# Shared Task Board

Quy ước trạng thái: `TODO`, `DOING`, `BLOCKED`, `DONE`, `DROPPED` (bỏ khỏi phạm vi, có quyết định trong DECISIONS).

## Mốc hiện tại: Kế hoạch nhóm 4 người

- `CI-02` (DONE, 2026-10-08): cập nhật checkout v5, setup-node v6 và setup-python v6 dùng runtime Node.js 24; giữ Node ứng dụng theo `.nvmrc` và Python 3.12. Xác minh bằng workflow Linux validation sau push.

- `FIX-ML-01` (DONE): chuẩn hóa JSON contract về LF và sửa hash baseline đã xác minh chỉ khác CRLF/LF; giữ kiểm tra SHA-256 nghiêm ngặt.

- `SETUP-06` (DONE, leader): lập danh sách công cụ/thư viện và hướng dẫn macOS, Ubuntu, Windows WSL tại `docs/SETUP.md`. Việc xác minh trên máy từng thành viên vẫn thuộc `SETUP-05`.
- `LINUX-01` (DONE, leader + Linux/MLOps): chuyển repo sang Linux-first; có host check, runbook và ranh giới triển khai tại `scripts/linux-check.sh`, `docs/LINUX.md` và `infra/README.md`.
- `LINUX-02` (DONE, leader): dashboard Node standalone/Compose đã build và healthy trên Ubuntu; smoke 3 route đạt. Ngày 2026-10-07 xác nhận lại web healthy sau VM resume, cấu hình `PUBLIC_API_URL=http://127.0.0.1:8100` và LightGBM API healthy qua SSH/Guest Tools.

| ID | Công việc | Owner | Trạng thái | Tiêu chí hoàn thành |
|---|---|---|---|---|
| SETUP-01 | Xác nhận 4 thành viên và quyền repository | Leader | DOING | Hảo, BauThai04, hiep-hiep186 và Hoanglv253 clone/pull/push được |
| SETUP-02 | Chuẩn hóa context cho Codex trong repository | Cả hai | DONE | Có `AGENTS.md` và bộ tài liệu trong `docs/` |
| SETUP-03 | Chốt tên 4 thành viên và trách nhiệm | Leader | DONE | Có trong `PLAN.md` và `docs/TEAM.md` |
| SETUP-04 | Chốt API transaction schema v1 | Leader + Backend | DONE (leader chốt contract/schema 2026-11-04, owner không ký riêng) | Có contract demo trong backend/README.md và DEC-011; chờ review |
| SETUP-05 | Chạy project hiện tại và xác nhận môi trường | Linux/MLOps | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; đã tái lập qua FINAL-02 Ubuntu VM 2026-10-09, FINAL-04 WSL2 2026-11-09 và OPS-05 VM 2026-12-15 theo `docs/SETUP.md`/`docs/HOST_SERVICE.md`) | Có hướng dẫn chạy tái lập được |

## P0 - Nghiệm thu Linux

Minh chứng người dùng ngày 2026-09-24: Ubuntu đã replay 12/12 giao dịch sau
restart API; web healthy và smoke 3 route đạt. Bản web mới đã trả /api/config
đúng API 8100; kiểm tra trực tiếp Chrome xác nhận hao2, realtime và đủ 12 ID
sim-ubuntu-01 qua SSH tunnel 3100/8100. API health live/ready đều đạt.
Sau bước restart PostgreSQL/API do người dùng thực hiện và báo ready, agent
kiểm tra health và tải lại dashboard: đủ 12 giao dịch, dữ liệu hiển thị không
đổi, phiên hao2 và realtime hoạt động. Chưa nghiệm thu reboot VM hoặc full MVP.

