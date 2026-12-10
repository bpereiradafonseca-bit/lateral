# World Bank Indicators Pipeline

Local Dagster pipeline that ingests yearly country indicators from the public World Bank API.

## Prerequisites

- Docker Desktop (or Docker Engine + Compose)

## Run ingestion (single command)

From a clean checkout:

```bash
docker compose run --rm --build dagster ./run_ingest.sh
```

This retrieves country metadata and indicator observations, writes raw API payloads under `data/raw/`, and upserts analytical rows into `data/analytical/worldbank.sqlite`.

## Optional: Dagster UI

```bash
docker compose up --build
```

Open http://localhost:3000 and run job `world_bank_ingest_job`.

## Configuration

Edit [`config/pipeline.yaml`](config/pipeline.yaml) for countries, indicators, years, API paging/retries, and local paths. No API key or cloud account is required.

## Outputs

| Path | Contents |
| --- | --- |
| `data/raw/countries/page_*.json` | Full country metadata API page payloads + provenance envelope |
| `data/raw/indicators/<code>/page_*.json` | Full indicator observation API page payloads + provenance envelope |
| `data/analytical/worldbank.sqlite` | Tables `country_metadata` and `indicator_observations` |

## Ingestion guarantees

- **Paging / failures:** The World Bank client follows `pages` until complete and retries transient network/5xx errors with backoff.
- **Traceability:** Each analytical row stores `source_request_url`, `source_fetched_at`, `source_raw_path`, `source_page`, and `source_lastupdated`.
- **Idempotency:** Raw files use deterministic paths (overwrite on re-run). Analytical tables use primary keys with `INSERT OR REPLACE`, so a re-run with unchanged source data does not create duplicate rows.
- **Missing values:** API `null` values are stored as SQL `NULL` (never coerced to zero).

## Scope covered so far

Data ingestion only. Analytics preparation beyond the normalized observation table and reporting outputs are next.
