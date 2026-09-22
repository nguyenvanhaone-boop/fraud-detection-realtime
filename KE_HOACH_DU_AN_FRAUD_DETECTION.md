# KẾ HOẠCH ĐỒ ÁN

> Bản lịch sử của nhóm cũ. Phân công, ưu tiên và lịch hiện hành xem [PLAN.md](PLAN.md); triển khai Linux xem [docs/LINUX.md](docs/LINUX.md).

## Hệ thống AI phát hiện giao dịch gian lận theo thời gian thực cho ngân hàng số

### 1. Thông tin chung

- **Quy mô nhóm:** 2 thành viên
- **Thời gian mặc định:** 8 tuần
- **Sản phẩm cuối:** Một web dashboard nhận luồng giao dịch mô phỏng, chấm điểm rủi ro bằng mô hình AI, phát cảnh báo theo thời gian thực và hỗ trợ nhân viên xác nhận giao dịch gian lận/hợp lệ.
- **Đối tượng sử dụng:** Nhân viên giám sát giao dịch và điều tra gian lận.
- **Phạm vi dữ liệu:** Chỉ sử dụng dữ liệu công khai hoặc dữ liệu mô phỏng; không sử dụng dữ liệu khách hàng thật.

### 2. Mục tiêu của đồ án

1. Xây dựng mô hình phân loại giao dịch gian lận trên dữ liệu mất cân bằng.
2. Đưa mô hình vào một luồng xử lý gần thời gian thực thay vì chỉ chạy trong notebook.
3. Xây dựng dashboard hiển thị giao dịch, điểm rủi ro, cảnh báo và lý do mô hình đưa ra quyết định.
4. Cho phép analyst xác nhận **Gian lận/Hợp lệ** và lưu lịch sử xử lý.
5. Đánh giá đồng thời chất lượng AI và hiệu năng toàn hệ thống.

### 3. Phạm vi MVP bắt buộc

- Trình mô phỏng phát giao dịch với tốc độ điều chỉnh được.
- Mô hình AI trả về xác suất gian lận và điểm rủi ro từ 0 đến 100.
- Quyết định: **Cho phép**, **Cần xem xét** hoặc **Chặn mô phỏng**.
- Dashboard cập nhật trực tiếp qua WebSocket.
- Các KPI: số giao dịch/phút, tỷ lệ bị gắn cờ, số cảnh báo mở và độ trễ xử lý.
- Bảng giao dịch có tìm kiếm và lọc theo mức rủi ro, trạng thái, loại giao dịch.
- Trang hoặc bảng trượt chi tiết cảnh báo, có các nguyên nhân làm tăng điểm rủi ro.
- Quy trình xử lý: **Mới → Đang điều tra → Gian lận/Hợp lệ → Đã đóng**.
- Lưu phản hồi của analyst và lịch sử thao tác.
- Trang đánh giá mô hình: PR-AUC, Precision, Recall, F1, confusion matrix và độ trễ p95.

### 4. Ngoài phạm vi

- Kết nối hoặc tự động chặn giao dịch ngân hàng thật.
- Ứng dụng mobile, SMS/email thật, thanh toán thật.
- Kubernetes, microservice quy mô lớn, tự động tái huấn luyện.
- GNN, deep learning hoặc phát hiện mạng lưới gian lận nếu MVP chưa hoàn thành.
- Hệ thống bảo mật và phân quyền đạt chuẩn ngân hàng thực tế.

### 5. Kiến trúc đề xuất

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

**Công nghệ mặc định**

- Frontend: React, TypeScript, Vite, Recharts.
- Backend: FastAPI, REST API và WebSocket.
- AI: Logistic Regression làm baseline; LightGBM làm mô hình chính.
- Dữ liệu: PaySim; các tín hiệu thiết bị/IP có thể được sinh thêm để minh họa và phải ghi rõ là dữ liệu mô phỏng.
- Lưu trữ: PostgreSQL.
- Hàng đợi realtime: Redis Streams.
- Đóng gói chạy thử: Docker Compose.

Nếu máy yếu hoặc tiến độ chậm, có thể cho simulator và scoring worker chạy chung trong FastAPI ở bản đầu. Sau khi luồng end-to-end hoạt động mới tách sang Redis Streams.

### 6. Phân công cố định

