# Kịch bản bảo vệ FraudShield — 6 phút

## Chuẩn bị

- Ubuntu: API/PostgreSQL/web healthy; `/health/ready` báo paysim-lightgbm-v1.
- Giữ tunnel 3100/8100; đăng nhập analyst. Chỉ dùng dữ liệu synthetic/PaySim.
- Đối chiếu giờ Mac/Ubuntu với nguồn thời gian tin cậy. Nếu lệch, ghi rõ trong
  minh chứng; không sửa timestamp của giao dịch hoặc audit cũ để che sai lệch.
- Mở sẵn Tổng quan, Giao dịch, Hàng đợi cảnh báo, Đánh giá mô hình và Audit log.
  Dùng ID mới do form tạo cho mỗi ví dụ; không chạy lại acceptance 60 dòng chỉ để
  làm đẹp dashboard.
- Phím tắt giao diện: `/` để mở giao dịch theo ID, `J`/`K` để sang cảnh báo kế/trước
  trên trang điều tra, `Esc` để đóng sheet chi tiết.

| Thời gian | Thao tác | Nội dung trình bày và kết quả cần thấy |
|---|---|---|
| 0:00–0:40 | Tổng quan | Mục tiêu: giúp analyst ưu tiên kiểm tra giao dịch đáng ngờ, ghi được ai xử lý và kết luận gì. Chỉ vào 4 KPI và khối "Cần xử lý trước" (cảnh báo xếp theo điểm cao nhất). Chip "Chế độ demo": không kết nối ngân hàng. |
| 0:40–1:20 | Pipeline demo | Luồng thực tế: simulator → FastAPI/auth → LightGBM → policy demo → PostgreSQL → REST/WS. Scoring đồng bộ; Redis/MLflow chưa triển khai. |
| 1:20–2:20 | Giao dịch → "Gửi giao dịch demo" | Step 350: PAYMENT 100 → APPROVE; TRANSFER 100 → REVIEW; CASH_OUT 10000000 → BLOCK_SIMULATED. Giữ ID trả về để lọc; bấm một dòng để mở sheet chi tiết bên phải. Các ví dụ kiểm luồng, không đo chất lượng AI. |
| 2:20–3:10 | Hàng đợi cảnh báo → Điều tra | Tab "Chặn mô phỏng", chọn CASH_OUT vừa gửi (hoặc dán ID vào ô tìm ở header). Chỉ thước điểm có vạch ngưỡng Review/Block, model và TreeSHAP. Risk score = score × 100, chưa là xác suất gian lận. Thanh TreeSHAP là đóng góp tương đối, không phải quan hệ nhân quả. |
| 3:10–4:20 | Panel "Xử lý cảnh báo" (cột phải) | Bấm "Nhận xử lý", lưu INVESTIGATING. Chọn "Đã kết luận", bấm Gian lận hoặc Hợp lệ theo kịch bản synthetic, ghi chú rõ mô phỏng và lưu. Phiên bản tăng; score/decision gốc giữ nguyên. |
| 4:20–5:00 | Audit log | Lọc ID vừa xử lý (hoặc xem timeline ngay cuối trang điều tra), chỉ ra actor xác thực, thay đổi trước → sau và phiên bản. Reload xác nhận lịch sử vẫn còn. |
| 5:00–6:00 | Đánh giá mô hình | Trình bày PR-AUC, Precision/Recall/F1 từ temporal test; dùng lưới confusion matrix để chỉ số cảnh báo nhầm (FP) và bỏ sót (FN). Phân biệt metric offline với p95 server và WS snapshot 2 giây. Nêu giới hạn và bước tiếp theo. |

## Trả lời câu hỏi thường gặp

- **Vì sao không dùng accuracy?** Fraud rất hiếm, dự đoán toàn hợp lệ vẫn có
  accuracy cao; PR-AUC và precision/recall phản ánh trade-off phù hợp hơn.
- **Vì sao REVIEW dù score thấp?** Demo review threshold lấy từ validation;
  score chưa calibration. Block 0.5 chỉ là cutoff minh họa, không là policy ngân hàng.
- **Gửi trùng thì sao?** Cùng ID/payload trả kết quả đã lưu; khác payload trả 409.
- **Hai analyst sửa cùng lúc?** expected_version ngăn ghi đè, bản cũ bị 409;
  request UUID cho phép retry mà không tạo audit trùng.
- **Mất kết nối?** Client giữ snapshot cuối, polling/reconnect; dữ liệu nằm trong
  PostgreSQL. Không tuyên bố mọi lỗi hạ tầng tự phục hồi nếu chưa kiểm chứng.
- **Đã production chưa?** Chưa: cần review nhóm, calibration/ngưỡng nghiệp vụ,
  kiểm tải dài hạn và kiểm soát bảo mật theo môi trường triển khai.

## Minh chứng dự phòng

Run `acceptance-6b6d392f8453`: 60 created/60 replayed, 20 quyết định mỗi loại.
Giao dịch `acceptance-6b6d392f8453-058` có feedback v1/v2 và audit #6/#7
đã xác minh qua UI ngày 2026-10-08. Nếu dịch vụ mất kết nối, trình bày minh chứng
đã lưu và nêu lỗi hiện tại; không mô tả bản ghi cũ là giao dịch mới vừa phát.
