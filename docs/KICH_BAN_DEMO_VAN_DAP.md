# Kịch bản demo vấn đáp FraudShield

Thời lượng đề xuất: 5-7 phút. Kịch bản dùng dữ liệu mô phỏng, không kết nối
ngân hàng và không chặn tiền thật.

## 1. Chuẩn bị trước khi giảng viên vào

Mở terminal và chạy:

```bash
cd fraud-detection-realtime
bash scripts/demo-service.sh up
bash scripts/demo-service.sh ps
curl http://127.0.0.1:8000/health/ready
```

Mở <http://127.0.0.1:3000>, đăng nhập bằng tài khoản `analyst` đã tạo. Kiểm tra
readiness có trạng thái `ready` và model `paysim-lightgbm-v1`.

Nên chuẩn bị các tab sau:

1. `Tổng quan`
2. `Giao dịch`
3. `Hàng đợi cảnh báo`
4. `Đánh giá mô hình`
5. `Audit log`

Mỗi lần gửi giao dịch, hệ thống tự tạo một ID mới dạng `demo-...`. Ghi lại ID
của giao dịch `CASH_OUT` để dùng ở bước điều tra và audit.

## 2. Bảng thao tác trình bày

| Thời gian | Thao tác trên màn hình | Câu trình bày với giảng viên | Kết quả cần chỉ ra |
|---|---|---|---|
| 0:00-0:30 | Mở **Tổng quan** | “Đây là dashboard FraudShield dành cho analyst. Mục tiêu là nhận giao dịch, xếp hạng rủi ro, đưa cảnh báo cho analyst và lưu lại kết luận.” | 4 KPI, trạng thái realtime, khối giao dịch mới nhất và **Chế độ demo**. |
| 0:30-1:00 | Mở **Pipeline & cấu hình demo** hoặc `/settings` | “Luồng xử lý là simulator hoặc form → FastAPI → LightGBM → policy demo → PostgreSQL → REST/WebSocket → dashboard.” | Model, policy demo, giới hạn “không chặn tiền thật”. |
| 1:00-1:40 | Vào **Giao dịch**, bấm **Gửi giao dịch demo**. Chọn `PAYMENT`, số tiền `100`, step `350`, bấm **Gửi giao dịch**. | “Giao dịch đầu tiên là trường hợp bình thường để kiểm tra nhánh chấp thuận.” | Giao dịch xuất hiện trong bảng, quyết định `APPROVE`, điểm và model version. |
| 1:40-2:20 | Gửi tiếp `TRANSFER`, số tiền `100`, step `350`. | “Giao dịch thứ hai được đưa vào hàng đợi cần xem xét theo ngưỡng policy demo.” | Quyết định `REVIEW`, bảng realtime cập nhật mà không cần tải lại trang. |
| 2:20-3:00 | Gửi tiếp `CASH_OUT`, số tiền `10000000`, step `350`. | “Đây là giao dịch bất thường dùng để minh họa nhánh chặn mô phỏng.” | Quyết định `BLOCK_SIMULATED`; nhấn mạnh đây không phải chặn tiền thật. |
| 3:00-3:40 | Mở **Hàng đợi cảnh báo**, chọn tab **Chặn mô phỏng**, bấm **Điều tra** giao dịch vừa tạo. | “Cảnh báo được xếp theo điểm. Analyst có thể xem dữ liệu gốc, score và lý do model trước khi kết luận.” | Risk score 0-100, model score 0-1, vạch review/block, model `paysim-lightgbm-v1`. |
| 3:40-4:10 | Cuộn đến phần giải thích điểm. | “TreeSHAP cho biết các feature đóng góp tương đối vào điểm xếp hạng. Đây chưa phải xác suất fraud và không phải quan hệ nhân quả.” | Reason codes/TreeSHAP, loại giao dịch, amount, step và SHA-256 model nếu cần. |
| 4:10-4:50 | Trong **Xử lý cảnh báo**, bấm **Nhận xử lý**, chọn **Đã kết luận**, chọn **Gian lận**, nhập `Demo vấn đáp: giao dịch CASH_OUT giá trị lớn, kết luận mô phỏng.` rồi bấm **Lưu phản hồi**. | “Kết luận của analyst được lưu riêng với score gốc. Hệ thống ghi người xử lý, trạng thái, kết luận và ghi chú.” | Thông báo lưu thành công, version feedback tăng, quyết định/model score không bị thay đổi. |
| 4:50-5:20 | Mở **Audit log** hoặc timeline audit ngay trong trang điều tra. | “Audit log cho phép truy vết ai đã thay đổi gì và thay đổi từ trạng thái nào sang trạng thái nào.” | Username analyst, thời gian, before/after, version và transaction ID. |
| 5:20-6:20 | Mở **Đánh giá mô hình**, chọn tab **Test**. | “Model được đánh giá bằng temporal split. Vì fraud mất cân bằng nên dùng PR-AUC, Precision, Recall, F1 thay vì chỉ nhìn Accuracy.” | PR-AUC khoảng `0.2385`, Precision khoảng `2.50%`, Recall khoảng `83.95%`, confusion matrix và p95 latency. |
| 6:20-6:40 | Kết thúc tại **Tổng quan** hoặc **Pipeline**. | “MVP đã hoàn thành luồng ingest, scoring, realtime dashboard, cảnh báo, feedback và audit. Các phần mở rộng là calibration production, Redis worker, MLflow và retraining tự động.” | Phạm vi và giới hạn được nói rõ, không tuyên bố hệ thống production. |

