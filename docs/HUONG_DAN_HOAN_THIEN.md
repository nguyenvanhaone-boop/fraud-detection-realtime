# Hướng dẫn hoàn thiện đồ án trước buổi bảo vệ

Cập nhật 2026-11-26, theo `main` `f3a4ef2` (đã merge PR #1–#16). Theo `docs/TASKS.md`
hiện có 25/41 task DONE. Phần lớn task DOING đã có code chạy, chỉ còn **nghiệm thu
trên VM thật** hoặc **owner review**. File này giao việc cụ thể cho từng người.

## Tổng quan: ai làm gì, theo thứ tự

| # | Việc | Người làm | Phụ thuộc | Kết quả nộp |
|---|---|---|---|---|
| L1 | Nghiệm thu systemd/Nginx/ufw trên VM (OPS-05) | Hoanglv253 | — | `docs/reports/<ngày>-host-service-check.md` + ảnh |
| L2 | Chạy MLflow + Prometheus/Grafana trên VM (MLOPS-02/03) | Hoanglv253 | L1 | Bổ sung vào cùng báo cáo + ảnh Grafana |
| L3 | Review và đóng OPS-01, OPS-03 | Hoanglv253 | L1 | Dòng TASKS chuyển DONE |
| L4 | Sửa và mở PR nhánh graph | Hoanglv253 | sau L1–L3 | PR từ `feat/graph-network-analysis` |
| B1 | Review DEC-023 (MLflow) và chụp ảnh MLflow | BauThai04 | — | Comment review + 2 ảnh |
| B2 | Review RT-01 và đóng SETUP-05 | BauThai04 | — | Dòng TASKS cập nhật |
| B3 | Tập nói slide 3, 5, 6, 12 + câu hỏi AI | BauThai04 | — | Ghi âm/tập dượt với nhóm |
| H1 | Review DEC-024 (`/metrics` trong API) | hiep-hiep186 | — | Comment review |
| H2 | Review và đóng RT-02, WEB-02, WEB-03 | hiep-hiep186 | — | Dòng TASKS chuyển DONE |
| H3 | Tập nói slide 7, 8 + phần analyst trong demo | hiep-hiep186 | — | Tập dượt với nhóm |
| P1–P7 | Việc của leader (mục cuối) | Hảo | các mục trên | DECISIONS, TASKS, tag `v1.1.0` |

Cách nộp chung cho mọi người:

1. `git checkout main && git pull`, tạo branch riêng, ví dụ
   `git checkout -b qa/ops-05-vm-acceptance`.
2. Sửa đúng phần mình: báo cáo trong `docs/reports/`, dòng task trong
   `docs/TASKS.md`, một mục bàn giao mới **ở đầu** `docs/HANDOFF.md`.
3. Push và mở PR vào `main`, ghi rõ đã chạy lệnh nào, kết quả ra sao, phần nào
   chưa chạy được và vì sao.
4. Review trên GitHub: nếu đạt, bấm **Approve**; nếu chưa, comment kèm dòng code và lý do.
   Không commit `.env`, mật khẩu hay file model.

---

## Hoanglv253 — Linux/MLOps/Graph

### L1. Nghiệm thu OPS-05 trên Ubuntu VM (quan trọng nhất)

Mục tiêu: chứng minh stack tự chạy khi boot dưới user `fraudshield`, đi qua Nginx
cổng 80 và chỉ mở cổng cần thiết. Runbook đầy đủ ở `docs/HOST_SERVICE.md`.

1. Chuẩn bị trên VM (Ubuntu 24.04):

   ```bash
   cd ~/fraud-detection-realtime && git checkout main && git pull
   ls ml/artifacts/lightgbm_v1.json ml/artifacts/lightgbm_v1.txt   # lấy từ gói release nếu thiếu
   bash scripts/demo-service.sh init     # chỉ lần đầu
   bash scripts/demo-service.sh up
   curl -fsS http://127.0.0.1:8000/health/ready
   systemctl status ssh.socket --no-pager   # xem SSH có chạy socket activation, ghi lại cổng
   hostname -I                               # IP VM, dùng cho --server-name
   ```

2. Xem trước rồi mới cài (thay `VM_IP` bằng IP thật; thêm `--ssh-port N` nếu SSH
   không ở cổng 22, nếu không ufw có thể chặn phiên SSH):

   ```bash
   sudo bash scripts/fraudshield-host.sh install --dry-run --server-name VM_IP
   sudo bash scripts/fraudshield-host.sh install --server-name VM_IP
   sudo bash /opt/fraudshield/scripts/fraudshield-host.sh verify
   ```

   Giữ một cửa sổ SSH thứ hai đang mở trong lúc cài, phòng trường hợp ufw chặn nhầm.

3. Chạy toàn bộ "Lệnh nghiệm thu" trong `docs/HOST_SERVICE.md` và lưu output:

   ```bash
   mkdir -p ~/ops05 && cd ~/ops05
   ( set -x; systemctl status fraudshield nginx --no-pager; systemctl is-enabled fraudshield nginx;
     sudo nginx -t; sudo ufw status verbose;
     sudo ss -lntp | grep -E ':(80|3000|8000|5050|9090|3300)\b';
     id fraudshield; getent passwd fraudshield;
     curl -fsS http://127.0.0.1/health/ready; echo; curl -i http://VM_IP/metrics | head -1;
     sudo bash /opt/fraudshield/scripts/fraudshield-host.sh verify ) > before-reboot.txt 2>&1
   ```

   Chạy thêm vòng 12 lần login sai trong runbook: sau khoảng 6 lần phải ra `429`.

4. Test reboot:

   ```bash
   sudo reboot
   # SSH lại vào VM, không chạy lệnh khởi động tay nào
   ( set -x; systemctl status fraudshield --no-pager; sudo docker ps --format '{{.Names}}\t{{.Status}}';
     sudo bash /opt/fraudshield/scripts/fraudshield-host.sh verify ) > ~/ops05/after-reboot.txt 2>&1
   ```

5. Kiểm tra từ Mac:
   - Mở `http://VM_IP/` và đăng nhập. Chip realtime phải ghi "WebSocket"; trong
     DevTools > Network > WS, request `/ws/events` phải trả 101.
   - Chạy `nc -vz VM_IP 8000` và `nc -vz VM_IP 3000`: cả hai phải bị chặn.
   - Chụp màn hình cho slide 11:
     1. `systemctl status fraudshield`
     2. `sudo ufw status verbose`
     3. dashboard mở qua `http://VM_IP/`

6. Nộp:
   - Báo cáo `docs/reports/<ngày>-host-service-check.md` gồm ngày, IP/phiên bản Ubuntu, commit, từng lệnh kèm kết quả đạt/không đạt, và đoạn trích output (xoá IP công cộng, mật khẩu nếu có).
   - Ảnh lưu vào `docs/reports/`.
   - Chuyển OPS-05 sang DONE trong TASKS (nếu tất cả đạt), thêm mục HANDOFF.

**Tiêu chí xong:** unit `active (exited)` và `enabled` sau reboot; chỉ cổng 80 và SSH mở ra
ngoài; `/metrics` trả 404; login sai lần thứ 7 trở đi ra 429; WebSocket qua Nginx trả 101;
dữ liệu cũ còn nguyên sau reboot.

Nếu lỗi: chạy `sudo bash scripts/fraudshield-host.sh uninstall` để trả VM về trạng
thái trước khi cài, chép nguyên lỗi vào PR và báo leader. Không sửa tay file trong `/etc`.

### L2. MLflow và Prometheus/Grafana trên VM

```bash
cd ~/fraud-detection-realtime
bash scripts/mlflow-service.sh init && bash scripts/mlflow-service.sh up
python3 -m venv .venv && .venv/bin/pip install -r ml/requirements.txt -r ml/requirements-mlflow.txt   # nếu chưa có
MLFLOW_TRACKING_URI=http://127.0.0.1:5050 .venv/bin/python ml/scripts/log_mlflow_runs.py
bash scripts/mlflow-service.sh smoke

bash scripts/monitoring-service.sh init && bash scripts/monitoring-service.sh up
bash scripts/monitoring-service.sh check
python3 -m simulator.run --username <analyst> --run-id vm-grafana-01 --count 200 --interval 0.2
```

Từ Mac:
1. Mở tunnel: `ssh -N -L 5050:127.0.0.1:5050 -L 3300:127.0.0.1:3300 -L 9090:127.0.0.1:9090 USER@VM_IP`.
2. Mở `http://127.0.0.1:3300` và đăng nhập Grafana bằng mật khẩu trong `infra/.env.monitoring`. Không chụp mật khẩu.
3. Chụp dashboard "FraudShield API - Monitoring (demo)" lúc simulator đang chạy, đây là ảnh cho slide 13.
4. Mở `http://127.0.0.1:9090/targets`: các target phải `up`.

Ghi kết quả vào cùng báo cáo L1. Nếu tất cả đạt, chuyển MLOPS-02 và MLOPS-03 sang DONE
(MLOPS-02 cần thêm BauThai04 approve DEC-023, MLOPS-03 cần hiep-hiep186 approve DEC-024).

### L3. Đóng OPS-01 và OPS-03

OPS-01 (VM, SSH, cổng) và OPS-03 (log, healthcheck, restart, rollback) đã đạt ngày
2026-10-07, chỉ còn chờ review. Sau L1, đọc lại `docs/UBUNTU_VM.md` và
`docs/LINUX.md`, chạy thử `bash scripts/demo-service.sh rollback` trên VM
(LightGBM → baseline → LightGBM, dữ liệu phải giữ nguyên). Đạt thì chuyển hai dòng sang DONE,
ghi ngày và commit.

### L4. Nhánh graph (`feat/graph-network-analysis`)

Nhánh này chưa có PR và tách từ `main` cũ. Trước khi mở PR:

1. Gộp `main` mới vào nhánh và chạy lại toàn bộ test: `bash scripts/api-test.sh`, `npm run lint`,
   `npm run typecheck`, `npm test`, `bash scripts/test-graph-analytics.sh`.
2. Tài khoản trong đồ thị được **tự sinh từ hash của `transaction_id`**, vì contract
   không có account ID; các vòng `C_RING_*` cũng là vòng tự cấy. Theo `AGENTS.md`, phải
   ghi rõ là **dữ liệu mô phỏng**: trên trang `/network`, trong API response và trong
   `docs/GRAPH_ANALYTICS.md`. Không trình bày là "phát hiện rửa tiền thật".
3. Nếu graph cộng điểm vào risk score hoặc đổi quyết định, đó là thay đổi
   scoring/threshold → phải ghi quyết định mới trong `docs/DECISIONS.md`. Nếu chỉ hiển thị
   thì ghi rõ "không ảnh hưởng điểm".
4. Sửa các lỗi tìm thấy khi review ngày 2026-11-26 (endpoint `/api/graph/*` đã được
   middleware chung bắt đăng nhập, `sync` cần quyền analyst — phần này đạt):
   - `detect_cycles` cache kết quả mà không theo `max_length`: gọi `max_length=3` trước
     rồi `5` vẫn trả kết quả cũ; `add_transaction` xoá cache nhưng không chạy lại
     `mark_cycles`, nên cờ `is_in_cycle` của giao dịch mới bị cũ.
   - DFS dùng chung `visited` cho mọi gốc và dừng theo độ sâu, nên có thể bỏ sót chu trình.
     Dùng thuật toán liệt kê chu trình đúng (ví dụ Johnson, hoặc DFS từ từng đỉnh có giới
     hạn độ dài) và thêm test chu trình chồng nhau.
   - Graph lưu trong RAM, đọc lại tối đa 500 giao dịch khi API khởi động; các request
     chạy song song trong threadpool đọc/ghi cùng dict mà không có lock → cần
     `threading.Lock` quanh thao tác ghi và đọc.
   - Trang `/network` hiện "+N pts" (`graph_risk_boost`) nhưng điểm này không được cộng
     vào risk score thật: ghi rõ "chỉ tham khảo, không đổi quyết định" hoặc bỏ.
5. Dữ liệu: tài khoản sinh từ hash có dạng C→M (khách → merchant) nên tự nhiên không có
   chu trình nào; mọi chu trình tìm được đều là 4 vòng `C_RING_0..3` tự cấy (chạy thử
   2.000 giao dịch giả lập: đúng 4 chu trình, đều là vòng cấy). Phải ghi trên UI và trong
   tài liệu là "đồ thị mô phỏng, vòng cấy sẵn để minh hoạ thuật toán". Để có kết quả có
   ý nghĩa cho môn Thuật toán/AI, chạy thêm phân tích offline trên cột `nameOrig`/`nameDest`
   của PaySim (dữ liệu công khai), không cần đổi contract.
6. Đây là phần mở rộng (P1), nên chỉ merge sau khi L1–L2 xong để không làm vỡ phần chính.

---

## BauThai04 — AI/Data

### B1. Review MLflow (DEC-023) và chụp ảnh cho slide 12

Có thể chạy ngay trên WSL như lần nghiệm thu trước (`docs/HUONG_DAN_KIEM_TRA_WSL.md`):

```bash
git checkout main && git pull
bash scripts/mlflow-service.sh init && bash scripts/mlflow-service.sh up
.venv/bin/pip install -r ml/requirements-mlflow.txt
MLFLOW_TRACKING_URI=http://127.0.0.1:5050 .venv/bin/python ml/scripts/log_mlflow_runs.py
bash scripts/mlflow-service.sh smoke
.venv/bin/python -m pytest ml/tests -q        # phải 134 passed
```

Mở `http://127.0.0.1:5050` và kiểm tra:
1. Experiment `fraudshield-paysim` có run LR và LightGBM.
2. Metric `test_average_precision_pr_auc` ≈ 0.2385 (LightGBM) và 0.1105 (LR), không có accuracy.
3. Model `lightgbm_v1` có tag `model_sha256` bắt đầu bằng `E0B19BF1`.

Chụp 2 ảnh: màn hình so sánh hai run, và trang version của `lightgbm_v1`.

Đọc DEC-023 trong `docs/DECISIONS.md`, `ml/src/fraud_ml/tracking.py` và
`ml/scripts/log_mlflow_runs.py`. Nếu đồng ý, comment "BauThai04 approve DEC-023" trong PR
của bạn (kèm 2 ảnh trong `docs/reports/`); nếu không, ghi rõ điểm cần sửa.

### B2. Review RT-01 và đóng SETUP-05

- RT-01: chấm điểm đồng bộ baseline/LightGBM trong API (DEC-004). Kiểm tra
  `backend/app/scoring.py` dùng đúng artifact và preprocessor của `ml/`, rồi ghi nhận xét
  vào PR. Redis worker (RT-03) sẽ được leader ghi là hướng phát triển.
- SETUP-05 ("chạy project và xác nhận môi trường"): lần chạy WSL ngày 2026-11-09
  (`docs/reports/2026-11-09-wsl-check.md`) đã đáp ứng. Chuyển SETUP-05 sang DONE và dẫn
  báo cáo đó.

### B3. Tập nói

Phần của bạn trong `docs/presentation/SCRIPT_EN.md`: slide 3 (Data), 5 (split theo thời
gian), 6 (model và metric), 12 (MLflow), bước 3:15–3:30 trong demo. Câu hỏi AI cần
thuộc: câu 1–9, 18 và 20 trong `docs/presentation/QA_EN.md`. Luôn nói PR-AUC/precision/recall,
không nói accuracy.

---

## hiep-hiep186 — Backend/Realtime

### H1. Review `/metrics` trong API (DEC-024)

Đọc DEC-024, phần diff của PR #14 trong `backend/app/` (middleware `access_guard`,
`backend/app/monitoring.py`) và `backend/tests/test_monitoring.py`. Kiểm tra:

