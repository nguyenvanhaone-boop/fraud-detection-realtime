# Decision Log

## DEC-026 - Redis Streams và worker riêng ngoài phạm vi đồ án

- Ngày: 2026-12-21. Trạng thái: Accepted (leader Hảo).
- Quyết định: không triển khai RT-03 (Redis Streams + scoring worker) trước buổi bảo vệ.
  API giữ chấm điểm đồng bộ trong request; RT-01 và OPS-02 được đóng với phạm vi này.
- Lý do: luồng đồng bộ đã đạt số liệu đo được (4.744 giao dịch, 0 lỗi, p95 91,46 ms;
  khoảng 130 giao dịch/giây), có idempotency theo `transaction_id`; thêm hàng đợi lúc này
  tăng rủi ro mà không cần cho demo. DEC-004 giữ nguyên: Redis Streams là hướng phát triển.
- Ảnh hưởng: không đổi API contract, schema hay threshold. Slide và báo cáo ghi Redis/worker
  là hướng phát triển, không trình bày là đã có.

## DEC-025 - Stack chạy bằng systemd sau Nginx, ufw và user dịch vụ riêng

- Ngày: 2026-11-20. Trạng thái: Accepted (2026-12-21: leader Hảo chấp nhận sau nghiệm thu
  Ubuntu VM 2026-12-15 `verify` 16/16 và reboot test; owner không ký riêng).
- Cổng: chỉ 22/tcp (SSH, `ufw limit`) và 80/tcp (Nginx) mở ra ngoài; ufw deny
  incoming, allow outgoing. Web 3000, API 8000, MLflow 5050, Prometheus 9090,
  Grafana 3300 giữ bind 127.0.0.1 (xem qua SSH tunnel);
  PostgreSQL chỉ trong mạng Compose. Không mở 443 vì demo không có domain/chứng
  chỉ; `COOKIE_SECURE` giữ false. Installer từ chối `WEB_BIND_ADDRESS` khác
  loopback vì cổng Docker publish đi vòng qua ufw.
- Nginx là một origin duy nhất: `/` và `/api/config` → web, `/api/`, `/health/`,
  `/ws/events` (Upgrade) → API theo allowlist; `/metrics` (DEC-024, không xác
  thực) bị Nginx trả 404. `PUBLIC_API_URL=http://<server-name>` và origin
  đó thêm vào `WEB_ORIGINS` qua `fraudshield-config.sh`. Không đổi API contract,
  schema hay ngưỡng.
- IP client cho giới hạn đăng nhập. Rủi ro: API đếm 50 lần/15 phút theo
  `request.client.host`; sau Nginx + docker-proxy mọi client có cùng IP gateway
  Docker, nên một người có thể khoá đăng nhập của tất cả. Sửa hai lớp:
  (1) Nginx `limit_req` 5r/m, burst 5, trả 429 trên `= /api/auth/login`, theo IP
  thật; (2) Nginx ghi đè `X-Forwarded-For $remote_addr` (không nối header client)
  và uvicorn chỉ tin header này từ `FORWARDED_ALLOW_IPS`. Compose chỉ thêm một
  dòng truyền biến, mặc định `127.0.0.1` đúng bằng mặc định của uvicorn nên triển
  khai cũ không Nginx giữ nguyên hành vi (không có peer nào ngoài container là
  127.0.0.1); không bao giờ dùng `*`. Gateway khác nhau giữa Docker Desktop và
  Linux nên không hardcode: `fraudshield-host.sh` lấy bằng `docker network inspect
  fraud-api_default` rồi ghi vào `infra/.env.api` qua `fraudshield-config.sh`
  (khoá mới `FORWARDED_ALLOW_IPS`, chặn `*`); `verify` kiểm tra lại khớp gateway.
- Giới hạn còn lại: gateway cũng là nguồn của mọi kết nối thẳng tới
  `127.0.0.1:8000` (curl trên host, SSH tunnel). Người có quyền local/tunnel có thể
  đổi `X-Forwarded-For` để né bucket theo IP; bucket theo user (10/15 phút) vẫn áp
  dụng. Chấp nhận cho demo; trên host đã cài, Nginx là lối vào duy nhất được
  khuyến nghị. Nếu `docker compose down` tạo lại mạng với gateway khác, API quay
  về hành vi cũ (bucket chung) đến khi chạy lại `install`.
