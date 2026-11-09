# Nhờ Báu: kiểm tra FraudShield v1.0.0 trên Windows (WSL2 Ubuntu)

Mục tiêu: chứng minh bản `v1.0.0` chạy được trên một máy **khác máy của Hảo**
(FINAL-04) và chạy tải liên tục khoảng 1 giờ không lỗi (QA-02 soak).
Không cần cài máy ảo riêng: dùng WSL2 Ubuntu 24.04 có sẵn trong Windows.
Tổng thời gian khoảng 2 giờ, phần lớn là chờ máy chạy.

Gói release **không nằm trong Git** (chứa model, DEC-017). Hảo gửi riêng file
`fraudshield-v1.0.0-handoff.tar.gz` (7.9 MB), tạo từ tag `v1.0.0`; tải về Downloads
của Windows. Phạm vi: kết quả WSL dùng cho FINAL-04 và QA-02, chưa thay cho OPS-04
(Ubuntu thật mới cài). Bối cảnh: [RELEASE_HANDOFF.md](RELEASE_HANDOFF.md), [SETUP.md](SETUP.md).

## 0. Cài một lần trên Windows

1. PowerShell **Run as administrator**:
   ```powershell
   wsl --install -d Ubuntu-24.04
   ```
   Khởi động lại nếu Windows yêu cầu, mở app **Ubuntu 24.04**, tạo user/mật khẩu Linux.
   Nếu đã có WSL, kiểm tra bằng `wsl -l -v`: cần `Ubuntu-24.04`, VERSION `2`.
2. Cài [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/),
   mở **Settings → Resources → WSL integration**, bật cho `Ubuntu-24.04`.
   Settings → Resources: cho Docker ít nhất 4 GB RAM.
3. Trong lúc soak (bước 4), tắt Sleep: **Settings → System → Power → Sleep: Never**,
   cắm sạc nếu là laptop. Docker Desktop phải luôn mở.

> Không chạy `scripts/ubuntu-bootstrap.sh` và không `apt install docker.io` trong WSL:
> sẽ xung đột với Docker Desktop.

## 1. Đưa file vào WSL, kiểm tra và giải nén

Mở terminal **Ubuntu 24.04** (mọi lệnh từ đây trở đi chạy trong terminal này).
Thay `TEN_WINDOWS` bằng tên user Windows, đường dẫn tới chỗ đã tải file:

```bash
cp /mnt/c/Users/TEN_WINDOWS/Downloads/fraudshield-v1.0.0-handoff.tar.gz ~
cd ~
sha256sum fraudshield-v1.0.0-handoff.tar.gz
# Phải ra: 61c84f66d169efb277584870abb8b4167ca07fc0967d753e29d3b4ad71297bd9
tar -xzf fraudshield-v1.0.0-handoff.tar.gz
cd final-handoff-v1.0.0
sha256sum -c SHA256SUMS            # 3 dòng đều phải OK

mkdir ~/fraudshield-v1.0.0
tar -xzf source.tar.gz -C ~/fraudshield-v1.0.0
tar -xzf model.tar.gz  -C ~/fraudshield-v1.0.0
cd ~/fraudshield-v1.0.0
ls -l ml/artifacts/                # phải có lightgbm_v1.json và lightgbm_v1.txt
```

Giữ project trong `~` của WSL, **không** chạy từ `/mnt/c/...` (rất chậm, lỗi quyền file).

## 2. Kiểm tra máy

```bash
sudo apt-get update && sudo apt-get install -y git curl ca-certificates openssl
docker version && docker compose version   # nếu lỗi: mở Docker Desktop, kiểm tra WSL integration
bash scripts/linux-check.sh deploy         # cuối phải là "Failed checks: 0"

mkdir -p ~/ketqua-v1.0.0
{ uname -a; cat /etc/os-release; nproc; free -h; df -h ~; docker version; docker compose version; } \
  > ~/ketqua-v1.0.0/may.txt 2>&1
```

Nếu `docker` báo `permission denied`, thêm `sudo` trước các lệnh `bash scripts/...` bên dưới.

## 3. Release check (FINAL-04), khoảng 10 phút

Script tự build API + web, chạy 60 giao dịch kiểm tra, tải 120 giây, restart API
rồi tự dọn. Không đụng vào stack demo.

```bash
cd ~/fraudshield-v1.0.0
bash scripts/release-check.sh 2>&1 | tee ~/ketqua-v1.0.0/release-check.log
```

