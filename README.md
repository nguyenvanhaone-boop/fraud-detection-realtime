# FraudShield - chạy nhanh để demo vấn đáp

Đây là hệ thống demo phát hiện giao dịch gian lận gần thời gian thực. Khi demo,
cần chạy **API + PostgreSQL + Web** bằng Docker Compose.

## 1. Yêu cầu

- Docker Desktop hoặc Docker Engine có Docker Compose v2.
- Đã có file model: `ml/artifacts/lightgbm_v1.json` và
  `ml/artifacts/lightgbm_v1.txt`.
- Chạy các lệnh từ thư mục `fraud-detection-realtime`.

## 2. Khởi động project

```bash
cd fraud-detection-realtime

# Chỉ cần chạy một lần trên máy mới
bash scripts/demo-service.sh init

# Build và khởi động PostgreSQL, API và Web
bash scripts/demo-service.sh up

# Kiểm tra container
bash scripts/demo-service.sh ps
```

Mở Web tại <http://127.0.0.1:3000> hoặc API/Swagger tại
<http://127.0.0.1:8000/docs>.

Kiểm tra nhanh API:

```bash
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
```

Readiness cần có `"status":"ready"` và model `paysim-lightgbm-v1`.

## 3. Tạo tài khoản đăng nhập

Chạy lệnh sau, sau đó nhập mật khẩu khi terminal hỏi:

```bash
bash scripts/api-service.sh create-user analyst_demo analyst
```

Tài khoản `analyst` có thể gửi giao dịch và xử lý cảnh báo. Tài khoản `viewer`
chỉ xem dữ liệu:

```bash
bash scripts/api-service.sh create-user viewer_demo viewer
```

Sau đó đăng nhập tại Web bằng tài khoản vừa tạo.

## 4. Kịch bản demo nhanh

Trong giao diện, vào phần gửi giao dịch và dùng các giá trị sau:

| Loại | Số tiền | Kết quả kỳ vọng |
|---|---:|---|
| `PAYMENT` | `100` | `APPROVE` |
| `TRANSFER` | `100` | `REVIEW` |
| `CASH_OUT` | `10000000` | `BLOCK_SIMULATED` |

Sau khi gửi giao dịch:

1. Mở **Transactions** để xem giao dịch và risk score.
2. Mở **Alerts** để xem giao dịch `REVIEW` hoặc `BLOCK_SIMULATED`.
3. Mở chi tiết để giải thích reason codes/TreeSHAP.
4. Nhận xử lý, chọn `FRAUD` hoặc `LEGITIMATE`, rồi nhập ghi chú.
5. Mở **Audit** để chứng minh lịch sử thao tác.
6. Mở **Metrics** để trình bày chỉ số model và latency.

Có thể phát nhiều giao dịch bằng simulator:

```bash
python3 -m simulator.run --username analyst_demo \
  --run-id van-dap-01 --count 10 --interval 1
```

Nếu chỉ muốn xem trước payload:

```bash
python3 -m simulator.run --dry-run --run-id xem-truoc --count 5
```

## 5. Xem log và xử lý lỗi

```bash
bash scripts/demo-service.sh ps       # trạng thái
bash scripts/demo-service.sh logs     # log API và Web
bash scripts/api-service.sh restart   # khởi động lại API
bash scripts/web-service.sh restart   # khởi động lại Web
```

Nếu báo thiếu Docker, hãy mở Docker Desktop rồi chạy lại
`bash scripts/demo-service.sh up`. Nếu báo thiếu model, kiểm tra hai file trong
`ml/artifacts/`.

## 6. Dừng project sau khi vấn đáp

```bash
bash scripts/web-service.sh down
bash scripts/api-service.sh down
```

Lệnh `down` không xóa database volume, nên dữ liệu demo vẫn còn cho lần chạy sau.
Không dùng `docker compose down -v` nếu muốn giữ dữ liệu.

Tài liệu kỹ thuật chi tiết nằm trong `docs/`, `backend/README.md` và
`simulator/README.md`.

Kịch bản thao tác demo để vấn đáp nằm tại
[`docs/KICH_BAN_DEMO_VAN_DAP.md`](docs/KICH_BAN_DEMO_VAN_DAP.md).