- User: system user `fraudshield` (nologin), sở hữu `infra/` và env file 600 trong
  `/opt/fraudshield`; code thuộc root, dịch vụ chỉ đọc. Unit chạy bằng user này với
  hardening systemd. Thuộc group `docker` là tương đương root; chấp nhận cho demo vì
  Compose cần Docker socket, rootless Docker ngoài phạm vi. Container giữ user
  non-root sẵn có.
- systemd là nơi khởi động khi boot (`ExecStop` dừng container nên restart policy
  Docker không chạy song song sau shutdown sạch). Thay thế ghi chú trong DEC-010
  rằng bootstrap không đổi firewall/nhóm user: việc đó nay chỉ do
  `fraudshield-host.sh install` làm, có backup và `uninstall`.

## DEC-024 - Prometheus metrics endpoint và Grafana provisioning (MLOPS-03)

- Ngày: 2026-11-20. Trạng thái: Accepted (2026-12-21: leader Hảo chấp nhận; chạy trên Ubuntu
  VM 2026-12-15; owner không ký riêng).
- Contract mới: `GET /metrics` trả Prometheus text exposition
  (`text/plain; version=0.0.4`), `Cache-Control: no-store`, không cần session vì
  Prometheus không đăng nhập được. Chỉ chứa counter/histogram tổng hợp, model
  version/SHA-256 và policy mode; label dùng route template (`/api/transactions/{transaction_id}`
  hoặc `unmatched`), không bao giờ chứa transaction_id, payload hay username.
  `GET /api/metrics` (JSON, cần đăng nhập) giữ nguyên contract DEC-013/DEC-021.
- Counter tính theo process từ lúc API khởi động; Prometheus tính rate/p95.
  p95 ingest dùng histogram `fraud_api_ingest_duration_seconds` đo cùng phạm vi với
  DEC-021 (POST `/api/transactions` HTTP 201, auth + score + persist); gauge
  `fraud_api_ingest_window_p95_milliseconds` phản chiếu đúng giá trị nearest-rank
  của `/api/metrics` để đối chiếu. Tỷ lệ cảnh báo = (REVIEW + BLOCK_SIMULATED) / giao
  dịch mới; bằng 0 khi `DECISION_POLICY=disabled`; ngưỡng vẫn là ngưỡng demo.
- Hạ tầng: Prometheus, Grafana, node-exporter nằm trong override
  `infra/compose.monitoring.yaml` (không sửa Compose chính), config/dashboards trong
  `infra/monitoring/`, Grafana provisioning bằng file (datasource + dashboard
  read-only). Mọi cổng bind 127.0.0.1.
- Bí mật: không có mật khẩu Grafana mặc định trong file commit. `scripts/monitoring-service.sh
  init` tạo `infra/.env.monitoring` (umask 077, noclobber, Git ignore qua `.env*`) với
  `GRAFANA_ADMIN_PASSWORD` từ `openssl rand -hex 24` và cổng; các lệnh khác truyền file
  qua `--env-file`. Compose dùng `${GRAFANA_ADMIN_PASSWORD:?...}` nên thiếu file thì
  dừng ngay. `check` đọc mật khẩu từ file và đưa cho curl qua stdin.
- Prometheus không bật `--web.enable-lifecycle` (tránh endpoint reload/quit không xác
  thực); reload config bằng SIGHUP (`monitoring-service.sh reload`) hoặc
  `docker compose ... restart prometheus`.
- Lý do: đáp ứng Topic 14 (monitoring) mà không đổi API cũ; `/metrics` ngoài
  `/api/` để không cần nới lỏng middleware xác thực.
- Ảnh hưởng: thêm dependency `prometheus-client==0.25.0`. Reverse proxy công khai
  (OPS-05) không được expose `/metrics`; nếu cần, thêm token sau quyết định mới.
  Không đổi schema, feature hay threshold.

## DEC-023 - MLflow tracking và model registry tùy chọn

- Ngày: 2026-11-20
- Trạng thái: Accepted (2026-12-21: leader Hảo chấp nhận; chạy trên Ubuntu VM 2026-12-15; owner không ký riêng)
- Quyết định: MLflow 3.15.2 chạy bằng Compose project riêng
  `infra/compose.mlflow.yaml` (`fraud-mlflow`), backend store là PostgreSQL 16
  riêng (`mlflow-postgres`, volume `mlflow-db`), artifact ở volume
  `mlflow-artifacts` do server phục vụ (`--serve-artifacts`), chỉ bind
  `127.0.0.1:5050`. Mật khẩu sinh bởi `scripts/mlflow-service.sh init` vào
  `infra/.env.mlflow` (Git ignore). Training ghi run khi và chỉ khi có
  `MLFLOW_TRACKING_URI`; experiment mặc định `fraudshield-paysim`
  (`MLFLOW_EXPERIMENT_NAME`). Run LightGBM đăng ký model `lightgbm_v1`; mỗi version
  có tag `model_sha256` của file `.txt` API tải. `log_mlflow_runs.py` ghi artifact
  đã khóa mà không train lại. Tên run có hậu tố theo tag `fraudshield.source`:
  `-trained` (script training) hoặc `-imported` (`log_mlflow_runs.py`).
