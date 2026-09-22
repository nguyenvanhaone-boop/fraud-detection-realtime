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

The dashboard can already be self-hosted with `compose.web.yaml`. Backend
services and the full Compose stack are planned next; this directory documents
the Linux boundary without pretending those services are already deployable.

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

See [Linux runbook](../docs/LINUX.md) for port configuration, SSH access, logs, restart and evidence. Container build still requires verification on a Docker-capable host.
