# Architecture

## Kiến trúc mục tiêu

Môi trường triển khai chuẩn là Ubuntu 24.04 LTS. macOS và Windows/WSL2 chỉ là
môi trường phát triển; mọi service vận hành và minh chứng Topic 14 phải được
kiểm tra lại trên Linux.

```text
PaySim/CSV
    ↓
Transaction Simulator
    ↓
FastAPI Ingestion API
    ↓
Redis Stream → AI Scoring Worker → PostgreSQL
                                  ↓
                            Fraud Alert
                                  ↓
                         WebSocket Gateway
                                  ↓
                         React Web Dashboard
                                  ↓
                    Analyst feedback + Audit log
```

## Công nghệ mặc định

| Thành phần | Lựa chọn |
|---|---|
| Frontend | React + TypeScript |
| Backend | FastAPI + REST + WebSocket |
| Database | PostgreSQL |
| Realtime queue | Redis Streams |
| Baseline AI | Logistic Regression |
| Model chính | LightGBM |
| Dữ liệu | PaySim + tín hiệu demo được mô phỏng rõ ràng |
| Chạy local | Docker Compose |

## Phương án giảm độ phức tạp

Bản end-to-end đầu tiên được phép chạy simulator và scoring worker trong cùng backend process. Chỉ chuyển sang Redis Streams sau khi luồng ingest → score → persist → push dashboard hoạt động ổn định.

## API contract tối thiểu

| Method | Path | Mục đích |
|---|---|---|
| POST | `/api/transactions` | Nhận giao dịch từ simulator |
| GET | `/api/transactions` | Danh sách và lọc giao dịch |
| GET | `/api/alerts` | Danh sách cảnh báo |
| GET | `/api/alerts/{id}` | Chi tiết và reason codes |
| PATCH | `/api/alerts/{id}` | Trạng thái, kết luận và ghi chú |
| GET | `/api/metrics` | KPI hệ thống và mô hình |
| WS | `/ws/events` | Giao dịch và cảnh báo mới |

## Entity tối thiểu

- `transactions`
- `fraud_scores`
- `alerts`
- `analyst_feedback`
- `audit_logs`
- `model_versions`

Mọi thay đổi contract hoặc entity phải được ghi trong `docs/DECISIONS.md`.
