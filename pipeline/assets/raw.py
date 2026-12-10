"""Raw extraction assets: persist full World Bank API page payloads."""

from typing import List

from dagster import AssetExecutionContext, MaterializeResult, MetadataValue, asset

from pipeline.config import load_pipeline_config
from pipeline.resources.world_bank import WorldBankApiResource
from pipeline.storage import write_json


@asset(
    group_name="ingest_raw",
    description="Raw World Bank country metadata API responses (full page payloads).",
)
def raw_country_metadata(
    context: AssetExecutionContext,
    world_bank_api: WorldBankApiResource,
) -> MaterializeResult:
    config = load_pipeline_config()
    pages = world_bank_api.fetch_country_metadata(config.countries)

    written: List[str] = []
    for page in pages:
        out_path = config.raw_dir / "countries" / f"page_{page.page:04d}.json"
        envelope = {
            "request_url": page.request_url,
            "fetched_at": page.fetched_at,
            "page": page.page,
            "pages": page.pages,
            "per_page": page.per_page,
            "total": page.total,
            "lastupdated": page.lastupdated,
            "payload": page.payload,
        }
        written.append(write_json(out_path, envelope))
        context.log.info("Wrote country metadata page %s -> %s", page.page, out_path)

    return MaterializeResult(
        metadata={
            "files_written": len(written),
            "countries_requested": MetadataValue.json(config.countries),
            "paths": MetadataValue.json(written),
        }
    )


@asset(
    group_name="ingest_raw",
    description="Raw World Bank indicator observation API responses (full page payloads).",
)
def raw_indicator_observations(
    context: AssetExecutionContext,
    world_bank_api: WorldBankApiResource,
) -> MaterializeResult:
    config = load_pipeline_config()
    written: List[str] = []
    record_count = 0

    for indicator_code in config.indicators:
        pages = world_bank_api.fetch_indicator_observations(
            country_codes=config.countries,
            indicator_code=indicator_code,
            year_start=config.year_start,
            year_end=config.year_end,
        )
        for page in pages:
            out_path = (
                config.raw_dir
                / "indicators"
                / indicator_code
                / f"page_{page.page:04d}.json"
            )
            envelope = {
                "indicator_code": indicator_code,
                "request_url": page.request_url,
                "fetched_at": page.fetched_at,
                "page": page.page,
                "pages": page.pages,
                "per_page": page.per_page,
                "total": page.total,
                "lastupdated": page.lastupdated,
                "year_start": config.year_start,
                "year_end": config.year_end,
                "payload": page.payload,
            }
            written.append(write_json(out_path, envelope))
            record_count += len(page.records)
            context.log.info(
                "Wrote %s page %s (%s records) -> %s",
                indicator_code,
                page.page,
                len(page.records),
                out_path,
            )

    return MaterializeResult(
        metadata={
            "files_written": len(written),
            "observation_records_seen": record_count,
            "indicators": MetadataValue.json(list(config.indicators)),
            "paths": MetadataValue.json(written),
        }
    )