Đạt khi dòng cuối có: `Fresh source build, web smoke, sustained load and restart persistence: PASS`.
Sau đó copy thư mục báo cáo:

```bash
cp -r outputs/fraud-release-* ~/ketqua-v1.0.0/
```

Nếu lỗi: **dừng lại**, gửi ngay `release-check.log` và thư mục `outputs/fraud-release-*`
(trong đó có `services.log`) cho Hảo. Không sửa code.

## 4. Soak test 1 giờ (QA-02)

Bật stack demo, tạo tài khoản, rồi phát 4 × 1000 giao dịch, 1 giao dịch/giây (khoảng 67 phút).

```bash
cd ~/fraudshield-v1.0.0
bash scripts/demo-service.sh init
bash scripts/demo-service.sh up
curl -fsS http://127.0.0.1:8000/health/ready    # phải có "ready" và paysim-lightgbm-v1
bash scripts/api-service.sh create-user soak_analyst analyst   # tự đặt mật khẩu
```

Tạo file đăng nhập cho simulator (thay `MAT_KHAU` bằng mật khẩu vừa đặt):

```bash
printf 'ANALYST_USERNAME=soak_analyst\nANALYST_PASSWORD=MAT_KHAU\n' > ~/soak.cred
chmod 600 ~/soak.cred
```

Ghi tài nguyên container mỗi 30 giây ở nền, rồi chạy soak:

```bash
( while true; do docker stats --no-stream --format '{{json .}}'; sleep 30; done ) \
  > ~/ketqua-v1.0.0/soak-resources.jsonl &
STATS_PID=$!

date -Is > ~/ketqua-v1.0.0/soak-start.txt
for i in 1 2 3 4; do
  python3 -m simulator.run --credentials-file ~/soak.cred \
    --run-id soak-v100-$i --seed $i --count 1000 --interval 1 \
    > ~/ketqua-v1.0.0/soak-$i.jsonl 2> ~/ketqua-v1.0.0/soak-$i.err
  echo "run $i exit=$?" | tee -a ~/ketqua-v1.0.0/soak-summary.txt
done
date -Is > ~/ketqua-v1.0.0/soak-end.txt
kill $STATS_PID

tail -n 1 ~/ketqua-v1.0.0/soak-*.jsonl
curl -fsS http://127.0.0.1:8000/health/ready > ~/ketqua-v1.0.0/soak-ready.json
```

Đạt khi cả 4 lần `exit=0`, và dòng cuối mỗi file `soak-*.jsonl` có
`"status": "complete"` với `"created": 1000`.
Không đóng terminal Ubuntu trong lúc chạy.

## 5. (Nếu được) Restart Docker vẫn giữ dữ liệu

Trên WSL không cần reboot máy. Thay vào đó:

1. Chạy `bash scripts/demo-service.sh ps > ~/ketqua-v1.0.0/truoc-restart.txt`.
2. Thoát Docker Desktop (chuột phải icon cá voi → **Quit**), mở lại, chờ báo running.
3. Chạy:
   ```bash
   cd ~/fraudshield-v1.0.0
   bash scripts/demo-service.sh up
   curl -fsS http://127.0.0.1:8000/health/ready > ~/ketqua-v1.0.0/sau-restart-ready.json
   bash scripts/demo-service.sh ps > ~/ketqua-v1.0.0/sau-restart.txt
   ```

## 6. Gửi lại cho Hảo

```bash
rm -f ~/soak.cred
cd ~ && tar -czf ketqua-v1.0.0-$(hostname).tar.gz ketqua-v1.0.0
cp ketqua-v1.0.0-*.tar.gz /mnt/c/Users/TEN_WINDOWS/Downloads/
```

Gửi file `ketqua-v1.0.0-<tên máy>.tar.gz` (trong thư mục Downloads của Windows) cho Hảo.
Kèm một dòng: CPU/RAM của máy, phiên bản Windows, và có bước nào lỗi hoặc bỏ qua không.

Dọn sau khi xong (không bắt buộc): `bash scripts/web-service.sh down`
và `bash scripts/api-service.sh down`.

Lưu ý: dữ liệu trong hệ thống là giao dịch mô phỏng, `BLOCK_SIMULATED` không chặn tiền thật.
Không gửi file `infra/.env.*` hay mật khẩu cho ai.
