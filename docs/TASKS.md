# Shared Task Board

Quy ước trạng thái: `TODO`, `DOING`, `BLOCKED`, `DONE`.

## Mốc hiện tại: Khởi tạo dự án

| ID | Công việc | Owner | Trạng thái | Tiêu chí hoàn thành |
|---|---|---|---|---|
| SETUP-01 | Tạo repository chung và mời thành viên còn lại | Cả hai | DOING | Đã gửi lời mời `NgocThai-source`; chờ chấp nhận và xác nhận máy hai clone/pull/push được |
| SETUP-02 | Chuẩn hóa context cho Codex trong repository | Cả hai | DONE | Có `AGENTS.md` và bộ tài liệu trong `docs/` |
| SETUP-03 | Chốt tên hai thành viên và trách nhiệm | Cả hai | TODO | Cập nhật owner A/B bằng tên thật |
| SETUP-04 | Chốt API transaction schema v1 | Cả hai | TODO | Có request/response mẫu được review |
| SETUP-05 | Chạy project hiện tại và xác nhận môi trường | B | TODO | Có hướng dẫn chạy tái lập được |

## P0 – MVP

| ID | Công việc | Owner | Trạng thái |
|---|---|---|---|
| ML-01 | EDA PaySim và data dictionary | A | TODO |
| ML-02 | Temporal split và preprocessing pipeline | A | TODO |
| ML-03 | Logistic Regression baseline | A | TODO |
| ML-04 | LightGBM model v1 | A | TODO |
| ML-05 | Threshold và reason codes | A | TODO |
| SIM-01 | Transaction simulator | A | TODO |
| API-01 | Transaction ingestion API | B | TODO |
| API-02 | Alert và feedback API | B | TODO |
| DB-01 | Schema và migration | B | TODO |
| RT-01 | Scoring worker | A | TODO |
| RT-02 | WebSocket event stream | B | TODO |
| WEB-01 | Dashboard KPI và biểu đồ | B | TODO |
| WEB-02 | Bảng giao dịch và bộ lọc | B | TODO |
| WEB-03 | Chi tiết cảnh báo và analyst workflow | B | TODO |
| QA-01 | End-to-end test | Cả hai | TODO |
| QA-02 | Model evaluation và latency test | A | TODO |
| DOC-01 | Hướng dẫn chạy và tài liệu bàn giao | Cả hai | TODO |

## Quy tắc cập nhật

- Chỉ một người giữ một task ở trạng thái `DOING`.
- Khi bắt đầu, ghi branch hoặc pull request vào task nếu có.
- Khi `BLOCKED`, ghi nguyên nhân và bước cần người khác hỗ trợ trong `docs/HANDOFF.md`.
- Không bắt đầu P1 khi P0 chưa có demo end-to-end ổn định.