## 3. Nếu giảng viên hỏi sâu

| Câu hỏi | Câu trả lời ngắn |
|---|---|
| Vì sao không dùng Accuracy? | Fraud là bài toán mất cân bằng; dự đoán toàn bộ là hợp lệ vẫn có Accuracy cao. PR-AUC, Precision và Recall phản ánh tốt hơn khả năng bắt fraud và cảnh báo nhầm. |
| `BLOCK_SIMULATED` có chặn tiền thật không? | Không. Đây là policy minh họa trong môi trường demo, chỉ lưu nhãn và tạo cảnh báo. |
| Risk score có phải xác suất gian lận không? | Không. Đây là điểm xếp hạng chưa calibration, được hiển thị bằng `model_score × 100`. |
| Vì sao dùng step 350? | `step` là mốc thời gian trong PaySim; dùng một step cố định giúp các ví dụ demo dễ lặp lại và so sánh. |
| Model dùng feature nào? | `step`, `type`, `amount` và các biến đổi stateless như log amount, đặc trưng chu kỳ thời gian và one-hot type; không dùng `isFraud` làm feature. |
| Gửi lại cùng một giao dịch thì sao? | Cùng ID và cùng payload sẽ replay kết quả cũ, không tạo bản ghi mới. Cùng ID nhưng payload khác trả lỗi xung đột `409`. |
| Vì sao cần analyst feedback? | Model chỉ xếp hạng và tạo cảnh báo. Analyst là người đưa kết luận nghiệp vụ; kết luận được lưu riêng để audit. |
| Web realtime hoạt động thế nào? | API lưu vào PostgreSQL và WebSocket gửi snapshot định kỳ; client cũng có cơ chế reconnect/polling. |
| Đã sẵn sàng production chưa? | Chưa. Cần calibration/ngưỡng nghiệp vụ, kiểm thử bảo mật, chạy dài hạn và bổ sung worker/monitoring phù hợp production. |

## 4. Phương án dự phòng

- Nếu không gửi được giao dịch: kiểm tra `bash scripts/demo-service.sh ps`, sau đó
  xem `bash scripts/demo-service.sh logs`.
- Nếu Web mất dữ liệu: kiểm tra `curl http://127.0.0.1:8000/health/ready`, rồi
  tải lại trang sau khi API healthy.
- Nếu không muốn tạo dữ liệu mới trước mặt giảng viên, mở một giao dịch đã có
  trong **Hàng đợi cảnh báo**, nhưng phải nói rõ đó là bản ghi đã lưu.
- Không chạy acceptance/load check trong lúc vấn đáp vì chúng tạo nhiều bản ghi
  và làm giao diện khó theo dõi.

## 5. Dừng sau buổi demo

```bash
bash scripts/web-service.sh down
bash scripts/api-service.sh down
```
