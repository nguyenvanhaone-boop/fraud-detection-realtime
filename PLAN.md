# Kế hoạch phát triển đề tài

Trước khi nhận task, mỗi thành viên làm theo [danh sách công cụ và hướng dẫn setup](docs/SETUP.md), gồm môi trường chung, thư viện theo vai trò và checklist xác nhận máy.

## 1. Thông tin chung

- **Tên đề tài:** Mô hình AI phát hiện giao dịch gian lận theo thời gian thực cho các hệ thống ngân hàng số.
- **Định hướng:** Topic 14 - Configure and Deploy MLOps Services in Linux.
- **Mục tiêu:** Xây dựng hệ thống mô phỏng nhận giao dịch, chấm điểm rủi ro, tạo cảnh báo, hiển thị gần thời gian thực và triển khai được trên Linux.
- **Dữ liệu:** PaySim và dữ liệu mô phỏng bổ sung cho các kịch bản demo. Không sử dụng dữ liệu khách hàng hoặc giao dịch ngân hàng thật.
- **Kết quả phân loại:** `APPROVE`, `REVIEW`, `BLOCK_SIMULATED`.

## Ưu tiên môn Linux

Linux là trọng tâm nghiệm thu: Ubuntu, user/quyền truy cập, process/service, network/port, shell script cấu hình, log, healthcheck, phục hồi và tái triển khai. AI cung cấp workload; dashboard là công cụ quan sát. Tích hợp 5 môn vẫn giữ nhưng graph/đồ họa nâng cao thực hiện sau luồng xử lý và vận hành Linux ổn định.

Đầu việc chung của leader: contract, cấu hình triển khai, điều phối và minh chứng. Mỗi thành viên chịu trách nhiệm module của mình chạy trên Linux, cung cấp lệnh kiểm tra và log.

Xem [docs/LINUX.md](docs/LINUX.md) cho các mốc kiểm tra. Hiện Compose chạy **PostgreSQL + API + dashboard** (`bash scripts/demo-service.sh up`, ghép các file trong `infra/`); Redis Streams, scoring worker riêng và MLflow chưa triển khai.

## 2. Phạm vi sản phẩm

### 2.1. Chức năng bắt buộc

1. Simulator phát giao dịch theo thứ tự thời gian.
2. API nhận giao dịch và kiểm tra schema.
3. Scoring worker tính điểm rủi ro bằng model AI.
4. Lưu giao dịch, điểm số, cảnh báo và phản hồi analyst.
5. Dashboard cập nhật giao dịch/cảnh báo qua WebSocket.
6. Hiển thị lý do cảnh báo và lịch sử xử lý.
7. Quản lý thí nghiệm và phiên bản model bằng MLflow.
8. Chạy được bằng Docker Compose trên Ubuntu/Linux.
9. Có log, healthcheck và đo latency/throughput.

### 2.2. Ngoài phạm vi MVP

- Kết nối ngân hàng hoặc cổng thanh toán thật.
- Khóa tiền hoặc tài khoản thật.
- Tự động retrain production.
- Kubernetes, OpenStack và mô hình GNN.

## 3. Kiến trúc thống nhất

```text
PaySim/CSV
    |
    v
Transaction Simulator
    |
    v
FastAPI Ingestion API
    |
    v
Redis Streams
    |
    v
AI Scoring Worker ------> PostgreSQL
    |                         |
    +----> Fraud Alerts <-----+
                  |
                  v
          WebSocket Gateway
                  |
                  v
        React/TypeScript Dashboard
                  |
                  v
        Analyst feedback + Audit log

Training pipeline --> MLflow --> Model version được triển khai
Các service -------> Prometheus/Grafana hoặc log metrics
```

### 3.1. Công nghệ mặc định