- Bảo mật: MLflow server không có xác thực (ai gọi được cổng là đọc/ghi được run
  và registry). Chỉ bảo vệ bằng bind `127.0.0.1` và truy cập từ máy khác qua SSH
  tunnel (`ssh -L 5050:127.0.0.1:5050 ...`). Không được mở MLflow ra ngoài qua
  Nginx, ufw hay bind `0.0.0.0`; cấu hình reverse proxy/firewall của OPS-05
  (DEC-025) không được thêm route hoặc cổng cho MLflow.
- Metric ghi: PR-AUC, precision, recall, F1, alert rate, ROC-AUC phụ,
  amount-weighted recall và confusion matrix theo split temporal; không ghi Accuracy.
- Lý do: không dùng chung database ứng dụng để migration MLflow không lẫn với
  `schema_migrations`; project riêng tránh sửa file compose đang dùng cho demo;
  tag SHA giúp đối chiếu registry với model runtime khi rollback.
- Ảnh hưởng: không đổi API contract, schema ứng dụng, feature hay threshold. API
  vẫn đọc model từ `ml/artifacts` (DEC-020); dùng registry để triển khai là việc
  sau. Lỗi MLflow không xóa artifact local nhưng script trả exit code 3.

## DEC-022 - Script đổi tham số cấu hình service

- Ngày: 2026-11-17. Trạng thái: Accepted (2026-12-21: leader Hảo chấp nhận; 34 test, dùng trong OPS-05 trên VM).
- `scripts/fraudshield-config.sh` là cách vận hành chuẩn để đổi tham số runtime
  trong `infra/.env.api` và `infra/.env.demo`: `show`, `get`, `set`, `validate`,
  `history`, `rollback`. Chỉ cho phép danh sách khóa cố định: hai ngưỡng demo,
  `API_PORT`, `WEB_PORT`, `WEB_BIND_ADDRESS`, `PUBLIC_API_URL`, `WEB_ORIGINS`.
- Mỗi lần `set` kiểm tra kiểu/khoảng giá trị và ràng buộc chéo (block > review,
  hai cổng khác nhau, cảnh báo origin/URL lệch), khóa bằng thư mục lock, backup
  cả hai file vào `infra/config-backups/<id>/` (mode 700), ghi atomic mode 600 và
  log `user`, giá trị cũ/mới vào `changes.log`. `--apply` chỉ recreate container
  bị ảnh hưởng rồi kiểm tra health. `POSTGRES_PASSWORD` không bao giờ hiển thị
  hay đổi vì phải khớp volume database.
- Không đổi API contract, schema, mặc định Compose hay ngưỡng đã chốt trong
  DEC-021. Đổi ngưỡng bằng script chỉ áp dụng cho cấu hình local bị Git ignore;
  ngưỡng mặc định của repo vẫn chỉ đổi qua quyết định mới.

## Chốt review contract MVP 2026-11-04

Leader Hảo (`nguyenvanhaone-boop`) chấp nhận DEC-011 đến DEC-021 dựa trên rà
soát kỹ thuật trong [CONTRACT_REVIEW.md](CONTRACT_REVIEW.md), AI review
2026-10-24 và release check 2026-11-04. Owner Backend (`hiep-hiep186`) và AI
(`BauThai04`) không ký riêng; leader quyết định miễn bước này để chốt MVP.
Không đổi API contract, migration, feature hoặc threshold khi chốt. Thay đổi
sau mốc này vẫn theo quy tắc review trong AGENTS.md.

## Rà soát triển khai 2026-10-09

Đã đối chiếu contract/schema trong [CONTRACT_REVIEW.md](CONTRACT_REVIEW.md).
Sửa tài liệu ARCHITECTURE cho đúng endpoint feedback và các bảng thực tế;
không đổi runtime contract, migration, feature hoặc threshold. Các quyết định
Proposed khi đó chờ leader/owner xác nhận (đã chốt 2026-11-04, mục trên).

## DEC-021 - Opt-in simulated decisions, persisted alerts and measured ingest latency

