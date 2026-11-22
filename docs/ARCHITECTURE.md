# Architecture

## Implemented demo (2026-10-07)

`simulator -> authenticated FastAPI -> LightGBM + explicit demo policy -> PostgreSQL`
is synchronous and idempotent. REST/2-second WebSocket snapshots feed the web.
Alerts are persisted REVIEW/BLOCK_SIMULATED decisions identified by transaction ID;
feedback/audit are separate immutable history. Default policy stays disabled;
`infra/compose.demo.yaml` opts into simulated decisions (DEC-021).
Runtime p95 measures successful new ingests on the server; live acceptance reports
HTTP round trips and WebSocket reconnect separately. The target diagram below is
the larger planned architecture, not a claim that Redis/MLflow are deployed.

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

### Phần đã triển khai (2026-09-24)

FastAPI chạy đồng bộ `ingest → model score → PostgreSQL`. Có POST/GET
`/api/transactions`, GET `/api/transactions/{id}`, GET `/api/dashboard`,
WebSocket `/ws/events` và healthcheck live/ready.
Contract demo chi tiết nằm ở [backend/README.md](../backend/README.md), DEC-011.
Kết quả là score xếp hạng chưa hiệu chỉnh. Chế độ mặc định giữ `decision=null`;
Compose demo bật policy tường minh để lưu `APPROVE`, `REVIEW` hoặc
`BLOCK_SIMULATED` và tạo cảnh báo mô phỏng. Dashboard Tổng quan/Giao dịch/
Alerts/Metrics/Audit đã nối API. Trang Đánh giá dùng `GET /api/metrics` đọc
metrics offline và latency runtime.
Response giao dịch hiện có thêm `risk_score` để hiển thị 0–100 và tối đa ba
`reason_codes` từ đóng góp dương của model đang chạy; đây là giải thích
ranking, không phải nguyên nhân nhân quả. Baseline là fallback mặc định của API; target Compose demo dùng LightGBM với
TreeSHAP và artifact read-only. Không có quyết định chặn tiền thật.

DEC-014 thêm phản hồi thủ công trên giao dịch: GET/PUT
`/api/transactions/{id}/feedback`, GET `/api/audit`. Hai bảng
`analyst_feedback` và `audit_logs` được migration 002 tạo; update có version
và request UUID, ghi feedback/audit nguyên tử. Dashboard `/audit` và form
trong chi tiết giao dịch đọc/ghi dữ liệu thật. DEC-015 bổ sung đăng nhập cookie
session 8 giờ và quyền viewer/analyst. REST/WS kiểm tra phiên từ PostgreSQL;
actor lấy từ tài khoản đăng nhập. Lịch sử trước migration 003 vẫn ghi rõ tên tự khai.

Simulator CLI `python3 -m simulator.run` (DEC-016) phát giao dịch giả lập theo
thứ tự step qua API đã đăng nhập, có dry-run/seed/run-id/pacing/retry. Không
kết nối database trực tiếp; dữ liệu đi qua scoring và snapshot WS hiện tại.
Chi tiết và giải thích thuật ngữ nằm ở [simulator/README.md](../simulator/README.md).

| Method | Path | Mục đích |
|---|---|---|
| POST | `/api/transactions` | Nhận giao dịch từ simulator |
| GET | `/api/transactions` | Danh sách và lọc giao dịch |
| GET | `/api/alerts` | Danh sách cảnh báo |
| GET | `/api/alerts/{id}` | Chi tiết và reason codes |
| GET / PUT | `/api/transactions/{id}/feedback` | Đọc/lưu trạng thái, kết luận và ghi chú |
| GET | `/api/audit` | Lịch sử trước/sau, lọc theo transaction_id |
| GET | `/api/metrics` | KPI hệ thống và mô hình |
| GET | `/metrics` | Prometheus text format, không cần đăng nhập, chỉ số tổng hợp (DEC-024) |
| WS | `/ws/events` | Giao dịch và cảnh báo mới |

## Entity triển khai trong MVP

- `transactions`
- `analyst_feedback`
- `audit_logs`
- `app_users`, `auth_sessions`, `login_attempts`
- `schema_migrations`

Score, model và quyết định alert nằm trong `transactions.score_result` JSONB.
Chưa có bảng riêng `fraud_scores`, `alerts` hoặc `model_versions`.

Mọi thay đổi contract hoặc entity phải được ghi trong `docs/DECISIONS.md`.

Migration 001 tạo `transactions` (payload và score_result JSONB,
primary key transaction_id, received_at/index); 002 tạo feedback/audit;
003 tạo app_users/auth_sessions/login_attempts và audit.actor_verified;
004 thêm partial index cho cảnh báo đã lưu.
`schema_migrations` lưu checksum; runner áp dụng tuần tự, không sửa migration cũ.
