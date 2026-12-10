"""Dagster Definitions entrypoint for the World Bank indicators pipeline."""

from __future__ import annotations

from dagster import Definitions

from worldbank_pipeline.assets import ALL_ASSETS
from worldbank_pipeline.config.settings import load_pipeline_settings
from worldbank_pipeline.jobs import ALL_JOBS
from worldbank_pipeline.resources import WorldBankApiResource


def _build_resources() -> dict:
    settings = load_pipeline_settings()
    world_bank_cfg = settings.raw.get("world_bank", {})
    return {
        "world_bank_api": WorldBankApiResource(
            base_url=world_bank_cfg.get("base_url", "https://api.worldbank.org/v2"),
            per_page=int(world_bank_cfg.get("per_page", 1000)),
            format=str(world_bank_cfg.get("format", "json")),
        )
    }


defs = Definitions(
    assets=ALL_ASSETS,
    jobs=ALL_JOBS,
    resources=_build_resources(),
)
