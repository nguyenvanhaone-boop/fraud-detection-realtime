# Release candidate verification — 2026-10-09

Source nền: `045659c` cộng `release-check.sh` và `demo-sustained-check.py`.
Source được xuất bằng `git archive` rồi giải nén ở thư mục mới trên Ubuntu VM;
build hai image với tên project riêng. Docker cache được phép dùng. Đây không
phải một host Ubuntu mới cài: FINAL-02 đạt phạm vi checkout/database độc lập
đã ghi trong TASKS, còn nghiệm thu máy vật lý khác thuộc OPS-04.

## Kết quả

- Ubuntu ARM64, Docker 29.1.3, Compose 2.40.3; resource limit VM khoảng 3.8 GiB.
- Build API LightGBM và web từ source: PASS; web/API/PostgreSQL healthy.
- Sáu route web trả HTTP thành công; đây là smoke trang đăng nhập, không thay
  cho visual QA đã thực hiện trong UI-07/UI-08.
- Web config trên stack tạm trả `http://127.0.0.1:18000` đúng cổng kiểm thử.
- Acceptance: 60 created, 60 replayed, 20 quyết định mỗi loại, feedback/audit
  idempotent và WS reconnect snapshot đạt. Xem JSON acceptance kèm theo.
- Sustained demo: 8 clients, tối đa 5 request/s/client, 120 giây, 4744 created
  và persisted, 0 lỗi, 39.53 completed/s; p95 91.46 ms, max 145.47 ms.
  Mục tiêu kiểm thử: không lỗi, số lưu khớp và p95 < 500 ms; không phải SLO production.
- Docker stats: 18 mẫu/service; CPU cao nhất API 56.24%, PostgreSQL 38.67%,
  web 0.01%. Bộ nhớ mẫu cuối lần lượt 29.11, 102.7, 38.63 MiB; không phải peak.
- Restart API: healthy trở lại; fingerprint trước/sau khớp chính xác:

```text
transactions: 4804 | 88ce622d57de865cee8ef5fce2392179
feedback:        1 | 0ff11ada71f9e2b5a082ab5d508ed9b6
audit:           1 | f17e368ee502a890c4ccad1455b5af81
```

Stack và network tạm được dọn, demo chính không đổi. PostgreSQL kiểm thử dùng
tmpfs; không gọi `down -v` trên demo. Report thô ở thư mục riêng trên Ubuntu:
`/home/NguyenVanHao/fraud-release-GE4px19f/outputs/fraud-release-575238/`.

## Tình huống lỗi và giới hạn

Lượt đầu API unhealthy vì model được copy với mode 600/root. Sửa bản sao thành
644 cho phép UID 10001 đọc; model không phải credential, mount vẫn read-only.
Runner nay lưu log dịch vụ trước cleanup, kể cả khi lỗi.

Suite API trên Ubuntu đạt **111 tests + 48 subtests** (một warning thư viện),
bao gồm database failure/recovery, WS reconnect, frame không hợp lệ và session
revocation. Docker bridge recovery có bằng chứng thao tác ngày 2026-10-08 trong
HANDOFF; không cố phá bridge của VM đang phục vụ demo trong lần này.

Web lint/typecheck/build/render, ML 124 tests và simulator 24 tests đạt trong
lượt kiểm tra trước khi tiếp tục ngày 2026-10-09. Thay đổi mới chỉ là runner và
tài liệu; runner đã được chạy thực tế, shell syntax/Python compile/diff đạt.

Đồng hồ guest và Mac có sai lệch đã quan sát. Giữ nguyên UTC do guest ghi trong
JSON; ngày báo cáo theo lịch client. Latency đo bằng monotonic clock, nhưng
timestamp audit/session expiry có thể bị ảnh hưởng nếu chỉnh đồng hồ. Chưa sửa
clock và chưa tuyên bố sai lệch này vô hại cho mọi chức năng.

Chưa chứng minh saturation capacity, soak dài hạn, browser reconnect dưới mọi
lỗi mạng hoặc môi trường production. Review của leader/Backend/AI vẫn chờ.
