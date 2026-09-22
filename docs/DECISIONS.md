# Decision Log

Các quyết định đã chấp nhận không được thay đổi âm thầm. Thêm mục mới nếu cần thay đổi hoặc thay thế quyết định cũ.

## DEC-001 — Context chung nằm trong repository

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Git repository, `AGENTS.md` và thư mục `docs/` là nguồn sự thật chung cho cả hai máy và cả hai phiên Codex.
- **Lý do:** Lịch sử chat của từng người có thể khác nhau; context cần được version hóa cùng code.

## DEC-002 — Phạm vi là đồ án mô phỏng

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Chỉ dùng dữ liệu công khai/mô phỏng và chỉ mô phỏng quyết định chặn.
- **Lý do:** Không có quyền truy cập dữ liệu hay hạ tầng ngân hàng thật.

## DEC-003 — PaySim và temporal split

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Dùng PaySim làm dữ liệu chính; chia tập theo thời gian; Logistic Regression là baseline và LightGBM là model chính.
- **Lý do:** Dữ liệu có ngữ nghĩa giao dịch phù hợp và mô hình cây phù hợp dữ liệu bảng mất cân bằng.

## DEC-004 — Kiến trúc realtime vừa sức nhóm 2 người

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** FastAPI + WebSocket + PostgreSQL; Redis Streams được thêm sau khi bản end-to-end đơn giản chạy ổn định.
- **Lý do:** Giữ được yếu tố realtime mà không tạo quá nhiều microservice ở MVP.

## DEC-005 — Feature policy cho model PaySim v1

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Model chính chỉ dùng trường có tại thời điểm quyết định: thời gian từ `step`, `type`, `amount` và đặc trưng hành vi được tính từ quá khứ. Không dùng trực tiếp nhãn, `isFlaggedFraud`, mã tài khoản raw hoặc bốn trường balance của PaySim.
- **Lý do:** `newbalance*` là hậu giao dịch; dataset ghi rõ giao dịch fraud bị hủy nên các trường balance có thể chứa artifact của simulator. ID chỉ được dùng để tính rolling feature trước thời điểm hiện tại.
- **Ảnh hưởng:** Loader vẫn giữ đủ 11 cột cho EDA, nhưng feature guard sẽ chặn các raw field không an toàn khỏi pipeline model realtime.

## DEC-006 — Temporal split v1 và stress slice

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Chọn ranh giới theo số dòng tích lũy gần 70/15/15 nhưng không cắt đôi cùng một `step`: train 1–323, validation 324–377, test 378–718. Step 719–743 là stress/artifact slice riêng, không dùng chọn model, threshold hoặc headline metric. Preprocessing chỉ fit trên train.
- **Lý do:** Chia 70/15/15 theo số lượng step làm train chiếm hơn 95% số dòng. Phần đuôi 719–743 chỉ có 296 fraud và không có legitimate, nên không phải holdout vận hành hợp lệ.
- **Ảnh hưởng:** ML-03 trở đi phải đọc `ml/config/temporal_split_v1.json`, giữ prevalence gốc của validation/test, không random split và không fit preprocessing ngoài train.

## DEC-007 — Logistic Regression baseline v1

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Baseline dùng scikit-learn `LogisticRegression` với solver `newton-cholesky`, L2 và class weight tính riêng từ train. `fit_intercept=False` vì preprocessor giữ đủ 5 cột one-hot loại giao dịch; mỗi category có hệ số nền riêng và không tạo cột intercept phụ thuộc tuyến tính. Model được xuất thành JSON nhỏ gồm hệ số, intercept bằng 0, feature contract và metadata để scoring bằng NumPy mà không cần pickle. Ngưỡng baseline tạm thời được chọn trên validation theo recall tối thiểu 80% rồi áp dụng nguyên trạng cho test.
- **Lý do:** Train có 4,46 triệu dòng nhưng chỉ 10 feature; solver này phù hợp trường hợp số mẫu lớn hơn nhiều số feature và chạy được trên máy 16 GB. JSON nhỏ dễ kiểm tra, version hóa và tích hợp worker hơn artifact nhị phân.
- **Ảnh hưởng:** Score của model có class weight dùng để xếp hạng rủi ro, chưa được tuyên bố là xác suất đã hiệu chỉnh. `ML-05` sẽ chốt risk score và ngưỡng vận hành cuối; mọi đánh giá ML-03 vẫn dùng split/preprocessor v1 và không tune trên test/stress.

## DEC-008 - JSON contract dùng LF trên mọi hệ điều hành

- Ngày: 2026-09-20
- Trạng thái: Accepted
- Quyết định: Git checkout `ml/config/*.json` dùng LF; các writer JSON của ML-02/03 và preprocessor ghi UTF-8 với newline LF tường minh. SHA-256 vẫn tính theo byte, không bỏ qua kiểm tra contract.
- Bằng chứng: đổi LF sang CRLF của hai file hiện tại tái tạo chính xác cả hai hash cũ trong baseline: temporal `64C2545A...` và preprocessor `BE297B8A...`. Cập nhật metadata sang hash LF `6EB7A12E...` và `5070F61D...`.
- Ảnh hưởng: không thay nội dung split/preprocessor, hệ số model, threshold hoặc metrics; không huấn luyện lại. Quy ước áp dụng cho JSON contract, không thay cách hash dataset CSV.
## DEC-009 - Linux là đích triển khai chính

- Ngày: 2026-09-20
- Trạng thái: Accepted
- Quyết định: Ubuntu 24.04 là host nghiệm thu; web dùng vinext Node standalone, Vite không nạp Cloudflare/Sites plugin. Có Compose riêng cho dashboard, user node, loopback mặc định, restart policy và log rotation.
- Phạm vi: API/model contract, mô hình và threshold không đổi. File Cloudflare/D1 cũ không được runtime web sử dụng; còn lưu để tham khảo theo `docs/LEGACY.md`, không phải PostgreSQL nghiệp vụ.
- Ưu tiên: triển khai, shell script cấu hình, healthcheck, log, phục hồi và model lifecycle trước graph/đồ họa nâng cao. Test HTTP dùng build handler trực tiếp; smoke container cần chạy trên Linux.
- Giới hạn: Docker build và cài sạch dependency chưa xác minh do giới hạn mạng/socket và lỗi duyệt quyền tự động; không đánh dấu full stack hoàn thành.

## DEC-010 - Bootstrap Ubuntu VM cho dashboard

- Ngày: 2026-09-22
- Trạng thái: Accepted
- Quyết định: script bootstrap dành cho Ubuntu 24.04 VM sử dụng Git, OpenSSH và gói Ubuntu `docker.io`/`docker-compose-v2`; nếu Docker và Compose đã có thì giữ nguyên. Không trộn Docker CE với gói Ubuntu. Node/Python trên host không bắt buộc khi chỉ chạy dashboard container.
- Ảnh hưởng: không tự thay đổi firewall, quyền Docker socket hoặc nhóm của user; dùng sudo cho thao tác Docker khi cần. Truy cập dashboard từ Mac qua SSH tunnel, giữ bind loopback.

## Mẫu quyết định mới

```md
## DEC-XXX — Tên quyết định

- Ngày: YYYY-MM-DD
- Trạng thái: Proposed | Accepted | Superseded
- Quyết định:
- Lý do:
- Ảnh hưởng:
```
