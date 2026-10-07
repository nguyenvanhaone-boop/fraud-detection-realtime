# Fraud Detection MLOps on Linux

Hệ thống mô phỏng phát hiện giao dịch gian lận gần thời gian thực cho ngân
hàng số, theo Topic 14: triển khai dịch vụ MLOps trên Linux.

## Trạng thái hiện tại

- Dashboard React/TypeScript chạy được bằng Node.js.
- Pipeline PaySim, temporal split, preprocessing, Logistic Regression baseline
  và LightGBM v1 đã có; bộ test ML đạt 124 tests.
- Ubuntu 24.04 LTS là môi trường triển khai chuẩn.
- Có Docker Compose cho dashboard và API FastAPI/PostgreSQL riêng. API đã
  nhận giao dịch, chấm điểm LightGBM demo và lưu kết quả idempotent. Dashboard
  nối REST/WebSocket, metrics offline, cảnh báo mô phỏng, phản hồi analyst và
  audit log. Redis Streams, worker riêng và MLflow là phần mở rộng; policy demo
  không chặn tiền thật. Trang `/settings` giải thích mục tiêu, pipeline và giới hạn.

## Tài liệu bắt đầu

- [PLAN.md](PLAN.md): mục tiêu, phân công 4 người và lộ trình.
- [docs/SETUP.md](docs/SETUP.md): cài công cụ trên macOS, Ubuntu và Windows WSL2.
- [infra/README.md](infra/README.md): ranh giới triển khai Linux và bằng chứng cần thu thập.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): kiến trúc và API contract.
- [docs/TASKS.md](docs/TASKS.md): bảng công việc.
- [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md): mục tiêu, luồng demo, bằng chứng và giới hạn để thuyết trình.
- [docs/RELEASE_HANDOFF.md](docs/RELEASE_HANDOFF.md): nhận gói source/model, kiểm checksum và chạy trên Ubuntu khác.
- [backend/README.md](backend/README.md): chạy API, contract demo và kiểm thử PostgreSQL.

## Chạy dashboard phát triển

```bash
npm ci
npm run dev:web
```

Mở URL local được in trong terminal. Chạy API demo ở port 8000 theo
`backend/README.md` để xem giao dịch được chấm điểm và lưu trong PostgreSQL.
Tạo tài khoản bằng `bash scripts/api-service.sh create-user your_name analyst`
(hoặc role `viewer` chỉ xem), rồi đăng nhập dashboard. Lệnh hỏi mật khẩu kín.
Chỉ dùng dữ liệu demo, không kết nối ngân hàng thật.

Self-host dashboard trên Linux bằng Docker:

```bash
bash scripts/web-service.sh up
bash scripts/web-service.sh smoke
```

## Phát luồng giao dịch mô phỏng

```bash
python3 -m simulator.run --dry-run --run-id bai-hoc-01 --count 12
python3 -m simulator.run --username your_analyst --run-id bai-hoc-01 --count 20 --interval 1
```

Lệnh đầu chỉ xem trước; lệnh sau hỏi mật khẩu và gửi một giao dịch mỗi khoảng
một giây. Cùng run-id và cấu hình giúp gửi lại không tạo trùng. Xem
[hướng dẫn simulator và thuật ngữ](simulator/README.md). Chưa phải replay CSV.

## Kiểm tra host Linux/macOS

```bash
./scripts/linux-check.sh
```

Trên macOS, kết quả chỉ xác nhận môi trường phát triển. Khi triển khai theo
Topic 14, chạy lại lệnh trên Ubuntu 24.04 và lưu phiên bản OS, Docker/Compose,
healthcheck, log và kết quả smoke test.

## Kiểm tra code

```bash
npm run lint
npm run typecheck
npm test
source .venv/bin/activate
python -m pytest ml/tests -q
```

Không commit dữ liệu PaySim, credential, `.env`, `.venv`, `node_modules` hoặc
model artifact lớn.

Xem [quy trình vận hành Linux](docs/LINUX.md) và [runbook demo](docs/DEMO_RUNBOOK.md).
API/web đã build và nghiệm thu luồng analyst trên Ubuntu qua SSH tunnel.
