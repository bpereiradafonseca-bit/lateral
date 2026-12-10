"""World Bank public API client with paging and retries."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests
from dagster import ConfigurableResource
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)


class WorldBankApiError(RuntimeError):
    """Raised when the World Bank API returns an unrecoverable error."""


class TransientWorldBankApiError(WorldBankApiError):
    """Raised for retryable API failures (timeouts already covered by requests)."""


@dataclass(frozen=True)
class ApiPageResult:
    """One paginated API response with provenance for traceability."""

    request_url: str
    fetched_at: str
    page: int
    pages: int
    per_page: int
    total: Optional[int]
    lastupdated: Optional[str]
    payload: Any
    records: List[Dict[str, Any]]


class WorldBankApiResource(ConfigurableResource):
    base_url: str = "https://api.worldbank.org/v2"
    per_page: int = 1000
    response_format: str = "json"
    timeout_seconds: int = 30
    max_retries: int = 5
    retry_backoff_seconds: float = 2.0

    def fetch_country_metadata(self, country_codes: List[str]) -> List[ApiPageResult]:
        country_path = ";".join(country_codes)
        return self._fetch_all_pages(f"/country/{country_path}")

    def fetch_indicator_observations(
        self,
        country_codes: List[str],
        indicator_code: str,
        year_start: int,
        year_end: int,
    ) -> List[ApiPageResult]:
        country_path = ";".join(country_codes)
        return self._fetch_all_pages(
            f"/country/{country_path}/indicator/{indicator_code}",
            extra_params={"date": f"{year_start}:{year_end}"},
        )

    def _fetch_all_pages(
        self,
        path: str,
        extra_params: Optional[Dict[str, Any]] = None,
    ) -> List[ApiPageResult]:
        pages: List[ApiPageResult] = []
        page = 1
        total_pages = 1

        while page <= total_pages:
            result = self._fetch_page(path=path, page=page, extra_params=extra_params)
            pages.append(result)
            total_pages = max(result.pages, 1)
            page += 1

        return pages

    def _fetch_page(
        self,
        path: str,
        page: int,
        extra_params: Optional[Dict[str, Any]] = None,
    ) -> ApiPageResult:
        params: Dict[str, Any] = {
            "format": self.response_format,
            "per_page": self.per_page,
            "page": page,
        }
        if extra_params:
            params.update(extra_params)

        url = f"{self.base_url.rstrip('/')}{path}"

        @retry(
            reraise=True,
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(
                multiplier=self.retry_backoff_seconds,
                min=self.retry_backoff_seconds,
                max=60,
            ),
            retry=retry_if_exception_type(
                (
                    requests.Timeout,
                    requests.ConnectionError,
                    TransientWorldBankApiError,
                )
            ),
        )
        def _get() -> requests.Response:
            response = requests.get(url, params=params, timeout=self.timeout_seconds)
            if response.status_code >= 500:
                raise TransientWorldBankApiError(
                    f"World Bank API server error {response.status_code} for {response.url}"
                )
            if response.status_code >= 400:
                raise WorldBankApiError(
                    f"World Bank API client error {response.status_code} for {response.url}: "
                    f"{response.text[:300]}"
                )
            return response

        response = _get()
        fetched_at = datetime.now(timezone.utc).isoformat()
        try:
            payload = response.json()
        except ValueError as exc:
            raise WorldBankApiError(
                f"World Bank API returned non-JSON for {response.url}"
            ) from exc

        meta, records = self._parse_payload(payload, response.url)
        return ApiPageResult(
            request_url=response.url,
            fetched_at=fetched_at,
            page=int(meta.get("page") or page),
            pages=int(meta.get("pages") or 1),
            per_page=int(meta.get("per_page") or self.per_page),
            total=meta.get("total"),
            lastupdated=meta.get("lastupdated"),
            payload=payload,
            records=records,
        )

    @staticmethod
    def _parse_payload(payload: Any, request_url: str) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
        if not isinstance(payload, list) or len(payload) < 1:
            raise WorldBankApiError(
                f"Unexpected World Bank payload shape for {request_url}: expected list"
            )

        meta = payload[0] if isinstance(payload[0], dict) else {}
        if len(payload) == 1 or payload[1] is None:
            return meta, []

        records = payload[1]
        if not isinstance(records, list):
            raise WorldBankApiError(
                f"Unexpected World Bank records shape for {request_url}: expected list"
            )
        return meta, [record for record in records if isinstance(record, dict)]