- Date: 2026-10-07. Status: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- `DECISION_POLICY=disabled` preserves null decisions by default. Explicit `demo`
  mode requires `DEMO_REVIEW_THRESHOLD`; optional `DEMO_BLOCK_THRESHOLD` must be
  greater. Finite values in [0,1] only; invalid configuration fails startup.
  Decisions compare the unrounded model score and store policy/version/thresholds
  with each result. Replays and historical rows never acquire a new decision.
- `/api/alerts` lists persisted REVIEW/BLOCK_SIMULATED transactions across model
  versions, newest first, bounded/paginated; `/api/alerts/{transaction_id}` reads
  one. Each transaction is its own stable alert identity, so creation is atomic
  with ingestion/idempotency. Existing feedback/audit endpoints handle resolution.
  Migration 004 adds a partial index; no old migrations or scores are rewritten.
- `demo-service.sh init` writes an ignored demo config: review uses the LightGBM
  validation threshold 0.0011758743211919232; block 0.5 is an illustrative demo
  cutoff, NOT optimized/calibrated or approved banking policy. Synthetic test
  scenarios demonstrate decisions, not model quality. No real money is blocked.
- `/api/metrics.latency` uses at most 1000 successful HTTP 201 ingest timings per
  API process since startup, nearest-rank p95; includes auth/scoring/database,
  excludes transport/WebSocket latency, errors and replays. Live acceptance
  separately reports sequential loopback HTTP round trips and WS reconnect time.
- MVP uses synchronous scoring and 2-second WS snapshots per DEC-004. Redis,
  independent workers and MLflow remain follow-up infrastructure; not required to
  demonstrate the current bounded end-to-end flow.

## DEC-019 - Baseline reason codes trong response API

- Ngày: 2026-09-30. Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- Response giao dịch thêm `risk_score` (0–100, chỉ để hiển thị) và
  `reason_codes`; reason codes lấy ba đóng góp dương lớn nhất của Logistic
  baseline sau preprocessing, sắp xếp ổn định theo độ lớn rồi tên feature.
- `decision` vẫn là `null`, `score_semantics` vẫn là
  `uncalibrated_ranking_score`, không áp dụng threshold để approve/review/block.
  Reason codes mô tả đóng góp vào ranking, không phải nguyên nhân nhân quả.
- Các bản ghi cũ không có hai trường mới được đọc tương thích với
  `risk_score = model_score * 100` và danh sách reason codes rỗng. Không đổi
  schema PostgreSQL, transaction payload, idempotency hoặc LightGBM offline
  artifact/TreeSHAP contract.

## DEC-020 - Chế độ LightGBM runtime có cấu hình và fail-closed

- Ngày: 2026-09-30. Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- API mặc định `SCORING_MODEL=baseline`. Chế độ `SCORING_MODEL=lightgbm` dùng
  image target riêng có package LightGBM và mount read-only
  `ml/artifacts/lightgbm_v1.{json,txt}`; `infra/compose.lightgbm.yaml` cung
  cấp cấu hình này. Artifact được kiểm SHA-256, feature order, split,
  preprocessor và objective trước khi nhận traffic.
- LightGBM runtime lưu score, risk score, TreeSHAP reason codes và explanation
  vào `score_result`; replay trả nguyên bản ghi đã lưu, không rescoring. Giao dịch
  cũ từ baseline vẫn đọc được sau khi đổi model; đổi lại baseline không sửa dữ
  liệu LightGBM đã lưu.
- `decision` và `operational_threshold` vẫn là `null`; thiếu package, artifact
  hoặc metadata làm startup thất bại, không tự fallback âm thầm.

## DEC-018 - Tách dependency LightGBM offline khỏi runtime baseline

- Ngày: 2026-09-30. Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- `fraud_ml` chỉ tải `LightGBMScorer` khi caller offline thực sự yêu cầu; API
  realtime hiện dùng Logistic baseline nên không cần cài LightGBM trong image
  backend. Hai export LightGBM vẫn giữ nguyên qua lazy import để các script ML
  và test có dependency `lightgbm` tiếp tục dùng cùng API Python.
- Lý do: image API phải khởi động được với bộ dependency runtime tối thiểu;
  LightGBM artifact/TreeSHAP là phần huấn luyện và giải thích offline, chưa
  được nối vào scoring API. Không thay model, score semantics, threshold hoặc
  contract HTTP.

## DEC-017 - LightGBM model v1 và đánh giá temporal

