# Review kỹ thuật contract MVP — 2026-10-09

Đối chiếu source nền `045659c`, `backend/app/main.py`, `schemas.py`,
`database.py`, migrations 001–004 và `backend/README.md`.
Đây là kết quả rà soát kỹ thuật của Codex; chưa thay thế xác nhận của leader
và owner Backend/AI theo AGENTS.md. Các DEC Proposed giữ nguyên trạng thái.

| Phạm vi | Contract đã đối chiếu | Bằng chứng |
|---|---|---|
| Ingest | transaction_id, step, type, amount; cấm trường ngoài schema; canonical amount hai số lẻ | TransactionIn, migration 001, integration suite |
| Idempotency | 201 mới; 200 replay cùng payload; 409 payload khác cùng ID; không rescoring | main.ingest, database và test concurrent replay |
| Feedback | GET/PUT /api/transactions/{id}/feedback; version + request UUID; actor từ session | FeedbackIn, save_feedback, migration 002/003 |
| Workflow | INVESTIGATING cần analyst; RESOLVED cần kết luận và ghi chú; stale version 409 | validators và integration suite |
| Audit | Feedback/audit ghi nguyên tử; không có API sửa/xóa lịch sử; DB admin vẫn có thể sửa | save_feedback, migration 002 |
| Auth | Cookie HttpOnly/SameSite Strict; viewer đọc, analyst ghi; 401/403; login rate limit 429 | auth.py, middleware, migration 003 |
| Policy | Tắt mặc định; demo lưu policy/threshold với score; không chặn tiền thật | DEC-021, policy.py |
| WS | Snapshot 2 giây; 1008 sai session/origin, 1003 client frame, 1013 DB lỗi | main.events và tests |
| Migration | Advisory lock, checksum, thứ tự; không chỉnh SQL đã áp dụng | database.migrate |

Đã sửa sai lệch tài liệu trong ARCHITECTURE.md: endpoint PATCH alert chưa tồn
tại; score/alert/model không có bảng riêng trong runtime hiện tại. Không thay
API, schema hoặc threshold.

## Xác nhận

| Người duyệt | Phạm vi | Trạng thái |
|---|---|---|
| Hảo (leader) | Scope MVP, DEC-011 đến DEC-021 | Accepted 2026-11-04 |
| hiep-hiep186 | API/status codes, migration và concurrency | Không ký riêng; leader miễn ngày 2026-11-04 |
| BauThai04 | Feature/score semantics, model và demo thresholds | Không ký riêng; leader miễn ngày 2026-11-04 |

Leader chấp nhận dựa trên bảng đối chiếu trên, [AI review 2026-10-24](reports/2026-10-24-ai-review.md)
và [release check 2026-11-04](reports/2026-11-04-release-check.md). Hai dòng owner
không phải xác nhận của chính người đó.
Các giới hạn còn lại: score chưa calibration, DB admin không bị audit chống sửa,
dashboard/WS chỉ giữ 100 bản ghi mới nhất, chưa có queue/worker độc lập.
