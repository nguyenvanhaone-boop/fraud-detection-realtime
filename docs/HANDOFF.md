# Team Handoff

## Bàn giao 2026-12-21 - Đóng task trước buổi bảo vệ

- DONE (leader Hảo chấp nhận, owner không ký riêng, giống cách đóng FINAL-01): SETUP-05,
  OPS-02, RT-01, RT-02, WEB-01, WEB-02, WEB-03, MLOPS-02, MLOPS-03. Căn cứ: nghiệm thu
  Ubuntu VM 2026-12-15 (mục dưới) và các mục bàn giao trước.
- DEC-022/023/024/025 chuyển Accepted. Thêm DEC-026: Redis Streams/worker (RT-03) ngoài
  phạm vi, RT-03 chuyển DROPPED.
- Còn mở: SETUP-01 (điền họ tên trong `docs/TEAM.md`), OPS-01/OPS-03 (owner Hoanglv253),
  OPS-04 (chưa có máy Ubuntu sạch ngoài VM), DOC-01/DOC-02, GRAPH-01 (PR #20).
- Chỉ sửa tài liệu; không chạy test.

## Bàn giao 2026-12-15 - Nghiệm thu OPS-05 trên Ubuntu VM thật (2 bug sửa)

- VM: Ubuntu 24.04.3 ARM64 (Parallels), Docker 29.1.3, Compose 2.40.3, 3.8 GiB RAM.
  `sudo bash scripts/fraudshield-host.sh install --server-name <IP VM>` cài vào
  `/opt/fraudshield`, Nginx :80, ufw (22 limit, 80 allow), `fraudshield.service` enabled.
- Bug 1 (`Dockerfile.api`): host install đặt mã nguồn 640 `root:fraudshield`, `COPY` giữ
  nguyên mode nên user `app` (uid 10001) không đọc được `/app/backend/app/__init__.py` →
  API unhealthy, install fail. Sửa: `RUN chmod -R a+rX` cho `/app/backend`, `/app/ml` (và
  `/app/backend/tests`, `/app/simulator` ở stage test) trước `USER app`. Chỉ bắt được trên VM:
  container test trước đó build từ checkout có mode 644.
- Bug 2 (`fraudshield-host.sh verify`): `Sec-WebSocket-Key` giải mã ra 17 byte, RFC 6455 bắt
  buộc 16 → API trả 400 cả khi gọi thẳng :8000, check WebSocket luôn FAIL dù Nginx đúng.
  Đổi sang nonce mẫu của RFC; thêm test hồi quy (`test-fraudshield-host.sh` 43/43). Trên VM
  với key đúng: `/ws/events` qua Nginx trả `101 Switching Protocols`.
- Kết quả `verify` trên VM trước khi sửa bug 2: 15/16 PASS (chỉ FAIL check WebSocket nói trên):
  unit enabled + active, nginx -t, `/`, `/api/config`, `/health/ready` qua Nginx, 3000/8000/
  5050/9090/3300 chỉ bind loopback, `/metrics` 404, XFF chỉ tin Docker gateway, ufw chỉ 22/80,
  user `fraudshield` nologin, `.env.api`/`.env.demo` 600, app dir root 750.
- Đã chạy thêm trên VM: MLflow (log baseline + LightGBM, registry `lightgbm_v1` v1),
  Prometheus (fraud-api/node/prometheus UP), Grafana, simulator 900 giao dịch `mixed`. Ảnh
  chụp màn hình để ngoài repo (`outputs/` bị gitignore).
- Sau khi sửa: `sudo bash scripts/fraudshield-host.sh verify` trên VM → 16/16 PASS,
  "All checks passed" (10:12).
- Reboot test đạt: boot 10:15, `fraudshield.service` active 10:16:13 không cần thao tác tay;
  API, web, Postgres, MLflow, Prometheus, Grafana đều healthy; qua Nginx `/` 200,
  `/health/ready` 200 (`paysim-lightgbm-v1`), `/metrics` 404, `/api/auth/me` 401.
- Lưu ý VM: `sudo reboot` bị từ chối khi còn phiên SSH khác đăng nhập (systemd gợi ý
  `systemctl reboot -i`). SSH từ Mac từng bị "Connection refused" vài phút: do `ufw limit 22/tcp`
  chặn IP sau 6 kết nối/30 giây khi script kiểm tra mở SSH liên tục (đúng thiết kế, ssh.socket vẫn
  enabled). Script kiểm tra nên gom lệnh vào một phiên hoặc dùng ControlMaster.
- Chưa làm: `verify` bằng root sau reboot (chỉ kiểm tra không-root ở trên), `rollback`/`uninstall`
  trên VM. Không đổi contract, schema hay threshold.

## Bàn giao 2026-11-26 - Sửa source_commit trong gói bàn giao

- `scripts/create-release-handoff.py` lấy commit bằng `rev-parse --verify <ref>^{commit}`
  nên `manifest.json` ghi commit thật khi `--ref` là annotated tag (trước đây ghi tag
  object `3fb539c` thay vì `d69734b` cho `v1.0.0`, xem mục 2026-11-09). Gói `v1.0.0` đã
  phát cho BauThai04 giữ nguyên; checksum file nguồn/model không đổi vì nội dung archive như cũ.
- Kiểm tra: tạo lại gói từ `v1.0.0` vào thư mục tạm → `Source commit: d69734b8…`, 283 file
  nguồn, 2 file model, không chứa `lightgbm_v1.*` trong source. Không có test tự động cho script này.
- `.gitignore` thêm `/.claude/worktrees/` (worktree của agent cục bộ).

## Bàn giao 2026-11-22 - Slide và kịch bản thuyết trình tiếng Anh (DOC-02)

- Branch `docs/doc-02-english-presentation`, đã merge `main` `c08e04c` (có MLOPS-01/02/03,
  OPS-05). Bản nháp trong `docs/presentation/`: `SLIDES_EN.md` 17 slide, `SCRIPT_EN.md`
  (chia người nói theo AGENTS.md, tổng 14:30, demo 5:00), `QA_EN.md` 21 câu.
- Slide 11 systemd/Nginx/ufw, 12 MLflow, 13 Prometheus/Grafana viết theo code đã merge
  (DEC-023/024/025). Câu chữ: MLflow/monitoring "đã chạy trên Docker host"; OPS-05
  "đã test trong container Ubuntu, chưa nghiệm thu trên VM thật". Không còn "in progress".
- Demo 5:00: 0:00–3:15 phần analyst như cũ; 3:15–3:45 MLflow (AI) + Grafana (OPS);
  3:45–5:00 `fraudshield-config.sh` đổi review threshold sang 0.05 rồi rollback. Bước
  chuẩn bị có lệnh `mlflow-service.sh` / `monitoring-service.sh`, tunnel 5050/3300.
- Đã đo (2026-11-22, `ml/artifacts/lightgbm_v1.*` SHA `E0B19BF1…AEEE9`, step 350):
  PAYMENT 100 = 0.000005, TRANSFER 100 = 0.028975, CASH_OUT 10.000.000 = 0.935456. Vì vậy
  TRANSFER 100 ở review 0.05 → `APPROVE` (ở 0.0011758743 → `REVIEW`), dùng cho bước tùy chọn.
  Block threshold 0.5 không có metric offline; slide nói rõ chỉ báo metric ở review threshold.
- Kiểm thử QA (phiên fraud-detection-realtime-86, MacBook arm64, Docker Desktop, HEAD
  `0f9b2d4` = DOC-02 + `main` `c08e04c`, 2026-11-22), slide 14 dẫn mục này:
  - `bash scripts/api-test.sh`: 114 passed, 1 warning, 48 subtests passed.
  - `.venv/bin/python -m pytest ml/tests -q`: 134 passed.
  - `.venv/bin/python -m unittest discover -s simulator/tests -q`: Ran 24 tests, OK.
  - `bash scripts/test-fraudshield-config.sh` 34/34; `bash scripts/test-fraudshield-host.sh` 42/42.
  - `npm run lint`, `npm run typecheck`: exit 0; `npm test` pass 1, fail 0; `git diff --check` sạch.
- `[TBD]` còn lại (cần người/VM): ảnh `systemctl status fraudshield` + `ufw status verbose`
  trên VM thật (sau nghiệm thu OPS-05); ảnh MLflow và Grafana chụp khi tập dượt; họ tên đầy
  đủ ba thành viên cho slide 17.
- Chỉ thay đổi tài liệu; không đổi code, contract, schema hay threshold. Chưa tập dượt demo
  tiếng Anh trên stack thật.
- Người tiếp theo: cả nhóm review; tập dượt đúng 15 phút; Hoanglv253 chụp ảnh VM khi chạy
  `docs/HOST_SERVICE.md`; leader chuyển sang `.pptx` nếu cần.

## Bàn giao 2026-11-20 - systemd, Nginx, ufw, user dịch vụ (OPS-05)

- Branch `feat/ops-05-systemd-nginx`. `scripts/fraudshield-host.sh`:
  `install` (idempotent, `--dry-run`), `verify`, `rollback [ID]`, `uninstall`,
  `history`, `render DIR`. Mẫu cấu hình: `infra/systemd/fraudshield.service`,
  `infra/nginx/fraudshield.conf`. Runbook và lệnh nghiệm thu: `docs/HOST_SERVICE.md`.
  Quyết định cổng/user: DEC-025. Compose chỉ thêm một dòng `FORWARDED_ALLOW_IPS`.
- Cài vào `/opt/fraudshield`, user `fraudshield` (nologin, group docker); unit
  oneshot chạy `docker compose up --no-build --wait` API rồi web khi boot. Nginx
  :80 một origin cho web + API + WebSocket. ufw chỉ mở SSH (limit) và 80/tcp;
  3000/8000/5050/9090/3300 giữ loopback; API chỉ proxy `/api/`, `/health/`,
  `/ws/events`, còn `/metrics` trả 404. Đặt `PUBLIC_API_URL`/`WEB_ORIGINS` bằng
  `fraudshield-config.sh` (DEC-022). Mọi file hệ thống được backup vào
  `/var/backups/fraudshield/` trước khi ghi; `uninstall` trả về trạng thái trước cài.
- Kiểm thử (macOS chỉ `bash -n`; còn lại trong container `ubuntu:24.04`):
  `scripts/test-fraudshield-host.sh` 42/42 đạt root (bỏ qua `systemd-analyze` khi
  không có docker) và 42/42 non-root (đã thêm vào CI job python), shellcheck 0.9.0
  không có warning ở dòng mới, `nginx -t` (nginx 1.24) và
  `systemd-analyze verify` (systemd 255) đạt với stub `docker.service`; nginx chạy
  thật trả 404 cho `/metrics`, `/metrics/x`. Chạy thật
  install x2 → uninstall trong container với `docker`/`systemctl` giả: backup,
  quyền file, rule ufw, idempotent và khôi phục site default/ufw inactive đều đúng.
- Chưa chạy: install thật trên Ubuntu VM (Docker build, systemd PID 1, reboot test,
  truy cập từ Mac, WebSocket qua Nginx). Hoanglv253 chạy theo `docs/HOST_SERVICE.md`,
  lưu output `verify` + reboot vào `docs/reports/` rồi chuyển OPS-05 sang DONE.
- Đã sửa: `.dockerignore` trước chỉ loại `.env*` ở gốc nên `infra/.env.*` (có mật
  khẩu DB) lọt vào layer build stage của web qua `COPY . .`. Nay dùng `**/.env*`.
  Kiểm tra với file giả `infra/.env.test` và `.env.test`: build stage không có file
  `.env*` nào ngoài node_modules, image runtime (tìm bằng root) cũng không có; đã xoá
  file giả và image thử.
- Đã sửa: khoá đăng nhập dùng chung sau Nginx (mọi client cùng IP gateway Docker).
  Nginx `limit_req` 5r/m burst 5 → 429 trên `/api/auth/login`, ghi đè
  `X-Forwarded-For $remote_addr`; API (uvicorn) chỉ tin header từ
  `FORWARDED_ALLOW_IPS`, mặc định `127.0.0.1` như cũ, `install` đặt bằng gateway lấy
  từ `docker network inspect` (khoá mới trong `fraudshield-config.sh`, chặn `*`).
  Kiểm tra trong container (Nginx thật + API + PostgreSQL): hai client 172.30.0.11/.12
  có bucket riêng (3 và 2 lần); header giả `X-Forwarded-For: 1.2.3.4` vẫn tính theo
  IP thật; gọi thẳng API với XFF giả không được tin; 10 lần liên tiếp → 6 lần 401
  rồi 4 lần 429, API chỉ nhận 6. `scripts/api-test.sh` 111 + 48 subtests đạt,
  `test-fraudshield-config.sh` 34/34. Còn lại: ai có quyền local/tunnel tới
  `127.0.0.1:8000` vẫn giả được XFF (bucket user 10/15 phút vẫn áp dụng).
- SSH trên Ubuntu 24.04 có thể dùng socket activation: kiểm tra
  `systemctl status ssh.socket`, cổng khác 22 thì truyền `--ssh-port`.

## Bàn giao 2026-11-20 - Monitoring Prometheus + Grafana (MLOPS-03)

- Branch `feat/mlops-03-monitoring`, DEC-024 Proposed (chờ Hoanglv253 +
  hiep-hiep186 review). MLOPS-03 để DOING.
- API thêm `GET /metrics` (Prometheus text, không cần đăng nhập, chỉ counter tổng
  hợp, label là route template). `/api/metrics` JSON giữ nguyên. Dependency mới
  `prometheus-client==0.25.0`. Middleware tách `access_guard` để request bị từ chối
  (401/403) cũng được đếm và ghi log; logic auth/CSRF không đổi.
- Metrics: `fraud_api_ingest_duration_seconds` (histogram, cùng phạm vi đo với p95
  `/api/metrics`), `fraud_api_transactions_scored_total{decision,scoring_mode}`,
  `fraud_api_transactions_replayed_total`, `fraud_api_http_requests_total`,
  `fraud_api_http_request_duration_seconds`, `fraud_api_model_info`,
  `fraud_api_ingest_window_p95_milliseconds`, process CPU/RSS. Counter tính theo
  process, reset khi restart API.
- Hạ tầng: `infra/compose.monitoring.yaml` (override cùng project fraud-api:
  Prometheus v3.5.0, Grafana 12.1.0, node-exporter v1.9.1; cổng 127.0.0.1:9090 và
  127.0.0.1:3300), config trong `infra/monitoring/`, dashboard `FraudShield API -
  Monitoring (demo)` provisioning bằng file (p95, throughput, tỷ lệ cảnh báo,
  CPU/RAM API + host). Không có mật khẩu Grafana mặc định:
  `monitoring-service.sh init` sinh `infra/.env.monitoring` (mode 600, Git ignore)
  với `GRAFANA_ADMIN_PASSWORD` ngẫu nhiên và cổng; Compose báo lỗi nếu thiếu.
  Mật khẩu lưu trong volume Grafana từ lần chạy đầu. Prometheus tắt lifecycle API;
  reload config bằng `monitoring-service.sh reload` (SIGHUP) hoặc restart service.
- Chạy: sau `bash scripts/demo-service.sh up` (hoặc `api-service.sh up`), chạy
  `bash scripts/monitoring-service.sh init`, `bash scripts/monitoring-service.sh up`, rồi `bash scripts/monitoring-service.sh check`.
  Truy cập qua SSH tunnel 9090/3300. Script dùng `--no-deps`, không recreate API.
- Kiểm thử: `bash scripts/api-test.sh` 114 passed + 48 subtests (3 test mới trong
  `backend/tests/test_monitoring.py`); promtool check config đạt; stack cô lập
  (`COMPOSE_PROJECT_NAME=fraud-mlops03`, cổng 8180/9190/3390, baseline + demo policy
  0.05/0.5) với ~3.400 giao dịch synthetic: targets fraud-api/node up,
  `monitoring-service.sh check` PASS, cả 19 truy vấn panel có dữ liệu (p95 ingest
  ~70 ms, ~19.6 tx/s, tỷ lệ cảnh báo ~39% do ngưỡng demo thấp), Grafana proxy datasource
  và dashboard provisioning đạt. Chỉ kiểm tra trên Docker Desktop Mac.
- QA độc lập (phiên fraud-detection-realtime-51, 2026-11-20) tại `a28fbd5`, demo LightGBM:
  acceptance 60/60 (20/20/20), `fraud_api_model_info{scoring_mode=lightgbm,decision_policy=demo}`,
  scored 20/20/20, guard 401/403 được đếm, `/metrics` không có ID, `POST /-/reload` 403,
  Grafana từ chối ẩn danh và mật khẩu cũ; dòng `/metrics` đã thêm vào ARCHITECTURE.md.
- Chưa làm: chạy trên Ubuntu VM; chưa thêm `compose.monitoring.yaml config` vào CI.
  Nginx OPS-05 trả 404 cho `/metrics`.

## Bàn giao 2026-11-20 - MLflow tracking + model registry (MLOPS-02)

- Branch `feat/mlops-02-mlflow` (rebase trên `main` `4b78b2d`), DEC-023. Chưa push/PR.
- `infra/compose.mlflow.yaml` là Compose project riêng `fraud-mlflow` (không sửa
  file compose API/demo): `mlflow-postgres` (PostgreSQL 16, volume `mlflow-db`,
  không dùng chung DB ứng dụng) + `mlflow` (image `infra/mlflow/Dockerfile` từ
  `ghcr.io/mlflow/mlflow:v3.15.2` + psycopg2, user 10001, volume
  `mlflow-artifacts`, `--serve-artifacts`, cổng `127.0.0.1:5050`, healthcheck).
- `scripts/mlflow-service.sh init|up|down|ps|logs|config|smoke|url`; `init` tạo
  `infra/.env.mlflow` mode 600 (Git ignore) với mật khẩu ngẫu nhiên.
- `ml/src/fraud_ml/tracking.py`: chỉ bật khi có `MLFLOW_TRACKING_URI`, import
  MLflow lười. `train_logistic_baseline.py`/`train_lightgbm.py` ghi run sau khi
  artifact local đã ghi xong; LightGBM đăng ký `lightgbm_v1` (tắt bằng
  `--mlflow-register-name ""`). `ml/scripts/log_mlflow_runs.py` ghi artifact đã
  khóa mà không train lại, kiểm SHA-256 file model trước khi đăng ký. Client:
  `ml/requirements-mlflow.txt` (`mlflow-skinny==3.15.2`), không thêm vào
  `ml/requirements.txt`. API, contract, threshold, feature không đổi.
- Tên run có hậu tố `-trained`/`-imported` theo tag `fraudshield.source` (các run
  cũ trên server Mac trước thay đổi này vẫn mang tên không hậu tố). MLflow không
  có xác thực: chỉ bind 127.0.0.1, xem qua SSH tunnel, không mở qua Nginx/ufw.
- Xác minh trên Mac (Docker 29.8.0): stack healthy, bảng MLflow nằm trong
  PostgreSQL; backfill tạo run LR + LightGBM và `lightgbm_v1` v1; train thật
  trên PaySim (output ra thư mục tạm, không ghi đè `ml/config`) tạo run LR
  (PR-AUC val/test 0,0640/0,1105) và LightGBM (0,3401/0,2385, best iteration 154)
  và `lightgbm_v1` v2. Cả hai version có tag `model_sha256` `E0B19BF1…AEEE9` trùng
  file API đang dùng; load `models:/lightgbm_v1/N` dự đoán khớp file gốc.
  `down`/`up` giữ nguyên registry và artifact.
- Kiểm thử: `pytest ml/tests` 132 passed (8 test mới, chạy không cần MLflow);
  `test-fraudshield-config.sh` 29/29; compose config hợp lệ.
- Chưa làm: chưa chạy trên Ubuntu VM/CI; LR train lại khác hệ số ~2e-3 do
  scikit-learn 1.9.1 so với 1.9.0 lúc tạo artifact (PR-AUC giống tới 4 chữ số),
  nên artifact commit giữ nguyên. API chưa đọc model từ registry (ngoài phạm vi).
- Người tiếp theo: BauThai04 + Hoanglv253 review DEC-023, chạy lại trên Ubuntu;
  DOC-02 có thể chụp MLflow UI `http://127.0.0.1:5050` cho slide.

## Bàn giao 2026-11-17 - Script cấu hình service (MLOPS-01)

- Review theo Topic 14 và đề môn: thêm nhóm task MLOPS-01..03, OPS-05, DOC-02,
  RT-03 vào TASKS. Thứ tự: script cấu hình → MLflow + Prometheus/Grafana →
  systemd/Nginx/ufw → slide tiếng Anh → Redis worker nếu còn thời gian.
- `scripts/fraudshield-config.sh` (DEC-022): đổi ngưỡng demo, cổng, bind address,
  URL và origins có kiểm tra, backup `infra/config-backups/`, change log, rollback.
  `POSTGRES_PASSWORD` không hiển thị, không đổi. Thư mục backup đã Git ignore.
- Kiểm thử: `scripts/test-fraudshield-config.sh` 29/29 đạt với bash 3.2 (macOS)
  và đã thêm vào CI job python (Ubuntu). Chạy thật trên stack: `set --apply
  DEMO_REVIEW_THRESHOLD=0.05` → container nhận 0.05, API ready; `rollback --apply`
  trả về 0.0011758743211919232. Không có shellcheck trên máy nên chưa lint.

## Bàn giao 2026-11-16 - Kết quả kiểm tra v1.0.0 của BauThai04 trên WSL2

- Báu chạy gói `v1.0.0` trên Windows/WSL2 Ubuntu 24.04.5 + Docker Desktop
  (Ryzen 5 5600H, RAM WSL 7.4 GiB) ngày 2026-11-09. Leader đối chiếu file kết quả.
- FINAL-04 DONE: checksum, linux-check 0 lỗi, `release-check.sh` PASS
  (4793 giao dịch 120 giây, 0 lỗi, p95 141.36 ms; restart giữ fingerprint).
- QA-02 DONE với giới hạn: soak 4 × 1000 giao dịch đều exit=0, 0 lỗi, RAM ổn
  định; máy ngủ ở lượt 3 nên tải liên tục khoảng 65 phút chia hai đoạn.
  Restart Docker Desktop giữ nguyên 4000 transactions.
- OPS-04 vẫn mở: WSL2 không phải Ubuntu cài mới.
- Báo cáo: `docs/reports/2026-11-09-wsl-check.md` và hai file JSON cùng ngày.
  Chỉ thêm tài liệu, không chạy lại test.

## Bàn giao 2026-11-09 - Giao BauThai04 kiểm tra v1.0.0 trên WSL2

- Tạo `outputs/final-handoff-v1.0.0/` từ tag `v1.0.0`, checksum đạt; đóng gói
  `fraudshield-v1.0.0-handoff.tar.gz` (SHA-256 `61c84f66…7bd9`), leader gửi riêng
  ngoài Git vì có model.
- Hướng dẫn `docs/HUONG_DAN_KIEM_TRA_WSL.md`: WSL2 Ubuntu 24.04 + Docker Desktop,
  `release-check.sh` (FINAL-04), soak 4 × 1000 giao dịch ở 1/giây (~67 phút, QA-02),
  restart Docker Desktop. Không dùng `ubuntu-bootstrap.sh` trong WSL.
- Kết quả WSL không đóng OPS-04 vì Windows/WSL2 là môi trường phát triển theo
  PROJECT_CONTEXT. Tham số simulator đã thử trên Mac; toàn bộ hướng dẫn chưa
  chạy thử trên Windows.
- Đã biết: `manifest.json` ghi `source_commit` là tag object `3fb539c`, commit
  thật là `d69734b`; script cần dùng `ref^{commit}`. Chưa sửa.

## Bàn giao 2026-11-04 - Chốt MVP và release v1.0.0

- FINAL-01: leader Hảo chấp nhận DEC-011 đến DEC-021 dựa trên
  `CONTRACT_REVIEW.md`, AI review 2026-10-24 và release check 2026-11-04.
  hiep-hiep186 và BauThai04 không ký riêng; leader quyết định miễn, ghi rõ trong
  DECISIONS/CONTRACT_REVIEW, không điền thay tên owner. Không đổi contract,
  migration, feature hay threshold.
- SETUP-04, API-01, API-02, DB-01 (chỉ còn chờ review) và QA-01 chuyển DONE.
  RT-01/RT-02 (chưa Redis worker), WEB-01/02/03 và OPS giữ nguyên trạng thái.
- Danh sách kiểm thử cuối (MacBook arm64, Docker 29.8.0, commit `63112f1`, code
  trùng `main` `e70e7c9`):
  - `bash scripts/api-test.sh`: 111 passed, 48 subtests passed.
  - `.venv/bin/python -m pytest ml/tests -q`: 124 passed.
  - `.venv/bin/python -m unittest discover -s simulator/tests -q`: 24 OK.
  - `npm run lint`, `npm run typecheck`, `npm test` (build + render): đạt.
  - `release-check.sh` từ gói `final-handoff-20261104` giải nén sạch: PASS.
- FINAL-06: tag annotated `v1.0.0` trên merge commit chốt MVP vào `main`.
- Còn mở: FINAL-04/OPS-04 cần chạy trên host Ubuntu khác hoặc mới cài.

## Bàn giao 2026-11-04 - Gói release ứng viên từ main sau PR #7

- PR #7 đã merge (`e70e7c9`). Tạo `outputs/final-handoff-20261104/` từ `main`;
  `SHA256SUMS` đạt, source 280 file không chứa model/credential/báo cáo, model
  mode 644 và hash khớp các lần nghiệm thu trước.
- Giải nén source + model vào thư mục mới ngoài repo và chạy
  `scripts/release-check.sh`: PASS. Acceptance 60/60, sustained 120 giây/8
  client 4720 created, 0 lỗi, p95 77.43 ms, restart giữ fingerprint. Báo cáo:
  `docs/reports/2026-11-04-release-check.md` kèm `2026-11-04-release-acceptance.json`
  và `2026-11-04-sustained.json`.
- Chạy trên MacBook/Docker Desktop, không phải Ubuntu; FINAL-04 vẫn DOING chờ
  người nhận chạy độc lập trên host Ubuntu khác. Không chạy lại suite pytest
  API/ML/simulator riêng; CI PR #7 (api, python, web) đã pass.
- Việc tiếp theo: FINAL-01 chờ leader/Backend/AI ký `CONTRACT_REVIEW.md`, sau
  đó mới FINAL-06 (tag release).

## Bàn giao 2026-11-04 - Gỡ model/báo cáo đã commit nhầm khỏi Git

- Commit `f2cd0c2` đã track `model-lightgbm-v1.zip`, bản trùng `ziSMTzi9`
  (cùng nội dung: `lightgbm_v1.json` + `lightgbm_v1.txt`),
  `BaoCaoThucTap_FraudShield*.docx/.pdf` (~18 MB) và `.dev-server.log`. Trái
  DEC-017 (model không commit) và tách source/model của release handoff.
- Đã `git rm --cached` các file trên (file local giữ nguyên) và thêm vào
  `.gitignore`. Model vẫn bàn giao qua `model.tar.gz` của release handoff hoặc
  `ml/artifacts/`. Lịch sử Git vẫn còn blob cũ; không rewrite history.
- `scripts/create-release-handoff.py` trước đây chỉ chặn model trong
  `ml/artifacts/`, nên zip ở thư mục gốc lọt vào `source.tar.gz`. Nay chặn thêm
  file `lightgbm_v1.*` ở mọi đường dẫn và mọi file zip (kể cả không đuôi) chứa chúng.
- Kiểm thử: chạy script với `--ref HEAD` (còn zip) bị từ chối đúng; chạy với
  tree đã dọn tạo gói thành công (280 source file, 2 model file); `py_compile` và
  `git diff --check` đạt. Gói `outputs/final-handoff-20261024` tạo trước
  `f2cd0c2` nên không chứa các file này. Không chạy lại suite API/ML/web vì
  không đổi runtime, contract, schema hay threshold.
- Báo cáo thực tập nếu cần lưu nên đặt trong `deliverables/` theo quyết định
  của leader; chưa di chuyển.
- Đồng bộ tài liệu: AGENTS.md trỏ kế hoạch đầy đủ về `PLAN.md` (khớp
  PROJECT_CONTEXT; `KE_HOACH_...` là bản lịch sử). PLAN.md bỏ câu cũ "Compose
  chỉ cho dashboard". TASKS ghi rõ ML-01–05 do Hảo thực hiện trước khi `ml/`
  giao cho BauThai04. Chỉ sửa tài liệu, không chạy test.

## Bàn giao 2026-10-26 - Nâng cấp UI/UX FinTech Enterprise & Quick Presets cho demo vấn đáp

- Nâng cấp giao diện Analyst Console theo hướng FinTech Enterprise (Stripe Radar / Linear / Sardine), giữ nguyên hoàn toàn API contract, schema, model và threshold:
  - [`PageHeader.tsx`](../app/components/ui/PageHeader.tsx) và [`globals.css`](../app/globals.css): thẻ `Stat` KPI có vạch màu ngữ nghĩa (`tone`) ở cạnh trên và icon badge; cải thiện phân cấp bề mặt sáng/tối.
  - [`Decision.tsx`](../app/components/ui/Decision.tsx): `DecisionBadge` có viền `ring-inset` sắc nét; `ScoreMeter` thêm thang chia vạch `0–25–50–75–100` và đánh dấu màu ngưỡng `Review` / `Block` trực quan, giữ nguyên logic `formatThreshold` không làm tròn ngưỡng nhỏ về 0.
  - [`ScoreExplanation.tsx`](../app/components/transactions/ScoreExplanation.tsx): hiển thị nhãn phương pháp giải thích (`TreeSHAP · LightGBM` / `Đóng góp tuyến tính · Baseline`), số thứ tự, mã kỹ thuật của feature và thanh tỷ lệ đóng góp dương vào log-odds.
  - [`LiveTransactions.tsx`](../app/components/transactions/LiveTransactions.tsx): thêm 3 nút **Kịch bản mẫu 1-click** trong `DemoSubmitForm` khớp với `docs/KICH_BAN_DEMO_VAN_DAP.md` (`PAYMENT 100`, `TRANSFER 100`, `CASH_OUT 10,000,000` tại `step 350`) và nút **Mở điều tra ngay** ngay sau khi gửi giao dịch thành công.
  - [`FeedbackPanel.tsx`](../app/components/alerts/FeedbackPanel.tsx): bổ sung các nút điền nhanh mẫu ghi chú điều tra, giữ nguyên khóa lạc quan `expected_version` và `request_id` idempotent.
  - [`alerts/page.tsx`](../app/alerts/page.tsx), [`alerts/[id]/page.tsx`](../app/alerts/%5Bid%5D/page.tsx), [`metrics/page.tsx`](../app/metrics/page.tsx): thêm dải 4 thẻ KPI đầu trang Hàng đợi cảnh báo, cải thiện nút sao chép ID giao dịch ở trang Điều tra và hiển thị thêm tỷ lệ `%` tổng mẫu trong từng ô Confusion Matrix.
- Kiểm thử đã chạy: `npm run typecheck`, `npm run lint`, `npm test` (`vinext build` + `tests/rendered-html.test.mjs` trên cả 7 route) và `git diff --check` đều đạt (`exit code 0`).
- Kiểm thử chưa chạy trong lượt này: không chạy lại suite Python ML/simulator hoặc Docker API container vì chỉ thay đổi giao diện frontend (`app/`), không chạm backend, model hay database.

## Bàn giao 2026-10-24 - Tiếp tục phần release handoff

- Thêm `scripts/create-release-handoff.py` để tạo source/model archive, manifest
  và checksum từ một Git ref. Source archive giải nén trực tiếp vào checkout,
  loại model artifact khỏi source và từ chối credential/generated directories.
- Tạo `outputs/final-handoff-20261024/` từ HEAD hiện tại; checksum, kiểm tra
  nội dung, giải nén vào checkout tạm và `scripts/release-check.sh` đạt. Gói
  chưa được coi là nghiệm thu độc lập trên host Ubuntu khác.
- Web: `npm run lint`, `npm run typecheck`, `npm test` đạt. Python `.venv`:
  `148 passed` cho ML + simulator. Python hệ thống 3.13 thiếu pytest.
- README và `docs/KICH_BAN_DEMO_VAN_DAP.md` được bổ sung để chạy nhanh buổi
  vấn đáp, với các bước khởi động, ba giao dịch minh họa, TreeSHAP, feedback,
  audit và metrics. Đã kiểm tra các lệnh health/compose trên stack đang chạy.

## Bàn giao 2026-10-24 - Đo tải tăng dần và rà soát phần AI

- QA-02: thêm `scripts/demo-capacity-check.py` và lệnh `demo-service.sh capacity-check`
  (tải vòng kín 1→32 client, 15 giây mỗi mức, tự dọn dữ liệu thử). Trên MacBook/Docker:
  0 lỗi ở mọi mức, trần ~130 giao dịch/giây tại 4 client (p95 40 ms); 32 client p95 346 ms.
  Thông lượng bão hoà do API xử lý đồng bộ một tiến trình. Báo cáo:
  `docs/reports/2026-10-24-capacity.md`. ML test: 124 passed.
- FINAL-01 (phần AI): `docs/reports/2026-10-24-ai-review.md` đối chiếu hash model, feature
  contract, temporal split, ngưỡng và ngữ nghĩa điểm; không thấy sai lệch. Dòng xác nhận của
  BauThai04 trong CONTRACT_REVIEW.md vẫn chờ người duyệt tự điền.
- UI: sửa nhãn ngưỡng nhỏ trên thước điểm, giật màn hình và lỡ click khi chuyển trang
  (nhánh `fix/ui-navigation-jank`).

## Bàn giao 2026-10-23 - Làm lại UI/UX dashboard theo mẫu analyst console

- Tham khảo Stripe Radar review queue (xếp theo rủi ro, Previous/Next + phím J/K,
  "Assign to me", risk insights), Sardine/Unit21 case management (gom bằng chứng một
  chỗ, timeline xử lý). Chỉ đổi giao diện; không đổi API contract, schema, threshold.
- Shell: bỏ thanh đăng nhập và banner gradient trùng lặp; header có breadcrumb, ô mở
  giao dịch theo ID (phím `/`), chip "Chế độ demo", menu tài khoản chứa Đăng xuất.
  Theme lưu localStorage được áp trước first paint (script trong layout).
- Tổng quan: KPI, "Cần xử lý trước" (cảnh báo xếp theo điểm), phân bố quyết định,
  bảng giao dịch mới nhất; bấm dòng mở sheet chi tiết bên phải.
- Hàng đợi cảnh báo: tab theo quyết định có đếm, bảng dày đặc, mặc định điểm cao trước.
- Trang điều tra: 2 cột; trái là điểm + thước đo có vạch ngưỡng policy, TreeSHAP,
  thông tin đã lưu, audit timeline; phải là panel xử lý dính (sticky). Prev/Next + J/K
  theo thứ tự hàng đợi.
- Màu bar điểm theo quyết định đã lưu, không tự đặt dải rủi ro mới.
- Kiểm tra: `tsc --noEmit`, ESLint `app`, `npm run build` (Mac, 2026-10-23) và render
  test 7 route đạt. Giao diện đã kiểm bằng render React với API giả lập, sáng/tối/mobile.
  Còn thiếu: walkthrough với API + PostgreSQL thật và review nhóm (UI-09).

## Bàn giao 2026-10-09 - Nghiệm thu FINAL và tài liệu bảo vệ

- FINAL-02/03 đạt trong phạm vi checkout/database độc lập trên Ubuntu VM hiện có:
  build web/API, 60 created/replayed, 6 route smoke, 120 giây/8 client tạo 4744
  giao dịch, 0 lỗi, 39.53/s, p95 91.46 ms. Restart giữ fingerprint 4804 transactions,
  1 feedback, 1 audit; stack tạm đã dọn. Xem reports/2026-10-09-release-check.md.
- API suite Ubuntu 111 tests + 48 subtests; web lint/typecheck/build/render,
  ML 124 và simulator 24 đạt trong lượt kiểm tra này. Runner mới được kiểm syntax,
  compile và chạy thực tế. Không thay contract/model/migration/threshold.
- FINAL-01 đã rà kỹ thuật và sửa ARCHITECTURE endpoint/schema cũ; vẫn DOING chờ
  leader/Backend/AI ký review trong CONTRACT_REVIEW.md. FINAL-05 DONE: kịch bản
  bảo vệ 6 phút, câu hỏi và minh chứng dự phòng trong DEFENSE_WALKTHROUGH.md.
- FINAL-04 có gói source/model candidate và checksum extract verify cục bộ,
  vẫn DOING chờ người nhận kiểm độc lập. FINAL-06 chưa tạo tag khi review P0 chưa
  chốt. Gói local: outputs/final-handoff-20261009, không commit artifacts.
- Lỗi kiểm thử lần đầu: model copy mode 600/root khiến API không đọc được;
  bản sao/gói model nay dùng 644 (không áp dụng cho credential). Runner giữ log
  lỗi trước cleanup. Sai lệch clock guest/Mac chưa được khắc phục; timestamp cũ
  giữ nguyên, số latency dùng monotonic clock. Không coi ảnh hưởng session expiry
  là đã kiểm chứng. Kiểm chứng trên máy Ubuntu mới cài vẫn thuộc OPS-04.

## Bàn giao 2026-10-08 - Backlog chốt dự án

- Sau khi UI-01 đến UI-08 hoàn tất, đã bổ sung nhóm `FINAL-01` đến `FINAL-06`
  vào `docs/TASKS.md` và task board Google Sheets. Các task bao phủ review
  contract/schema, acceptance Ubuntu sạch, capacity/failure, reproducible
  release handoff, kịch bản bảo vệ và tag release.
- Tất cả task FINAL đang giữ `TODO` vì chưa có bằng chứng độc lập tương ứng.
  `FINAL-06` chỉ được chốt sau khi các blocker P0 và review nhóm hoàn tất.
- Không thay đổi API, schema, model hoặc threshold trong lượt lập backlog này.

## Bàn giao 2026-10-08 - Hoàn tất demo walkthrough

- Chạy acceptance trên Ubuntu với run `acceptance-6b6d392f8453`: 60 giao dịch
  synthetic tạo mới, replay đủ 60, quyết định `20 APPROVE / 20 REVIEW /
  20 BLOCK_SIMULATED`; WebSocket reconnect snapshot 18.80 ms và server ingest
  p95 19.19 ms. Dữ liệu chỉ là mô phỏng, không phải nhãn gian lận thật.
- Browser walkthrough hoàn chỉnh trên giao dịch
  `acceptance-6b6d392f8453-058`: mở hàng đợi cảnh báo, xem risk score/TreeSHAP,
  nhận xử lý bằng `hao2`, lưu `INVESTIGATING` phiên bản 1, kết luận
  `LEGITIMATE` phiên bản 2, mở audit và reload xác nhận dữ liệu bền vững.
  Audit #6/#7 ghi actor xác thực và nội dung trước/sau.
- `UI-08` đã chuyển `DONE` trên task board. `docs/DEMO_RUNBOOK.md` là hướng dẫn
  chạy lại; các giới hạn policy demo, score chưa calibration và không chặn tiền
  thật vẫn được hiển thị trong giao diện.
- Đồng hồ guest Ubuntu đang lệch timezone/clock so với Mac nên thời gian giao dịch
  trong acceptance có thể khác giờ task board; không ảnh hưởng dữ liệu hoặc thứ tự
  workflow. Contract/schema review và sustained capacity vẫn là việc nhóm riêng.

## Bàn giao 2026-10-08 - Responsive QA và khôi phục SSH tunnel

- Sau khi VM resume, Docker bridge bị kẹt dù container vẫn báo healthy. Restart
  Docker và rebuild web đã khôi phục `/api/config` (`apiUrl=http://127.0.0.1:8100`)
  và API `/health/ready` (`paysim-lightgbm-v1`). Không dùng `down -v`, dữ liệu
  PostgreSQL được giữ nguyên.
- UI-07 hoàn tất: kiểm tra alert detail ở desktop `1280x900` và mobile
  `390x844`. Mobile không tràn ngang; nút menu được hạ xuống dưới thanh đăng nhập
  và header chừa khoảng cho menu, desktop giữ nguyên sidebar.
- Kiểm thử sau thay đổi: `npm run lint`, `npm run typecheck`, `npm test` và
  `git diff --check` đạt; container web Ubuntu build/healthy và browser reload
  hiển thị đầy đủ risk card, transaction card, next analyst action và TreeSHAP.
- UI-08 demo walkthrough vẫn TODO; contract/schema review và sustained capacity
  test của nhóm vẫn là các hạng mục riêng trong `docs/TASKS.md`.

## Bàn giao 2026-10-08 - UI-06 Alert investigation

- Task board Google Sheets đã được tạo tại bảng người dùng cung cấp, gồm UI-01 đến
  UI-08; UI-06 được cập nhật `DONE` sau khi deploy và kiểm tra visual. UI-07
  responsive/visual QA vẫn `TODO` vì mobile cần thêm một vòng tinh chỉnh.
- Trang `/alerts/[id]` nay có header điều tra, badge quyết định, ba thẻ risk score /
  giao dịch / hành động tiếp theo, thanh risk score và thanh đóng góp TreeSHAP.
  Feedback panel được nhấn mạnh bằng accent và nút nhận xử lý rõ hơn.
- Kiểm tra qua tunnel với `acceptance-e205af254180-055`: desktop render đủ header,
  risk card, transaction card và model explanation; mobile render không tràn ngang
  nhưng cần cải thiện thêm tỷ lệ không gian của shell/sidebar.
- Local lint, typecheck, build/render và test đạt. Web Ubuntu đã build healthy.

## Bàn giao 2026-10-08 - Sửa độ tương phản thay đổi UI

- Phản hồi visual cho thấy các thay đổi trước nằm thấp dưới viewport và khó phân
  biệt với giao diện cũ. Dashboard nay có banner command center, nền gradient,
  hero “Live risk command center” và CTA mở hàng đợi cảnh báo/pipeline ngay đầu
  trang; dữ liệu bên dưới vẫn giữ nguyên từ API.
- Đã build lại container web trên Ubuntu, reload browser và xác nhận trực quan ở
  viewport hẹp: banner/hero mới hiển thị, snapshot vẫn có 86 giao dịch và 41 cảnh
  báo. Local lint/typecheck/build/render/test đạt.

## Bàn giao 2026-10-08 - Hoàn thiện các trang vận hành còn lại

- `/alerts` chuyển từ bảng dài sang các thẻ cảnh báo có KPI tổng số, REVIEW,
  BLOCK_SIMULATED; thêm lọc theo ID và quyết định, mỗi thẻ mở trực tiếp chi tiết.
- `/metrics` thêm phần đọc nhanh PR-AUC, Precision và Recall bằng thanh trực quan,
  vẫn giữ confusion matrix, giới hạn đánh giá và cảnh báo score chưa calibration.
- `/audit` thêm bộ lọc theo transaction ID và thống kê số bản ghi, tài khoản xác
  thực, giao dịch; `/settings` hiển thị model runtime, trạng thái policy và p95
  ingest lấy từ API thay vì chỉ mô tả tĩnh.
- Đã kiểm tra trực tiếp qua tunnel khi đăng nhập `hao2`: 41 cảnh báo (20 REVIEW,
  21 BLOCK_SIMULATED), metrics `paysim-lightgbm-v1`, audit 4 bản ghi. Local lint,
  typecheck, build/render và test đều đạt; web Ubuntu đã build healthy lại.

## Bàn giao 2026-10-08 - Làm đầy Dashboard Tổng quan

- Dashboard Tổng quan nay hiển thị thêm phần “Bức tranh giao dịch” lấy trực tiếp
  từ snapshot API: donut phân bố quyết định, thanh phân bố loại giao dịch và ba
  cảnh báo mới nhất liên kết tới trang chi tiết. Các nhãn phân biệt rõ quyết định
  policy demo với tỷ lệ gian lận đã xác nhận; không chấm điểm lại dữ liệu cũ.
- Danh sách Tổng quan giới hạn sáu giao dịch gần nhất và có liên kết sang toàn
  bộ `/transactions`; trang giao dịch vẫn giữ đầy đủ cửa sổ 100 bản ghi. Form gửi
  giao dịch được thu gọn trên Tổng quan để ưu tiên thông tin vận hành.
- Ở màn hình hẹp, danh sách chuyển sang thẻ dễ đọc với ID, loại, số tiền, điểm,
  quyết định và thời gian; bảng desktop giữ nguyên. Thành phần dùng dữ liệu và
  CSS token hiện có, không đổi API contract, schema, model hoặc threshold.
- `npm run lint`, `npm run typecheck`, `npm test` và `git diff --check` đạt trước
  bàn giao. Image web đã build/healthy trên Ubuntu; API `/health/ready` vẫn
  `ready` với `paysim-lightgbm-v1`, cấu hình web trỏ đúng API cổng 8100.
- Browser tab cũ mất phiên sau thời gian chờ/tunnel restart; tab mới đã xác nhận
  tải được trang đăng nhập. Chưa ghi nhận nghiệm thu trực quan Dashboard sau
  đăng nhập trong lượt này; cần người dùng đăng nhập lại để xem dữ liệu hiện tại.

## Bàn giao 2026-10-08 - Runtime GitHub Actions

- Chuyển checkout v4 -> v5, setup-node v4 -> v6 và setup-python v5 -> v6
  trong workflow Linux validation. Đã đối chiếu `action.yml` của ba ref upstream:
  đều dùng `node24`, xử lý cảnh báo runtime Node.js 20 ở lượt CI trước.
- Giữ nguyên Node ứng dụng theo `.nvmrc`, Python 3.12, cache và các lệnh test.
  Không đổi runtime demo, API contract, schema hoặc model threshold.
- Kiểm tra diff và YAML trước push; CI remote chạy lại web, Python và API trên
  Ubuntu 24.04 để xác minh tương thích. Log kết quả nằm trong GitHub Actions
  của commit này; không cần chạy lại suite local cho thay đổi action runner.

## Bàn giao 2026-10-07 - Mở rộng CI cho đủ lớp MVP

- `.github/workflows/linux.yml` thêm job Python trên Ubuntu 24.04, cài từ
  `ml/requirements.txt`, chạy toàn bộ ML tests và simulator tests; thêm lint web.
  Simulator vốn đã được kiểm trong image test của job API; job Python kiểm thêm
  độc lập trên Python 3.12 để tách lỗi khỏi Docker/PostgreSQL.
- Kiểm thử local trước khi đổi workflow: ML **124 passed**, simulator **24/24**;
  YAML parse và `git diff --check` đạt. Không thêm dataset PaySim hay model
  artifact vào CI; các test dùng fixture nhỏ và contract đã có trong repo.

## Bàn giao 2026-10-07 - Tài liệu chốt mục tiêu và demo MVP

- Thêm `docs/PROJECT_REPORT.md` làm tài liệu trình bày ngắn: mục tiêu sản phẩm,
  luồng simulator -> API -> LightGBM -> policy demo -> PostgreSQL -> dashboard,
  quy trình analyst, bằng chứng nghiệm thu và giới hạn còn lại.
- `README.md` đã liên kết tới báo cáo này để người mới vào repo nắm hướng đi
  trước khi chạy hệ thống. Báo cáo và README đã đồng bộ sang Ubuntu.
- MVP vận hành end-to-end; các mục còn DOING trong `docs/TASKS.md` chủ yếu là
  review contract/schema của nhóm và capacity test sustained, không phải lỗi
  đang chặn demo hiện tại.
- Kiểm tra lượt chốt tài liệu: `git diff --check` đạt; API qua tunnel trả
  `status=ready`, model `paysim-lightgbm-v1`; web trả API URL cổng 8100.
  Web lint/typecheck/build/render chạy lại đều đạt. Không chạy lại suite API/ML/
  simulator vì lượt này chỉ sửa tài liệu; kết quả gần nhất nằm ngay bên dưới.
  Chưa nghiệm thu trên máy Ubuntu sạch khác VM.
- Tạo gói bàn giao cục bộ trong `outputs/handoff-20261007/`: source snapshot,
  model LightGBM, manifest và `SHA256SUMS`. Quy trình nhận gói nằm ở
  `docs/RELEASE_HANDOFF.md`; credential, dataset và database dump không nằm trong
  archive.

## Bàn giao 2026-10-07 - Chốt nghiệm thu MVP trên Ubuntu

- Web cuối đã build/healthy sau khi cập nhật nhãn runtime; `/settings` giải thích
  mục tiêu và pipeline end-to-end. Local web lint/typecheck/build/render đạt; API
  Docker **111 passed + 48 subtests**, ML **124 passed**, simulator **24/24**.
- Reboot acceptance đạt: boot ID đổi, SSH/tunnel nối lại; API, PostgreSQL và web
  tự khởi động healthy. Fingerprint trước/sau khớp: **86 transactions, 3 feedback,
  4 audit**. Dump trước reboot ở `/home/NguyenVanHao/fraud-before-reboot-20261007.dump`.
- `scripts/demo-isolated-check.sh` đạt trên Ubuntu với database tmpfs riêng:
  acceptance 60 created/60 replayed, 20 APPROVE/20 REVIEW/20 BLOCK_SIMULATED;
  đổi LightGBM -> baseline -> LightGBM giữ nguyên fingerprints và dọn container.
- MVP hiện có luồng simulator -> API/auth -> LightGBM -> policy demo -> PostgreSQL
  -> REST/WS dashboard -> alert/TreeSHAP -> feedback/audit. Redis worker, MLflow,
  calibration production và sustained capacity là phần mở rộng/giới hạn đã ghi rõ.

## Bàn giao 2026-10-07 - Nghiệm thu UI qua SSH tunnel

- Browser hoạt động lại; người dùng đăng nhập `hao2` (analyst). Đã kiểm tra UI
  ingest CASH_OUT 10000000 tại step 350, ID
  `demo-2ec19250-a118-4e53-b9ba-4fb408f6566d`: score 0.9354559344961768,
  BLOCK_SIMULATED, TreeSHAP hiển thị. Dashboard tăng 85 → 86 giao dịch và
  40 → 41 cảnh báo; lọc ID và trang Alerts tìm thấy giao dịch mới.
- UI nhận xử lý lưu v1 INVESTIGATING; kết luận thử nghiệm LEGITIMATE lưu v2
  RESOLVED, không đổi model score/decision. Audit chi tiết và trang tổng hiển thị
  hai bản ghi #3/#4 với actor xác thực hao2. Reload giữ nguyên kết quả.
  Giữ giao dịch synthetic và ghi chú nghiệm thu làm minh chứng, không xóa audit.
- Sửa banner DashboardShell còn ghi baseline/ML-03/chưa bật cảnh báo và đổi nhãn
  sidebar thành Cảnh báo giao dịch. Không đổi model/API/schema/threshold.
  Lint/typecheck/build/render đạt; image web build lại và healthy trên Ubuntu,
  browser xác nhận banner mới. Console Audit không ghi nhận error.
- Ảnh `docs/reports/2026-10-07-ui-audit.jpg` ghi lại UI ở viewport hẹp hiện tại.
  Đây là luồng happy path; chưa thay thế kiểm tra browser viewer/conflict/reconnect,
  clean-machine deployment, VM reboot hay sustained load.

## Bàn giao 2026-10-07 - Concurrent smoke và WS delivery có thể chạy lại

- Thêm `scripts/demo-load-check.py` và `demo-service.sh load-check`: 8 clients,
  80 giao dịch synthetic, replay nguyên JSON, race cùng ID mới (1 created/7 replayed),
  payload conflict 409 và ba mẫu POST → snapshot trên WS đang mở. Không thay API,
  schema, model hay threshold. Test thu hồi phiên, vô hiệu hóa user và chỉ dọn ID
  do chính lượt chạy tạo; giữ nguyên test row nếu analyst đã review/audit.
- Ubuntu run `loadcheck-b23349057a07fd5f` đạt: 80 created, 80 replayed, 84 ID
  duy nhất; ingest p95 115.23 ms, replay p95 63.83 ms, WS 2037.53–2046.76 ms.
  Đã dọn đủ 84 giao dịch test. Báo cáo/JSON tại `docs/reports/2026-10-07-*`.
  Đây là closed-loop smoke ngắn, không chứng minh sustained throughput; ba mẫu
  WS không đủ để báo p95. Server rolling p95 trộn traffic trước đó với traffic test.
- README backend và DEMO_RUNBOOK cập nhật alerts/policy/latency hiện có và lệnh
  chạy test. Kiểm tra Python compile, shell syntax, JSON và diff đạt.
- Browser tool báo `Codex auth token is unavailable`; chưa nghiệm thu UI tương tác
  trong lượt này. Reboot VM, clean-machine deployment, sustained load và team
  review contract/schema còn chờ; các mục bàn giao cũ dưới đây là lịch sử.

## Bàn giao 2026-10-07 - SSH tunnel và cấu hình web đã xác nhận

- SSH alias `ubuntu-vku` hiện kết nối trực tiếp tới Ubuntu VM; không còn phụ thuộc
  vào endpoint `apue`/NetBSD. Tunnel đang giữ hai cổng loopback: Mac `3100` →
  Ubuntu web `3000`, Mac `8100` → Ubuntu API `8000`.
- API qua tunnel trả `GET /health/ready` với `status=ready` và model
  `paysim-lightgbm-v1`. Web qua tunnel trả `GET /api/config` với
  `apiUrl=http://127.0.0.1:8100`; lỗi cấu hình `PUBLIC_API_URL=null` đã được sửa
  bằng cách khởi động lại web Compose với `infra/.env.demo`.
- Docker socket vẫn giới hạn với user SSH; các thao tác Compose cần quyền Guest
  Tools/root. Không đổi quyền socket và không chạy `down -v`.
- Kiểm thử API Docker chạy lại trên Ubuntu từ source hiện tại: **111 passed +
  48 subtests**, một cảnh báo Starlette/httpx không làm fail. Chưa đánh dấu full
  MVP hoàn tất vì contract/schema review, reboot acceptance và concurrent load
  test vẫn là các bước riêng.

## Bàn giao 2026-10-07 - LightGBM demo runtime, alerts và acceptance Ubuntu

- VM Ubuntu đã resume; `NetworkManager`, Docker và NTP được khôi phục. Nguyên
  nhân build fail trước đó là clock guest ở 2026-10-01 làm TLS Docker Hub chưa
  hợp lệ; NTP đồng bộ về 2026-10-07. `No route to host` direct SSH từ Codex vẫn
  còn do lớp mạng/Local Network của macOS; Guest Tools vẫn truy cập được guest.
- Source hiện tại được backup ở `/home/NguyenVanHao/fraud-project-backup-20261001-223252.tgz`;
  PostgreSQL dump trước demo ở `/home/NguyenVanHao/fraud-db-before-demo-20261007.dump`.
  `.env.api` và volume database được giữ nguyên. LightGBM artifacts được mount
  read-only, API readiness trả `paysim-lightgbm-v1`; web container healthy.
- Thêm DEC-021: `DECISION_POLICY=disabled` mặc định giữ `decision=null`;
  `compose.demo.yaml` bật policy mô phỏng cần threshold tường minh. `/api/alerts`
  đọc các REVIEW/BLOCK_SIMULATED đã lưu; migration 004 thêm partial index.
  Replay không rescoring và không đổi quyết định cũ. API metrics đo cửa sổ p95
  ingest server tối đa 1000 mẫu/process; `DEMO_RUNBOOK.md` ghi phạm vi số đo,
  rollback và recovery.
- Acceptance run `acceptance-e205af254180`: 60 created, 60 replayed, quyết định
  `20 APPROVE / 20 REVIEW / 20 BLOCK_SIMULATED`, feedback retry + một audit entry,
  WebSocket snapshot/reconnect. HTTP tuần tự loopback p50 24.03 ms, p95 90.02 ms,
  max 143.59 ms; server ingest p95 79.98 ms; WS reconnect 14.98 ms. Đây không
  phải concurrent load test hay xác suất fraud đã calibration.
- Kiểm thử cuối: Ubuntu Docker **111 passed + 48 subtests** (một warning
  Starlette/httpx), ML **124 passed**, simulator **24/24**, web lint/typecheck/
  build/render, `git diff --check` đạt. Còn review contract/schema, clean-machine
  deploy, reboot acceptance và load test đồng thời.

## Bàn giao 2026-09-30 - LightGBM runtime switch và TreeSHAP persistence

- API có `SCORING_MODEL=baseline` mặc định và target `runtime-lightgbm` riêng;
  override `infra/compose.lightgbm.yaml` mount `ml/artifacts` read-only, cài
  `lightgbm==4.7.0`, và fail-closed khi artifact/package/hash/metadata sai.
- Chế độ LightGBM dùng cùng `LightGBMScorer`, lưu `risk_score`, TreeSHAP
  reason codes, explanation và artifact hash trong `score_result`; replay trả
  nguyên kết quả, không chạy lại model. Giao dịch cũ baseline vẫn đọc được sau
  khi chuyển model và không bị sửa khi rollback.
- Trang metrics/chi tiết/realtime hiển thị model type, risk score và explanation
  method. `decision=null`, threshold vận hành chưa bật.
- Kiểm thử: Docker **97 passed + 48 subtests**; ML **124 passed**; simulator
  **23/23**; web lint/typecheck/build/render; LightGBM artifact smoke và Compose
  config đạt; `git diff --check` sạch.
- Ubuntu mất route trong lúc cập nhật nên chưa restart runtime remote; bản
  PaySim live trước đó vẫn thuộc baseline Logistic đang chạy trên Ubuntu.

## Bàn giao 2026-09-30 - Reason codes trong API baseline

- API response giao dịch đã thêm `risk_score` 0–100 để hiển thị và tối đa ba
  reason codes từ đóng góp dương của Logistic baseline sau preprocessing.
  Bản ghi cũ vẫn đọc được với fallback score/rỗng reason codes.
- Trang chi tiết giao dịch và panel realtime hiển thị risk score/reason codes;
  `decision=null`, threshold vận hành và cảnh báo tự động chưa bật.
- Không nhúng LightGBM artifact/dependency vào API image. LightGBM TreeSHAP
  tiếp tục là luồng offline đã kiểm thử ở ML-05.
- Kiểm thử sau thay đổi: Docker API **91 passed + 48 subtests**; ML **124
  passed**; web lint/typecheck/build/render đạt; `git diff --check` sạch.
- Ubuntu mất route SSH trong lúc cập nhật nên chưa build/restart image remote;
  `/health/ready` và PaySim evidence trước đó thuộc bản runtime baseline đang
  chạy. Cần triển khai lại khi route trở lại để hiển thị reason codes trên web.

## Bàn giao 2026-09-30 - PaySim live replay và idempotency trên Ubuntu

- Chạy live replay trên Ubuntu `10.211.55.3` bằng tài khoản analyst `hao2` với
  run-id `ubuntu-paysim-20260930`; 12/12 dòng được tạo thành công, trạng thái
  `complete`, mỗi response giữ `decision=null` theo baseline contract.
- Chạy lại nguyên batch và cùng run-id: **created=0, replayed=12, complete**.
  Các transaction ID và model score khớp lần đầu, xác nhận idempotency qua API
  và không tạo bản ghi trùng.
- Bằng chứng terminal đã được người dùng cung cấp; SSH đóng sau khi lệnh kết
  thúc là hành vi bình thường. Simulator local/Ubuntu đều đạt 23/23 tests.
- PaySim live replay giới hạn 12 dòng đã hoàn tất; không gửi nhãn fraud,
  balance, account ID hoặc `isFlaggedFraud`.

## Bàn giao 2026-09-30 - SSH Ubuntu và kiểm tra simulator từ xa

- Public key đã được thêm đúng vào Ubuntu `10.211.55.3`; SSH xác nhận host
  `VKU`, Ubuntu 24.04, user `NguyenVanHao`, project tại
  `~/projects/fraud-detection-realtime`. API `/health/ready` trả `ready`.
- User Ubuntu chưa có quyền Docker không mật khẩu; không dùng `sudo` tự động
  vì yêu cầu secret. Không cần Docker cho bước simulator qua API đang chạy.
- Đã chuyển vào thư mục tạm trên Ubuntu một archive nghiệm thu chỉ gồm simulator
  và 12 dòng PaySim đã whitelist `step/type/amount`; không chuyển nhãn, balance,
  account ID hoặc cờ fraud. Remote simulator **23/23 tests** và dry-run 12 dòng
  đạt. Thư mục tạm có dạng `~/paysim-acceptance-20260930-*`.
- Live replay chưa gửi vì cần mật khẩu analyst `hao2` (không lưu trong repo,
  ảnh chụp hoặc log). Lệnh đã sẵn sàng: chạy `python3 -m simulator.paysim_replay
  paysim-prefix-12.csv --api-url http://127.0.0.1:8000 --username hao2
  --run-id ubuntu-paysim-20260930 --count 12`; chương trình sẽ hỏi password kín.

## Bàn giao 2026-09-30 - Phân biệt SSH endpoint

- Sau khi người dùng nạp `~/.ssh/apue`, SSH vào `apue` thành công nhưng endpoint
  đó là NetBSD 10.1 tại `192.168.64.2`, không phải Ubuntu deployment.
- Ubuntu đang giữ tunnel web/API tại `10.211.55.3`; máy này từ chối cùng public
  key với `Permission denied (publickey,password)`. Không gửi password, không
  sửa `authorized_keys` từ xa và không triển khai nhầm sang NetBSD.
- Cần thêm public key hiện hành vào tài khoản `NguyenVanHao` trên Ubuntu hoặc
  cung cấp đúng key/alias Ubuntu; sau đó có thể tiếp tục replay PaySim live.

## Bàn giao 2026-09-30 - Tiếp tục sau yêu cầu `tiếp`

- Recheck tunnel: `health/live` trả `ok`, `health/ready` trả `ready` với
  `paysim-logistic-baseline-v1`. Tab Audit vẫn mở theo app context; chưa xác
  minh lại phiên đăng nhập vì công cụ browser báo thiếu Codex auth token.
- Thử SSH trực tiếp tới `NguyenVanHao@10.211.55.3` để triển khai/review bị từ
  chối `Permission denied (publickey,password)`. Không thử đoán mật khẩu, không
  sửa tunnel đang chạy, không tạo tài khoản mới.
- Thêm DEC-018 ghi rõ LightGBM là dependency offline tùy chọn; source đã
  `py_compile` và `git diff --check` đạt. Replay PaySim live vẫn chờ credential
  analyst Ubuntu hợp lệ hoặc quyền SSH hợp lệ.

## Bàn giao 2026-09-30 - Kiểm tra tích hợp sau khi dừng các task song song

- Build lại Docker từ source hiện tại phát hiện lỗi import: `fraud_ml.__init__`
  tải LightGBM bắt buộc, khiến baseline API không khởi động được trong image
  chỉ có dependency backend. Chuyển hai export LightGBM sang lazy import;
  vẫn giữ API Python offline, không thêm LightGBM vào runtime baseline.
- Xác minh image mới: Docker API/simulator **91 passed + 48 subtests** trong
  27,05 giây; WebSocket text/binary và auth regression đều đạt. Còn một warning
  deprecation Starlette/httpx. Không cần sửa thêm WebSocket hoặc tắt cache.
- Web lint/typecheck/build/render đạt; ML **124 passed** (20,53 giây), simulator
  **23/23**; package export LightGBM kiểm tra đạt; `git diff --check` sạch.
- PaySim CSV local dry-run 12 dòng đạt. Thử live qua Ubuntu tunnel 8100 bằng
  credential demo local trả HTTP 401: **created=0, replayed=0**. File credential
  local không dùng được cho Ubuntu; cần tài khoản analyst hợp lệ trên Ubuntu
  để hoàn tất replay/idempotency/WS live. Không in credential hoặc tạo user mới.
- Ubuntu `/health/ready` vẫn ready với Logistic baseline. Chưa triển khai các
  sửa đổi local lên Ubuntu, chưa chạy CI remote/reboot VM; runtime vẫn
  `decision=null`. Giữ nguyên worktree hiện có, không commit.

## Bàn giao 2026-09-30 - Chốt ML-05 theo xác nhận người dùng

- Người dùng xác nhận ML-05 đã xong. Task board chuyển DONE cho phạm vi ML
  offline: threshold validation, risk score/policy utility, TreeSHAP explainer
  và kiểm tra kiểu đầu vào. Các mục DOING bên dưới là lịch sử trước xác nhận.
- Threshold ML-04 đang có là `0.0011758743211919232`, chọn trên validation
  theo recall 80%; score vẫn là `uncalibrated_ranking_score`. Chưa có bằng chứng
  hoàn tất calibration hoặc phê duyệt operational/block threshold.
- RT-01/API-02 tiếp tục phần tích hợp scoring/alert và review policy trước khi
  bật quyết định. Runtime hiện vẫn `decision=null`; cập nhật này chỉ sửa tài liệu.
- Kiểm tra `git diff --check`; không chạy lại test code vì không sửa runtime.

## Bàn giao 2026-09-30 - ML-05 policy input hardening

- Chỉ chỉnh phần ML-05: `reasons.py` từ chối boolean, chuỗi, complex, mảng,
  giá trị không hữu hạn hoặc ngoài `[0, 1]` ở model score/review/block policy;
  score dùng để quyết định vẫn là giá trị gốc, không bị ảnh hưởng bởi làm tròn
  risk score hiển thị.
- Bổ sung test biên cho kiểu dữ liệu, ngưỡng bao gồm và trường hợp ngay dưới
  ngưỡng; không đổi API, schema, LightGBM artifact hay tác vụ khác.
- Kiểm thử: full ML suite **124 passed**, CLI TreeSHAP explanation chạy thành
  công (`paysim-lightgbm-v1`, `decision=null`), py_compile và `git diff --check`
  đạt. ML-05 vẫn DOING vì calibration/operational threshold chưa được phê duyệt
  và chưa nối vào API.

## Bàn giao 2026-09-30 - Auth fail-closed với hash hỏng

- `verify_password()` chỉ chấp nhận định dạng scrypt hiện hành (salt 16 byte,
  digest 64 byte dạng hex), so sánh digest theo byte và từ chối hash hỏng.
- Login với hash hỏng trả 401 chung, không tạo session/cookie; thêm 7 trường
  hợp regression gồm format, algorithm, salt, digest, độ dài và Unicode.
- Docker API/simulator suite đạt **91 tests + 48 subtests** (26,94 giây),
  còn cảnh báo deprecation Starlette/httpx. Chưa triển khai sửa đổi này lên Ubuntu
  hoặc chạy CI remote. Không đổi schema, hash writer, score hay threshold.

## Bàn giao 2026-09-30 - ML-05 LightGBM explanations

- Thêm `ml/src/fraud_ml/lightgbm_scoring.py` và `ml/scripts/explain_lightgbm.py`.
  Explainer kiểm SHA-256 model/preprocessor/split, kiểm feature order/objective,
  tính TreeSHAP và xác nhận tổng đóng góp khớp raw log-odds trước khi trả JSON.
- Reason codes nhóm `amount`, cyclic `hour`/`weekday` và `transaction_type`;
  chỉ báo đóng góp làm tăng score, không nói đó là nguyên nhân gian lận. Kết quả
  luôn `score_semantics=uncalibrated_ranking_score`, `decision=null`,
  `operational_threshold=null`.
- Ví dụ: `.venv/bin/python ml/scripts/explain_lightgbm.py --step 350 --type TRANSFER --amount 1000000`.
  Không có network call. Thêm 25 test explainer/reason policy; ML suite hiện
  **101 passed**, simulator **23 passed**.
- ML-05 vẫn DOING: chưa calibration, chưa chọn block threshold và chưa nối
  LightGBM/decision/reason codes vào API contract.

## Bàn giao 2026-09-30 - Hoàn thành ML-04 LightGBM

- Tải PaySim từ Kaggle về `data/raw/` local; CSV khớp SHA-256 manifest:
  `16910F90577B0D981BF8FF289714510BB89BC71BFF7D3F220F024E287E4EEA6B`.
  Dataset/model artifact lớn không commit.
- Cài `lightgbm==4.7.0`, thêm trainer `ml/scripts/train_lightgbm.py` và test
  fail-closed `ml/tests/test_lightgbm.py`. Trainer dùng cùng preprocessor/split
  ML-02, early stopping theo validation PR-AUC, khóa threshold validation trước
  khi đọc test, kiểm tra SHA-256 và reload model parity.
- Kết quả: validation PR-AUC **0,340137**, test **0,238533**; so với Logistic
  baseline 0,064035/0,110490 là **5,31x/2,16x**. Threshold recall 80% là
  0,0011758743; precision validation 0,5522%, test 2,5002%; top 0,5% test
  precision/recall 32,2938%/41,5455%.
- Stress slice vẫn chỉ dùng kiểm tra phản ứng, không chọn model/threshold.
  Score là `uncalibrated_ranking_score`; chưa nối LightGBM vào API và chưa bật
  APPROVE/REVIEW/BLOCK_SIMULATED.
- Giới hạn đánh giá: lần chạy sơ bộ đã mở test trước khi screening validation;
  các lần chạy cuối lặp lại để sửa CLI/export. Không tuyên bố test là holdout
  chưa từng xem; xem `ml/reports/ml04_experiments.md` cho toàn bộ 16 cấu hình.
- Kiểm thử: ML **83 passed** (72 cũ + 11 ML-04), simulator **23 passed**;
  readiness, py_compile và `git diff --check` đạt.

## Bàn giao 2026-09-30 - WebSocket frame và lỗi database

- WebSocket `/ws/events` dùng `socket.receive()` để xử lý nhất quán cả frame
  text và binary. Frame client không thuộc giao thức bị đóng bằng code `1003`
  thay vì để exception nội bộ; lỗi PostgreSQL tiếp tục đóng `1013`.
- Thêm test frame text/binary và test database failure ở bước auth/snapshot,
  xác nhận reconnect nhận lại snapshot sau khi dịch vụ hồi phục.
- `bash scripts/api-test.sh`: **84 tests passed, 48 subtests passed**, còn một
  cảnh báo deprecation Starlette/httpx. Không đổi schema, score, threshold hoặc
  UI contract.

## Bàn giao 2026-09-30 - WEB-QA lint và lifecycle cleanup

- Sửa 16 lỗi ESLint trong giao diện: thời gian cảnh báo không gọi `Date.now()`
  trong render, WebSocket dọn socket/timer khi unmount và reconnect an toàn,
  form có label liên kết, overlay dùng button truy cập được bằng bàn phím,
  Card hỗ trợ Enter/Space, loại bỏ import/biến thừa và áp dụng `maxHeight`.
- Theme toggle dùng `useSyncExternalStore` để giữ HTML server/client ổn định,
  khôi phục theme từ localStorage và vẫn hoạt động khi storage bị chặn.
- Kiểm thử: `npm run lint`, `npm run typecheck`, `npm test` (build + render
  route) đều đạt; simulator `unittest` đạt 23/23. Không đổi API, schema, model
  hoặc threshold.

## Bàn giao 2026-09-30 - ML-05 offline preparation

- Thêm `ml/src/fraud_ml/reasons.py` và test: score 0–1 được đổi thành display
  risk score 0–100; policy hỗ trợ `APPROVE`, `REVIEW`, `BLOCK_SIMULATED` chỉ khi
  threshold được truyền rõ; không tự bật threshold baseline vào API.
- Reason codes lấy đóng góp dương của Logistic Regression theo feature, sắp xếp
  ổn định và ghi rõ đây là giải thích ranking, không phải quan hệ nhân quả.
  Tài liệu ở `ml/reports/ml05_reason_codes.md`.
- ML-05 hiện vẫn chưa hoàn tất vì chưa có ML-04 để so sánh/chốt policy. ML-04
  bị BLOCKED: checkout thiếu PaySim CSV và runtime không có package `lightgbm`.
- Thêm `lightgbm>=4.5,<5.0` vào `ml/requirements.txt` và readiness check
  `ml/scripts/check_ml04_ready.py`; chạy check trước training để tránh chạy nhầm
  khi thiếu dữ liệu hoặc contract.

## Bàn giao 2026-09-30 - Xác nhận triển khai qua tunnel

- SSH tunnel Mac đang giữ cổng 3100 (web) và 8100 (API). `GET /api/config`
  trả `apiUrl=http://127.0.0.1:8100`; `/health/live` trả `ok`, `/health/ready`
  trả `ready` với `paysim-logistic-baseline-v1`.
- Ubuntu đang chạy healthy: `infra-fraud-web-1`, `fraud-api-fraud-api-1` và
  `fraud-api-postgres-1`; PostgreSQL giữ 12 giao dịch.
- Browser tại `http://127.0.0.1:3100/audit` đăng nhập `hao2` và hiển thị Audit
  #1 cho `sim-ubuntu-01-000010`: `v0 NEW` -> `v1 INVESTIGATING`, actor xác thực.
- Regression `python3 -m unittest discover -s simulator/tests -v` đạt **23/23**.
  Không có PaySim CSV trong `data/raw/`, nên chưa chạy replay CSV live.
- Không build lại hoặc restart dịch vụ trong lần xác nhận này; triển khai hiện
  tại đã healthy và có thể tiếp tục dùng qua tunnel.

## Bàn giao 2026-09-30 - Giữ idempotency khi assignee thay đổi

- Sửa API feedback để kiểm tra `assigned_to` trong cùng transaction ghi, sau bước
  replay theo `request_id`. Vì vậy retry của một request đã commit vẫn trả lại
  kết quả cũ nếu analyst sau đó bị disable/đổi role; một edit mới vẫn trả 422
  nếu assignee không còn là analyst active.
- Thêm regression test `test_feedback_replay_survives_assignee_deactivation`;
  test cũng xác nhận không sinh audit entry thứ hai và edit mới bị từ chối.
- `python3 -m py_compile` và `git diff --check` đạt. Docker suite đạt **80 test
  và 48 subtests**; còn cảnh báo deprecation `httpx`/Starlette như trước.
- Không đổi schema, score, threshold hoặc UI contract.

## Bàn giao 2026-09-30 - PaySim replay adapter / ML-04-05 blocker

- `simulator/paysim_replay.py` hỗ trợ replay CSV có giới hạn tối đa 1000 dòng,
  ID ổn định theo run-id và số dòng, kiểm tra thứ tự step/kiểu/amount; chỉ gửi
  bốn trường API. Nhãn `isFraud`, `isFlaggedFraud`, balance và account IDs không
  được đưa vào payload. Batch được validate xong mới login/send; dry-run không mạng.
- Thêm test adapter; toàn bộ simulator đạt **23 tests**, ML regression đạt
  **54 passed**. `git diff --check` và py_compile đạt.
- Checkout này không có `data/raw/` PaySim CSV và `lightgbm` chưa cài, nên chưa
  thể huấn luyện/đánh giá ML-04, chốt ML-05 hoặc chạy replay live. Cần máy có
  file PaySim đã tải cục bộ (không commit) và dependency LightGBM được cài;
  sau đó chạy dry-run trước rồi replay có giới hạn.

## Bàn giao 2026-09-30 - Kiểm tra replay PaySim

- Rà soát `simulator/paysim_replay.py` và test fail do fixture “missing columns”
  thực tế vẫn có đủ `step,type,amount`; sửa fixture thành thiếu `amount` để
  kiểm tra đúng fail-closed. Không thay contract hay logic runtime.
- Chạy `python3 -m unittest discover -s simulator/tests -v`: **16 tests passed**,
  gồm whitelist payload, thứ tự step, số lẻ amount, dry-run không đăng nhập,
  retry/idempotency/logout và viewer bị từ chối gửi.
- Ubuntu chưa có PaySim CSV trong `data/raw/` (chỉ `.gitkeep`), nên chưa replay
  dữ liệu thật qua API. Không tạo hoặc commit dataset; cần đặt CSV local trước
  khi chạy nghiệm thu SIM-01 live.

## Bàn giao 2026-09-30 - Feedback/audit trực tiếp trên Ubuntu

- Khôi phục NetworkManager và restart Docker sau khi bridge Docker mất IPv4.
  Web /api/config và API /health/ready truy cập được từ host Ubuntu; container
  web/API/PostgreSQL đều healthy. Đã ngắt/nối lại net0, giữ loại Shared Network.
- Smoke qua HTTP bên trong container: đăng nhập analyst tạm, đọc giao dịch
  sim-ubuntu-01-000010, lưu NEW -> INVESTIGATING phiên bản 1 và đọc lại thành
  công. Audit #1 có actor_verified=true, before version 0 và after version 1.
  Ghi chú: Ubuntu reboot E2E feedback check (tên ghi chú test, không chứng minh
  đã reboot). Không gán kết luận FRAUD/LEGITIMATE; tổng giao dịch vẫn là 12.
- Kiểm tra độc lập xác nhận feedback khớp audit, tài khoản ubuntu_e2e_b148f347
  cùng session đã xóa; endpoint feedback/audit trả 401 khi không đăng nhập.
  assigned_to trong feedback vẫn giữ tên tài khoản test đã xóa để giữ minh
  chứng; lần thao tác UI kế tiếp cần nhận xử lý bằng analyst đang hoạt động.
- Sau khi người dùng mở lại SSH tunnel, browser tại 127.0.0.1:3100 đăng nhập
  hao2 hiển thị đủ 12 giao dịch và trang `/audit` đã tải bản ghi #1 lúc
  06:41 30/9/2026 với nhãn tài khoản xác thực. Như vậy feedback/audit đã được
  xác minh cả API lẫn giao diện; không cần sửa code.
- Kết nối Mac -> VM trước đó báo No route to host sau resume nhưng hiện tunnel
  đã hoạt động lại theo ảnh người dùng cung cấp.
- Đính chính: thao tác prlctl start ngày 30/9 là resume VM từ suspended,
  không phải reboot hệ điều hành. Chưa có bằng chứng reboot VM thành công.

## Bàn giao 2026-09-24 - Xác nhận dashboard Ubuntu tích hợp API

- Kiểm tra trực tiếp qua SSH tunnel: web 127.0.0.1:3100 trả /api/config với
  apiUrl=http://127.0.0.1:8100; API /health/live trả ok, /health/ready trả ready
  và model paysim-logistic-baseline-v1. Hai tunnel đang do tiến trình SSH giữ.
- Chrome tại 127.0.0.1:3100 đăng nhập hao2 (analyst), hiển thị Realtime đang
  kết nối và đủ 12 ID sim-ubuntu-01-000001 đến sim-ubuntu-01-000012. Điểm trung
  bình 0.3346; giao dịch 000010 có điểm 0.9787. Quyết định vẫn Chưa áp dụng.
- Xác nhận bản web mới đã triển khai; ghi chú /api/config 404 bên dưới là
  lịch sử trước cập nhật. Không thay API contract, model hoặc threshold.
- Sau hướng dẫn restart PostgreSQL/API, người dùng báo ready. Agent kiểm tra
  /health/ready qua 8100 đạt, tải lại Chrome và xác nhận đủ 12 ID, số tiền,
  điểm và thời gian nhận hiển thị như trước; phiên hao2 và realtime hoạt động.
  Lệnh restart do người dùng thực hiện, agent không thu log Docker của lệnh.
- Chưa kiểm tra reboot VM. SSH BatchMode từ phiên agent bị từ chối xác thực;
  các thao tác host tiếp theo cần terminal Ubuntu đã đăng nhập của người dùng.

## Bàn giao 2026-09-30 - Kiểm tra sau resume VM (trước sửa mạng)

- Parallels VM `Ubuntu 24.04.3 ARM64` đã resume từ suspended. Docker daemon hoạt
  động; `infra-fraud-web-1`, `fraud-api-fraud-api-1` và
  `fraud-api-postgres-1` đều `Up (healthy)`.
- Kiểm tra trực tiếp trong VM: API `/health/ready` trả `ready` với model
  `paysim-logistic-baseline-v1`; PostgreSQL còn đủ 12 transactions. Bảng
  `analyst_feedback` và `audit_logs` lúc kiểm tra đều 0; không có bằng chứng
  dữ liệu đã bị reset.
- Sau resume, NetworkManager đã cấp lại `10.211.55.3` nhưng Mac chưa kết nối
  được tới SSH/22 (host báo `No route to host`), nên chưa mở lại tunnel để
  chạy browser flow feedback/audit. Đã start NetworkManager trong bước này.
- Bước kế tiếp: khôi phục kết nối Parallels Shared Network/SSH, sau đó chạy
  một giao dịch kiểm thử và xác minh `INVESTIGATING`, phiên bản feedback và
  audit entry trên dashboard.

## Bàn giao 2026-09-24 - Kiểm tra Ubuntu qua ảnh terminal

- Ảnh terminal NguyenVanHao@VKU xác nhận simulator ubuntu-01 replay đủ 12 dòng
  (created=0, replayed=12, complete), kể cả sau restart container API. Chưa
  kiểm tra restart PostgreSQL hoặc reboot VM trong bước này.
- Web Ubuntu healthy, smoke /, /metrics, /transactions đều OK; tuy nhiên
  GET /api/config trả 404 nên chưa xác nhận bản web tích hợp API đã triển khai.
- Chuẩn bị outputs/fraud-web-ubuntu.tar.gz gồm 69 file web/config, không chứa
  credentials/dataset/backend. npm test đạt trên Mac; handler build trả 200
  và đúng PUBLIC_API_URL runtime. Chờ người dùng chuyển gói và build trên Ubuntu.
- Dự kiến dùng web tunnel Mac 3100 -> Ubuntu 3000, API 8100 -> 8000 và
  PUBLIC_API_URL=http://127.0.0.1:8100 để tránh nhầm API Mac tại port 8000.


## Bàn giao 2026-09-24 - Simulator synthetic-v1

- Thêm simulator/run.py, CLI standard library Python 3.12+, dry-run, seed/run-id,
  routine/mixed, tối đa 1000 dòng, khoảng nghỉ và retry giới hạn. Đăng nhập analyst
  bằng prompt kín hoặc file local private đã có; cookie trong bộ nhớ, logout khi
  kết thúc. Không có credential trong code/log và không dùng DB trực tiếp.
- Gửi lại cùng ID/payload khi timeout/5xx; dừng khi 401/403/409/422/429. Summary
  phân biệt created/replayed và status complete/failed/interrupted; Ctrl-C 130.
  Mỗi 10 dòng step tăng; mixed có transfer lớn nhưng không gán nhãn gian lận.
- Skill Test Master và DevOps Engineer được đọc/áp dụng; test image hiện có copy
  simulator và chạy cùng suite API nên CI tự bao phủ. Không đổi runtime API image.
- Kết quả: 13 unittest simulator đạt trên host; tổng Docker **69 passed + 19
  subtests** trong 22,11 giây. Có 1 warning TestClient/httpx như trước.
- Live: run-id sim01-check-20260924 tạo 12 dòng; chạy lại tạo 0, replay 12.
  WebSocket runtime đăng nhập viewer nhận đủ 12 ID duy nhất và snapshot tiếp theo.
  TRANSFER lớn dòng 10 score 0,978716, decision=null. Dữ liệu demo được giữ lại.
  Tài khoản viewer tạm dùng kiểm tra socket đã dọn; credentials local không in log.
- Tài liệu giải thích thuật ngữ/cách chạy/dừng/phục hồi ở simulator/README.md;
  DEC-016 Proposed. Chưa chạy CI remote/Ubuntu VM, chưa replay PaySim CSV,
  benchmark tải hoặc đánh giá chất lượng ML bằng dữ liệu synthetic.
- Tiếp theo: replay CSV theo thời gian với whitelist bốn trường API; hoặc ML-04/05
  theo owner để cải thiện model và chốt threshold trước cảnh báo tự động.

## Bàn giao 2026-09-24 - Đăng nhập và phân quyền

- Hoàn thiện migration 003 và session PostgreSQL 8 giờ. Password băm scrypt,
  session chỉ lưu hash; API/WS yêu cầu user active. Viewer đọc, analyst ghi;
  đăng xuất/hết hạn/vô hiệu hóa thu hồi truy cập. Có CSRF header/origin guard,
  CORS credentials, no-store và login rate limit dùng DB.
- Feedback bỏ actor từ client, server gắn username/actor_verified; assignee
  phải là analyst active. Audit cũ vẫn ghi tên tự khai, không sửa lịch sử cũ.
- Dashboard có login/logout, danh tính thật ở sidebar/header, viewer read-only,
  nút nhận xử lý bằng tài khoản hiện tại và error boundary. Kiểm tra phiên có
  generation guard để phản hồi cũ không ghi đè login/logout mới.
- TypeScript strict đã đạt: sửa kiểu status trong mock-data, loại đúng các file
  Cloudflare/D1 đã khai báo legacy ở docs/LEGACY.md khỏi tsconfig. Thêm npm run
  typecheck và CI web gate. Không cài lại dependency legacy.
- Xác minh: **55 API tests passed** (18,79 giây, Docker Desktop ARM64), smoke live
  đạt; npm test (build + render 6 route), npm run typecheck, ESLint phần sửa đạt.
  Còn cảnh báo deprecation TestClient/httpx; Ubuntu VM/CI remote chưa chạy.
- Browser: viewer login xem realtime và không lưu được; analyst gửi transaction
  demo-6dec99a3-0ae9-49d7-bd0a-8566a7c622d1, nhận xử lý INVESTIGATING v1, ghi note
  kiểm thử, audit #2 hiển thị tài khoản xác thực; logout về form. Không kết luận
  fraud/legitimate. Tài khoản qa_auth_* đã disable và thu hồi phiên sau test;
  giữ bản ghi demo làm bằng chứng, actor cũ Demo QA vẫn là unverified.
- Local web 127.0.0.1:3000 và API 8000 đã cập nhật. Hai tài khoản demo dùng thử
  được tạo ngẫu nhiên, credential chỉ lưu ở infra/.env.demo-accounts (mode 600,
  Git ignore). Máy khác dùng scripts/api-service.sh create-user USER ROLE,
  nhập mật khẩu 12-256 ký tự. Không copy file credential vào Git/chat.
- DEC-015 Proposed chờ review leader/owner. Không đổi model/threshold/decision;
  chưa MFA/password recovery/admin UI. Bước tiếp theo SIM-01: phát luồng dữ liệu
  mô phỏng qua API đã đăng nhập; ML-04/05 và nghiệm thu Ubuntu tiếp tục theo board.

## Bàn giao 2026-09-24 - Analyst feedback và audit log

- Thêm migration 002 cho `analyst_feedback` và `audit_logs`; migration runner áp dụng file SQL theo thứ tự, advisory lock và kiểm checksum migration cũ. Không sửa dữ liệu `transactions`.
- Thêm GET/PUT `/api/transactions/{id}/feedback` và GET `/api/audit`. Feedback dùng version để phát hiện ghi đè, request UUID để retry idempotent, khóa giao dịch khi cập nhật cạnh tranh. Feedback và audit commit nguyên tử; audit lỗi rollback feedback.
- Workflow kiểm tra NEW/INVESTIGATING/RESOLVED; trạng thái xử lý cần người nhận, RESOLVED cần FRAUD/LEGITIMATE và ghi chú. Kết luận analyst không đổi model score hoặc decision=null.
- Dashboard chi tiết có form nhận xử lý/kết luận, giữ draft khi conflict, tải bản mới chủ động và thông báo actor tự khai; thêm `/audit` hiển thị lịch sử trước/sau, phân trang cursor. Browser đã lưu `smoke-baseline-v1` thành INVESTIGATING v1 và hiển thị audit entry.
- Kiểm thử container: **44 passed** trong 5,09 giây; build/render web, ESLint phần mới và `git diff --check` đạt. Cảnh báo deprecation TestClient/httpx còn nhưng không làm test thất bại.
- Giới hạn: chưa có authentication/phân quyền, actor/assigned_to chưa xác thực; DB admin vẫn có thể sửa audit. Cảnh báo tự động, reason codes, Redis/worker và LightGBM vẫn chưa có.

## Bàn giao 2026-09-24 - Metrics offline và danh sách xem xét

- `GET /api/metrics` đọc validation/test, threshold offline, SHA-256 từ artifact ML-03. Giao diện có chọn tập và confusion matrix; bỏ kết quả LightGBM và p95 giả, p95 hiện là chưa đo.
- `GET /api/review-candidates` xếp hạng tối đa 100 giao dịch cùng model hash, không dùng threshold baseline tạo cảnh báo. `/alerts` polling 5 giây, chi tiết tải giao dịch thật theo ID. Bỏ badge 7, reason codes giả và form chỉ lưu state local.
- Giữ `decision=null`; không đổi schema/model/threshold. Alert tự động và lưu phản hồi analyst vẫn thuộc API-02/ML-05. Contract mới ghi ở DEC-013 (Proposed).
- Kiểm thử: 27 integration test API đạt trong 3,96 giây; build/render web và ESLint phần mới đạt. Một cảnh báo deprecation TestClient/httpx vẫn còn. Full TypeScript check và Ubuntu nghiệm thu chưa được giải quyết trong task này.
- Browser xác nhận PR-AUC test 0,110490 và validation 0,064035; chuyển tập, xem danh sách/chi tiết smoke-baseline-v1, quay lại và layout màn hình hẹp hoạt động. Sửa lỗi `next/link` của vinext beta.2 (RSC transition TypeError) bằng PageLink dùng điều hướng HTML cho sidebar và luồng xem xét; mỗi lần đổi trang sẽ tải document mới. Sửa overlay menu thành button có tên truy cập.
- Sửa ghi chú phiên trước: runtime Uvicorn cần dependency `websockets==15.0.1`, đã pin trong backend/requirements.in và requirements.txt; test ASGI đơn thuần không đủ chứng minh HTTP upgrade ở runtime.

## Bàn giao 2026-09-24 - Nối dashboard với API

- Dashboard Tổng quan và Giao dịch đã bỏ dữ liệu tự sinh: dùng `GET /api/dashboard`, gửi giao dịch qua `POST /api/transactions` và nhận snapshot qua `/ws/events`. Có trạng thái kết nối, timestamp, polling fallback, reconnect backoff, lọc ID/loại và chi tiết model/score.
- API thêm snapshot repeatable-read tối đa 100 dòng, CORS localhost/dev origins và WebSocket origin guard. Compose nhận `PUBLIC_API_URL` và `WEB_ORIGINS`; mặc định dashboard local tìm API tại port 8000.
- Xác minh browser: trạng thái `Realtime đang kết nối`, tổng `1`, dòng `smoke-baseline-v1`, score `0.8392` xuất hiện từ database. `npm test`, ESLint phần thay đổi và `git diff --check` đạt.
- `npx tsc` vẫn báo lỗi legacy Cloudflare/Drizzle và type narrowing trong `app/lib/mock-data.ts`, không phát sinh từ phần nối; không dùng TypeScript check toàn repo làm gate hiện tại.
- `bash scripts/api-test.sh` sau thay đổi đạt 26/26 trong 3,88 giây; có một cảnh báo deprecation từ Starlette TestClient/httpx. Không thêm dependency websocket vì Starlette/TestClient đã hỗ trợ endpoint này.
- DEC-012 là Proposed. Cảnh báo, feedback, metrics và quyết định nghiệp vụ còn mock; chưa tuyên bố full MVP.

## Bàn giao 2026-09-24 - Tiếp tục API baseline sau phiên bị ngắt

- Hoàn thiện phần API/PostgreSQL đang có trong worktree: FastAPI ingest/list/detail, scoring ML-03 kiểm SHA-256, idempotency có kiểm tra payload, migration checksum/advisory lock, Docker Compose với volume bền vững. API vẫn là baseline demo, decision=null, dashboard chưa nối API.
- Bổ sung `scripts/api-test.sh` tạo project/database tmpfs độc lập mỗi lần chạy, truyền exit code pytest và tự dọn container/network; thêm job API vào CI Ubuntu 24.04. `backend/README.md` có contract, lệnh chạy, giới hạn và vận hành credential.
- Kiểm thử: chạy lại script test mới đạt 23/23 trong 1,52 giây và tự dọn tài nguyên thành công; smoke live đạt; restart cả PostgreSQL/API giữ nguyên payload, score và timestamp. ML regression đạt 54/54 trong 17,97 giây. Bash syntax, Compose config và git diff --check đạt. Có một cảnh báo deprecation từ Starlette TestClient/httpx, không làm test thất bại.
- Docker Desktop ARM64 đã khả dụng, API và PostgreSQL healthy trên host loopback 8000; đây chưa phải minh chứng Ubuntu VM. CI remote chưa chạy.
- DEC-011 là Proposed, chờ leader và owner Backend/AI review contract/schema. Chưa đổi threshold/model, chưa thêm queue/WebSocket/alerts; các task full stack còn DOING/TODO.
- Việc tiếp theo: review contract, nghiệm thu trên Ubuntu, rồi nối simulator/dashboard qua API và bổ sung WebSocket. ML-04/05 tiếp tục theo kế hoạch AI.

## Bàn giao 2026-09-22 - Chuẩn bị Ubuntu VM

- Dependency web hiện đã đầy đủ; `npm ls --depth=0` và `npm test` đạt trên macOS (Node 24.20.0). Test render kiểm tra năm route, static assets và 404; chưa phải kiểm thử container.
- Máy có UTM/Parallels; tìm thấy VM UTM tên `Virtual Machine`, ARM64, RAM 4 GB, Shared Network. Chưa xác định OS bên trong, không sửa disk/cấu hình VM.
- Thêm `scripts/ubuntu-bootstrap.sh` và `docs/UBUNTU_VM.md`: cài host packages trong Ubuntu 24.04, chuyển source bằng Git bundle/SSH và chạy dashboard qua tunnel.
- Đã kiểm tra cú pháp Bash và guard từ chối chạy bootstrap trên macOS. Chưa chạy apt/systemd/container trên Ubuntu. Docker daemon trên Mac chưa khả dụng.
- Lệnh mở UTM ngoài sandbox không được thực thi do lỗi xác thực dịch vụ duyệt quyền tự động. Cần người dùng mở UTM, khởi động VM và xác nhận OS/IP để tiếp tục triển khai.

## Bàn giao 2026-09-20 - Sửa hash contract ML-03

- Nguyên nhân: artifact lưu hash CRLF từ Windows; file trong Git dùng LF. Đã xác minh cả hai hash cũ khớp chính xác khi chuyển newline, không có thay đổi nội dung JSON.
- Sửa cả temporal split và preprocessor hash trong artifact; thêm `.gitattributes` và ghi LF tường minh trong các JSON writer để tránh tái phát.
- Giữ nguyên kiểm tra hash và model/metrics; không cần cài lại Python hoặc train lại. Kiểm thử `.venv/bin/python -m pytest ml/tests -q`: **54 passed** (26.57s) trên macOS; chưa chạy trên Windows. `git diff --check` đạt, Git attributes xác nhận LF cho hai contract.

## Bàn giao 2026-09-20 - Hướng dẫn setup nhóm

- Thêm `docs/SETUP.md`, liên kết từ README và PLAN: công cụ chung, lệnh cài frontend/AI hiện có, phần bổ sung theo vai trò và dịch vụ Docker dự kiến.
- Dùng Node 22.x (>=22.13.0), đề xuất Python 3.12.x; Windows dùng WSL2 Ubuntu do npm scripts hiện dùng shell Linux.
- Đã đối chiếu package.json, package-lock.json và ml/requirements.txt; chưa cài dependency hoặc chạy build/test trên máy các thành viên.
- Backend manifest, Compose và image version chưa có; owner cần bổ sung và kiểm chứng trước khi yêu cầu nhóm cài phần dự kiến.
- Phân công hiện hành xem PLAN.md; các mục bàn giao cũ bên dưới là lịch sử và có thể còn mô tả nhóm trước.

## Bàn giao 2026-09-20 - Chuyển sang Linux-first

- Đổi tên package ứng dụng thành `fraud-detection-mlops-linux`, thêm alias `dev:web`, `build:web`, `start:web` và lệnh `npm run check:linux`.
- Thêm `scripts/linux-check.sh` và `infra/README.md`; Ubuntu 24.04 là môi trường triển khai chuẩn, macOS/WSL2 là môi trường phát triển hoặc kiểm tra.
- README đã chuyển trọng tâm sang Linux MLOps và ghi rõ backend FastAPI, PostgreSQL, Redis Streams, MLflow, Compose còn là module kế tiếp.
- Đổi hồ sơ analyst trong giao diện mẫu sang leader Nguyễn Văn Hảo; dữ liệu mock vẫn được đánh dấu mô phỏng.
- Runtime web đã chuyển sang Node standalone; các file Cloudflare/D1 cũ không nằm trong runtime hiện hành, xem `docs/LEGACY.md`.
- Thêm `Dockerfile.web`, `infra/compose.web.yaml` và test server standalone; cần xác minh image trên Ubuntu trước khi nghiệm thu, còn full stack AI/API/queue/database là bước kế tiếp.
- Khóa Node major bằng `.nvmrc`, thêm `infra/.env.example` và GitHub Actions Ubuntu 24.04 để chạy build, test và kiểm tra Compose trên Linux.
- Máy agent hiện không có npm registry hoặc Docker daemon: `npm ci` chưa hoàn tất do lỗi DNS tới `registry.npmjs.org`, Docker smoke chưa chạy. ML test vẫn đạt **54 passed**; manifest/lockfile đã được kiểm tra nhất quán.
- Kiểm tra cuối: 54 test ML đạt trong 52,04 giây; `bash -n`, `git diff --check` và Compose config đạt. CI Ubuntu mới chỉ được viết, chưa chạy. Build/test web và lint chưa chạy lại vì `node_modules` hiện trống; lần xin quyền mạng bị lỗi hệ thống duyệt tự động, không được thực thi. Khôi phục bằng `npm ci`, sau đó `npm test` và `npm run lint` khi registry truy cập được; lint cũ còn lỗi hooks/accessibility cần xử lý ở WEB-QA.

## Trạng thái hiện tại

- Project đã có kế hoạch 8 tuần tại `KE_HOACH_DU_AN_FRAUD_DETECTION.md`.
- Đã thêm context dùng chung cho Codex: `AGENTS.md` và bộ tài liệu trong `docs/`.
- Repository private đã được tạo tại `https://github.com/nguyenvanhaone-boop/fraud-detection-realtime`.
- Local repository đã gắn remote `origin`; branch `main` đang theo dõi `origin/main`.
- Commit khởi tạo đã được push thành công.
- Đã gửi lời mời collaborator cho `thành viên cũ`; GitHub đang hiển thị `Pending Invite`.
- Phân công hiện hành là nhóm 4 người theo `PLAN.md`; các dòng lịch sử về nhóm cũ không còn áp dụng.
- Hảo đã hoàn thành `ML-01` trên branch `feat/ml-01-paysim-eda`: loader, schema guard, data dictionary, báo cáo EDA và 6 biểu đồ.
- Hảo đã hoàn thành `ML-02` trên branch `feat/ml-02-temporal-preprocessing`: temporal split, feature contract và fitted preprocessing v1.
- Hảo đã hoàn thành `ML-03` trên branch `feat/ml-03-logistic-baseline`: Logistic Regression baseline, model JSON portable, báo cáo và biểu đồ.
- PaySim local đã xác minh: 6.362.620 dòng, 8.213 fraud (0,1291%), 0 ô thiếu và 0 dòng trùng.
- Artifact cần xử lý ở ML-02: step 719–743 chỉ chứa 296 fraud vì luồng legitimate kết thúc ở step 718; riêng ngày 31 (step 721–743) có 272/272 fraud. Không dùng phần đuôi này một cách ngây thơ khi chốt temporal split.
- Quyết định ML-02: train step 1–323, validation 324–377, test 378–718; giữ 719–743 thành stress/artifact slice riêng và không bao giờ cắt đôi các giao dịch cùng một step.
- File CSV/ZIP nằm trong `data/raw/` và được Git ignore; không được push lên GitHub.
- Dashboard hiện là lớp quan sát mock; backend Fraud Detection thật chưa tích hợp.

## Việc tiếp theo (lịch sử ML-03; xem bàn giao mới nhất phía trên)

1. `thành viên cũ` chấp nhận lời mời collaborator trên GitHub.
2. Thành viên còn lại clone repository và mở đúng thư mục đó trong Codex.
3. Xác nhận máy thứ hai pull và push được trên một branch thử nghiệm.
4. Hảo mở `ML-04`: LightGBM model v1 dùng cùng split/preprocessor để so sánh công bằng với baseline.

## Việc AI đã hoàn thành

1. Đặt và xác minh PaySim trong `data/raw/`; dataset không xuất hiện trong Git.
2. Kiểm tra schema, dữ liệu thiếu, trùng lặp và tỷ lệ `isFraud`.
3. Phân tích fraud theo `step`, `type`, `amount` và `isFlaggedFraud`.
4. Chốt feature policy chống leakage trong `DEC-005`.
5. Tạo báo cáo tái lập được tại `ml/reports/eda_summary.md`.
6. Chạy 23 test schema/loader/feature guard và EDA smoke test thành công.
7. Hoàn thành ML-02 với split gần 70/15/15 theo số dòng, giữ nguyên thứ tự thời gian và không cắt đôi `step`.
8. Tạo `temporal_split_v1.json`, `preprocessor_v1.json`, báo cáo prevalence và chạy 43 test thành công.
9. Huấn luyện Logistic Regression trên đủ 4.463.587 dòng train; khóa ngưỡng bằng validation trước khi đánh giá test.
10. Xuất model JSON portable và báo cáo ML-03; PR-AUC validation/test 0,0640/0,1105, tổng 54 test đạt.

### 2026-08-16 — Hảo — `feat/ml-01-paysim-eda`

- Đã làm: hoàn thành ML-01 và môi trường Python local.
- File/contract đã thay đổi: `ml/`, `data/README.md`, DEC-005 và task board.
- Kiểm thử đã chạy: `23 passed`; full EDA trên 6.362.620 dòng.
- Việc chưa xong: chưa làm temporal split/model.
- Blocker: không có.
- Người tiếp theo nên làm: Hảo mở ML-02; thành viên cũ review feature availability khi bắt đầu API schema.

### 2026-08-16 — Hảo — `feat/ml-02-temporal-preprocessing`

- Đã làm: hoàn thành temporal split và stateless preprocessing v1 trên toàn bộ PaySim.
- File/contract đã thay đổi: `ml/config/temporal_split_v1.json`, `ml/config/preprocessor_v1.json`, feature contract và DEC-006.
- Kiểm thử đã chạy: `43 passed`; pipeline full-data xác nhận train/validation/test/stress lần lượt 4.463.587 / 943.289 / 955.448 / 296 dòng.
- Việc chưa xong: chưa huấn luyện Logistic Regression baseline.
- Blocker: không có.
- Người tiếp theo nên làm: Hảo mở ML-03; thành viên cũ tiếp tục SETUP-01/04/05 khi rảnh.

### 2026-08-16 — Hảo — `feat/ml-03-logistic-baseline`

- Đã làm: train/evaluate Logistic Regression baseline trên temporal split v1; tạo portable NumPy scorer, model artifact, báo cáo và hai biểu đồ.
- File/contract đã thay đổi: dependency scikit-learn, DEC-007, `logistic_baseline_v1.json`, script train và metric contract.
- Kiểm thử đã chạy: `54 passed`; full training hội tụ sau 10 iteration trên 4.463.587 dòng train.
- Kết quả: validation AP 0,064035; test AP 0,110490. Ngưỡng recall 80% chỉ đạt precision validation 0,2974% với alert rate 16,00%, nên không dùng baseline làm threshold web.
- Việc chưa xong: chưa huấn luyện LightGBM và chưa chốt risk score/threshold vận hành cuối.
- Blocker: không có.
- Người tiếp theo nên làm: Hảo mở ML-04; thành viên cũ có thể dùng feature order/model JSON làm dữ liệu tham khảo nhưng chưa tích hợp threshold này vào API.

## Mẫu bàn giao sau mỗi phiên

```md
### YYYY-MM-DD — Tên người — Branch/PR

- Đã làm:
- File/contract đã thay đổi:
- Kiểm thử đã chạy:
- Việc chưa xong:
- Blocker:
- Người tiếp theo nên làm:
```
