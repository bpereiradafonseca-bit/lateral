"""Job definitions for the World Bank indicators pipeline."""

from dagster import AssetSelection, define_asset_job

world_bank_indicators_job = define_asset_job(
    name="world_bank_indicators_job",
    selection=AssetSelection.groups("extract", "prepare", "report"),
    description=(
        "End-to-end local pipeline: extract World Bank indicators, prepare an "
        "analytics dataset, and emit reporting outputs."
    ),
)