| Thành phần | Công nghệ |
|---|---|
| Hệ điều hành | Ubuntu Server 24.04 LTS hoặc Ubuntu VM |
| AI/Data | Python, scikit-learn, LightGBM, NumPy/Pandas |
| MLOps | MLflow |
| Backend | FastAPI, REST, WebSocket |
| Realtime queue | Redis Streams |
| Database | PostgreSQL |
| Frontend/đồ họa | React, TypeScript, Canvas/SVG |
| Đóng gói | Docker, Docker Compose |
| Quản lý mã nguồn | GitHub, Issues, Pull Requests |

## 4. Phân công nhóm 4 người

### 4.1. Leader - Nguyễn Văn Hảo (`nguyenvanhaone-boop`)

**Vai trò:** phụ trách phần chung, tích hợp và quản lý tiến độ.

**Công việc chính:**

- Chốt phạm vi, kiến trúc, API contract, schema và quy ước dữ liệu.
- Quản lý repository, Issues, Projects, branch, Pull Request và review.
- Tích hợp các module của ba thành viên vào luồng end-to-end.
- Xây dựng hoặc hoàn thiện transaction simulator và kịch bản demo.
- Quản lý Ubuntu/Compose tổng, MLflow và cấu hình môi trường dùng chung.
- Viết phần chung của đề cương, báo cáo, slide và kịch bản thuyết trình.
- Chạy kiểm thử cuối, đo kết quả tổng thể và chuẩn bị phương án dự phòng.

**Áp dụng 5 môn:**

- **AI:** tích hợp model, versioning và cách diễn giải điểm rủi ro.
- **Linux:** quản lý môi trường Ubuntu, service, volume, log và triển khai.
- **Phân tích & thiết kế thuật toán:** simulator phát theo thời gian, điều phối pipeline và phân tích độ phức tạp.
- **Lập trình mạng:** thiết kế contract REST/WebSocket, retry, timeout và xử lý lỗi kết nối.
- **Đồ họa máy tính:** khung dashboard, bộ điều khiển simulator và hoạt ảnh luồng giao dịch.

### 4.2. Member 1 - `BauThai04`

**Vai trò:** AI và dữ liệu - phát hiện rủi ro từng giao dịch.

**Công việc chính:**

- Hoàn thiện EDA, data dictionary và feature policy cho PaySim.
- Duy trì temporal split, preprocessing và kiểm tra leakage.
- Huấn luyện Logistic Regression baseline và LightGBM model chính.
- Chọn threshold trên validation; đánh giá test bằng PR-AUC, Precision, Recall, F1 và confusion matrix.
- Tạo reason codes cho cảnh báo.
- Ghi experiment, metric và model version vào MLflow.
- Cung cấp scorer/API interface để worker gọi model.

**Áp dụng 5 môn:**

- **AI:** huấn luyện, đánh giá và giải thích model.
- **Linux:** Docker hóa scoring service, healthcheck và log.
- **Phân tích & thiết kế thuật toán:** so sánh mô hình, chi phí suy luận và thuật toán chọn threshold.
- **Lập trình mạng:** thiết kế request/response dự đoán, validate input và timeout.
- **Đồ họa máy tính:** biểu diễn score, threshold, Precision-Recall và reason codes.

**Đầu ra:** `ml/`, model contract, MLflow runs, báo cáo metric và hướng dẫn scoring.

### 4.3. Member 2 - `hiep-hiep186`

**Vai trò:** Backend và realtime - xử lý giao dịch theo luồng.

**Công việc chính:**

- Xây dựng FastAPI ingestion, alert, feedback và metrics API.
- Tích hợp Redis Streams và viết scoring worker.
- Đảm bảo mỗi `transaction_id` được xử lý idempotent.
- Lưu transactions, fraud scores, alerts, feedback và audit logs.
- Phát sự kiện mới qua WebSocket; xử lý reconnect ở phía client.
- Thêm retry, dead-letter/error handling và kiểm thử giao dịch trùng.

**Áp dụng 5 môn:**

- **AI:** gọi model và kết hợp score/reason codes vào quyết định.
- **Linux:** chạy worker/API bằng container, cấu hình process và restart.
- **Phân tích & thiết kế thuật toán:** sliding window, hash map và cập nhật trạng thái theo luồng.
- **Lập trình mạng:** REST, WebSocket, Redis Streams, timeout, retry và backpressure.
- **Đồ họa máy tính:** timeline realtime, biểu đồ lưu lượng và tương tác lọc dữ liệu.