| ID | Công việc | Owner | Trạng thái |
|---|---|---|---|
| OPS-01 | VM Ubuntu, tài khoản vận hành, SSH và cổng dịch vụ | Hoanglv253 | DOING (SSH alias/tunnel xác nhận; reboot acceptance 2026-10-07 đạt, chờ team review) |
| OPS-02 | Cấu hình full stack API/worker/PostgreSQL/Redis/MLflow | Hảo + các owner | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; API/web/PostgreSQL + MLflow (MLOPS-02) + Prometheus/Grafana (MLOPS-03) chạy trên Ubuntu VM 2026-12-15; Redis/worker ngoài phạm vi theo DEC-026) |
| OPS-03 | Log, healthcheck, restart, lưu dữ liệu và rollback model | Hoanglv253 + các owner | DOING (backup, rollback, healthcheck và reboot persistence đạt; operator/team review còn lại) |
| OPS-04 | Tái triển khai trên Ubuntu sạch, ghi số liệu và minh chứng | Hảo | DOING (fresh source checkout + tmpfs Compose trên Ubuntu VM đạt; 2026-12-21: chưa có máy Ubuntu sạch ngoài VM hiện tại, ghi là giới hạn trong báo cáo; WSL không tính) |
| WEB-QA | Sửa các lỗi hooks/accessibility cũ của giao diện | Owner từng module | DONE (2026-09-30: AlertCard time updates moved out of render; WebSocket cleanup/reconnect hardened; form labels, overlay, cards and theme toggle accessibility/purity fixed; lint/typecheck/build pass) |

## P0 – MVP

Cột Owner ghi người đã thực hiện. ML-01 đến ML-05 do Hảo làm trước khi phân công
nhóm 4 người; từ đó `ml/` thuộc `BauThai04` (xem `docs/TEAM.md`).

