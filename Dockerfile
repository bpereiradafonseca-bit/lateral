FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DAGSTER_HOME=/opt/dagster/dagster_home

WORKDIR /opt/dagster/app

COPY requirements.txt pyproject.toml ./
COPY src ./src
COPY config ./config
COPY workspace.yaml ./
COPY dagster_home/dagster.yaml ${DAGSTER_HOME}/dagster.yaml

COPY setup.cfg ./

RUN mkdir -p ${DAGSTER_HOME} \
    && mkdir -p /opt/dagster/app/data/raw \
    && mkdir -p /opt/dagster/app/data/prepared \
    && mkdir -p /opt/dagster/app/data/reports \
    && pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e .

EXPOSE 3000

CMD ["dagster", "dev", "-h", "0.0.0.0", "-p", "3000", "-w", "workspace.yaml"]