**Đầu ra:** backend/API, worker, schema database, WebSocket events và integration tests.

### 4.4. Member 3 - `Hoanglv253`

**Vai trò:** Linux, MLOps và phân tích mạng lưới giao dịch.

**Công việc chính:**

- Cài đặt Ubuntu, Docker, Docker Compose và cấu hình môi trường.
- Viết `setup`, `start`, `stop`, `healthcheck` và `smoke-test` scripts.
- Cấu hình MLflow artifact store, PostgreSQL, Redis và monitoring.
- Theo dõi CPU, RAM, disk, queue backlog, error rate và p95 latency.
- Xây dựng module phân tích đồ thị tài khoản - giao dịch sau khi P0 Linux và luồng end-to-end ổn định.
- Tính bậc vào/ra, số đối tác, đường đi hoặc thành phần liên thông cho đồ thị con.
- Cung cấp API truy vấn đồ thị và dữ liệu cho dashboard.

**Áp dụng 5 môn:**

- **AI:** tạo graph features để hỗ trợ xếp hạng rủi ro hoặc cảnh báo.
- **Linux:** triển khai service, volume, network, monitoring, log và CI.
- **Phân tích & thiết kế thuật toán:** adjacency list, BFS/DFS, độ phức tạp thời gian/bộ nhớ.
- **Lập trình mạng:** API truy vấn đồ thị, giới hạn payload, phân trang và cập nhật dữ liệu.
- **Đồ họa máy tính:** vẽ graph bằng Canvas/SVG, layout nút, zoom/pan và chọn node/edge.

**Đầu ra:** `compose.yaml`, `infra/`, `scripts/`, monitoring, graph service và tài liệu vận hành.

## 5. Phần chung leader phải kiểm soát

Leader không làm thay toàn bộ phần riêng của thành viên, mà chịu trách nhiệm các điểm giao nhau:

1. **Contract:** schema giao dịch, response scoring, event WebSocket và database entities.
2. **Tích hợp:** kết nối simulator -> API -> Redis -> worker -> model -> database -> dashboard.
3. **Chất lượng:** review code, kiểm thử end-to-end, kiểm tra leakage, idempotency và lỗi mạng.
4. **Môi trường:** một lệnh khởi động được hệ thống; README đủ để máy mới chạy lại.
5. **Tài liệu:** đề cương, kiến trúc, quyết định, minh chứng từng môn, báo cáo và slide.
6. **Demo:** chuẩn bị dữ liệu bình thường, dữ liệu gian lận, giao dịch trùng, lỗi worker và rollback model.

## 6. Lộ trình 8 tuần

| Tuần | Leader/phần chung | AI/Data | Backend/Realtime | Linux/MLOps/Graph | Mốc nghiệm thu |
|---|---|---|---|---|---|
| 1 | Chốt phạm vi, kiến trúc, repo và contract | Kiểm tra PaySim, feature policy | Thiết kế API/DB/event | Dựng Ubuntu, Docker và repo | Có kiến trúc, schema, branch và issue |
| 2 | Review contract, dựng simulator khung | EDA, preprocessing, baseline pipeline | API mock và migration đầu | Compose cơ bản, healthcheck | Gửi được một transaction mẫu |
| 3 | Tích hợp bản end-to-end đầu tiên | Logistic baseline, scorer | Redis Streams, worker và lưu DB | Redis/PostgreSQL/MLflow | Simulator -> API -> score -> DB chạy được |
| 4 | Chốt model/threshold và review | LightGBM, MLflow, reason codes | Alert/feedback/WebSocket | Script deploy, graph features | Có cảnh báo và event realtime |
| 5 | Tích hợp dashboard và kịch bản demo | Đánh giá validation/test | API hoàn chỉnh, retry, idempotency | Monitoring, graph API/view | MVP chạy bằng Docker Compose |
| 6 | Kiểm thử hệ thống và đo hiệu năng | Báo cáo PR-AUC/Recall/F1 | Test tải, lỗi mạng, reconnect | CPU/RAM/latency/backlog | Có bảng metric AI và hệ thống |
| 7 | Hoàn thiện báo cáo/slide | Viết phần AI | Viết phần backend/network | Viết phần Linux/graph/MLOps | README và báo cáo có minh chứng |
| 8 | Đóng phiên bản và diễn tập | Giải thích model | Demo API/realtime | Demo deploy/monitor/restart | Demo hoàn chỉnh, code freeze |