- Ngày: 2026-09-30. Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- ML-04 dùng cùng `temporal_split_v1` và `preprocessor_v1` với baseline; không
  dùng `isFraud` làm feature, loại `isFlaggedFraud`, balances và account IDs.
  Stress slice 719–743 chỉ để kiểm tra phản ứng.
- Cấu hình reproducible: LightGBM 4.7.0, seed 42, 4 threads, 300 boosting
  rounds tối đa, learning rate 0.05, 7 leaves, min data 100, L2=1,
  `scale_pos_weight=1`, early stopping 40 rounds theo validation average
  precision. Best iteration 154.
- Threshold chọn trên validation với recall floor 80%, không tune lại sau khi
  mở test. PR-AUC validation/test 0.340137/0.238533, cao hơn Logistic baseline
  5.31x/2.16x. Đây vẫn là ranking score chưa calibration và chưa đổi API,
  decision hoặc operational threshold.
- Artifact model text/JSON chỉ tạo local trong `ml/artifacts/`, không commit.
- Test đã được mở ở lần chạy sơ bộ; final run là development comparison,
  không phải đánh giá trên holdout chưa từng xem. Lịch sử thử nghiệm ghi trong
  `ml/reports/ml04_experiments.md`; cần holdout mới cho tuyên bố chất lượng tiếp.

## DEC-016 - Simulator synthetic-v1 qua API hiện tại

- Ngày: 2026-09-24. Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- CLI Python standard library tạo tối đa 1000 giao dịch giả lập, hỗ trợ dry-run,
  seed/run-id, step tăng mỗi 10 dòng, khoảng nghỉ 0,1-60 giây. Payload giữ đúng
  transaction_id/step/type/amount. Không đổi schema/API/model/threshold.
- Generator dùng SHA-256 theo version/seed/index để giữ nguyên prefix khi tăng
  count; ID sim-{run_id}-{index}. Cùng cấu hình/version và run-id cho phép replay
  idempotent. Mixed thêm một TRANSFER lớn mỗi 10 dòng, không gán nhãn gian lận.
- Đăng nhập analyst bằng cookie bộ nhớ, gửi header hiện hành và logout khi xong.
  Password nhập kín hoặc đọc file credential local đã được phê duyệt ở DEC-011/015;
  không nhận password qua argv, không thực thi file như shell, không in secrets.
- Retry có giới hạn cho lỗi mạng/500/502/503/504, giữ nguyên payload/ID, chờ 1/2/4
  giây; lỗi quyền/validation/conflict/rate-limit dừng ngay. Summary đếm kết quả
  đã xác nhận, không tuyên bố lỗi mạng đồng nghĩa chưa lưu. HTTP chỉ loopback,
  remote dùng HTTPS/tunnel, không follow redirect.
- Bản đầu chỉ synthetic, chưa replay CSV PaySim, đo tải/latency hoặc queue.
  Dữ liệu không dùng để đánh giá chất lượng mô hình. Ubuntu VM còn chờ nghiệm thu.

## DEC-015 - Session và phân quyền cho dashboard demo

- Ngày: 2026-09-24. Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- Migration 003 thêm app_users, auth_sessions, login_attempts và audit_logs.actor_verified. Mật khẩu băm scrypt có salt; token ngẫu nhiên 32 byte chỉ lưu SHA-256 trong database. Phiên hết hạn sau 8 giờ, không tự gia hạn; đăng xuất thu hồi phiên ở máy chủ.
- POST /api/auth/login, GET /api/auth/me, POST /api/auth/logout. Cookie HttpOnly, SameSite=Strict; COOKIE_SECURE=true khi dùng HTTPS, false chỉ cho HTTP local. Client gửi credentials=include; request ghi phải có X-Requested-With: FraudShield và Origin nếu có phải trong WEB_ORIGINS. Web/API phải cùng site; localhost và 127.0.0.1 không được trộn.
- Các API dữ liệu và WebSocket yêu cầu phiên hợp lệ. Viewer chỉ đọc; analyst được ingest và lưu feedback. API đọc lại active/role mỗi request, WS mỗi snapshot. Health và tài liệu OpenAPI vẫn công khai. Giới hạn login dùng PostgreSQL: 10 lần/tài khoản và 50 lần/IP trong cửa sổ 15 phút, tính cả lần thành công; không tin X-Forwarded-For.
- Feedback không nhận actor từ client; server ghi username và actor_verified=true. assigned_to phải là analyst đang hoạt động. Migration giữ audit cũ với actor_verified=false; không xác nhận ngược danh tính tự khai. Không thay score, model hoặc decision=null.
- UI có login/logout, nhận xử lý bằng tài khoản hiện tại, quyền chỉ xem và error boundary. Các lời gọi psycopg đồng bộ chạy trong sync endpoint/threadpool để không chặn event loop; chưa chuyển toàn backend sang async driver.
- Chỉ demo local: chưa MFA, tự đăng ký, khôi phục mật khẩu, giao diện quản trị hoặc audit chống sửa bởi DB admin. Không bật truy cập public. Không có credential mặc định trong Git.

