"""Extract stage: pull raw World Bank indicator payloads."""

from dagster import AssetExecutionContext, asset

from worldbank_pipeline.config.settings import load_pipeline_settings
from worldbank_pipeline.resources.world_bank import WorldBankApiResource


@asset(
    group_name="extract",
    description=(
        "Retrieve raw yearly indicator observations from the public World Bank API "
        "for the configured countries, indicators, and year range."
    ),
)
def raw_world_bank_indicators(
    context: AssetExecutionContext,
    world_bank_api: WorldBankApiResource,
) -> None:
    """Scaffold asset — fetch + persistence logic comes next."""
    settings = load_pipeline_settings()
    context.log.info(
        "Extract scaffold ready | countries=%s indicators=%s years=%s-%s base_url=%s",
        settings.countries,
        list(settings.indicators),
        settings.year_start,
        settings.year_end,
        world_bank_api.base_url,
    )
    context.log.warning(
        "raw_world_bank_indicators is a scaffold stub and does not call the API yet."
    )
