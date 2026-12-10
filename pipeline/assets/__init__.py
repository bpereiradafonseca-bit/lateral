from pipeline.assets.analytical import country_metadata, indicator_observations
from pipeline.assets.prepare import indicator_values
from pipeline.assets.raw import raw_country_metadata, raw_indicator_observations

ALL_ASSETS = [
    raw_country_metadata,
    raw_indicator_observations,
    country_metadata,
    indicator_observations,
    indicator_values,
]

__all__ = [
    "ALL_ASSETS",
    "raw_country_metadata",
    "raw_indicator_observations",
    "country_metadata",
    "indicator_observations",
    "indicator_values",
]