- **Thành viên A:** Nguyễn Văn Hảo (`nguyenvanhaone-boop`) — AI/Data.
- **Thành viên B:** Nguyễn Ngọc Thái (`NgocThai-source`) — Web/System.

| Vai trò | Thành viên A | Thành viên B |
|---|---|---|
| Trách nhiệm chính | Dữ liệu, AI, feature engineering, scoring worker | Backend API, cơ sở dữ liệu, frontend dashboard |
| Trách nhiệm phụ | Kiểm thử tải và đánh giá mô hình | Kiểm thử chức năng, UX và tài liệu sử dụng |
| Cùng chịu trách nhiệm | Kiến trúc, API contract, tích hợp, báo cáo, slide, demo | Kiến trúc, API contract, tích hợp, báo cáo, slide, demo |

Quy tắc: mỗi phần quan trọng phải được người còn lại review; không để đến tuần cuối mới ghép frontend, backend và mô hình.

### 7. Tiến độ 8 tuần

| Tuần | Thành viên A – AI/Data | Thành viên B – Web/System | Việc làm chung | Đầu ra bắt buộc |
|---|---|---|---|---|
| **1. Chốt bài toán** | Khảo sát PaySim, mô tả nhãn và mức mất cân bằng; dựng notebook EDA ban đầu | Vẽ wireframe dashboard; khởi tạo frontend và dữ liệu mock | Chốt MVP, kiến trúc, quy ước Git, API contract và schema dữ liệu | Đề cương 1–2 trang, sơ đồ kiến trúc, wireframe, backlog |
| **2. Baseline** | Làm sạch dữ liệu, chia train/validation/test theo thời gian; huấn luyện Logistic Regression | Làm dashboard tĩnh bằng dữ liệu mock: KPI, biểu đồ, bảng giao dịch, bộ lọc | Chốt định dạng request/response và các mức risk score | Báo cáo EDA, kết quả baseline, dashboard mock hoàn chỉnh |
| **3. Mô hình chính và API** | Feature engineering; xử lý mất cân bằng; huấn luyện và tinh chỉnh LightGBM; lưu model artifact | Xây FastAPI, PostgreSQL và các API giao dịch/cảnh báo/metrics | Kiểm thử API bằng bộ JSON mẫu; thống nhất lỗi và validation | Model v1, báo cáo so sánh baseline, API và DB chạy được |
| **4. Luồng realtime** | Làm transaction simulator, scoring service và các đặc trưng cửa sổ thời gian | Làm WebSocket, cập nhật bảng/biểu đồ trực tiếp và xử lý reconnect | Nối Simulator → API → Model → DB → WebSocket → Dashboard | Demo end-to-end đầu tiên với tối thiểu 10 giao dịch/giây |
| **5. Cảnh báo và giải thích** | Chọn threshold; tạo reason codes/feature contribution; định nghĩa quy tắc cảnh báo | Làm chi tiết cảnh báo, thao tác nhận xử lý, Gian lận/Hợp lệ, ghi chú và audit log | Kiểm thử 3 kịch bản: bình thường, nghi ngờ, nghiêm trọng | Quy trình cảnh báo đầy đủ và giải thích được điểm rủi ro |
| **6. Kiểm thử và tối ưu** | Đo PR-AUC, Precision, Recall, F1; kiểm tra leakage; đo latency và throughput | Test API/UI, lỗi mạng, dữ liệu thiếu, bộ lọc; sửa responsive và accessibility | Chạy soak test 10 phút, sửa lỗi tích hợp và đóng băng chức năng | Bản release candidate, test report, danh sách lỗi còn lại |
| **7. Báo cáo và hoàn thiện** | Viết phần dữ liệu, thuật toán, thí nghiệm và phân tích kết quả | Viết phần yêu cầu, thiết kế hệ thống, triển khai, kiểm thử và hướng dẫn | Hoàn thiện giao diện, sơ đồ, slide và kịch bản demo | Báo cáo bản nháp hoàn chỉnh, slide, video nháp |
| **8. Bàn giao** | Viết script tái huấn luyện/chạy đánh giá; kiểm tra khả năng tái lập kết quả | Hoàn thiện Docker Compose, dữ liệu demo và hướng dẫn chạy | Code freeze, chạy thử trên máy khác, tập thuyết trình và quay video | Source code, model, tài liệu, slide, video và bản demo ổn định |

