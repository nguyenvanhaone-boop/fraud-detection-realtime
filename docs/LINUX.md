# Vận hành dự án trên Linux

Ubuntu 24.04 LTS là đích nghiệm thu Topic 14. AI cung cấp workload; dashboard
là công cụ quan sát. Ưu tiên vận hành, script cấu hình, log và khả năng phục hồi.

Lần đầu dựng máy ảo trên Mac: xem [Ubuntu VM](UBUNTU_VM.md).
Trong Ubuntu có thể chạy `sudo bash scripts/ubuntu-bootstrap.sh` để cài
Git, SSH, Docker và Compose. Nếu user chưa có quyền Docker, thêm `sudo`
trước các lệnh `bash scripts/...` bên dưới.

## Chạy phần hiện có

Cài Git, Docker Engine và Compose plugin theo SETUP.md, clone repo bằng user
thường. Không cần Node/Python trên host nếu chỉ build/chạy container web.

```bash
bash scripts/linux-check.sh deploy
bash scripts/web-service.sh up
bash scripts/web-service.sh ps
bash scripts/web-service.sh smoke
bash scripts/web-service.sh logs
```

`up` build và đợi healthcheck. Dữ liệu giao diện là mock; Compose này chưa có
API, worker, PostgreSQL, Redis hoặc MLflow. Dockerfile dùng Debian Bookworm
với Node 22; host nghiệm thu là Ubuntu. Container chạy bằng user `node`, log
xoay vòng, restart policy `unless-stopped` và HTTP healthcheck.

Mặc định chỉ bind `127.0.0.1:3000`. Nếu cổng dev đang chiếm 3000:

```bash
WEB_PORT=3100 bash scripts/web-service.sh up
```

Để cấu hình cổng bền vững, copy `infra/.env.example` thành `infra/.env` rồi
đổi `WEB_PORT` hoặc `WEB_BIND_ADDRESS` (file `.env` được Git ignore).
Giữ cùng giá trị cho các lệnh vận hành. Đây là biến Docker Compose thay đổi
cổng triển khai thật, không chỉ đổi nhãn giao diện.

Để xem từ máy khác, ưu tiên SSH tunnel:

```bash
ssh -L 3100:127.0.0.1:3000 user@ubuntu-host
```

Mở localhost:3100 ở máy cá nhân. Chỉ đặt `WEB_BIND_ADDRESS=0.0.0.0` khi đã xác
định firewall và phạm vi truy cập mong muốn; demo chưa có xác thực người dùng.

## Demo phục hồi

```bash
bash scripts/web-service.sh restart
bash scripts/web-service.sh ps
# Đợi healthy rồi kiểm tra lại:
bash scripts/web-service.sh smoke
bash scripts/web-service.sh logs
```

Dừng môi trường bằng `bash scripts/web-service.sh down`. Script chỉ điều khiển
Compose web của repo; không xoá volume/dữ liệu ngoài dự án.

## Đổi tham số cấu hình service

Dùng `scripts/fraudshield-config.sh` thay vì sửa tay file env (DEC-022):

```bash
bash scripts/fraudshield-config.sh show                 # giá trị đang dùng và nguồn
bash scripts/fraudshield-config.sh set --dry-run DEMO_REVIEW_THRESHOLD=0.05
bash scripts/fraudshield-config.sh set --apply DEMO_REVIEW_THRESHOLD=0.05
bash scripts/fraudshield-config.sh history              # backup + change log
bash scripts/fraudshield-config.sh rollback --apply     # trả về backup gần nhất
```

Script kiểm tra giá trị, backup `infra/.env.*` vào `infra/config-backups/`, ghi
log người đổi và giá trị cũ/mới, giữ quyền 600; `--apply` chỉ recreate service
bị ảnh hưởng và gọi healthcheck. Kiểm thử: `bash scripts/test-fraudshield-config.sh`.

## API baseline và PostgreSQL

