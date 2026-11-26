# Team Setup

Project: Real-time AI Fraud Detection for Digital Banking (Topic 14 - MLOps on Linux)

## Members

Đồ án dùng chung cho 5 môn: Trí tuệ nhân tạo (AI), Linux, Thuật toán / Cấu trúc
dữ liệu, Lập trình mạng, Đồ họa máy tính. Mỗi môn có nhóm riêng; Nguyễn Văn Hảo
ở cả hai nhóm và tích hợp chung. Ô `[điền]` để leader bổ sung.

### Nhóm đồ án (các môn AI, Thuật toán, Lập trình mạng, Đồ họa máy tính)

| Họ tên | GitHub | Vai trò | Môn phụ trách |
|---|---|---|---|
| Nguyễn Văn Hảo | `nguyenvanhaone-boop` | Leader, tích hợp | `[điền]` |
| Nguyễn Hải Lâm | `nguyenhailamVKU-24IT` | `[điền]` | `[điền]` |

### Nhóm Linux (Topic 14 — Configure and Deploy MLOps Services in Linux/Ubuntu)

| Họ tên | GitHub | Vai trò | Main paths |
|---|---|---|---|
| Nguyễn Văn Hảo | `nguyenvanhaone-boop` | Leader, integration and shared work | `docs/`, `simulator/`, integration |
| `[điền — xác nhận: Long Văn Hoàng?]` | `Hoanglv253` | Linux/MLOps/Graph | `infra/`, `scripts/`, Docker, monitoring |
| `[điền]` | `[điền — BauThai04?]` | `[điền — AI/Data?]` | `ml/`, `data/`, model evaluation |
| `[điền]` | `[điền — hiep-hiep186?]` | `[điền — Backend/Real-time?]` | `backend/`, API, WebSocket |

Collaborator khác trên repo chưa xếp nhóm: `LeDuyKhang2004`, `NgocThai-source` (`[điền]`).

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