```bash
git checkout main && git pull
bash scripts/api-test.sh                       # phải 114 passed + 48 subtests
bash scripts/demo-service.sh up
curl -s http://127.0.0.1:8000/metrics | grep fraud_api_ | head
```

Xác nhận:
1. Request bị từ chối (401/403) vẫn được đếm.
2. Logic xác thực/CSRF không đổi.
3. `/metrics` không chứa transaction ID hay username.

Đạt thì comment "hiep-hiep186 approve DEC-024".

### H2. Đóng RT-02, WEB-02, WEB-03 (và cùng Hảo đóng WEB-01)

Chạy demo và đi đúng luồng trong `docs/DEFENSE_WALKTHROUGH.md`:

| Task | Kiểm tra |
|---|---|
| RT-02 WebSocket | Dashboard nhận giao dịch mới không cần reload; `bash scripts/api-service.sh restart` → dashboard báo "đang nối lại" rồi tự nối lại, số giao dịch không đổi |
| WEB-02 Bảng giao dịch | Lọc theo ID và loại; trên mobile (DevTools 390px) hiện dạng thẻ |
| WEB-03 Cảnh báo | Mở cảnh báo → TreeSHAP → Nhận xử lý → Kết luận → audit có version mới; reload vẫn còn |
| WEB-01 KPI | 4 KPI và donut khớp số liệu API `/api/metrics` |

