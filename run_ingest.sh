#!/usr/bin/env bash
set -euo pipefail

cd /opt/dagster/app
exec dagster job execute -f pipeline/definitions.py -j world_bank_ingest_job