Các quyết định đã chấp nhận không được thay đổi âm thầm. Thêm mục mới nếu cần thay đổi hoặc thay thế quyết định cũ.

## DEC-001 — Context chung nằm trong repository

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Git repository, `AGENTS.md` và thư mục `docs/` là nguồn sự thật chung cho cả hai máy và cả hai phiên Codex.
- **Lý do:** Lịch sử chat của từng người có thể khác nhau; context cần được version hóa cùng code.

## DEC-002 — Phạm vi là đồ án mô phỏng

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Chỉ dùng dữ liệu công khai/mô phỏng và chỉ mô phỏng quyết định chặn.
- **Lý do:** Không có quyền truy cập dữ liệu hay hạ tầng ngân hàng thật.

## DEC-003 — PaySim và temporal split

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Dùng PaySim làm dữ liệu chính; chia tập theo thời gian; Logistic Regression là baseline và LightGBM là model chính.
- **Lý do:** Dữ liệu có ngữ nghĩa giao dịch phù hợp và mô hình cây phù hợp dữ liệu bảng mất cân bằng.

## DEC-004 — Kiến trúc realtime vừa sức nhóm 2 người

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** FastAPI + WebSocket + PostgreSQL; Redis Streams được thêm sau khi bản end-to-end đơn giản chạy ổn định.
- **Lý do:** Giữ được yếu tố realtime mà không tạo quá nhiều microservice ở MVP.

## DEC-005 — Feature policy cho model PaySim v1

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Model chính chỉ dùng trường có tại thời điểm quyết định: thời gian từ `step`, `type`, `amount` và đặc trưng hành vi được tính từ quá khứ. Không dùng trực tiếp nhãn, `isFlaggedFraud`, mã tài khoản raw hoặc bốn trường balance của PaySim.
- **Lý do:** `newbalance*` là hậu giao dịch; dataset ghi rõ giao dịch fraud bị hủy nên các trường balance có thể chứa artifact của simulator. ID chỉ được dùng để tính rolling feature trước thời điểm hiện tại.
- **Ảnh hưởng:** Loader vẫn giữ đủ 11 cột cho EDA, nhưng feature guard sẽ chặn các raw field không an toàn khỏi pipeline model realtime.

## DEC-006 — Temporal split v1 và stress slice

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Chọn ranh giới theo số dòng tích lũy gần 70/15/15 nhưng không cắt đôi cùng một `step`: train 1–323, validation 324–377, test 378–718. Step 719–743 là stress/artifact slice riêng, không dùng chọn model, threshold hoặc headline metric. Preprocessing chỉ fit trên train.
- **Lý do:** Chia 70/15/15 theo số lượng step làm train chiếm hơn 95% số dòng. Phần đuôi 719–743 chỉ có 296 fraud và không có legitimate, nên không phải holdout vận hành hợp lệ.
- **Ảnh hưởng:** ML-03 trở đi phải đọc `ml/config/temporal_split_v1.json`, giữ prevalence gốc của validation/test, không random split và không fit preprocessing ngoài train.

## DEC-007 — Logistic Regression baseline v1

- **Ngày:** 2026-08-16
- **Trạng thái:** Accepted
- **Quyết định:** Baseline dùng scikit-learn `LogisticRegression` với solver `newton-cholesky`, L2 và class weight tính riêng từ train. `fit_intercept=False` vì preprocessor giữ đủ 5 cột one-hot loại giao dịch; mỗi category có hệ số nền riêng và không tạo cột intercept phụ thuộc tuyến tính. Model được xuất thành JSON nhỏ gồm hệ số, intercept bằng 0, feature contract và metadata để scoring bằng NumPy mà không cần pickle. Ngưỡng baseline tạm thời được chọn trên validation theo recall tối thiểu 80% rồi áp dụng nguyên trạng cho test.
- **Lý do:** Train có 4,46 triệu dòng nhưng chỉ 10 feature; solver này phù hợp trường hợp số mẫu lớn hơn nhiều số feature và chạy được trên máy 16 GB. JSON nhỏ dễ kiểm tra, version hóa và tích hợp worker hơn artifact nhị phân.
- **Ảnh hưởng:** Score của model có class weight dùng để xếp hạng rủi ro, chưa được tuyên bố là xác suất đã hiệu chỉnh. `ML-05` sẽ chốt risk score và ngưỡng vận hành cuối; mọi đánh giá ML-03 vẫn dùng split/preprocessor v1 và không tune trên test/stress.