Ghi kết quả từng dòng vào PR, chuyển task đạt sang DONE.

### H3. Tập nói

Slide 7 (realtime và WebSocket), 8 (analyst workflow), demo 1:15–2:45 (Alert queue →
điều tra → claim → resolve → audit). Câu hỏi cần thuộc: câu 9, 11–14 trong `docs/presentation/QA_EN.md`
(TreeSHAP, idempotency, realtime, WebSocket, optimistic locking).

---

## Hảo — Leader

| # | Việc | Cách làm |
|---|---|---|
| P1 | SETUP-01 | Điền họ tên, GitHub và môn phụ trách còn trống trong `docs/TEAM.md` (2 nhóm: nhóm đồ án và nhóm Linux). Không gỡ collaborator: repo dùng chung cho nhiều môn. `hiep-hiep186` chưa có commit nào: nhờ bạn push PR H1/H2, vậy là đủ để đóng SETUP-01 |
| P2 | Duyệt DEC-023/024/025 | Sau B1, H1, L1: đổi trạng thái DEC-023/024/025 từ Proposed sang Accepted, ghi người review |
| P3 | Đóng MLOPS-02/03, OPS-05 | Sau khi PR của Long có báo cáo VM: kiểm tra báo cáo, merge |
| P4 | OPS-04, RT-03 | OPS-04 cần một máy Ubuntu sạch ngoài VM hiện tại (WSL không tính, xem HANDOFF 2026-11-09): nếu Long hoặc ai đó có máy/VM Ubuntu 24.04 mới, chạy `scripts/ubuntu-bootstrap.sh` + `release-check.sh` theo `docs/RELEASE_HANDOFF.md`; nếu không, ghi giới hạn này trong báo cáo và giữ DOING. RT-03: thêm quyết định "ngoài phạm vi, hướng phát triển" vào DECISIONS (DEC-004 giữ nguyên) |
| P5 | DOC-01, DOC-02 | Điền họ tên đầy đủ 3 thành viên vào slide 17 và `docs/TEAM.md`; chèn ảnh từ L1, L2, B1 vào slide; chuyển sang `.pptx` nếu cần |
| P6 | Tập dượt | Cả nhóm chạy đủ 15 phút theo `SCRIPT_EN.md`, bấm giờ; sửa phần lố giờ |
| P7 | Phát hành | Khi mọi task chính DONE: tag `v1.1.0`, tạo gói bàn giao mới bằng `scripts/create-release-handoff.py`, xoá các branch đã merge trên GitHub |
