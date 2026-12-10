"""Offline idempotency tests for analytics upserts (no live API)."""

import sqlite3
from pathlib import Path

from pipeline.storage import count_rows, upsert_indicator_values


def _fixture_rows():
    return [
        {
            "country_code": "USA",
            "country_name": "United States",
            "indicator_code": "SP.POP.TOTL",
            "indicator_name": "Population, total",
            "year": 2020,
            "value": 331_000_000.0,
            "is_missing": 0,
        },
        {
            "country_code": "USA",
            "country_name": "United States",
            "indicator_code": "SP.DYN.LE00.IN",
            "indicator_name": "Life expectancy at birth, total years",
            "year": 2020,
            "value": None,
            "is_missing": 1,
        },
        {
            "country_code": "BRA",
            "country_name": "Brazil",
            "indicator_code": "SP.POP.TOTL",
            "indicator_name": "Population, total",
            "year": 2020,
            "value": 213_000_000.0,
            "is_missing": 0,
        },
    ]


def test_upsert_indicator_values_twice_does_not_duplicate(tmp_path: Path):
    db_path = tmp_path / "test.sqlite"
    rows = _fixture_rows()

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        upsert_indicator_values(conn, rows)
        first_count = count_rows(conn, "indicator_values")
        upsert_indicator_values(conn, rows)
        second_count = count_rows(conn, "indicator_values")

    assert first_count == len(rows)
    assert second_count == first_count