## DEC-008 - JSON contract dùng LF trên mọi hệ điều hành

- Ngày: 2026-09-20
- Trạng thái: Accepted
- Quyết định: Git checkout `ml/config/*.json` dùng LF; các writer JSON của ML-02/03 và preprocessor ghi UTF-8 với newline LF tường minh. SHA-256 vẫn tính theo byte, không bỏ qua kiểm tra contract.
- Bằng chứng: đổi LF sang CRLF của hai file hiện tại tái tạo chính xác cả hai hash cũ trong baseline: temporal `64C2545A...` và preprocessor `BE297B8A...`. Cập nhật metadata sang hash LF `6EB7A12E...` và `5070F61D...`.
- Ảnh hưởng: không thay nội dung split/preprocessor, hệ số model, threshold hoặc metrics; không huấn luyện lại. Quy ước áp dụng cho JSON contract, không thay cách hash dataset CSV.
## DEC-009 - Linux là đích triển khai chính

- Ngày: 2026-09-20
- Trạng thái: Accepted
- Quyết định: Ubuntu 24.04 là host nghiệm thu; web dùng vinext Node standalone, Vite không nạp Cloudflare/Sites plugin. Có Compose riêng cho dashboard, user node, loopback mặc định, restart policy và log rotation.
- Phạm vi: API/model contract, mô hình và threshold không đổi. File Cloudflare/D1 cũ không được runtime web sử dụng; còn lưu để tham khảo theo `docs/LEGACY.md`, không phải PostgreSQL nghiệp vụ.
- Ưu tiên: triển khai, shell script cấu hình, healthcheck, log, phục hồi và model lifecycle trước graph/đồ họa nâng cao. Test HTTP dùng build handler trực tiếp; smoke container cần chạy trên Linux.
- Giới hạn: Docker build và cài sạch dependency chưa xác minh do giới hạn mạng/socket và lỗi duyệt quyền tự động; không đánh dấu full stack hoàn thành.

## DEC-010 - Bootstrap Ubuntu VM cho dashboard

- Ngày: 2026-09-22
- Trạng thái: Accepted
- Quyết định: script bootstrap dành cho Ubuntu 24.04 VM sử dụng Git, OpenSSH và gói Ubuntu `docker.io`/`docker-compose-v2`; nếu Docker và Compose đã có thì giữ nguyên. Không trộn Docker CE với gói Ubuntu. Node/Python trên host không bắt buộc khi chỉ chạy dashboard container.
- Ảnh hưởng: không tự thay đổi firewall, quyền Docker socket hoặc nhóm của user; dùng sudo cho thao tác Docker khi cần. Truy cập dashboard từ Mac qua SSH tunnel, giữ bind loopback.

## DEC-011 - API baseline đồng bộ và PostgreSQL

- Ngày: 2026-09-24
- Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- Quyết định: FastAPI nhận transaction_id, step, type, amount; validate và canonical hóa amount thành chuỗi hai chữ số thập phân. Chấm điểm bằng artifact/preprocessor ML-03 đã kiểm hash; lưu payload và toàn bộ score_result cùng timestamp trong PostgreSQL. Primary key đảm bảo idempotency dưới concurrency: 201 khi mới, 200 khi replay, 409 khi cùng ID khác payload.
- Giới hạn: score là uncalibrated_ranking_score, scoring_mode=baseline_demo, decision=null. Không dùng threshold baseline làm quyết định nghiệp vụ; không thay model/feature contract. API list/detail và live/ready có sẵn; queue, WebSocket, alerts và dashboard integration chưa có.
- Vận hành: Python 3.12 và PostgreSQL 16 qua Compose riêng, API non-root, loopback, healthcheck/restart/log rotation, volume database bền vững. Migration có advisory lock/checksum; integration test dùng database tmpfs độc lập. Credential tạo ngẫu nhiên trong file Git ignore mode 600.
- Bằng chứng: 23 integration test đạt trên Docker Desktop ARM64, API smoke đạt; chưa xác nhận Ubuntu VM hoặc CI remote.

## DEC-012 - Dashboard nối API baseline qua REST và WebSocket snapshot

