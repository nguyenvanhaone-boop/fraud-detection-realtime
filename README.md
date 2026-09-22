# Fraud Detection MLOps on Linux

Hệ thống mô phỏng phát hiện giao dịch gian lận gần thời gian thực cho ngân
hàng số, theo Topic 14: triển khai dịch vụ MLOps trên Linux.

## Trạng thái hiện tại

- Dashboard React/TypeScript chạy được bằng Node.js.
- Pipeline PaySim, temporal split, preprocessing và Logistic Regression baseline
  đã có; bộ test ML đạt 54/54.
- Ubuntu 24.04 LTS là môi trường triển khai chuẩn.
- Có cấu hình Docker Compose cho dashboard. FastAPI, PostgreSQL, Redis Streams
  và MLflow là các module kế tiếp; chưa gọi hệ thống là deployable cho tới khi các module này có code và
  smoke test.

## Tài liệu bắt đầu

- [PLAN.md](PLAN.md): mục tiêu, phân công 4 người và lộ trình.
- [docs/SETUP.md](docs/SETUP.md): cài công cụ trên macOS, Ubuntu và Windows WSL2.
- [infra/README.md](infra/README.md): ranh giới triển khai Linux và bằng chứng cần thu thập.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): kiến trúc và API contract.
- [docs/TASKS.md](docs/TASKS.md): bảng công việc.

## Chạy dashboard phát triển

```bash
npm ci
npm run dev:web
```

Mở URL local được in trong terminal. Dữ liệu hiện tại là mô phỏng ở frontend;
chưa kết nối API ngân hàng hoặc backend scoring thật.

Self-host dashboard trên Linux bằng Docker:

```bash
bash scripts/web-service.sh up
bash scripts/web-service.sh smoke
```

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
npm test
source .venv/bin/activate
python -m pytest ml/tests -q
```

Không commit dữ liệu PaySim, credential, `.env`, `.venv`, `node_modules` hoặc
model artifact lớn.

Xem [quy trình vận hành Linux](docs/LINUX.md). Docker build và chạy container còn cần xác nhận trên máy có quyền truy cập Docker.
