# World Bank Indicators Pipeline

Local Dagster pipeline that ingests yearly country indicators from the public World Bank API, prepares analytics tables, and generates reporting outputs.

## Prerequisites

- Docker Desktop (or Docker Engine + Compose)

## Run pipeline (single command)

From a clean checkout:

```bash
docker compose run --rm --build dagster ./run_ingest.sh
```

This:

1. Pulls country metadata and indicator observations from the World Bank API  
2. Writes raw JSON under `data/raw/`  
3. Upserts cleaned tables in SQLite  
4. Builds analytics-ready `indicator_values`  
5. Creates reporting SQL views + CSV samples + interactive HTML

## Optional: Dagster UI

```bash
docker compose up --build
```

Open http://localhost:3000 and run job `world_bank_ingest_job`.

## Configuration

Edit [`config/pipeline.yaml`](config/pipeline.yaml) for countries, indicators, years, API settings, and paths. No API key or cloud account is required.

### Add a country or indicator (no code copy)

- Country → append ISO3 under `scope.countries`  
- Indicator → add code + `name` under `scope.indicators`  
- Years → change `year_start` / `year_end`

Then re-run the command above.

## Outputs

| Path | Contents |
| --- | --- |
| `data/raw/...` | Raw API payloads |
| `data/analytical/worldbank.sqlite` | Cleaned tables, `indicator_values`, reporting views |
| `data/reports/indicators_report.html` | Interactive HTML report |
| `data/reports/*.csv` | Sample reporting extracts |

Open the report:

```bash
open data/reports/indicators_report.html
```

Reporting views and YoY rules: [`docs/REPORTS.md`](docs/REPORTS.md)

## Data model

See [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) for grain, business keys, relationships, and missing-value rules.

**Analysts:** query `indicator_values` (friendly names; missing values are `NULL` / `is_missing = 1`).

## Pipeline guarantees

- **Paging / failures:** API client pages results and retries transient errors  
- **Traceability:** cleaned rows keep source URL / raw file path / fetch time  
- **Idempotency:** re-runs upsert on business keys — no duplicate analytical rows  
- **Missing values:** never coerced to zero  

## Tests (offline — no live API)

```bash
docker compose run --rm --build dagster pytest -q
```

Results print in the terminal (`9 passed`, etc.). These tests use fixture data only.
