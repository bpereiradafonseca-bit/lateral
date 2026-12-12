"""Load pipeline configuration from YAML."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml

DEFAULT_CONFIG_PATH = Path(
    os.getenv(
        "PIPELINE_CONFIG_PATH",
        Path(__file__).resolve().parents[1] / "config" / "pipeline.yaml",
    )
)


@dataclass(frozen=True)
class PipelineConfig:
    raw: Dict[str, Any]
    config_path: Path

    @property
    def countries(self) -> List[str]:
        return list(self.raw["scope"]["countries"])

    @property
    def indicators(self) -> Dict[str, Dict[str, Any]]:
        return dict(self.raw["scope"]["indicators"])

    @property
    def year_start(self) -> int:
        return int(self.raw["scope"]["year_start"])

    @property
    def year_end(self) -> int:
        return int(self.raw["scope"]["year_end"])

    @property
    def base_url(self) -> str:
        return str(self.raw["world_bank"]["base_url"]).rstrip("/")

    @property
    def per_page(self) -> int:
        return int(self.raw["world_bank"]["per_page"])

    @property
    def response_format(self) -> str:
        return str(self.raw["world_bank"]["format"])

    @property
    def timeout_seconds(self) -> int:
        return int(self.raw["world_bank"]["timeout_seconds"])

    @property
    def max_retries(self) -> int:
        return int(self.raw["world_bank"]["max_retries"])

    @property
    def retry_backoff_seconds(self) -> float:
        return float(self.raw["world_bank"]["retry_backoff_seconds"])

    @property
    def raw_dir(self) -> Path:
        return Path(self.raw["paths"]["raw_dir"])

    @property
    def analytical_db(self) -> Path:
        return Path(self.raw["paths"]["analytical_db"])

    @property
    def reports_dir(self) -> Path:
        return Path(self.raw["paths"].get("reports_dir", "data/reports"))


def load_pipeline_config(config_path: Path | None = None) -> PipelineConfig:
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"Pipeline config must be a mapping: {path}")
    return PipelineConfig(raw=payload, config_path=path)