- Ngày: 2026-09-24
- Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- Quyết định: Dashboard dùng `GET /api/dashboard` để tải snapshot và `/ws/events` để nhận lại cửa sổ 100 giao dịch mới nhất mỗi 2 giây. WebSocket gửi lại snapshot đầy đủ thay vì yêu cầu Redis/worker, vì API hiện là luồng đồng bộ một process. Khi mất socket, client giữ dữ liệu cuối, polling REST tạm thời và tự reconnect với backoff.
- Giới hạn: chỉ nối trang Tổng quan/Giao dịch; Cảnh báo, feedback, metrics và các quyết định APPROVE/REVIEW/BLOCK vẫn chưa được bật. Score hiển thị là `uncalibrated_ranking_score`, không phải xác suất hoặc quyết định nghiệp vụ.
- Bảo vệ: CORS và WebSocket origin chỉ cho localhost/dev origins; API URL có thể cấu hình qua `PUBLIC_API_URL`. API snapshot dùng repeatable-read và giới hạn 100 dòng.

## DEC-013 - Đánh giá offline và danh sách xem xét từ dữ liệu thật

- Ngày: 2026-09-24
- Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- Quyết định: `GET /api/metrics` cung cấp kết quả validation/test trong artifact ML-03 đang được API tải. Ngưỡng trong response chỉ là ngưỡng đánh giá offline; p95=null do chưa đo. Không trình bày kết quả LightGBM giả.
- `GET /api/review-candidates?limit=100` trả tối đa 100 giao dịch cùng model_sha256 với artifact đang chạy, sắp xếp score giảm dần rồi thời gian/ID giảm dần. operational_threshold=null, không lọc bằng ngưỡng baseline và không sinh alert/decision. Đây là danh sách ưu tiên xem xét, không thay thế API alerts nghiệp vụ.
- Giao diện `/alerts` dùng danh sách này và polling mỗi 5 giây; `/alerts/{id}` dùng ID giao dịch để tải kết quả thật. ID cũ như AL-demo sẽ hiển thị không tìm thấy. Bỏ badge cảnh báo 7, reason codes và lưu analyst giả. Feedback/audit cần API và migration riêng trong API-02.
- Runtime web: sidebar và liên kết xem xét dùng anchor HTML (PageLink) do next/link của vinext beta.2 lỗi RSC transition trên browser; điều hướng tải lại document. Không đổi framework/dependency trong task này.

## DEC-014 - Phản hồi analyst và audit theo giao dịch

- Ngày: 2026-09-24
- Trạng thái: Accepted (leader Hảo chốt 2026-11-04, owner Backend/AI không ký riêng; xem CONTRACT_REVIEW.md).
- Contract: GET/PUT `/api/transactions/{id}/feedback`, GET `/api/audit` với transaction_id tùy chọn, limit 1–100, before_id để phân trang theo ID. Feedback ban đầu có version=0, status=NEW; PUT ghi đủ status, assigned_to, conclusion, note, actor, expected_version và request_id UUID.
- Workflow: NEW/INVESTIGATING không có conclusion; INVESTIGATING/RESOLVED cần assigned_to; RESOLVED cần FRAUD hoặc LEGITIMATE và ghi chú. Cho phép sửa/reopen với version hiện tại và ghi lịch sử mới. Kết luận thủ công không thay score_result hoặc decision của model.
- Lưu trữ: migration 002 thêm analyst_feedback/audit_logs; runner áp dụng mọi migration theo thứ tự và kiểm checksum. Khóa row giao dịch để serialize update đầu tiên/cạnh tranh; version cũ trả 409. Request UUID trùng cùng payload trả kết quả cũ, khác payload trả 409. Feedback và audit ghi cùng SQL transaction, audit lỗi thì rollback toàn bộ.
- Giao diện: bản đang nhập không bị polling ghi đè; khi 409 giữ draft và yêu cầu tải bản mới chủ động. Lỗi mạng giữ request_id để thử lại an toàn. Audit polling 5 giây, hiển thị trước/sau và tên người thao tác.
- Giới hạn: actor/assigned_to là tên tự khai, chưa có đăng nhập/phân quyền. Audit chỉ append qua API nhưng không chống sửa trực tiếp bởi tài khoản database. Không tự tạo cảnh báo/threshold; dữ liệu chỉ là demo.

## Mẫu quyết định mới

```md
## DEC-XXX — Tên quyết định

- Ngày: YYYY-MM-DD
- Trạng thái: Proposed | Accepted | Superseded
- Quyết định:
- Lý do:
- Ảnh hưởng:
```
