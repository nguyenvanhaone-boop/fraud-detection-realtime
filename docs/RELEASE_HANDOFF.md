# Bàn giao MVP ngày 2026-10-07

## Thành phần gói bàn giao

- `fraudshield-source-20261007.tar.gz`: snapshot source đang làm việc, gồm cả
  file chưa commit; không phải bản phát hành từ Git tag.
- `fraudshield-model-20261007.tar.gz`: cặp artifact LightGBM JSON/TXT riêng,
  giữ ngoài Git. Không cần PaySim CSV để chạy inference.
- `source-manifest.json` và `model-manifest.json`: đường dẫn, kích thước,
  quyền file và SHA-256 của từng file, cùng commit nền của snapshot.
- `SHA256SUMS`: checksum của hai archive và hai manifest.

Các file được tạo trong `outputs/handoff-20261007/` trên máy đóng gói, thư mục
đã được Git ignore. Chuyển cả thư mục gói bàn giao sang máy nhận. Source không
chứa `.git`, credential, env thật, database dump, dataset, dependency cài sẵn
hoặc build output. File `infra/.env.example` chỉ là cấu hình mẫu.

Các tài liệu Word/PowerPoint và sơ đồ trong `deliverables/` là tài liệu đã có
trong repo, chưa được rà lại nội dung theo bản runtime cuối. Khi thuyết trình,
lấy `docs/PROJECT_REPORT.md` và `docs/DEMO_RUNBOOK.md` làm mốc hiện hành.

## Kiểm tra và giải nén trên Ubuntu

Chạy từ thư mục chứa gói, trên Ubuntu 24.04 có Docker Engine và Compose v2:

```bash
sha256sum -c SHA256SUMS
mkdir fraudshield-mvp-20261007
tar -xzf fraudshield-source-20261007.tar.gz -C fraudshield-mvp-20261007
tar -xzf fraudshield-model-20261007.tar.gz -C fraudshield-mvp-20261007
cd fraudshield-mvp-20261007
docker version
docker compose version
timedatectl status
```

Checksum xác nhận file không đổi so với manifest nhận được, không phải chữ ký
xác thực người phát hành. Giữ bản checksum từ người bàn giao để đối chiếu.

## Chạy demo trên máy nhận

```bash
bash scripts/demo-service.sh init
nano infra/.env.demo
# Mở browser ngay trong Ubuntu: đặt PUBLIC_API_URL=http://127.0.0.1:8000
# Mở qua SSH tunnel 3100/8100: giữ giá trị mặc định cổng 8100.
bash scripts/demo-service.sh up
bash scripts/demo-service.sh ps
bash scripts/api-service.sh create-user analyst analyst
curl --fail http://127.0.0.1:8000/health/ready
curl --fail http://127.0.0.1:3000/api/config
```

`create-user` hỏi mật khẩu kín. Nếu user chưa có quyền Docker, dùng `sudo bash`
cho các lệnh script cần Docker theo cấu hình máy; không đổi quyền socket.
Chỉ mở loopback hoặc SSH tunnel theo [runbook](DEMO_RUNBOOK.md). Đồng hồ và DNS
phải hoạt động để tải base image/dependency khi build.

Compose dùng tên project `fraud-api` và `infra`; hướng dẫn này dành cho máy mới.
Trên máy đang có demo, chạy từ thư mục khác vẫn có thể tác động cùng stack:
phải giữ đúng `.env.api` của database hiện hữu, backup trước khi cập nhật và
không dùng `down -v`. Gói source không chuyển tài khoản hoặc lịch sử database.

## Xác nhận bàn giao

1. API báo `ready` và model `paysim-lightgbm-v1`, web trả đúng API URL.
2. Đăng nhập, gửi ba ví dụ ở step 350 trong runbook, kiểm tra ba quyết định.
3. Mở cảnh báo, xem TreeSHAP, nhận xử lý, kết luận và kiểm tra Audit sau reload.
4. Có thể chạy `bash scripts/demo-isolated-check.sh` để kiểm database tạm và
   đổi model; ghi kết quả OS/CPU/Docker cùng log kiểm thử của máy nhận.

Nghiệm thu hiện có: API 111 tests + 48 subtests, ML 124 tests, simulator 24,
web lint/typecheck/build/render, UI analyst/audit, concurrent smoke và reboot
persistence trên Ubuntu VM. Kiểm lại gói sau giải nén không thay thế nghiệm thu
trên máy Ubuntu sạch khác. Review contract/schema, sustained capacity và CI
remote vẫn cần xác nhận riêng. Hướng mở rộng Redis/MLflow/Kubernetes chưa có.
