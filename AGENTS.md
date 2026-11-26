# Fraud Detection Project Instructions

## Context bắt buộc

Trước khi lập kế hoạch hoặc sửa code, đọc theo thứ tự:

1. `docs/PROJECT_CONTEXT.md`
2. `docs/ARCHITECTURE.md`
3. `docs/DECISIONS.md`
4. `docs/TASKS.md`
5. `docs/HANDOFF.md`
6. `PLAN.md` khi cần xem kế hoạch đầy đủ; `KE_HOACH_DU_AN_FRAUD_DETECTION.md` chỉ là bản lịch sử của nhóm cũ

Nếu code và tài liệu khác nhau, kiểm tra thay đổi gần nhất rồi cập nhật tài liệu trong cùng task. Không âm thầm giả định tài liệu cũ vẫn đúng.

## Mục tiêu sản phẩm

Xây dựng web dashboard phát hiện giao dịch gian lận gần thời gian thực trên dữ liệu công khai hoặc mô phỏng. Hệ thống phải nhận giao dịch, chấm điểm rủi ro, tạo cảnh báo, giải thích nguyên nhân và lưu phản hồi của analyst.

## Phạm vi và an toàn

- Đây là đồ án/demo, không phải hệ thống ngân hàng production.
- Không dùng dữ liệu khách hàng thật.
- Không commit `.env`, token, khóa API, credential, dataset lớn hoặc model artifact lớn.
- Tín hiệu IP, thiết bị và vị trí do hệ thống sinh phải được ghi rõ là dữ liệu mô phỏng.
- Không thêm tính năng P1/P2 khi chức năng P0 trong `docs/TASKS.md` chưa ổn định.
- Không thay đổi API contract, schema hoặc threshold mà không ghi quyết định vào `docs/DECISIONS.md`.

## Phân công hiện tại

Đồ án dùng chung cho 5 môn (AI, Linux, Thuật toán/CTDL, Lập trình mạng, Đồ họa máy tính), với hai nhóm: nhóm đồ án (Nguyễn Văn Hảo, Nguyễn Hải Lâm) và nhóm Linux (danh sách dưới). Danh sách đầy đủ và môn phụ trách ở `docs/TEAM.md`. Khi thêm tính năng, ghi rõ nó phục vụ môn nào.

- Nguyễn Văn Hảo (`nguyenvanhaone-boop`) — leader, phần chung và tích hợp: `docs/`, `simulator/`, contract và end-to-end.
- `BauThai04` — AI/Data: `ml/`, preprocessing, training, scoring và đánh giá mô hình.
- `hiep-hiep186` — Backend/Realtime: API, Redis Streams, worker, database và WebSocket.
- `Hoanglv253` — Linux/MLOps/Graph: Docker, Compose, scripts, monitoring và graph module.
- Thay đổi liên quan contract, schema hoặc threshold phải được leader và owner affected area review.

## Quy tắc kỹ thuật

- Mỗi giao dịch phải có `transaction_id` duy nhất và xử lý idempotent.
- Chia dữ liệu train/validation/test theo thời gian; không random split toàn bộ.
- Không dùng Accuracy làm metric AI chính. Báo cáo PR-AUC, Precision, Recall, F1 và confusion matrix tại threshold vận hành.
- Không dùng `isFraud` làm feature; loại `isFlaggedFraud` khỏi mô hình chính.
- Dashboard nhận sự kiện mới qua WebSocket và phải có cơ chế reconnect.
- Ưu tiên hoàn thành luồng end-to-end đơn giản trước khi tách thêm service.

## Hoàn tất một task

Trước khi kết thúc:

1. Chạy kiểm thử phù hợp với phần đã sửa.
2. Cập nhật trạng thái trong `docs/TASKS.md`.
3. Ghi thay đổi cần bàn giao vào `docs/HANDOFF.md`.
4. Ghi quyết định kiến trúc hoặc thay đổi contract vào `docs/DECISIONS.md`.
5. Nêu rõ kiểm thử nào chưa chạy được và lý do.
