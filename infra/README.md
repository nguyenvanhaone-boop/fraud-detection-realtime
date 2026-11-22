# Linux Deployment Boundary

Ubuntu 24.04 LTS is the deployment target for Topic 14. macOS and Windows/WSL2
are development environments; final Linux evidence must be captured on Ubuntu.

## Target layout

```text
Ubuntu 24.04
└── Docker Compose
    ├── fraud-web       # React dashboard
    ├── fraud-api       # FastAPI ingestion and analyst API
    ├── fraud-worker    # model scoring worker
    ├── postgres        # transactions, alerts and audit log
    ├── redis           # Redis Streams transport
    ├── mlflow          # experiments and model registry
    └── monitoring      # Prometheus/Grafana or equivalent
```

The dashboard can be self-hosted with `compose.web.yaml`. `compose.api.yaml`
runs FastAPI baseline scoring and persistent PostgreSQL separately;
`compose.api-test.yaml` uses an ephemeral test database. The dashboard is not
yet connected to the API. Worker/queue remains planned. MLflow (optional,
DEC-023) runs as its own project: `bash scripts/mlflow-service.sh init|up|smoke`.

Run the API and its isolated tests with `bash scripts/api-service.sh init`,
`bash scripts/api-service.sh up`, `bash scripts/api-service.sh smoke` and
`bash scripts/api-test.sh`. See [API runbook](../backend/README.md).

Run the current dashboard image on Linux:

```bash
docker compose -f infra/compose.web.yaml up --build -d
curl -fsS http://127.0.0.1:3000/ >/dev/null
docker compose -f infra/compose.web.yaml logs --tail=100 fraud-web
```

## Required Linux evidence

- Ubuntu version, `uname -a`, Docker and Compose versions.
- Clean `docker compose up` after Compose is added.
- Service healthchecks, logs and restart behavior.
- Model version, p95 latency, throughput and queue metrics.
- Repeatable setup and smoke-test commands.

Run the current host check from the repository root:

```bash
./scripts/linux-check.sh
```

See [Linux runbook](../docs/LINUX.md) for port configuration, SSH access, logs,
restart and evidence. API containers have been checked on Docker Desktop ARM64;
the Ubuntu deployment still requires verification.

## Monitoring (MLOPS-03, DEC-024)

`compose.monitoring.yaml` adds Prometheus, Grafana and node-exporter to the
running API/demo project; configs and the file-provisioned dashboard live in
`monitoring/`. Start it after the API stack and verify scraping:

```bash
bash scripts/monitoring-service.sh init    # infra/.env.monitoring (mode 600, Git-ignored)
bash scripts/monitoring-service.sh up      # 127.0.0.1:9090 Prometheus, 127.0.0.1:3300 Grafana
bash scripts/monitoring-service.sh check   # targets up, series present, dashboard provisioned
```

`init` generates a random Grafana admin password (user `admin`) and the ports;
there is no default password, and Compose refuses to start Grafana without it.
Grafana stores the password in its volume on first start. The Prometheus
lifecycle API is disabled: after editing `prometheus.yml`, run
`bash scripts/monitoring-service.sh reload` (SIGHUP) or restart the
`prometheus` service.