### 8. Backlog ưu tiên

#### P0 – phải hoàn thành

- Simulator, AI scoring, REST API, WebSocket.
- Dashboard realtime và bảng giao dịch.
- Cảnh báo, chi tiết nguyên nhân, cập nhật trạng thái.
- Analyst feedback và audit log.
- Đánh giá mô hình và đánh giá độ trễ.
- Hướng dẫn chạy toàn bộ dự án.

#### P1 – chỉ làm khi P0 ổn định

- Đăng nhập analyst đơn giản.
- Biểu đồ so sánh phiên bản mô hình.
- Replay lại một phiên giao dịch.
- Xuất báo cáo CSV/PDF.
- Bản đồ vị trí mô phỏng.

#### P2 – hướng phát triển, không cam kết

- Kafka/Redpanda, graph fraud detection, thông báo đa kênh.
- Phân quyền nhiều cấp, model monitoring, drift detection.
- Tái huấn luyện và triển khai model tự động.

### 9. API tối thiểu

| Endpoint | Mục đích |
|---|---|
| `POST /api/transactions` | Nhận một giao dịch từ simulator |
| `GET /api/transactions` | Lấy danh sách và lọc giao dịch |
| `GET /api/alerts` | Lấy danh sách cảnh báo |
| `GET /api/alerts/{id}` | Xem chi tiết và lý do cảnh báo |
| `PATCH /api/alerts/{id}` | Cập nhật trạng thái, kết luận, ghi chú |
| `GET /api/metrics` | Lấy KPI và số liệu mô hình/hệ thống |
| `WS /ws/events` | Đẩy giao dịch và cảnh báo mới lên dashboard |

Mỗi giao dịch phải có `transaction_id` duy nhất để tránh ghi trùng khi xử lý lại.

### 10. Cách làm phần AI

1. Chia dữ liệu theo thứ tự thời gian; không random split toàn bộ vì dễ gây rò rỉ dữ liệu.
2. Baseline bằng Logistic Regression.
3. Mô hình chính bằng LightGBM với class weight hoặc `scale_pos_weight`.
4. Feature gợi ý: loại giao dịch, `log(amount)`, giờ giao dịch, số dư trước/sau, số lượng và tổng tiền trong cửa sổ thời gian, độ lệch số tiền so với lịch sử tài khoản.
5. Chọn threshold theo mục tiêu vận hành, không mặc định 0,5.
6. Không dùng Accuracy làm KPI chính vì dữ liệu gian lận rất mất cân bằng.
7. Dùng PR-AUC làm metric tổng quát; báo cáo thêm Precision, Recall, F1 và confusion matrix tại threshold đã chọn.
8. Phần giải thích MVP dùng reason codes và feature contribution; SHAP là phần nâng cao nếu còn thời gian.

Với PaySim, không đưa `isFraud` vào feature và nên loại `isFlaggedFraud` khỏi mô hình chính để tránh biến một luật gắn cờ có sẵn thành tín hiệu làm sai lệch kết quả. Không dùng đồng thời `is_unbalance` và `scale_pos_weight` trong LightGBM.

### 11. Tiêu chí nghiệm thu

#### Chức năng

- Luồng demo chạy liên tục tối thiểu 10 phút ở 10–20 giao dịch/giây mà ứng dụng không dừng.
- Giao dịch mới xuất hiện trên dashboard không cần tải lại trang.
- Giao dịch rủi ro cao sinh cảnh báo và mở được trang chi tiết.
- Thao tác Gian lận/Hợp lệ được lưu lại cùng người xử lý, thời gian và ghi chú.
- Khởi động toàn hệ thống theo đúng hướng dẫn trên một máy khác.

#### AI

- Có baseline và mô hình chính được đánh giá trên cùng một temporal test set.
- PR-AUC của mô hình chính tốt hơn baseline; mọi con số trong báo cáo tái tạo được bằng script.
- Báo cáo rõ Precision–Recall tại threshold đang dùng trên web.
- Không sử dụng cột nhãn hoặc thông tin phát sinh sau giao dịch làm feature.

#### Hiệu năng

- Thời gian từ lúc API nhận giao dịch đến lúc có điểm rủi ro: **p95 dưới 1 giây** trên máy demo.
- Dashboard tiếp tục hoạt động khi WebSocket mất kết nối ngắn và tự kết nối lại.
- Không ghi trùng giao dịch có cùng `transaction_id`.

