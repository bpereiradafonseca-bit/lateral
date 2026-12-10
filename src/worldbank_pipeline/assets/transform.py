"""Transform stage: prepare analytics-ready datasets."""

from dagster import AssetExecutionContext, asset

from worldbank_pipeline.config.settings import load_pipeline_settings


@asset(
    deps=["raw_world_bank_indicators"],
    group_name="prepare",
    description=(
        "Normalize raw World Bank payloads into an analytics-ready dataset. "
        "Missing values are preserved as nulls (never coerced to zero)."
    ),
)
def prepared_country_indicators(context: AssetExecutionContext) -> None:
    """Scaffold asset — cleaning / modeling logic comes next."""
    settings = load_pipeline_settings()
    context.log.info(
        "Prepare scaffold ready | prepared_dir=%s",
        settings.prepared_dir,
    )
    context.log.warning(
        "prepared_country_indicators is a scaffold stub and does not write data yet."
    )
