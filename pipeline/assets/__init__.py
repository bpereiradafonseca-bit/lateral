from pipeline.assets.analytical import country_metadata, indicator_observations
from pipeline.assets.raw import raw_country_metadata, raw_indicator_observations

ALL_ASSETS = [
    raw_country_metadata,
    raw_indicator_observations,
    country_metadata,
    indicator_observations,
]

__all__ = [
    "ALL_ASSETS",
    "raw_country_metadata",
    "raw_indicator_observations",
    "country_metadata",
    "indicator_observations",
]
