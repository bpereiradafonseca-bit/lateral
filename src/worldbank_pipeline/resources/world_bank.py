"""World Bank API client resource (scaffold only)."""

from __future__ import annotations

from dagster import ConfigurableResource


class WorldBankApiResource(ConfigurableResource):
    """HTTP client wrapper for the public World Bank API.

    Implementation will be added during development. This resource exists so
    assets can depend on a single, injectable API boundary.
    """

    base_url: str = "https://api.worldbank.org/v2"
    per_page: int = 1000
    format: str = "json"

    def fetch_indicator(
        self,
        country_codes: list[str],
        indicator_code: str,
        year_start: int,
        year_end: int,
    ) -> list[dict]:
        """Fetch indicator observations for the configured country/year scope."""
        raise NotImplementedError(
            "WorldBankApiResource.fetch_indicator will be implemented during development."
        )
