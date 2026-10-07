# Simulator: phat giao dich mo phong

Chay tu thu muc goc repository, voi Python 3.12+. Khong can cai them thu vien.
Day la du lieu gia lap theo bon truong API, khong phai replay PaySim CSV va
khong dai dien cho phan phoi giao dich thuc te. Khong dung de danh gia chat luong AI.

## Replay PaySim CSV (SIM-01)

PaySim replay is bounded and streaming. It forwards only `transaction_id`,
`step`, `type` and a canonical two-decimal `amount`; labels, balances and
`isFlaggedFraud` stay local and are never sent to the API. Rows must be ordered
by non-decreasing `step`.

Preview without login or network:

```bash
python3 -m simulator.paysim_replay data/raw/PS_20174392719_1491204439457_log.csv \
  --dry-run --run-id paysim-demo --count 100
```

To send, use the same API URL and private credential-file convention as the
synthetic CLI. Reusing `--run-id`, `--start-row` and the same CSV gives stable
IDs for idempotent replay. The adapter validates the complete bounded batch
before prompting or sending; a short or invalid file fails closed.

## 1. Xem truoc, chua gui du lieu

```bash
python3 -m simulator.run --dry-run --run-id bai-hoc-01 --count 12
```

`--dry-run` chi in payload (noi dung request) thanh JSON, moi dong mot giao dich.
Khong dang nhap, khong truy cap mang, khong ghi database. So tien dung don vi
PaySim, khong gan nhan VND/USD. Khong gui isFraud, isFlaggedFraud, balance,
IP, thiet bi hay vi tri.

## 2. Gui vao API local

Khoi dong API va tao tai khoan analyst theo backend/README.md. Sau do:

```bash
python3 -m simulator.run --username your_analyst --run-id bai-hoc-01 --count 20 --interval 1
```

Chuong trinh hoi mat khau, khong hien ky tu khi nhap. Mo dashboard, dang nhap
va tim ID bat dau bang `sim-bai-hoc-01-`. Hai phien dang nhap doc lap; simulator
dang xuat phien cua chinh no khi ket thuc, khong dang xuat dashboard.

Tren may local hien tai, co the dung file tai khoan demo da duoc tao rieng:

```bash
python3 -m simulator.run --credentials-file infra/.env.demo-accounts --run-id bai-hoc-01 --count 20 --interval 1
```

File can quyen 600 va hai dong ANALYST_USERNAME=... / ANALYST_PASSWORD=...
(khong quote, khong `export`). Parser chi doc text, khong thuc thi shell.
Mat khau khong nam trong tham so dong lenh, log hoac Git. File nay khong duoc
dong goi trong Docker. Khuyen nghi nhap mat khau tuong tac tren may khac.

## 3. Doc ket qua va gui lai

- `created`: HTTP 201, vua tao ban ghi moi.
- `replayed`: HTTP 200, cung ID/cung noi dung da ton tai, tra lai ket qua cu.
- `summary`: tong ket so yeu cau, so tao moi, so da co va trang thai ket thuc.
- `model_score`: diem xep hang cua baseline, khong phai xac suat fraud.
- `decision: null`: chua ap dung quyet dinh chap nhan/chan.

Chay lai dung lenh, giu `run-id`, `seed`, `scenario`, `start-step` va phien ban
generator de gui lai an toan. Day la **idempotency**: gui lap khong tao trung.
Co the tang count de bo sung duoi chuoi; cac dong dau van giu nguyen.
Thay seed/scenario/step nhung giu ID cu co the gap HTTP 409 (xung dot du lieu).
Dung run-id moi khi muon tao mot luot moi; bo run-id se tu sinh ma ngau nhien.

## Tham so va thuat ngu

| Tham so | Y nghia |
|---|---|
| `--count 20` | So giao dich, tu 1 den 1000; khong chay vo han |
| `--interval 1` | Nghi 1 giay sau giao dich duoc xac nhan; 0.1-60 giay |
| `--seed 42` | So khoi tao de tao lai cung chuoi du lieu |
| `--run-id bai-hoc-01` | Ma luot chay, 1-40 ky tu chu/so/gach noi/gach duoi |
| `--start-step 1` | Gio gia lap bat dau; step tang sau moi 10 giao dich |
| `--scenario mixed` | Cu giao dich thu 10 la TRANSFER so tien lon; khong gan nhan gian lan |
| `--scenario routine` | Cac loai giao dich thong thuong; khong co nhan legitimate |
| `--timeout 10` | Cho toi da 10 giay cho thao tac HTTP; 1-60 giay |
| `--retries 3` | Them toi da 3 lan thu khi loi mang/HTTP 500,502,503,504; 0-5 |
| `--api-url ...` | Dia chi API, mac dinh http://127.0.0.1:8000 |

**Retry** la thu lai; **backoff** la cho tang dan 1, 2, 4 giay giua cac lan
thu de tranh gui don dap khi server loi. Thu lai luon giu nguyen ID/payload.
HTTP 401/403/409/422/429 dung ngay, khong tu dang nhap lap lai. Khi loi mang,
giao dich co the da luu nhung response chua ve: summary chi dem ket qua da
xac nhan; chay lai cung luot de doi chieu. Session het han sau 8 gio.

HTTP chi cho loopback (localhost/127.0.0.1/::1); may khac dung HTTPS hoac SSH
tunnel. Redirect (chuyen huong URL) bi tu choi de khong gui credential sai noi.
Cookies chi giu trong bo nho. Khong co ket noi truc tiep PostgreSQL tu simulator.

## Dung va phuc hoi

Nhan Ctrl-C de dung: exit code 130 va summary interrupted. Loi tra code 1,
tham so sai tra code 2, hoan tat tra code 0. Chuong trinh co gang dang xuat
ca khi loi; neu khong ket noi duoc, phien se tu het han trong 8 gio.
Giao dich da luu van con; khong tu xoa lich su. Khong can rollback schema
vi simulator khong sua API, database schema, model hoac threshold.

## Kiem thu

```bash
python3 -m unittest discover -s simulator/tests -v
bash scripts/api-test.sh
```

Lenh dau kiem thu generator, retry, pacing (khoang nghi), credentials, dry-run
va cookie/header bang HTTP server gia lap doc lap. Lenh sau chay ca API va
simulator trong Docker, co PostgreSQL test rieng: ingest, replay, conflict,
snapshot WebSocket va logout. CI API hien co tu dong chay cung bo nay.
WebSocket la ket noi giu mo de server day du lieu moi cho dashboard.
