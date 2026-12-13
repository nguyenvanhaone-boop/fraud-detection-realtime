# MLflow tracking server + model registry for MLOPS-02 (DEC-023).
# The upstream image has no PostgreSQL driver; add a pinned one and run as a
# non-root user. Keep the server version equal to ml/requirements-mlflow.txt.
FROM ghcr.io/mlflow/mlflow:v3.15.2

RUN pip install --no-cache-dir psycopg2-binary==2.9.10 \
    && groupadd --system --gid 10001 mlflow \
    && useradd --system --uid 10001 --gid mlflow --home-dir /mlflow --shell /usr/sbin/nologin mlflow \
    && mkdir -p /mlflow/artifacts \
    && chown -R mlflow:mlflow /mlflow

USER mlflow
WORKDIR /mlflow
EXPOSE 5000
