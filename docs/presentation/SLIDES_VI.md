# FraudShield — Slide báo cáo đồ án cơ sở (tiếng Việt)

Bản cho buổi báo cáo đồ án cơ sở, gồm các môn đã học trong học kỳ: Trí tuệ nhân
tạo, Thuật toán / Cấu trúc dữ liệu, Lập trình mạng, Đồ họa máy tính và Linux.
Thời lượng khoảng 15 phút: 13 slide + demo. Kịch bản nói nằm ở
`docs/presentation/KICH_BAN_VI.md`. Bản tiếng Anh cho môn Linux (Topic 14) giữ
nguyên ở `SLIDES_EN.md`.

Quy tắc khi trình bày:
- Mọi số liệu dưới đây lấy từ báo cáo trong repo (nguồn ghi cuối file). Không làm tròn
  khác đi, không thêm số chưa đo.
- Không dùng Accuracy làm chỉ số chính.
- Dữ liệu là công khai/mô phỏng. Tài khoản trên đồ thị và các vòng `C_RING_*` là
  **mô phỏng**; quyết định `BLOCK_SIMULATED` không chặn tiền thật.
- `[TBD]` = còn thiếu, phải điền trước buổi báo cáo.

---

## Slide 1 — FraudShield: phát hiện giao dịch gian lận gần thời gian thực

- Web dashboard nhận giao dịch, chấm điểm rủi ro, tạo cảnh báo, giải thích lý do và
  lưu phản hồi của analyst.
- Một hệ thống chạy thật, mỗi môn học là một tầng của nó.
- Nhóm: `[TBD: họ tên, MSSV các thành viên]` — GVHD: `[TBD]`.

Hình: ảnh chụp dashboard Tổng quan `[TBD: ảnh]`.

## Slide 2 — Bài toán và mục tiêu

- Gian lận rất hiếm: trong PaySim chỉ 0,1291% giao dịch là gian lận.
- Cần phát hiện nhanh, giải thích được và cho người kiểm tra (analyst) ra quyết định.
- Mục tiêu: luồng end-to-end chạy thật — nhận → chấm điểm → cảnh báo → giải thích →
  phản hồi → theo dõi vận hành.
- Phạm vi: đồ án/demo, không phải hệ thống ngân hàng thật.

## Slide 3 — Một hệ thống, năm môn học

| Môn | Phần trong đồ án |
|---|---|
| Trí tuệ nhân tạo | LightGBM, chia dữ liệu theo thời gian, PR-AUC, giải thích TreeSHAP, MLflow |
| Thuật toán / CTDL | Danh sách kề tự cài, BFS k bước, liệt kê chu trình, thành phần liên thông |
| Lập trình mạng | REST API, WebSocket có reconnect, idempotency, Nginx, giới hạn tốc độ |
| Đồ họa máy tính | Canvas 2D, bố trí đồ thị bằng mô phỏng lực, zoom/pan/chọn |
| Linux | Docker Compose, systemd, Nginx, ufw, script cấu hình có rollback, giám sát |

Hình: sơ đồ một giao dịch đi qua 5 tầng.

## Slide 4 — Kiến trúc

- Simulator / form demo → **FastAPI** (chấm điểm đồng bộ) → **PostgreSQL**.
- Dashboard nhận sự kiện qua **WebSocket**; module **đồ thị** cập nhật sau mỗi giao dịch.
- Vận hành: **Nginx** phía trước, **systemd** tự khởi động, **MLflow** quản lý model,
  **Prometheus/Grafana** giám sát.
- Redis Streams + worker riêng: hướng phát triển (DEC-026), chưa triển khai.

Hình: sơ đồ kiến trúc (hộp liền = đã chạy, hộp nét đứt = hướng phát triển).

## Slide 5 — AI (1): dữ liệu và cách đánh giá

- PaySim: 6.362.620 giao dịch, 8.213 gian lận (0,1291%); gian lận chỉ có ở TRANSFER
  và CASH_OUT.
- Chia train/validation/test **theo thời gian** (step), không chia ngẫu nhiên → tránh
  dùng "tương lai" để đoán "quá khứ".
- Không dùng `isFraud` làm feature, loại `isFlaggedFraud`.
- Chỉ số chính: **PR-AUC**, Precision, Recall, F1, ma trận nhầm lẫn — không dùng
  Accuracy (đoán "không gian lận" cho tất cả đã đúng 99,87%).

## Slide 6 — AI (2): mô hình và kết quả

| Mô hình | PR-AUC validation | PR-AUC test |
|---|---|---|
| Logistic Regression (baseline) | 0,0640 | 0,1105 |
| LightGBM v1 | **0,3401** | **0,2385** |

- Ngưỡng vận hành ưu tiên bắt gian lận: Recall 83,95%, Precision 2,50%, 13,05% giao
  dịch được đưa vào xem xét.
- Nếu analyst chỉ xem 0,5% giao dịch điểm cao nhất: Precision 32,29%, Recall 41,55%.
- Mỗi cảnh báo có giải thích bằng **TreeSHAP** (yếu tố nào đẩy điểm lên).
- **MLflow**: train lại cho ra đúng model đang chạy (cùng SHA-256 `E0B19BF1…`).

Hình: ma trận nhầm lẫn test (TN 830.140, FP 121.594, FN 596, TP 3.118).

## Slide 7 — Thuật toán (1): cấu trúc dữ liệu đồ thị

- Đỉnh = tài khoản, cạnh có hướng = giao dịch chuyển tiền.
- **Danh sách kề** tự cài (`adj_out`, `adj_in`), không dùng NetworkX.
- **BFS k bước** lấy mạng lưới quanh một tài khoản nghi vấn: O(V + E) trên đồ thị con,
  giới hạn số đỉnh trả về.
