"""Prepare analytics-ready tables from cleaned ingest data."""

from typing import Any, Dict, List

from dagster import AssetExecutionContext, MaterializeResult, asset

from pipeline.config import load_pipeline_config
from pipeline.storage import connect_db, count_rows, upsert_indicator_values


@asset(
    deps=["country_metadata", "indicator_observations"],
    group_name="prepare",
    description=(
        "Analytics-ready indicator values: one row per country + indicator + year, "
        "with friendly names. Missing API values stay NULL (is_missing=1)."
    ),
)
def indicator_values(context: AssetExecutionContext) -> MaterializeResult:
    config = load_pipeline_config()
    indicator_names = {
        code: meta.get("name", code) for code, meta in config.indicators.items()
    }

    with connect_db(config.analytical_db) as conn:
        cleaned = conn.execute(
            """
            SELECT
                o.country_iso3,
                COALESCE(c.name, o.country_name) AS country_name,
                o.indicator_code,
                o.year,
                o.value
            FROM indicator_observations AS o
            LEFT JOIN country_metadata AS c
                ON c.iso3 = o.country_iso3
            WHERE o.country_iso3 IN ({country_placeholders})
              AND o.indicator_code IN ({indicator_placeholders})
              AND o.year BETWEEN ? AND ?
            """.format(
                country_placeholders=",".join("?" for _ in config.countries),
                indicator_placeholders=",".join("?" for _ in config.indicators),
            ),
            (
                *config.countries,
                *list(config.indicators.keys()),
                config.year_start,
                config.year_end,
            ),
        ).fetchall()

        rows: List[Dict[str, Any]] = []
        missing_count = 0
        for row in cleaned:
            value = row["value"]
            is_missing = 1 if value is None else 0
            if is_missing:
                missing_count += 1
            rows.append(
                {
                    "country_code": row["country_iso3"],
                    "country_name": row["country_name"],
                    "indicator_code": row["indicator_code"],
                    "indicator_name": indicator_names.get(
                        row["indicator_code"], row["indicator_code"]
                    ),
                    "year": int(row["year"]),
                    "value": value,
                    "is_missing": is_missing,
                }
            )

        upsert_indicator_values(conn, rows)
        total = count_rows(conn, "indicator_values")

    context.log.info(
        "Upserted %s indicator_values rows (missing=%s, table total=%s)",
        len(rows),
        missing_count,
        total,
    )
    return MaterializeResult(
        metadata={
            "rows_upserted": len(rows),
            "missing_values": missing_count,
            "table_row_count": total,
            "db_path": str(config.analytical_db),
        }
    )