Dashboard/API đã yêu cầu đăng nhập (DEC-015). Sau khi API healthy, tạo tài khoản:

```bash
bash scripts/api-service.sh create-user analyst_name analyst
bash scripts/api-service.sh create-user viewer_name viewer
```

Lệnh hỏi mật khẩu 12-256 ký tự, không in ra màn hình. Đăng nhập trên dashboard;
viewer chỉ xem, analyst gửi demo và lưu phản hồi. Session hết hạn sau 8 giờ.
Khi tunnel, dùng cùng hostname cho web và API, ví dụ đều là 127.0.0.1;
không trộn localhost với 127.0.0.1. HTTPS phải bật COOKIE_SECURE=true trong
infra/.env.api rồi chạy lại up. HTTP loopback local dùng false. Chi tiết
header ghi/CORS và rate limit xem backend/README.md. Không có mật khẩu mặc định.

```bash
bash scripts/api-service.sh init
bash scripts/api-service.sh up
bash scripts/api-service.sh smoke
bash scripts/api-test.sh
```

API bind `127.0.0.1:8000`, PostgreSQL chỉ ở mạng Compose nội bộ. Credential
ngẫu nhiên nằm trong `infra/.env.api` (mode 600, Git ignore); giữ cùng volume.
`down` giữ dữ liệu. Test dùng database tmpfs riêng và tự dọn container.
Xem [backend/README.md](../backend/README.md) để đổi cổng, restart và xem contract.
Dashboard đã nối dữ liệu API và lưu feedback/audit; API chỉ trả score baseline,
chưa ra quyết định hoặc cảnh báo tự động.

## Minh chứng Linux cần nộp

Thử simulator qua API loopback hoặc SSH tunnel (Python 3.12+, không thêm dependency):

```bash
python3 -m simulator.run --username analyst_name --run-id ubuntu-demo-01 --count 20 --interval 1
```

Chạy lại đúng lệnh để xác nhận `created=0, replayed=20`; dashboard phải nhận
dữ liệu realtime. Ctrl-C dừng phát, giao dịch đã lưu vẫn còn. Không cần rollback
schema. Xem simulator/README.md để thử dry-run, xử lý lỗi và hiểu các thuật ngữ.

| Mảng | Thao tác/đầu ra cần chứng minh |
|---|---|
| Host | `uname -a`, `/etc/os-release`, `free -h`, `df -h`, `id` |
| User và quyền | User vận hành, quyền thư mục cấu hình, không chạy ứng dụng root |
| Process/service | `docker compose -f infra/compose.web.yaml ps`, `docker stats --no-stream` |
| Network | Cổng publish, `ss -lnt`, thử HTTP qua localhost/SSH tunnel |
| Shell automation | Đổi WEB_PORT, up, healthcheck, restart, logs, down |
| Log/phục hồi | Lưu log trước/sau restart, healthcheck thất bại/phục hồi |
| MLOps tiếp theo | MLflow run, model version, deploy/rollback, dữ liệu lưu qua restart |
| Tái lập | Clone trên Ubuntu mới, dùng lockfile, build và smoke lại |

Leader sở hữu cấu hình chung và báo cáo. Mỗi owner bàn giao module với lệnh
chạy Linux, kiểm thử, log và tài liệu; Hoanglv253 hỗ trợ tích hợp hạ tầng.
Graph/đồ họa nâng cao chỉ làm sau luồng nghiệp vụ và vận hành ổn định.

## Giới hạn kiểm chứng hiện tại

Đã build Node standalone trên macOS và validate Compose. API/PostgreSQL đã
build, chạy integration test và smoke trên Docker Desktop ARM64. Chưa chạy
container trên Ubuntu VM để thu thập minh chứng nghiệm thu.
Base image `node:22-bookworm`/`node:22-bookworm-slim` theo dòng phiên bản; cần
khóa digest sau khi build được image demo. Dependencies JavaScript cần cài lại
bằng `npm ci` sau khi đổi lockfile; không dùng sudo npm.
