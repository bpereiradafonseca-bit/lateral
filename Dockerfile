FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DAGSTER_HOME=/opt/dagster/dagster_home \
    PYTHONPATH=/opt/dagster/app

WORKDIR /opt/dagster/app

RUN mkdir -p ${DAGSTER_HOME}

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY workspace.yaml .
COPY config ./config
COPY pipeline ./pipeline
COPY tests ./tests
COPY run_ingest.sh ./run_ingest.sh

RUN mkdir -p /opt/dagster/app/data/raw /opt/dagster/app/data/analytical /opt/dagster/app/data/reports \
    && chmod +x /opt/dagster/app/run_ingest.sh

ENV PIPELINE_CONFIG_PATH=/opt/dagster/app/config/pipeline.yaml

EXPOSE 3000

CMD ["dagster", "dev", "-h", "0.0.0.0", "-p", "3000", "-w", "workspace.yaml"]