- **Thành phần liên thông yếu** bằng BFS để gom cụm tài khoản.
- Khóa `RLock` để an toàn khi nhiều request đọc/ghi cùng lúc.

## Slide 8 — Thuật toán (2): phát hiện vòng chuyển tiền

- Tìm chu trình A → B → C → A (dấu hiệu rửa tiền vòng tròn).
- Liệt kê **chu trình đơn** có giới hạn độ dài L (3–8): mỗi chu trình chỉ bắt đầu từ
  đỉnh nhỏ nhất của nó → không đếm trùng các cách xoay vòng, không bỏ sót chu trình
  chồng nhau.
- Độ phức tạp xấu nhất khoảng O(V · d^L) (d = bậc ra lớn nhất) — **không phải** O(V+E);
  chỉ *kiểm tra có chu trình* mới tuyến tính.
- Đo thực tế: sau 5.000 giao dịch, cập nhật đồ thị mất p95 0,86 ms.
- Dữ liệu mô phỏng: tìm đúng 4 vòng `C_RING_0..3` đã cấy sẵn để minh họa.

## Slide 9 — Lập trình mạng

- REST API (FastAPI) + **WebSocket** đẩy sự kiện mới lên dashboard.
- Mất kết nối: tự reconnect (chờ 1–15 giây), heartbeat 10 giây, tạm chuyển sang REST
  mỗi 5 giây.
- **Idempotency** theo `transaction_id`: gửi lại 60 giao dịch → 60 lần trả về bản cũ,
  không tạo trùng.
- Bảo mật: kiểm tra origin, CSRF, đăng nhập theo phiên.
- Tự tìm và sửa lỗi: sau Nginx mọi người dùng chung một IP nên 50 lần đăng nhập sai
  khóa tất cả → lấy IP thật từ `X-Forwarded-For` + giới hạn ở Nginx: thử 10 lần thì
  6 lần 401, 4 lần 429.

## Slide 10 — Đồ họa máy tính: vẽ mạng lưới giao dịch

- **Canvas 2D thuần**, không dùng thư viện vẽ đồ thị.
- Bố trí bằng **mô phỏng lực**: lực đẩy Coulomb giữa các nút, lực lò xo Hooke dọc
  cạnh, lực kéo về tâm, giảm chấn 0,82.
- Tương tác: zoom tại vị trí con trỏ, kéo nền để di chuyển, kéo thả nút, click chọn
  nút/cạnh xem chi tiết.
- Màu theo quyết định rủi ro; cạnh thuộc chu trình được làm nổi.
- Ghi rõ trên giao diện: đồ thị mô phỏng, điểm đồ thị chỉ tham khảo.

Hình: ảnh trang `/network` đang hiện một vòng `C_RING` `[TBD: ảnh]`.

## Slide 11 — Linux và vận hành

- Docker Compose; script đổi cấu hình `fraudshield-config.sh` có dry-run, kiểm tra
  giá trị, backup và rollback.
- systemd tự chạy khi bật máy, Nginx phía trước, ufw chỉ mở SSH và cổng 80, service
  chạy bằng user riêng.
- Nghiệm thu trên Ubuntu 24.04 VM: `verify` 16/16; khởi động lại máy, khoảng 1 phút
  sau stack tự chạy lại.
- Giám sát: Prometheus + Grafana (p95, throughput, tỷ lệ cảnh báo, CPU/RAM).

Hình: ảnh Grafana `[TBD: ảnh]`.

## Slide 12 — Kiểm thử và hiệu năng

| Hạng mục | Kết quả |
|---|---|
| Tải liên tục 120 giây, 8 client | 4.744 giao dịch, 0 lỗi, p95 91,46 ms |
| Chạy dài (WSL2) | 4 × 1.000 giao dịch, 0 lỗi |
| Cao nhất | khoảng 130 giao dịch/giây |
| Test tự động | API 124 + 48 subtests, ML 134, simulator 24, đồ thị 10, config 34, host 43 |

## Slide 13 — Hạn chế, hướng phát triển và hỏi đáp

- Precision ở ngưỡng vận hành còn thấp (2,50%) → cần thêm đặc trưng, đặc biệt là
  đặc trưng đồ thị trên dữ liệu tài khoản thật.
- Đồ thị dùng tài khoản mô phỏng (PaySim trong API không có mã tài khoản).
- Chưa có Redis Streams/worker riêng, chưa có HTTPS/tên miền.
- Hướng phát triển: đưa đặc trưng đồ thị vào mô hình, hàng đợi Redis, triển khai có TLS.
- Cảm ơn thầy cô — mời đặt câu hỏi.

---

## Nguồn số liệu

- Dữ liệu: `ml/reports/eda_summary.md`.
- Mô hình: `ml/reports/ml03_logistic_baseline.md`, `ml/reports/ml04_lightgbm.md`;
  chia dữ liệu và ngưỡng: DEC-006, DEC-017, DEC-021.
- MLflow/SHA: DEC-023 và HANDOFF 2026-11-20.
- Hiệu năng: `docs/reports/2026-10-09-release-check.md`, `docs/reports/2026-10-24-capacity.md`,
  `docs/reports/2026-11-09-wsl-check.md`.
- Idempotency 60/60: acceptance trong HANDOFF.
- Giới hạn đăng nhập và VM: DEC-025, HANDOFF 2026-12-15.
- Đồ thị: `docs/GRAPH_ANALYTICS.md` (PR #20); đo 0,86 ms ngày 2026-12-21 trên Mac.
- Số test: PR #20 ngày 2026-12-21 (Mac, Docker Desktop).
