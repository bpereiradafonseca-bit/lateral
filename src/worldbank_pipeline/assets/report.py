"""Report stage: produce analyst-facing output files."""

from dagster import AssetExecutionContext, asset

from worldbank_pipeline.config.settings import load_pipeline_settings


@asset(
    deps=["prepared_country_indicators"],
    group_name="report",
    description=(
        "Generate a small set of reporting outputs (e.g. CSV) from the prepared "
        "analytics dataset for sample queries."
    ),
)
def reporting_outputs(context: AssetExecutionContext) -> None:
    """Scaffold asset — report queries / writers come next."""
    settings = load_pipeline_settings()
    context.log.info(
        "Report scaffold ready | reports_dir=%s enabled=%s",
        settings.reports_dir,
        settings.raw.get("reports", {}).get("enabled"),
    )
    context.log.warning(
        "reporting_outputs is a scaffold stub and does not emit report files yet."
    )
