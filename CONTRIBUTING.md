# Team Workflow

## Roles

- **Hao (`nguyenvanhaone-boop`):** leader, shared contracts, simulator and integration.
- **`BauThai04`:** transaction scoring, AI/Data and model evaluation.
- **`hiep-hiep186`:** backend, realtime processing and related visualizations.
- **`Hoanglv253`:** Linux/MLOps and graph analysis.

Each member supplies tests, Linux run instructions and documentation for their module.
The leader integrates the shared deployment. See `PLAN.md` and `docs/TEAM.md`.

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