### 12. Quy trình làm việc nhóm

- Mỗi tuần họp 2 lần, mỗi lần 20–30 phút: đầu tuần chốt việc, cuối tuần demo phần đã chạy được.
- Mỗi task nên nhỏ hơn 1 ngày; task lớn phải tách nhỏ trước khi làm.
- Mỗi người làm trên branch riêng và tạo pull request để người còn lại review.
- Thứ Tư và cuối tuần luôn có một lần tích hợp; không giữ code riêng quá 3 ngày.
- Mỗi tuần phải có một bản demo chạy được, dù tính năng còn ít.
- Từ cuối tuần 6 không thêm P1/P2 nếu P0 còn lỗi.

### 13. Rủi ro và phương án xử lý

| Rủi ro | Cách xử lý |
|---|---|
| Dữ liệu quá mất cân bằng | Dùng PR-AUC, class weight, threshold tuning; không đánh giá bằng Accuracy |
| Data leakage làm kết quả đẹp giả | Temporal split; review feature trước khi train |
| PaySim không có IP/thiết bị | Sinh riêng cho demo và ghi rõ đây là tín hiệu mô phỏng/rule-based |
| Realtime quá phức tạp | Chạy worker trong FastAPI trước, chỉ thêm Redis Streams sau khi end-to-end ổn định |
| Ghép hệ thống trễ | Chốt API contract tuần 1 và tích hợp lần đầu ở tuần 4 |
| Máy yếu | Giảm tốc simulator, lấy mẫu dữ liệu và giới hạn số điểm trên biểu đồ |
| Ôm quá nhiều tính năng | Chỉ đánh giá P1 sau khi toàn bộ P0 đạt tiêu chí nghiệm thu |

### 14. Kịch bản demo 5 phút

1. Mở dashboard và giới thiệu KPI cùng luồng giao dịch bình thường.
2. Tăng tốc simulator để chứng minh dữ liệu cập nhật theo thời gian thực.
3. Bơm một giao dịch bất thường: số tiền lớn, loại giao dịch rủi ro hoặc hành vi khác lịch sử.
4. Hệ thống chấm điểm, gắn cờ và tạo cảnh báo.
5. Mở cảnh báo để trình bày các yếu tố làm tăng điểm rủi ro.
6. Analyst nhận xử lý, thêm ghi chú và xác nhận Gian lận.
7. Mở trang đánh giá để trình bày PR-AUC, Precision–Recall và p95 latency.

### 15. Danh sách bàn giao cuối kỳ

- Source code frontend, backend, simulator và phần huấn luyện AI.
- File model và thông tin phiên bản model.
- Schema/migration cơ sở dữ liệu.
- Docker Compose và hướng dẫn chạy.
- Script train, evaluate và tạo dữ liệu demo.
- Báo cáo, slide, video demo, test report.
- Danh sách hạn chế và hướng phát triển.

### 16. Mốc kiểm soát quan trọng

- **Hết tuần 2:** Có baseline AI và dashboard tĩnh.
- **Hết tuần 4:** Có demo end-to-end đầu tiên.
- **Hết tuần 6:** Code freeze P0 và có test report.
- **Hết tuần 8:** Bàn giao đầy đủ, chạy lại được trên máy khác.

Nếu thời gian thực tế ngắn hơn 8 tuần, gộp tuần 1–2, tuần 3–4 và bỏ toàn bộ P1/P2; không cắt luồng end-to-end, đánh giá AI hoặc tài liệu hướng dẫn chạy.

### 17. Tài liệu tham khảo ban đầu

- [Bài báo gốc về PaySim](https://www.msc-les.org/proceedings/emss/emss2016/emss2016_249.html)
- [Mã nguồn và mô tả PaySim của tác giả](https://github.com/EdgarLopezPhD/PaySim)
- [FastAPI WebSocket](https://fastapi.tiangolo.com/advanced/websockets/)
- [Tham số xử lý mất cân bằng của LightGBM](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- [Precision–Recall với dữ liệu lệch lớp trong scikit-learn](https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html)
- [SHAP TreeExplainer](https://shap.readthedocs.io/en/latest/generated/shap.TreeExplainer.html)
