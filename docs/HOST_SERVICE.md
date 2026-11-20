# Chạy stack như dịch vụ Linux: systemd, Nginx, ufw (OPS-05)

Áp dụng cho Ubuntu 24.04 VM sau khi demo Compose đã chạy được
(`scripts/ubuntu-bootstrap.sh`, `scripts/demo-service.sh init/up`). Quyết định
cổng và user ghi ở DEC-025. Đây là demo, không phải cấu hình ngân hàng production.

## Kết quả sau khi cài

| Thành phần | Giá trị |
|---|---|
| systemd unit | `/etc/systemd/system/fraudshield.service` (mẫu `infra/systemd/fraudshield.service`), `WantedBy=multi-user.target` |
| Thư mục ứng dụng | `/opt/fraudshield` (bản sao file đã commit + `ml/artifacts` + `infra/.env.*`) |
| User/group dịch vụ | `fraudshield` (system user, shell `nologin`, home `/var/lib/fraudshield`, thuộc group `docker`) |
| Nginx | `/etc/nginx/sites-available/fraudshield` (mẫu `infra/nginx/fraudshield.conf`), port 80 |
| Định tuyến | `/` và `/api/config` → web `127.0.0.1:3000`; `/api/`, `/health/`, `/ws/events` (WebSocket upgrade) → API `127.0.0.1:8000` |
| ufw | deny incoming; chỉ mở SSH (`limit`, mặc định 22/tcp) và 80/tcp |
| Không mở ra ngoài | 3000 (web), 8000 (API), 5050 (MLflow), 9090 (Prometheus), 3300 (Grafana), PostgreSQL (chỉ mạng Compose) |
| `/metrics` | Nginx trả 404 (metrics Prometheus của API không xác thực, DEC-024); API chỉ được proxy theo allowlist |
| Backup cấu hình hệ thống | `/var/backups/fraudshield/pre-install` và `/var/backups/fraudshield/<thời điểm>` (mode 700) |

Quyền file: code `root:fraudshield` 750/640 (dịch vụ chỉ đọc); `infra/` thuộc
`fraudshield` 750 để `fraudshield-config.sh` ghi backup; `infra/.env.api`,
`infra/.env.demo` là `fraudshield` 600; `ml/artifacts` 755/644 vì container API
(uid 10001) đọc qua bind mount read-only.

## Cài đặt

Chạy trên VM, trong checkout của user vận hành; cần có `ml/artifacts/lightgbm_v1.{json,txt}`.
Nếu checkout đã có `infra/.env.api`, script copy sang `/opt/fraudshield` để giữ
đúng mật khẩu của volume database `fraud-api_fraud-db`.

```bash
sudo bash scripts/fraudshield-host.sh install --dry-run --server-name 192.168.64.5   # xem trước, không ghi gì
sudo bash scripts/fraudshield-host.sh install --server-name 192.168.64.5
sudo bash /opt/fraudshield/scripts/fraudshield-host.sh verify
```

`--server-name` là IP/hostname mà trình duyệt dùng (mặc định IP đầu tiên của
`hostname -I`). Script đặt `PUBLIC_API_URL=http://<server-name>` và thêm origin đó
vào `WEB_ORIGINS` qua `fraudshield-config.sh` (có backup/change log, DEC-022).
Tùy chọn: `--allow-from 192.168.64.0/24` (chỉ mạng này được SSH/HTTP),
`--ssh-port N`, `--no-ufw`, `--app-dir DIR`. Chạy lại `install` là an toàn:
file giống nhau thì không ghi, rule ufw có rồi thì bỏ qua.

Mở `http://<server-name>/` từ Mac (UTM Shared Network). Sau khi cài, luồng SSH
tunnel 3100/8100 cũ không còn dùng cho bản ở `/opt` vì API URL đã trỏ về Nginx.
MLflow/Prometheus/Grafana vẫn xem qua tunnel, ví dụ
`ssh -N -L 5050:127.0.0.1:5050 -L 3300:127.0.0.1:3300 -L 9090:127.0.0.1:9090 USER@VM_IP`.

Đổi tham số sau khi cài (chạy dưới user dịch vụ rồi reload unit):

```bash
cd /opt/fraudshield
sudo -u fraudshield bash scripts/fraudshield-config.sh set DEMO_REVIEW_THRESHOLD=0.05
sudo systemctl reload fraudshield
```

## Lệnh nghiệm thu (lưu output làm minh chứng)

```bash
systemctl status fraudshield nginx --no-pager
systemctl is-enabled fraudshield nginx
sudo nginx -t
sudo ufw status verbose
sudo ss -lntp | grep -E ':(80|3000|8000|5050|9090|3300)\b'   # ngoài 80, chỉ 127.0.0.1
ls -ld /opt/fraudshield /opt/fraudshield/infra /opt/fraudshield/ml/artifacts
sudo ls -l /opt/fraudshield/infra/.env.api /opt/fraudshield/infra/.env.demo
id fraudshield; getent passwd fraudshield
curl -fsS http://127.0.0.1/health/ready; curl -fsS http://127.0.0.1/api/config
curl -i http://<server-name>/metrics        # phải là 404, không phải text Prometheus
sudo bash /opt/fraudshield/scripts/fraudshield-host.sh verify
```

Reboot test:

```bash
sudo reboot
# đăng nhập lại sau khi VM lên
systemctl status fraudshield --no-pager        # active (exited), không cần chạy lệnh tay
sudo docker ps --format '{{.Names}}\t{{.Status}}'   # api, postgres, web healthy
sudo bash /opt/fraudshield/scripts/fraudshield-host.sh verify
```

Kiểm tra từ Mac: dashboard đăng nhập được, trạng thái realtime "WebSocket"
(DevTools > Network > WS `/ws/events` trả 101), và `nc -vz VM_IP 8000` / `3000`
phải bị chặn hoặc từ chối.

## Rollback và gỡ

```bash
sudo bash scripts/fraudshield-host.sh history
sudo bash scripts/fraudshield-host.sh rollback [ID] [--dry-run]   # trả file hệ thống về một backup có thời điểm
sudo bash scripts/fraudshield-host.sh uninstall [--dry-run]        # dừng/disable unit, trả unit/Nginx/ufw về trạng thái trước cài
```

`uninstall` khôi phục site `default` của Nginx và trạng thái ufw cũ (tắt nếu trước
đó tắt). Script cố ý giữ `/opt/fraudshield`, user `fraudshield`, volume database
và gói nginx/ufw; xoá tay chỉ khi chắc chắn. Tham số trong `infra/.env.*` rollback
riêng bằng `fraudshield-config.sh rollback`.

## Giới hạn

- Group `docker` tương đương quyền root; chấp nhận cho demo (DEC-025). Rootless
  Docker nằm ngoài phạm vi.
- Chỉ HTTP; không có domain/chứng chỉ nên giữ `COOKIE_SECURE=false`.
- Sau Nginx, API thấy IP nguồn là gateway Docker, nên giới hạn đăng nhập theo IP
  dùng chung cho mọi client (giống khi dùng SSH tunnel).
- Đồng bộ code vào `/opt` chỉ ghi đè/thêm file, không xoá file đã bị xoá khỏi repo.
- Kiểm tra trong container: `bash scripts/test-fraudshield-host.sh` (dry-run, render,
  `nginx -t`, `systemd-analyze verify` khi chạy root). Chưa nghiệm thu trên VM thật.
