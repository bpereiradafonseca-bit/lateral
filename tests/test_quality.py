"""Offline data-quality tests (no live API)."""

import pytest

from pipeline.quality import (
    DataQualityError,
    check_gdp_population_consistency,
    check_missing_flags,
    check_unique_grain,
    run_all_checks,
)


def _row(country, indicator, year, value, is_missing=None):
    if is_missing is None:
        is_missing = 1 if value is None else 0
    return {
        "country_code": country,
        "country_name": country,
        "indicator_code": indicator,
        "indicator_name": indicator,
        "year": year,
        "value": value,
        "is_missing": is_missing,
    }


def test_unique_grain_passes():
    rows = [
        _row("USA", "SP.POP.TOTL", 2020, 100.0),
        _row("USA", "SP.POP.TOTL", 2021, 101.0),
    ]
    check_unique_grain(rows)


def test_unique_grain_fails_on_duplicates():
    rows = [
        _row("USA", "SP.POP.TOTL", 2020, 100.0),
        _row("USA", "SP.POP.TOTL", 2020, 100.0),
    ]
    with pytest.raises(DataQualityError, match="Duplicate grain"):
        check_unique_grain(rows)


def test_missing_flags_pass():
    rows = [
        _row("USA", "SP.POP.TOTL", 2020, 100.0, is_missing=0),
        _row("USA", "SP.DYN.LE00.IN", 2020, None, is_missing=1),
    ]
    check_missing_flags(rows)


def test_missing_flags_fail_when_mismatched():
    rows = [_row("USA", "SP.POP.TOTL", 2020, None, is_missing=0)]
    with pytest.raises(DataQualityError, match="is_missing"):
        check_missing_flags(rows)


def test_gdp_consistency_passes_within_tolerance():
    # GDP ≈ 20000 * 10 = 200000
    rows = [
        _row("USA", "NY.GDP.MKTP.CD", 2020, 200_000.0),
        _row("USA", "NY.GDP.PCAP.CD", 2020, 20_000.0),
        _row("USA", "SP.POP.TOTL", 2020, 10.0),
    ]
    check_gdp_population_consistency(rows)


def test_gdp_consistency_fails_when_inconsistent():
    rows = [
        _row("USA", "NY.GDP.MKTP.CD", 2020, 200_000.0),
        _row("USA", "NY.GDP.PCAP.CD", 2020, 20_000.0),
        _row("USA", "SP.POP.TOTL", 2020, 100.0),  # implies 2_000_000
    ]
    with pytest.raises(DataQualityError, match="inconsistency"):
        check_gdp_population_consistency(rows)


def test_gdp_consistency_skips_when_any_missing():
    rows = [
        _row("USA", "NY.GDP.MKTP.CD", 2020, 200_000.0),
        _row("USA", "NY.GDP.PCAP.CD", 2020, None),
        _row("USA", "SP.POP.TOTL", 2020, 10.0),
    ]
    check_gdp_population_consistency(rows)


def test_run_all_checks_on_good_fixture():
    rows = [
        _row("USA", "NY.GDP.MKTP.CD", 2020, 200_000.0),
        _row("USA", "NY.GDP.PCAP.CD", 2020, 20_000.0),
        _row("USA", "SP.POP.TOTL", 2020, 10.0),
        _row("USA", "SP.DYN.LE00.IN", 2020, None),
    ]
    run_all_checks(rows)
