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

### Technical meeting decks

Self-contained HTML in `documentation/` (01–03 = one-page overviews; 04 = full slides with ← →):

```bash
open documentation/presentations-index.html
```

| Deck | File |
| --- | --- |
| Repo files & run order (1 page) | [`documentation/01-repo-and-run-order.html`](documentation/01-repo-and-run-order.html) |
| Data model (1 page) | [`documentation/02-data-model.html`](documentation/02-data-model.html) |
| Architecture (1 page) | [`documentation/03-architecture.html`](documentation/03-architecture.html) |
| End-to-end presentation (slides) | [`documentation/04-end-to-end-presentation.html`](documentation/04-end-to-end-presentation.html) |

Reporting views and YoY rules: [`docs/REPORTS.md`](docs/REPORTS.md)

## Data model

See [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) for grain, business keys, relationships, and missing-value rules.

**Analysts:** query `indicator_values` (friendly names; missing values are `NULL` / `is_missing = 1`).

## Pipeline guarantees

- **Paging / failures:** API client pages results and retries transient errors  
- **Traceability:** cleaned rows keep source URL / raw file path / fetch time  
- **Idempotency:** re-runs upsert on business keys — no duplicate analytical rows  
- **Missing values:** never coerced to zero  

## Future work: data quality and testing (incomplete)

**Status: incomplete — deferred to future work.**

Assessment item **4. Data quality and testing** was **not completed** for this submission. In particular, the **test piece** (automated offline tests / data-quality suite) is unfinished and should be treated as future work:

- Implement automated data-quality checks and tests that give confidence in correctness and safe reprocessing
- Check that related indicators are consistent with each other (e.g. GDP vs GDP per capita × population)
- Ensure tests run **without calling the live API** (fixtures/mocks only)

Do not treat testing or DQ automation as a finished deliverable until this future work is done.

## Production design note

How this local design would operate in production (bullet summary).

### Scheduling and incremental refreshes

- Run `world_bank_ingest_job` on a Dagster **schedule** (e.g. daily or weekly); add a **sensor** if upstream publish signals become available.
- For this small config-driven scope, a full refresh of the configured countries/indicators/years is acceptable and simple.
- For larger history, partition by year (and optionally country): only re-extract partitions whose World Bank `lastupdated` (or equivalent watermark) changed since the last successful run.
- Keep `config/pipeline.yaml` (or env-specific config) as the source of truth for scope so schedule runs do not require code changes.

### Handling late, corrected, or changed source data

- Store raw API payloads in immutable/versioned paths (e.g. include fetch timestamp) so corrections never silently destroy audit history; today’s deterministic overwrite paths would become dated snapshots in production.
- Continue **upserting** cleaned and analytics tables on business keys (`country`, `indicator`, `year`) so late corrections replace prior values instead of duplicating rows.
- After corrected raw lands, re-materialize downstream assets (`indicator_values` → reporting views/HTML) so reports stay consistent with the latest accepted source.

### Monitoring, alerting, and data-quality failures

- Alert on Dagster run failures, long runtimes, and empty extracts (zero rows for an expected partition).
- Once data-quality work is completed (see Future work above), promote those checks into **asset checks / gates** and fail or warn the run on threshold breaches (unique grain, missing-value flags, related-indicator consistency).
- Track and alert on rising missingness, unexpected YoY spikes, and row-count drift vs the previous successful run.
- Ship run metadata (row counts, missing %, DQ results) to logs/metrics (CloudWatch, Azure Monitor, Datadog, etc.).

### Backfills and replay-ability

- Replay any slice by adjusting year range and country/indicator lists in config, then re-running the same job — no one-off scripts.
- Idempotent upserts make reprocessing safe: re-running the same scope does not create duplicate analytical records.
- For large backfills, run partitioned Dagster backfills (by year) with bounded concurrency against the API and the warehouse.
- Replay from retained raw snapshots when the API is unavailable or when you need bit-for-bit reproducibility of a past extract.

### Mapping local design to cloud (AWS or Azure)

| Local piece | AWS-oriented | Azure-oriented |
| --- | --- | --- |
| Dagster assets / `world_bank_ingest_job` | Dagster on ECS/EKS (or orchestrate Glue jobs from Dagster) | Dagster on AKS / Container Apps |
| `data/raw/` JSON | S3 (raw zone) | ADLS Gen2 (raw container) |
| Clean / prepare transforms | AWS Glue or EMR (Spark) | ADF + Synapse Spark / Fabric notebooks |
| SQLite tables (`indicator_values`, views) | Snowflake tables (load via Snowpipe / COPY from S3) | Snowflake on Azure, or Synapse/Fabric warehouse |
| Reports (CSV / HTML) | Export to S3 + BI (QuickSight/Tableau) or static hosting | Export to ADLS + Power BI / static web app |
| Config (`pipeline.yaml`) | S3/SSM + CI-deployed config per env | Azure App Config / Key Vault + repo config |
| DQ + tests (future) | CI pytest + warehouse DQ jobs / Great Expectations optional | Same pattern on Azure DevOps / GitHub Actions |

Same logical flow in either cloud: **extract → raw object store → transform (Glue/EMR or Synapse/Fabric) → warehouse (Snowflake or equivalent) → reporting**, with Dagster owning schedule, lineage, retries, and backfills.
