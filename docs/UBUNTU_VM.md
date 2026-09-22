# Ubuntu VM cho buoi demo Linux

## 1. May ao tren Mac Apple Silicon

Dung UTM da cai tren Mac. Neu da co VM, khoi dong va chay
`cat /etc/os-release` va `uname -m` de xac nhan Ubuntu 24.04 / aarch64.
Khong cai lai hoac ghi de dia cua VM cu.

Neu chua co Ubuntu: tai Ubuntu Server 24.04 LTS ARM64 tu
https://ubuntu.com/download/server/arm, trong UTM chon Create > Virtualize >
Linux va ISO ARM64. De xuat 4 CPU, RAM 4 GB cho dashboard (8 GB khi chay
nhieu service), disk 40 GB va Shared Network. Tao user thuong, bat OpenSSH
Server trong installer. Hoan thanh cai dat, thao ISO va boot tu disk.

## 2. Chuyen source vao Ubuntu

Co the clone private repository sau khi thiet lap GitHub authentication.
Khong nhung token vao URL hoac script. Neu chua co GitHub authentication
tren VM, dung bundle tu Mac, chi chua noi dung da commit:

```bash
# Mac, trong repository
git bundle create /tmp/fraud-linux.bundle main
scp /tmp/fraud-linux.bundle USER@VM_IP:~/fraud-linux.bundle
```

Thay USER va VM_IP bang user/IP that. Trong terminal Ubuntu, lay IP bang
`hostname -I`. Neu SSH chua duoc cai, chay tren console Ubuntu:

```bash
sudo apt-get update
sudo apt-get install -y openssh-server git
sudo systemctl enable --now ssh
```

Clone vao thu muc moi, khong ghi de checkout dang co:

```bash
mkdir -p ~/projects
cd ~/projects
git clone ~/fraud-linux.bundle fraud-detection-realtime
cd fraud-detection-realtime
git remote set-url origin https://github.com/nguyenvanhaone-boop/fraud-detection-realtime.git
```

Bundle khong chua file chua commit. Khi dung script moi chua commit,
copy rieng script da review bang scp vao `scripts/` cua checkout tren VM.

## 3. Cai cong cu va chay dashboard

Trong Ubuntu, tai thu muc repository:

```bash
sudo bash scripts/ubuntu-bootstrap.sh
sudo bash scripts/linux-check.sh deploy
sudo bash scripts/web-service.sh up
sudo bash scripts/web-service.sh smoke
sudo bash scripts/web-service.sh ps
sudo bash scripts/web-service.sh logs
```

Bootstrap dung goi Ubuntu Noble `docker.io` va `docker-compose-v2`;
khong tron voi Docker CE. Neu da co Docker + Compose, script giu nguyen
ban cai hien tai. Script bat Docker/SSH, khong doi firewall, khong them
user vao nhom docker va khong sua quyen socket. Neu firewall da bat,
kiem tra `sudo ufw status` va cho phep SSH trong pham vi mang demo.
Khong can Node/Python tren host cho dashboard container.

Tu Mac, mo SSH tunnel (giu terminal nay chay):

```bash
ssh -N -L 3100:127.0.0.1:3000 USER@VM_IP
```

Mo http://localhost:3100 tren Mac. Giao dien hien tai la du lieu demo.

## 4. Minh chung dau tien

Ghi lai OS/architecture, `docker version`, `docker compose version`,
container healthy, ket qua smoke va log. Restart service, doi healthy roi
smoke lai. Xem [LINUX.md](LINUX.md) cho checklist day du.

Chi danh dau Ubuntu deployment hoan thanh khi container thuc su chay tren
VM; build thanh cong tren Mac chua thay the buoc nay.
