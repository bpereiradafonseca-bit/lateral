"""Load and validate pipeline configuration from YAML."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG_PATH = Path(
    os.getenv(
        "PIPELINE_CONFIG_PATH",
        Path(__file__).resolve().parents[3] / "config" / "pipeline.yaml",
    )
)


@dataclass(frozen=True)
class PipelineSettings:
    """Typed view of config/pipeline.yaml."""

    raw: dict[str, Any]
    config_path: Path

    @property
    def countries(self) -> list[str]:
        return list(self.raw["scope"]["countries"])

    @property
    def indicators(self) -> dict[str, dict[str, Any]]:
        return dict(self.raw["scope"]["indicators"])

    @property
    def year_start(self) -> int:
        return int(self.raw["scope"]["year_start"])

    @property
    def year_end(self) -> int:
        return int(self.raw["scope"]["year_end"])

    @property
    def base_url(self) -> str:
        return str(self.raw["world_bank"]["base_url"])

    @property
    def raw_dir(self) -> Path:
        return Path(self.raw["paths"]["raw_dir"])

    @property
    def prepared_dir(self) -> Path:
        return Path(self.raw["paths"]["prepared_dir"])

    @property
    def reports_dir(self) -> Path:
        return Path(self.raw["paths"]["reports_dir"])


def load_pipeline_settings(config_path: Path | None = None) -> PipelineSettings:
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"Pipeline config must be a mapping: {path}")
    return PipelineSettings(raw=payload, config_path=path)
