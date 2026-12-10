# World Bank Indicators Pipeline

Local, configuration-driven Dagster pipeline that retrieves yearly country indicators from the public World Bank API, prepares them for analytics, and produces reporting outputs.

> Status: **scaffold only**. Project structure, Docker/Dagster wiring, config, and job/asset stubs are in place. Extract / prepare / report logic will be implemented next.

## Stack

- Python 3.11 in Docker (local non-Docker runs: Python 3.9+)
- Dagster (+ Dagster webserver)
- Docker / Docker Compose
- Config: `config/pipeline.yaml`

## Repository layout

```text
config/pipeline.yaml          # countries, indicators, years, paths
dagster_home/dagster.yaml     # local Dagster instance config
src/worldbank_pipeline/
  assets/                     # extract → prepare → report stubs
  jobs/                       # world_bank_indicators_job
  resources/                  # WorldBankApiResource scaffold
  config/settings.py          # YAML loader
  definitions.py              # Dagster Definitions entrypoint
data/{raw,prepared,reports}/  # local data products
docker-compose.yml
Dockerfile
workspace.yaml
```

## Prerequisites

- Docker Desktop (or compatible Docker Engine + Compose)
- Optional for local (non-Docker) runs: Python 3.11+, `pip`

## Quick start (Docker)

```bash
docker compose up --build
```

Open the Dagster UI: [http://localhost:3000](http://localhost:3000)

You should see:

- Assets: `raw_world_bank_indicators` → `prepared_country_indicators` → `reporting_outputs`
- Job: `world_bank_indicators_job`

Materializing the job currently runs **scaffold stubs** (logs only; no API calls or files yet).

Stop:

```bash
docker compose down
```

## Local development (without Docker)

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
pip install -e .
export DAGSTER_HOME="$(pwd)/dagster_home"
export PIPELINE_CONFIG_PATH="$(pwd)/config/pipeline.yaml"
dagster dev -w workspace.yaml
```

## Configuration

Edit `config/pipeline.yaml` to change:

- Country ISO3 codes
- Indicator codes / labels
- Year range
- Output directories
- World Bank API base settings

Application code reads this file via `load_pipeline_settings()` — scope changes should not require code edits.

## Assessment scope (locked so far)

| Item | Value |
| --- | --- |
| Source | Public World Bank API (no key) |
| Countries | BRA, CAN, DEU, GBR, IND, JPN, MEX, USA, ZAF |
| Indicators | SP.POP.TOTL, NY.GDP.MKTP.CD, NY.GDP.PCAP.CD, SP.DYN.LE00.IN |
| Years | 2018–2024 |
| Missing data | Meaningful nulls — never treated as zero |
| Deliverables | README, sample report outputs (e.g. CSV), GitHub repo with commit history |
| Runtime | Must run locally via README; Docker preferred |

## Assumptions / trade-offs / AI usage

To be completed during development once requirements are fully asserted and implementation decisions are finalized.

## Next

1. Finish asserting remaining requirements (reporting queries, acceptance criteria).
2. Implement World Bank client + extract persistence.
3. Implement prepare / analytics model (null-preserving).
4. Implement reporting outputs + sample CSVs.
5. Flesh out README walkthrough, trade-offs, and AI usage notes.
