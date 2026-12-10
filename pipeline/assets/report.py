"""Reporting outputs: SQL views, CSV samples, interactive HTML."""

from dagster import AssetExecutionContext, MaterializeResult, MetadataValue, asset

from pipeline.config import load_pipeline_config
from pipeline.reporting import generate_reports
from pipeline.storage import connect_db


@asset(
    deps=["indicator_values"],
    group_name="report",
    description=(
        "Create reporting SQL views, export sample CSVs, and generate an "
        "interactive HTML presentation with metric details."
    ),
)
def reporting_outputs(context: AssetExecutionContext) -> MaterializeResult:
    config = load_pipeline_config()
    reports_dir = config.reports_dir

    with connect_db(config.analytical_db) as conn:
        result = generate_reports(conn, reports_dir)

    context.log.info(
        "Wrote reports to %s (views=%s counts=%s)",
        reports_dir,
        result["views"],
        result["view_counts"],
    )
    return MaterializeResult(
        metadata={
            "html_path": result["html_path"],
            "csv_paths": MetadataValue.json(result["csv_paths"]),
            "views": MetadataValue.json(result["views"]),
            "view_row_counts": MetadataValue.json(result["view_counts"]),
        }
    )
