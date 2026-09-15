# Team Workflow

## Roles

- **Member 1 - AI/Data:** `ml/`, dataset, features, training, evaluation and MLflow experiments.
- **Member 2 - Web/System:** `app/`, dashboard, database schema and user-facing API.
- **Member 3 - Backend/Real-time:** `backend/` or `services/`, ingestion API, queue, worker and WebSocket events.
- **Member 4 - Linux/MLOps:** `infra/`, `scripts/`, Docker Compose, Ubuntu setup, monitoring and CI/CD.

Replace the role labels with names and GitHub usernames in `docs/TEAM.md` before the first sprint.

## Branches

- `main` is always demo-ready.
- Feature branches use `feat/<area>-<short-name>`.
- Fix branches use `fix/<area>-<short-name>`.
- One task per branch and pull request.

## Pull requests

1. Start from an updated `main`.
2. Link the task ID in the PR title, for example `ML-04: train LightGBM model v1`.
3. Include tests or a reproducible verification command.
4. Request review from the owner of the affected contract or service.
5. Merge only after CI passes and one teammate approves.

Do not commit credentials, raw datasets, model artifacts, `.env` files or generated build output.
