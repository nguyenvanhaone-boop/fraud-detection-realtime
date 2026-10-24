# Hướng dẫn chạy demo FraudShield

Tài liệu này hướng dẫn chạy **toàn bộ các demo** của đồ án môn Trí tuệ nhân tạo,
theo thứ tự nên trình bày khi báo cáo. Mọi lệnh chạy từ **thư mục gốc** của repository.

| # | Demo | Mục đích khi báo cáo | Cần gì | Thời gian |
|---|---|---|---|---|
| 1 | [Huấn luyện mô hình trên Google Colab](#demo-1--huấn-luyện-mô-hình-trên-google-colab) | Cho thầy xem quá trình train, kết quả, TreeSHAP | Trình duyệt + tài khoản Google | 5–10 phút |
| 2 | [Huấn luyện lại bằng script trên máy](#demo-2--huấn-luyện-lại-bằng-script-trên-máy-tùy-chọn) | Chứng minh code train trong repo chạy được | Python 3.12 + file PaySim CSV | 5–15 phút |
| 3 | [Hệ thống demo: API + PostgreSQL + Dashboard](#demo-3--hệ-thống-demo-api--postgresql--dashboard) | Mô hình chấm điểm giao dịch gần thời gian thực | Docker + Compose v2 | 5 phút khởi động |
| 4 | [Simulator phát luồng giao dịch](#demo-4--simulator-phát-luồng-giao-dịch) | Giao dịch chảy liên tục lên dashboard | Python 3.12 (không cần cài thêm thư viện) | 1–2 phút |
| 5 | [Kiểm tra tải & benchmark](#demo-5--kiểm-tra-tải--benchmark-tùy-chọn) | Số liệu 39,53 giao dịch/giây · p95 91,46 ms | Hệ thống demo 3 đang chạy | 1–3 phút |

> **Lưu ý trung thực khi trình bày:** dữ liệu PaySim là dữ liệu mô phỏng; `risk_score`
> là điểm xếp hạng chưa hiệu chỉnh, **không phải xác suất**; quyết định
> `BLOCK_SIMULATED` chỉ là mô phỏng, **không chặn tiền thật**.

---

## Chuẩn bị (làm một lần, trước buổi báo cáo)

| Công cụ | Phiên bản | Kiểm tra |
|---|---|---|
| Docker Desktop (Mac/Windows) hoặc Docker Engine (Ubuntu) | Compose v2 | `docker compose version` |
| Python | 3.12+ | `python3 --version` |
| Node.js (chỉ khi chạy dashboard dạng dev) | 22.x, ≥ 22.13.0 | `node --version` |
| openssl | bất kỳ | `openssl version` |

Hai file model phải có sẵn (đã có trong máy nhóm, **không** nằm trong Git):

```bash
ls -l ml/artifacts/lightgbm_v1.json ml/artifacts/lightgbm_v1.txt
```

Thiếu hoặc bị sửa một trong hai file thì API sẽ **cố ý không khởi động** (kiểm tra SHA-256).
File PaySim CSV **không cần** để chạy hệ thống demo, chỉ cần khi train lại (demo 1, 2).

---

## Demo 1 – Huấn luyện mô hình trên Google Colab

File: `ml/notebooks/FraudShield_training.ipynb`

1. Vào <https://colab.research.google.com> → **File → Upload notebook** → chọn file trên.
2. Chọn **Runtime → Run all**. Dữ liệu PaySim được tải tự động từ Kaggle (`ealaxi/paysim1`).
   - Nếu Kaggle lỗi: upload `PS_20174392719_1491204439457_log.csv` lên Google Drive,
     ở ô số 1 đổi `USE_DRIVE = True` rồi chạy lại.
3. Notebook lần lượt hiển thị:
   - phân bố gian lận theo loại giao dịch; luật `isFlaggedFraud` chỉ bắt 16 / 8.213;
   - bảng chia train / validation / test theo thời gian;
   - 10 đặc trưng stateless (chuẩn hóa chỉ fit trên train);
   - Logistic Regression: trọng số lớp, hệ số w;
   - LightGBM: log mỗi 25 vòng, biểu đồ early stopping (dừng ≈ vòng 154);
   - bảng so sánh trên test, đường Precision–Recall, ma trận nhầm lẫn;
   - TreeSHAP: mức ảnh hưởng của feature và giải thích một giao dịch cụ thể.
4. Đối chiếu với bảng "Kết quả tham chiếu" ở cuối notebook (PR-AUC test LightGBM ≈ 0,2385).

> **Mẹo:** chạy sẵn trước buổi báo cáo và lưu notebook kèm output
> (**File → Save a copy in Drive**). Khi thầy hỏi chỉ cần mở, không phải chờ.
> Ô thí nghiệm `scale_pos_weight` mặc định tắt; đổi `RUN_EXPERIMENT = True` để chạy (thêm 3–5 phút).

---

## Demo 2 – Huấn luyện lại bằng script trên máy (tùy chọn)

Cần file `data/raw/PS_20174392719_1491204439457_log.csv` (đúng SHA-256 trong
`ml/config/temporal_split_v1.json`).

```bash
python3 -m venv .venv
source .venv/bin/activate              # Windows: .\.venv\Scripts\activate
python -m pip install -r ml/requirements.txt

python ml/scripts/prepare_ml02.py              # chia theo thời gian + fit preprocessor trên train
python ml/scripts/train_logistic_baseline.py   # baseline Logistic Regression
python ml/scripts/check_ml04_ready.py          # kiểm tra môi trường/hash trước khi train LightGBM
python ml/scripts/train_lightgbm.py            # LightGBM + chọn ngưỡng + đánh giá test
python -m pytest ml/tests -q                   # bộ test ML
```

Kết quả:

| File | Nội dung |
|---|---|
| `ml/reports/ml02_temporal_preprocessing.md` | Bảng chia tập, phân bố loại giao dịch |
| `ml/reports/ml03_logistic_baseline.md` | Kết quả baseline |
| `ml/reports/ml04_lightgbm.md` | Kết quả LightGBM, ngưỡng, so sánh |
| `ml/artifacts/lightgbm_v1.json`, `.txt` | Model dùng cho API |

> ⚠️ Train lại sẽ **ghi đè** `ml/artifacts/lightgbm_v1.*`. Nếu số liệu khác bản cũ
> (do phiên bản thư viện), API demo vẫn chạy nhưng hash thay đổi. Hãy sao lưu thư mục
> `ml/artifacts/` trước khi chạy nếu không muốn thay model đang demo.

---

## Demo 3 – Hệ thống demo: API + PostgreSQL + Dashboard

Kiến trúc: **Simulator / form trên dashboard → FastAPI → LightGBM + policy demo → PostgreSQL → REST/WebSocket → Dashboard React**.

### 3.1. Chạy trực tiếp trên máy có Docker (Mac Docker Desktop hoặc Ubuntu)

```bash
# 1) Tạo file cấu hình (giữ nguyên nếu đã có)
bash scripts/demo-service.sh init
```

Mở `infra/.env.demo` và sửa dòng `PUBLIC_API_URL` để trình duyệt gọi thẳng API trên máy:

```dotenv
DEMO_REVIEW_THRESHOLD=0.0011758743211919232
DEMO_BLOCK_THRESHOLD=0.5
PUBLIC_API_URL=http://127.0.0.1:8000
```

```bash
# 2) Build image và khởi động API + PostgreSQL + dashboard (lần đầu mất vài phút)
bash scripts/demo-service.sh up

# 3) Kiểm tra cả 3 container đều "healthy"
bash scripts/demo-service.sh ps
curl -s http://127.0.0.1:8000/health/ready     # phải thấy paysim-lightgbm-v1

# 4) Tạo tài khoản analyst (lệnh hỏi mật khẩu kín, 12–256 ký tự)
bash scripts/api-service.sh create-user analyst analyst
```

Mở trình duyệt:

| Địa chỉ | Nội dung |
|---|---|
| <http://127.0.0.1:3000> | Dashboard, đăng nhập bằng tài khoản vừa tạo |
| <http://127.0.0.1:8000/docs> | Swagger UI của API |

> Dùng thống nhất `127.0.0.1` (không trộn với `localhost`) để cookie đăng nhập hoạt động.

### 3.2. Chạy trên Ubuntu VM, xem từ Mac qua SSH tunnel

Trên Ubuntu chạy các bước 1–4 ở trên nhưng **giữ** `PUBLIC_API_URL=http://127.0.0.1:8100`
(giá trị mặc định của `init`). Trên Mac mở tunnel và giữ terminal này mở:

```bash
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L 127.0.0.1:3100:127.0.0.1:3000 \
  -L 127.0.0.1:8100:127.0.0.1:8000 USER@UBUNTU_HOST     # máy nhóm: ubuntu-vku
```

Mở <http://127.0.0.1:3100> (dashboard) và <http://127.0.0.1:8100/docs> (API).

### 3.3. Kịch bản trình diễn trước thầy

1. Đăng nhập dashboard → trang tổng quan.
2. Gửi 3 giao dịch mẫu bằng form gửi giao dịch trên dashboard (khu vực giao dịch trực tiếp), đặt **step = 350**:

   | Type | Amount | Quyết định mong đợi |
   |---|---:|---|
   | PAYMENT | 100.00 | APPROVE |
   | TRANSFER | 100.00 | REVIEW |
   | CASH_OUT | 10000000.00 | BLOCK_SIMULATED |

3. Mở **Alerts** → chọn cảnh báo → xem **reason codes (TreeSHAP)**: đặc trưng nào đẩy điểm rủi ro lên.
4. Nhận cảnh báo (assign), đánh dấu đã xử lý kèm ghi chú.
5. Mở **Audit** để thấy lịch sử thao tác được ghi lại.
6. Mở **Metrics** để xem PR-AUC validation/test của model đang chạy và độ trễ server.
7. Mở **Settings** để xem mục tiêu, pipeline và giới hạn của hệ thống.

Câu nói gợi ý: *"Ngưỡng REVIEW chính là ngưỡng τ ≈ 0,00118 chọn trên validation;
ngưỡng BLOCK 0,5 chỉ để minh họa. Điểm là điểm xếp hạng, chưa phải xác suất."*

### 3.4. Lệnh quản lý

```bash
bash scripts/demo-service.sh logs        # xem log API + web
bash scripts/demo-service.sh acceptance  # tự kiểm 60 giao dịch, alerts, feedback, audit, WebSocket
bash scripts/demo-service.sh rollback    # chuyển về baseline Logistic Regression (không quyết định)
bash scripts/demo-service.sh up          # bật lại LightGBM
```

Dừng hệ thống, **giữ dữ liệu**:

```bash
docker compose --env-file infra/.env.api --env-file infra/.env.demo \
  -f infra/compose.api.yaml -f infra/compose.lightgbm.yaml -f infra/compose.demo.yaml down
docker compose -p infra --env-file infra/.env.demo -f infra/compose.web.yaml down
```

> ⛔ **Không** dùng `down -v` (sẽ xóa volume database). **Không** xóa hoặc tạo lại
> `infra/.env.api` khi còn giữ database: mật khẩu trong file phải khớp PostgreSQL.

### 3.5. Chạy dashboard ở chế độ phát triển (không Docker cho web)

Khi API đã chạy ở port 8000:

```bash
npm ci
npm run dev:web      # mở URL in ra trong terminal
```

---

## Demo 4 – Simulator phát luồng giao dịch

Simulator chỉ dùng thư viện chuẩn của Python, gửi đúng 4 trường
`transaction_id, step, type, amount` (không gửi nhãn, số dư hay `isFlaggedFraud`).

```bash
# Xem trước payload, không cần đăng nhập/mạng
python3 -m simulator.run --dry-run --run-id demo-01 --count 12

# Gửi 30 giao dịch, mỗi giây một giao dịch (hỏi mật khẩu analyst)
python3 -m simulator.run --username analyst --run-id demo-01 \
  --count 30 --interval 1 --start-step 350 --scenario mixed
```

- Mở dashboard song song: giao dịch có ID `sim-demo-01-…` xuất hiện dần qua WebSocket.
- `--scenario mixed`: cứ giao dịch thứ 10 là TRANSFER số tiền lớn → dễ thấy cảnh báo.
- Chạy lại **cùng** `run-id` sẽ trả `replayed` (HTTP 200), không tạo trùng (idempotency).
  Muốn luồng mới thì đổi `--run-id`.
- Khi xem qua SSH tunnel (mục 3.2) thêm `--api-url http://127.0.0.1:8100`.

Phát lại dữ liệu PaySim thật (cần file CSV):

```bash
python3 -m simulator.paysim_replay data/raw/PS_20174392719_1491204439457_log.csv \
  --dry-run --run-id paysim-demo --count 100
```

Bỏ `--dry-run` và thêm `--username analyst` để gửi lên API.

---

## Demo 5 – Kiểm tra tải & benchmark (tùy chọn)

Chỉ chạy trên database demo.

```bash
# 80 giao dịch, 8 client đồng thời; kiểm tra replay, xung đột 409 và độ trễ WebSocket
bash scripts/demo-service.sh load-check

# Kiểm tra độc lập: build sạch, tải đều 120 giây, restart giữ nguyên dữ liệu
# (Ubuntu, cần trống port 18000/13000; báo cáo lưu ở outputs/fraud-release-*)
bash scripts/release-check.sh
```

Kết quả nhóm đã đo trên Ubuntu: **39,53 giao dịch/giây · độ trễ p95 91,46 ms · 0 lỗi**
(8 client, 120 giây). Đây là kiểm tra vòng kín ngắn, không phải cam kết năng lực chịu tải.

---

## Xử lý sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `Run demo-service.sh init first` | Chạy `bash scripts/demo-service.sh init` |
| API không lên, log báo thiếu/sai model | Kiểm tra đủ `ml/artifacts/lightgbm_v1.json` và `.txt`, đúng cặp file |
| Dashboard báo không kết nối được API | Kiểm tra `PUBLIC_API_URL` trong `infra/.env.demo` khớp địa chỉ mở trên trình duyệt, rồi `demo-service.sh up` lại |
| Đăng nhập xong vẫn bị đẩy ra | Dùng cùng một hostname (`127.0.0.1`), không trộn `localhost` |
| `password authentication failed` của PostgreSQL | `infra/.env.api` đã bị tạo lại; khôi phục file cũ (không xóa volume) |
| Docker Hub báo lỗi chứng chỉ trên VM | Đồng hồ VM sai: `timedatectl status`, đồng bộ giờ rồi build lại |
| Port 3000/8000 đã bị chiếm | Đổi `API_PORT` trong `infra/.env.api`, hoặc `WEB_PORT=3001` khi chạy web |
| Simulator báo HTTP 409 | Cùng `run-id` nhưng đổi seed/scenario/step → dùng `run-id` mới |

## Checklist trước giờ báo cáo

- [ ] Notebook Colab đã chạy xong và lưu kèm output
- [ ] `bash scripts/demo-service.sh ps` thấy 3 container healthy
- [ ] Đăng nhập được dashboard bằng tài khoản analyst, nhớ mật khẩu
- [ ] Đã thử gửi 3 giao dịch mẫu và thấy APPROVE / REVIEW / BLOCK_SIMULATED
- [ ] Simulator chạy được với một `run-id` mới
- [ ] Mở sẵn các tab: Colab, dashboard, Swagger `/docs`, slide

Tài liệu chi tiết hơn: [docs/DEMO_RUNBOOK.md](docs/DEMO_RUNBOOK.md) ·
[backend/README.md](backend/README.md) · [simulator/README.md](simulator/README.md) ·
[ml/README.md](ml/README.md)