| ID | Công việc | Owner | Trạng thái |
|---|---|---|---|
| ML-01 | EDA PaySim và data dictionary | Hảo | DONE |
| ML-02 | Temporal split và preprocessing pipeline | Hảo | DONE |
| ML-03 | Logistic Regression baseline | Hảo | DONE |
| ML-04 | LightGBM model v1 | Hảo | DONE (LightGBM v1 đạt PR-AUC validation/test 0,3401/0,2385; artifact local và báo cáo đã tạo; model file không commit) |
| ML-05 | Threshold và reason codes | Hảo | DONE (người dùng xác nhận hoàn tất phạm vi ML offline: threshold validation, risk policy utility và TreeSHAP; calibration/operational threshold và tích hợp API còn riêng) |
| SIM-01 | Transaction simulator | Hảo | DONE (local và Ubuntu simulator 23/23; PaySim live 12/12 created trên Ubuntu và replay cùng run-id đạt 0 created, 12 replayed; payload chỉ whitelist step/type/amount) |
| API-01 | Transaction ingestion API | hiep-hiep186 | DONE (baseline ingest/idempotency/auth và reason codes đã tích hợp; 91 Docker tests + 48 subtests đạt; leader chốt contract/schema 2026-11-04, owner không ký riêng) |
| API-02 | Alert và feedback API | hiep-hiep186 | DONE (feedback/audit và alert persisted REVIEW/BLOCK_SIMULATED đã có; leader chốt contract/schema 2026-11-04, owner không ký riêng) |
| DB-01 | Schema và migration | hiep-hiep186 | DONE (001 transactions, 002 feedback/audit, 003 auth, 004 alert index; leader chốt contract/schema 2026-11-04, owner không ký riêng) |
| RT-01 | Scoring worker | BauThai04 + hiep-hiep186 | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; chấm điểm đồng bộ trong API, chuyển baseline/LightGBM lúc chạy, demo policy và quyết định được lưu; hàng đợi Redis/worker ngoài phạm vi theo DEC-026) |
| RT-02 | WebSocket event stream | hiep-hiep186 | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; snapshot 2 giây, origin guard, reconnect backoff 1–15 s, heartbeat 10 s, REST fallback 5 s; WebSocket 101 qua Nginx trên VM 2026-12-15) |
| WEB-01 | Dashboard KPI và biểu đồ | Hảo + hiep-hiep186 | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; Tổng quan/Giao dịch/Alerts/Metrics nối API, kiểm tra qua tunnel và qua Nginx trên VM 2026-12-15) |
| WEB-02 | Bảng giao dịch và bộ lọc | hiep-hiep186 | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; lọc ID/loại, giới hạn 6 dòng ở Tổng quan, thẻ mobile/bảng desktop, lọc Alerts theo ID/quyết định) |
| WEB-03 | Chi tiết cảnh báo và analyst workflow | hiep-hiep186 | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; luồng ingest → alert/TreeSHAP → nhận xử lý → kết luận → audit và reload đạt trên Ubuntu 2026-10-07) |
| UI-07 | Responsive và visual QA | Hảo | DONE (2026-10-08: kiểm tra desktop 1280x900 và mobile 390x844 qua SSH tunnel; sửa bố cục header/menu mobile, không tràn ngang; web rebuild healthy) |
| UI-08 | Demo walkthrough | Hảo | DONE (2026-10-08: acceptance-6b6d392f8453 chạy 60 created/60 replayed; browser walkthrough scoring → alert → TreeSHAP → nhận xử lý → kết luận LEGITIMATE → audit và reload đạt) |
| UI-09 | Làm lại UI/UX theo mẫu analyst console | Hảo | DONE (2026-10-24: PR #1 merge; walkthrough với API + PostgreSQL thật qua Chrome đạt; 2026-10-26: bổ sung quick presets kịch bản demo 1-click, gợi ý ghi chú nhanh ở FeedbackPanel, nâng cấp KPI/ScoreMeter/TreeSHAP/Confusion Matrix theo chuẩn FinTech Enterprise; lint/typecheck/build/render đạt) |
| QA-01 | End-to-end test | Hảo + cả nhóm | DONE (2026-11-04 trên Mac: API Docker 111 + 48 subtests, ML 124, simulator 24, web lint/typecheck/build/render và release-check PASS; trước đó: Ubuntu Docker 111 passed + 48 subtests, ML 124, simulator 24, web lint/typecheck/build/render; CI đã chạy API/web và bổ sung ML/simulator; live UI và reboot/fresh-db acceptance đạt; leader chốt contract/schema 2026-11-04, owner không ký riêng) |
| QA-02 | Model evaluation và latency test | BauThai04 + Hoanglv253 | DONE (2026-11-09 WSL2: soak 4 × 1000 giao dịch, 0 lỗi, RAM ổn định; máy ngủ giữa chừng nên tải liên tục khoảng 65 phút chia hai đoạn — xem `docs/reports/2026-11-09-wsl-check.md`; trước đó: 2026-10-09: 120 giây, 8 client paced: 4744 created, 0 lỗi, 39.53/s, p95 91.46 ms. 2026-10-24: capacity step-load 1→32 client, 0 lỗi, trần ~130/s tại 4 client p95 40 ms, 32 client p95 346 ms — xem `docs/reports/2026-10-24-capacity.md`; ML 124 test đạt. Còn soak dài hạn) |
| DOC-01 | Hướng dẫn chạy và tài liệu bàn giao | Hảo + cả nhóm | DOING (runbook, project report, contract review, defense walkthrough và source/model checksum candidate đã cập nhật; cần review nhóm) |

## Hoàn thiện Topic 14 – MLOps services (sau v1.0.0)

Review 2026-11-17: phần ứng dụng đã xong; phần dịch vụ MLOps và vận hành Linux
mà Topic 14 chấm còn mỏng. Đề môn yêu cầu shell script đổi tham số cấu hình
service và trừ 1,0 điểm nếu thuyết trình tiếng Việt. Làm theo thứ tự dưới đây.

| ID | Công việc | Owner | Trạng thái | Tiêu chí hoàn thành |
|---|---|---|---|---|
| MLOPS-01 | Script đổi tham số cấu hình service | Hảo + Hoanglv253 | DONE (2026-11-17: `scripts/fraudshield-config.sh`, DEC-022; 29 test bash 3.2/5, chạy thật set/rollback --apply trên stack) | show/set/validate/history/rollback, kiểm tra giá trị, backup, change log, apply + healthcheck |
| MLOPS-02 | MLflow tracking + model registry | BauThai04 + Hoanglv253 | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; DEC-023 Accepted; MLflow 3.15.2 + PostgreSQL riêng, run LR/LightGBM trên PaySim temporal split, `lightgbm_v1` cùng SHA với model API; chạy lại trên Ubuntu VM 2026-12-15, log baseline + LightGBM và registry v1, xem HANDOFF 2026-12-15) | MLflow trong Compose (PostgreSQL backend, artifact volume); log run LR/LightGBM; đăng ký `lightgbm_v1`; ghi DECISIONS |
| MLOPS-03 | Monitoring Prometheus + Grafana | Hoanglv253 + hiep-hiep186 | DONE (2026-12-21: leader Hảo chấp nhận, owner không ký riêng; DEC-024 Accepted; `GET /metrics`, Prometheus/Grafana provisioning, `scripts/monitoring-service.sh`; trên Ubuntu VM 2026-12-15 target fraud-api/node/prometheus UP, Grafana chạy, xem HANDOFF 2026-12-15) | API xuất metrics Prometheus; dashboard Grafana p95 latency, throughput, tỷ lệ cảnh báo, CPU/RAM |
| OPS-05 | systemd, Nginx reverse proxy, ufw, user service | Hoanglv253 | DONE (2026-12-15 nghiệm thu VM: verify 16/16, reboot test đạt; 2026-11-20, branch `feat/ops-05-systemd-nginx`: `scripts/fraudshield-host.sh`, mẫu `infra/systemd/` + `infra/nginx/`, DEC-025, runbook `docs/HOST_SERVICE.md`; 42 test + shellcheck + `nginx -t` (`/metrics` 404, login `limit_req`, XFF theo IP thật) + `systemd-analyze verify` đạt trong container Ubuntu 24.04; 2026-12-15 nghiệm thu trên Ubuntu 24.04 VM: install đạt sau khi sửa `Dockerfile.api` (chmod mã nguồn cho user `app`), verify 15/16 → sửa key WebSocket của check, test 43/43; verify lại 16/16; reboot → service tự lên sau ~1 phút, mọi container healthy) | Stack tự chạy khi boot; Nginx trước web/API; ufw chỉ mở cổng cần; user/group riêng, quyền file đúng |
| DOC-02 | Slide và kịch bản thuyết trình tiếng Anh | Hảo + cả nhóm | DOING (2026-11-22: `docs/presentation/SLIDES_EN.md` 17 slide gồm slide riêng cho systemd/Nginx/ufw, MLflow, Prometheus/Grafana theo code đã merge (PR #13/#14/#15); `SCRIPT_EN.md` 14:30 chia người nói, demo 5:00 có MLflow + Grafana + đổi ngưỡng bằng `fraudshield-config.sh`; `QA_EN.md` 21 câu. Còn: nhóm review, tập dượt và chụp ảnh MLflow/Grafana, ảnh systemd/ufw sau khi OPS-05 nghiệm thu trên VM, họ tên đầy đủ 3 thành viên) | Slide + script tiếng Anh theo kiến trúc MLOps cuối; demo chạy được |
| RT-03 | Redis Streams + scoring worker (tùy thời gian) | hiep-hiep186 + BauThai04 | DROPPED (2026-12-21: ngoài phạm vi đồ án theo DEC-026; ghi là hướng phát triển) | Chỉ làm sau MLOPS-02/03; giữ idempotency và contract hiện tại |

## Task chốt MVP và chuẩn bị bảo vệ

Các task dưới đây là phần việc tiếp theo sau khi luồng demo đã chạy end-to-end.
Chỉ chuyển sang `DONE` khi có bằng chứng ghi trong handoff hoặc báo cáo tương ứng.

| ID | Công việc | Owner | Trạng thái | Tiêu chí hoàn thành |
|---|---|---|---|---|
| FINAL-01 | Review API contract và schema | Leader + Backend + AI | DONE (2026-11-04: leader Hảo chấp nhận DEC-011 đến DEC-021 theo `docs/CONTRACT_REVIEW.md`; hiep-hiep186 và BauThai04 không ký riêng, leader miễn) | Review `backend/README.md`, `docs/ARCHITECTURE.md`, DEC-011/014/015/021; chốt field, status code, migration checksum và người duyệt; cập nhật DECISIONS.md |
| FINAL-02 | Acceptance trên Ubuntu sạch | Hảo + Linux/MLOps | DONE (2026-10-09: source checkout riêng, build API/web, tmpfs DB, 60 acceptance, web smoke, restart fingerprint giữ nguyên) | Dùng checkout và database tạm riêng; chạy `scripts/demo-isolated-check.sh`, health/readiness, web smoke và lưu fingerprint trước/sau; không dùng volume demo hiện tại |
| FINAL-03 | Capacity và failure test | Backend + Linux/MLOps | DONE (2026-10-09: 120 giây/8 client, 4744 created, 0 lỗi, 39.53/s, p95 91.46 ms; restart API và WS snapshot đạt) | Chạy sustained load có giới hạn, ghi throughput/p95/error rate/resource; kiểm tra restart API, mất WebSocket và Docker bridge recovery; báo cáo giới hạn rõ ràng |
| FINAL-04 | Release handoff reproducibility | Hảo + cả nhóm | DONE (2026-11-09: BauThai04 chạy gói `v1.0.0` trên WSL2 Ubuntu 24.04/Docker Desktop, release-check PASS — xem `docs/reports/2026-11-09-wsl-check.md`; trước đó: 2026-10-24: `outputs/final-handoff-20261024` tạo từ HEAD hiện tại; checksum, giải nén checkout sạch và `release-check.sh` đạt, source không chứa model/credential; 2026-11-04: gỡ model zip/báo cáo commit nhầm ở `f2cd0c2`, script release chặn model zip ở mọi đường dẫn; gói `outputs/final-handoff-20261104` tạo từ `main` `e70e7c9`, giải nén sạch và `release-check.sh` PASS trên Mac — xem `docs/reports/2026-11-04-release-check.md`; 2026-11-09: gói `final-handoff-v1.0.0` từ tag, giao BauThai04 chạy trên WSL2 theo `docs/HUONG_DAN_KIEM_TRA_WSL.md`) | Kiểm tra archive/checksum trên một checkout sạch; `docs/RELEASE_HANDOFF.md`, `docs/SETUP.md`, `docs/DEMO_RUNBOOK.md` khớp lệnh thực tế; không chứa credential/dataset lớn |
| FINAL-05 | Bản trình bày và kịch bản bảo vệ | Hảo | DONE (2026-10-09: `docs/DEFENSE_WALKTHROUGH.md`, kịch bản 6 phút và số liệu acceptance/release đã xác minh) | Tạo walkthrough 5–7 phút: mục tiêu → kiến trúc → scoring/TreeSHAP → alert/feedback/audit → metrics → giới hạn; dùng số liệu acceptance đã xác minh |
| FINAL-06 | Chốt trạng thái MVP và tag release | Leader | DONE (2026-11-04: FINAL-01 chốt, PROJECT_REPORT/HANDOFF cập nhật, danh sách kiểm thử cuối trong HANDOFF; tag `v1.0.0` trên merge commit chốt MVP. FINAL-04 chạy host Ubuntu khác còn mở) | Các blocker P0 được review; cập nhật PROJECT_REPORT/HANDOFF, ghi ngày nghiệm thu, tạo tag release và lưu danh sách kiểm thử cuối |

## Task vừa hoàn thành — ML-01

- **Owner:** Hảo
- **Branch:** `feat/ml-01-paysim-eda`
- **Đầu ra:** data dictionary, báo cáo EDA tái lập được và kiểm tra feature leakage.
- **Không commit:** file PaySim CSV, dữ liệu đã xử lý và model artifact lớn.
- **Hoàn thành khi:** đã mô tả schema, tỷ lệ fraud, phân bố theo thời gian/loại giao dịch/số tiền và danh sách feature hợp lệ tại thời điểm scoring.
- **Kết quả:** 6.362.620 dòng; 8.213 fraud (0,1291%); 0 ô thiếu; 0 dòng trùng; báo cáo và 6 biểu đồ đã tạo tái lập được.
- **Kiểm thử:** 23/23 test schema/loader/feature guard và EDA smoke test đạt.

## Task vừa hoàn thành — ML-02

- **Owner:** Hảo
- **Branch:** `feat/ml-02-temporal-preprocessing`
- **Mục tiêu:** tạo split theo thời gian không cắt đôi `step`, giữ phần đuôi all-fraud thành stress slice và fit preprocessing chỉ bằng train.
- **Kết quả:** train step 1–323 (4.463.587 dòng), validation 324–377 (943.289), test 378–718 (955.448); stress 719–743 (296/296 fraud) được tách riêng.
- **Đầu ra:** split manifest, feature contract, fitted preprocessing JSON và báo cáo prevalence từng split.
- **Kiểm thử:** 43 test đạt, gồm chống leakage, train-only fit, chunk invariance, parity batch/single/save-load và từ chối artifact sai contract.
- **Task tiếp theo:** `ML-03` — Logistic Regression baseline dùng đúng manifest và preprocessor v1.

## Task vừa hoàn thành — ML-03

- **Owner:** Hảo
- **Branch:** `feat/ml-03-logistic-baseline`
- **Mục tiêu:** huấn luyện Logistic Regression có class weight chỉ từ train, chọn ngưỡng tạm thời trên validation và đánh giá test đúng một lần.
- **Đầu ra:** model JSON nhỏ dùng được cho scoring, báo cáo PR-AUC/Precision/Recall/F1/confusion matrix và hai biểu đồ.
- **Ràng buộc:** không random split, không fit lại preprocessing, không dùng stress slice để chọn model/ngưỡng và không báo Accuracy làm KPI chính.
- **Kết quả:** PR-AUC validation/test 0,0640/0,1105. Tại ngưỡng validation recall ≥80%, precision 0,2974% và alert rate 16,00%, nên baseline chưa phù hợp vận hành.
- **Kiểm thử:** tổng 54 test đạt; scorer JSON khớp scikit-learn trong sai số dưới mức micro, artifact/contract fail-closed và CLI smoke test đạt.
- **Bước tiếp theo:** `RT-01`/`API-02` tiếp tục tích hợp scoring/alert; review calibration và operational threshold trước khi bật quyết định.

## Quy tắc cập nhật

### Phần tích hợp local hoàn thành 2026-09-24 - Đăng nhập

- Đã áp dụng skill FastAPI, React và Test Master sau khi đọc SKILL.md.
- Migration 003, cookie session 8 giờ, login/logout/me, quyền viewer/analyst,
  danh tính audit từ phiên và giới hạn đăng nhập đã chạy local. DEC-015 Proposed
  chờ leader/owner review, không tự đánh dấu contract được chấp nhận.
- 55 kiểm thử API container, build/render 6 route, TypeScript strict và ESLint
  phần thay đổi đạt. Kiểm thử browser lưu giao dịch/feedback và audit xác thực đạt.
- Ubuntu VM, CI remote và toàn bộ MVP chưa nghiệm thu.

- Chỉ một người giữ một task ở trạng thái `DOING`.
- Khi bắt đầu, ghi branch hoặc pull request vào task nếu có.
- Khi `BLOCKED`, ghi nguyên nhân và bước cần người khác hỗ trợ trong `docs/HANDOFF.md`.
- Không bắt đầu P1 khi P0 chưa có demo end-to-end ổn định.
