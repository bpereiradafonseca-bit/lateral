"""Local filesystem + SQLite helpers for raw and analytical persistence."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Sequence


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, payload: Any) -> str:
    ensure_parent(path)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return str(path)


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def connect_db(db_path: Path) -> sqlite3.Connection:
    ensure_parent(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_analytical_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS country_metadata (
            iso3 TEXT PRIMARY KEY,
            iso2 TEXT,
            name TEXT,
            region TEXT,
            income_level TEXT,
            lending_type TEXT,
            capital_city TEXT,
            longitude TEXT,
            latitude TEXT,
            source_request_url TEXT NOT NULL,
            source_fetched_at TEXT NOT NULL,
            source_raw_path TEXT NOT NULL,
            source_page INTEGER,
            source_lastupdated TEXT
        );

        CREATE TABLE IF NOT EXISTS indicator_observations (
            country_iso3 TEXT NOT NULL,
            indicator_code TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL,
            indicator_name TEXT,
            country_name TEXT,
            unit TEXT,
            obs_status TEXT,
            decimal INTEGER,
            source_request_url TEXT NOT NULL,
            source_fetched_at TEXT NOT NULL,
            source_raw_path TEXT NOT NULL,
            source_page INTEGER,
            source_lastupdated TEXT,
            PRIMARY KEY (country_iso3, indicator_code, year)
        );

        CREATE TABLE IF NOT EXISTS indicator_values (
            country_code TEXT NOT NULL,
            country_name TEXT,
            indicator_code TEXT NOT NULL,
            indicator_name TEXT,
            year INTEGER NOT NULL,
            value REAL,
            is_missing INTEGER NOT NULL,
            PRIMARY KEY (country_code, indicator_code, year)
        );
        """
    )
    conn.commit()


def upsert_country_metadata(conn: sqlite3.Connection, rows: Sequence[Dict[str, Any]]) -> int:
    init_analytical_schema(conn)
    conn.executemany(
        """
        INSERT OR REPLACE INTO country_metadata (
            iso3, iso2, name, region, income_level, lending_type, capital_city,
            longitude, latitude, source_request_url, source_fetched_at,
            source_raw_path, source_page, source_lastupdated
        ) VALUES (
            :iso3, :iso2, :name, :region, :income_level, :lending_type, :capital_city,
            :longitude, :latitude, :source_request_url, :source_fetched_at,
            :source_raw_path, :source_page, :source_lastupdated
        )
        """,
        list(rows),
    )
    conn.commit()
    return len(rows)


def upsert_indicator_observations(
    conn: sqlite3.Connection, rows: Sequence[Dict[str, Any]]
) -> int:
    init_analytical_schema(conn)
    conn.executemany(
        """
        INSERT OR REPLACE INTO indicator_observations (
            country_iso3, indicator_code, year, value, indicator_name, country_name,
            unit, obs_status, decimal, source_request_url, source_fetched_at,
            source_raw_path, source_page, source_lastupdated
        ) VALUES (
            :country_iso3, :indicator_code, :year, :value, :indicator_name, :country_name,
            :unit, :obs_status, :decimal, :source_request_url, :source_fetched_at,
            :source_raw_path, :source_page, :source_lastupdated
        )
        """,
        list(rows),
    )
    conn.commit()
    return len(rows)


def upsert_indicator_values(conn: sqlite3.Connection, rows: Sequence[Dict[str, Any]]) -> int:
    init_analytical_schema(conn)
    conn.executemany(
        """
        INSERT OR REPLACE INTO indicator_values (
            country_code, country_name, indicator_code, indicator_name,
            year, value, is_missing
        ) VALUES (
            :country_code, :country_name, :indicator_code, :indicator_name,
            :year, :value, :is_missing
        )
        """,
        list(rows),
    )
    conn.commit()
    return len(rows)


def count_rows(conn: sqlite3.Connection, table: str) -> int:
    cur = conn.execute(f"SELECT COUNT(*) AS n FROM {table}")
    return int(cur.fetchone()["n"])


def list_json_files(directory: Path) -> List[Path]:
    if not directory.exists():
        return []
    return sorted(path for path in directory.rglob("*.json") if path.is_file())
