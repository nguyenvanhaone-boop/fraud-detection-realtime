# Team Setup

Project: Real-time AI Fraud Detection for Digital Banking (Topic 14 - MLOps on Linux)

## Members

| Member | GitHub username | Role | Main paths |
|---|---|---|---|
| Nguyen Van Hao | `nguyenvanhaone-boop` | Leader, integration and shared work | `docs/`, `simulator/`, integration |
| Member 1 | `BauThai04` | AI/Data | `ml/`, `data/`, model evaluation |
| Member 2 | `hiep-hiep186` | Backend/Real-time | `backend/`, `services/`, queue, API |
| Member 3 | `Hoanglv253` | Linux/MLOps/Graph | `infra/`, `scripts/`, Docker, monitoring |

## First-day checklist

- [ ] Accept the GitHub invitation.
- [ ] Clone the repository and configure Git identity.
- [ ] Create a feature branch; never work directly on `main`.
- [ ] Run `git pull --rebase origin main`.
- [ ] Run the project checks in `README.md`.
- [ ] Add your name and username to this file through a pull request.

## Access setup (repository owner)

```bash
gh api --method PUT repos/nguyenvanhaone-boop/fraud-detection-realtime/collaborators/<USERNAME> \
  -f permission=push
```

The invited user must accept the invitation before push access is active. Verify access with:

```bash
gh api repos/nguyenvanhaone-boop/fraud-detection-realtime/collaborators/<USERNAME>/permission
```