## 7. Quy trình GitHub

Mỗi task phải có Issue, owner, tiêu chí hoàn thành và branch riêng:

```bash
git checkout main
git pull --rebase origin main
git checkout -b feat/<area>-<short-name>
```

Ví dụ:

```text
feat/model-lightgbm
feat/realtime-worker
feat/docker-monitoring
feat/transaction-simulator
```

Quy trình bắt buộc:

1. Tạo Issue và ghi owner.
2. Tạo branch từ `main` mới nhất.
3. Code, test và cập nhật tài liệu liên quan.
4. Push branch và tạo Pull Request.
5. Ít nhất một thành viên khác review.
6. Leader kiểm tra tích hợp rồi merge vào `main`.

Không commit `.env`, token, dữ liệu PaySim, file model lớn hoặc build output. Contract/schema/threshold thay đổi phải ghi thêm vào `docs/DECISIONS.md`.

## 8. Tiêu chí bàn giao của từng thành viên

Mỗi thành viên phải bàn giao một hoặc nhiều Pull Request có đủ:

- Code chạy được trong kiến trúc chung.
- Test hoặc lệnh kiểm tra tái lập được.
- Dockerfile/script nếu chức năng cần service riêng.
- Mô tả thuật toán và độ phức tạp thời gian/bộ nhớ.
- API/protocol và cách xử lý lỗi mạng.
- Thành phần trực quan có tương tác hoặc biểu diễn dữ liệu rõ ràng.
- README ngắn cho phần mình.
- Cập nhật `docs/TASKS.md`, `docs/HANDOFF.md` và `docs/DECISIONS.md` khi có thay đổi tương ứng.

## 9. Kịch bản demo cuối kỳ

1. Leader khởi động toàn hệ thống bằng Docker Compose.
2. Simulator phát giao dịch bình thường; dashboard cập nhật KPI.
3. Simulator phát giao dịch bất thường; worker chấm điểm và tạo cảnh báo.
4. Dashboard hiển thị score, reason codes và timeline; graph chỉ bổ sung sau khi P0 ổn định.
5. Analyst xác nhận `FRAUD` hoặc `LEGITIMATE`; hệ thống ghi audit log.
6. Gửi lại cùng `transaction_id` để chứng minh idempotency.
7. Dừng worker rồi khởi động lại; kiểm tra Redis stream và xử lý tiếp.
8. Mở MLflow/monitoring để trình bày model version, p95 latency và throughput.
9. Leader trình bày giới hạn: dữ liệu mô phỏng, không đại diện hệ thống ngân hàng production.

## 10. Tiêu chí thành công

- Luồng end-to-end chạy ổn định trên Ubuntu/Linux.
- Model được đánh giá bằng PR-AUC, Precision, Recall, F1 và confusion matrix; không dùng Accuracy làm KPI chính.
- Train/validation/test được chia theo thời gian và không có feature leakage.
- Mỗi giao dịch có `transaction_id` duy nhất và xử lý idempotent.
- Dashboard nhận sự kiện gần thời gian thực qua WebSocket.
- Có thể triển khai lại bằng Docker Compose và shell script.
- Có log, healthcheck, monitoring và số liệu p95 latency/throughput.
- Cả bốn thành viên đều có minh chứng áp dụng AI, Linux, thuật toán, lập trình mạng và đồ họa máy tính.
