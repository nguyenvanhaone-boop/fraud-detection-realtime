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

## Mẫu quyết định mới

```md
## DEC-XXX — Tên quyết định

- Ngày: YYYY-MM-DD
- Trạng thái: Proposed | Accepted | Superseded
- Quyết định:
- Lý do:
- Ảnh hưởng:
```
