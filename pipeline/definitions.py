"""Dagster Definitions: World Bank ingest pipeline."""

from dagster import AssetSelection, Definitions, define_asset_job

from pipeline.assets import ALL_ASSETS
from pipeline.config import load_pipeline_config
from pipeline.resources import WorldBankApiResource

world_bank_ingest_job = define_asset_job(
    name="world_bank_ingest_job",
    selection=AssetSelection.groups(
        "ingest_raw", "ingest_analytical", "prepare", "report"
    ),
    description=(
        "Retrieve World Bank data, prepare analytics tables, create reporting "
        "views, and generate CSV/HTML outputs."
    ),
)


def _build_resources() -> dict:
    config = load_pipeline_config()
    return {
        "world_bank_api": WorldBankApiResource(
            base_url=config.base_url,
            per_page=config.per_page,
            response_format=config.response_format,
            timeout_seconds=config.timeout_seconds,
            max_retries=config.max_retries,
            retry_backoff_seconds=config.retry_backoff_seconds,
        )
    }


defs = Definitions(
    assets=ALL_ASSETS,
    jobs=[world_bank_ingest_job],
    resources=_build_resources(),
)
