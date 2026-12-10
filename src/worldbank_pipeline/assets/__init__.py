from worldbank_pipeline.assets.extract import raw_world_bank_indicators
from worldbank_pipeline.assets.report import reporting_outputs
from worldbank_pipeline.assets.transform import prepared_country_indicators

ALL_ASSETS = [
    raw_world_bank_indicators,
    prepared_country_indicators,
    reporting_outputs,
]

__all__ = [
    "ALL_ASSETS",
    "raw_world_bank_indicators",
    "prepared_country_indicators",
    "reporting_outputs",
]
