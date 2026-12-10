"""Data-quality checks for analytics-ready indicator_values rows."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Mapping, Sequence, Tuple

GDP_CODE = "NY.GDP.MKTP.CD"
GDP_PCAP_CODE = "NY.GDP.PCAP.CD"
POP_CODE = "SP.POP.TOTL"
DEFAULT_GDP_TOLERANCE = 0.05


class DataQualityError(ValueError):
    """Raised when one or more data-quality checks fail."""


def _key(row: Mapping[str, Any]) -> Tuple[Any, Any, Any]:
    return (row["country_code"], row["indicator_code"], row["year"])


def check_unique_grain(rows: Sequence[Mapping[str, Any]]) -> None:
    seen = set()
    duplicates = []
    for row in rows:
        grain = _key(row)
        if grain in seen:
            duplicates.append(grain)
        seen.add(grain)
    if duplicates:
        raise DataQualityError(
            f"Duplicate grain keys in indicator_values: {duplicates[:10]}"
        )


def check_missing_flags(rows: Sequence[Mapping[str, Any]]) -> None:
    bad: List[Tuple[Any, Any, Any]] = []
    for row in rows:
        value = row.get("value")
        is_missing = int(row.get("is_missing", 0))
        expected = 1 if value is None else 0
        if is_missing != expected:
            bad.append(_key(row))
    if bad:
        raise DataQualityError(
            "is_missing must be 1 iff value is NULL; bad rows: "
            f"{bad[:10]}"
        )


def check_gdp_population_consistency(
    rows: Sequence[Mapping[str, Any]],
    tolerance: float = DEFAULT_GDP_TOLERANCE,
) -> None:
    """When GDP, GDP/capita, and population are all present, require GDP ≈ GDP_PCAP * POP."""
    by_country_year: Dict[Tuple[Any, Any], Dict[str, Any]] = defaultdict(dict)
    for row in rows:
        code = row["indicator_code"]
        if code not in {GDP_CODE, GDP_PCAP_CODE, POP_CODE}:
            continue
        by_country_year[(row["country_code"], row["year"])][code] = row.get("value")

    failures: List[str] = []
    for (country, year), values in sorted(by_country_year.items()):
        gdp = values.get(GDP_CODE)
        gdp_pcap = values.get(GDP_PCAP_CODE)
        pop = values.get(POP_CODE)
        if gdp is None or gdp_pcap is None or pop is None:
            continue
        if gdp == 0:
            failures.append(f"{country}/{year}: GDP is zero")
            continue
        implied = float(gdp_pcap) * float(pop)
        rel_error = abs(float(gdp) - implied) / abs(float(gdp))
        if rel_error > tolerance:
            failures.append(
                f"{country}/{year}: GDP={gdp}, GDP_PCAP*POP={implied:.4f}, "
                f"rel_error={rel_error:.4%} (tolerance={tolerance:.0%})"
            )
    if failures:
        raise DataQualityError(
            "GDP / GDP-per-capita / population inconsistency: "
            + "; ".join(failures[:10])
        )


def run_all_checks(
    rows: Sequence[Mapping[str, Any]],
    tolerance: float = DEFAULT_GDP_TOLERANCE,
) -> None:
    check_unique_grain(rows)
    check_missing_flags(rows)
    check_gdp_population_consistency(rows, tolerance=tolerance)
