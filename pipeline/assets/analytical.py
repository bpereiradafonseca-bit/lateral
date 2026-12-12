"""Analytical assets: normalize raw payloads into idempotent SQLite tables."""

from typing import Any, Dict, List, Optional

from dagster import AssetExecutionContext, MaterializeResult, asset

from pipeline.config import load_pipeline_config
from pipeline.storage import (
    connect_db,
    count_rows,
    list_json_files,
    read_json,
    upsert_country_metadata,
    upsert_indicator_observations,
)


def _nested_value(record: Dict[str, Any], *keys: str) -> Optional[Any]:
    current: Any = record
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


@asset(
    deps=["raw_country_metadata"],
    group_name="ingest_analytical",
    description=(
        "Normalized country metadata with provenance. Idempotent on iso3 primary key."
    ),
)
def country_metadata(context: AssetExecutionContext) -> MaterializeResult:
    config = load_pipeline_config()
    raw_files = list_json_files(config.raw_dir / "countries")
    rows: List[Dict[str, Any]] = []

    for raw_path in raw_files:
        envelope = read_json(raw_path)
        payload = envelope.get("payload") or []
        records = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        if not records:
            continue
        for record in records:
            if not isinstance(record, dict):
                continue
            iso3 = record.get("id")
            if not iso3 or iso3 not in config.countries:
                continue
            rows.append(
                {
                    "iso3": iso3,
                    "iso2": record.get("iso2Code"),
                    "name": record.get("name"),
                    "region": _nested_value(record, "region", "value"),
                    "income_level": _nested_value(record, "incomeLevel", "value"),
                    "lending_type": _nested_value(record, "lendingType", "value"),
                    "capital_city": record.get("capitalCity"),
                    "longitude": record.get("longitude"),
                    "latitude": record.get("latitude"),
                    "source_request_url": envelope.get("request_url"),
                    "source_fetched_at": envelope.get("fetched_at"),
                    "source_raw_path": str(raw_path),
                    "source_page": envelope.get("page"),
                    "source_lastupdated": envelope.get("lastupdated"),
                }
            )

    with connect_db(config.analytical_db) as conn:
        upsert_country_metadata(conn, rows)
        total = count_rows(conn, "country_metadata")

    context.log.info(
        "Upserted %s country metadata rows (table total=%s)", len(rows), total
    )
    return MaterializeResult(
        metadata={
            "rows_upserted": len(rows),
            "table_row_count": total,
            "db_path": str(config.analytical_db),
            "raw_files_read": len(raw_files),
        }
    )


@asset(
    deps=["raw_indicator_observations"],
    group_name="ingest_analytical",
    description=(
        "Normalized indicator observations with provenance. Idempotent on "
        "(country_iso3, indicator_code, year). Null API values stored as NULL."
    ),
)
def indicator_observations(context: AssetExecutionContext) -> MaterializeResult:
    config = load_pipeline_config()
    raw_files = list_json_files(config.raw_dir / "indicators")
    rows: List[Dict[str, Any]] = []
    null_values = 0

    for raw_path in raw_files:
        envelope = read_json(raw_path)
        payload = envelope.get("payload") or []
        records = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        if not records:
            continue
        for record in records:
            if not isinstance(record, dict):
                continue
            country_iso3 = record.get("countryiso3code") or _nested_value(
                record, "country", "id"
            )
            indicator_code = _nested_value(record, "indicator", "id") or envelope.get(
                "indicator_code"
            )
            year_raw = record.get("date")
            if not country_iso3 or not indicator_code or year_raw is None:
                continue
            if country_iso3 not in config.countries:
                continue
            if indicator_code not in config.indicators:
                continue
            try:
                year = int(year_raw)
            except (TypeError, ValueError):
                continue
            if year < config.year_start or year > config.year_end:
                continue

            value = record.get("value")
            if value is None:
                null_values += 1

            rows.append(
                {
                    "country_iso3": country_iso3,
                    "indicator_code": indicator_code,
                    "year": year,
                    "value": value,
                    "indicator_name": _nested_value(record, "indicator", "value"),
                    "country_name": _nested_value(record, "country", "value"),
                    "unit": record.get("unit") or None,
                    "obs_status": record.get("obs_status") or None,
                    "decimal": record.get("decimal"),
                    "source_request_url": envelope.get("request_url"),
                    "source_fetched_at": envelope.get("fetched_at"),
                    "source_raw_path": str(raw_path),
                    "source_page": envelope.get("page"),
                    "source_lastupdated": envelope.get("lastupdated"),
                }
            )

    with connect_db(config.analytical_db) as conn:
        upsert_indicator_observations(conn, rows)
        total = count_rows(conn, "indicator_observations")

    context.log.info(
        "Upserted %s observation rows (null values=%s, table total=%s)",
        len(rows),
        null_values,
        total,
    )
    return MaterializeResult(
        metadata={
            "rows_upserted": len(rows),
            "null_values": null_values,
            "table_row_count": total,
            "db_path": str(config.analytical_db),
            "raw_files_read": len(raw_files),
        }
    )
