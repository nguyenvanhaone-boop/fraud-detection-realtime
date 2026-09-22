# Shared Task Board

Quy ước trạng thái: `TODO`, `DOING`, `BLOCKED`, `DONE`.

## Mốc hiện tại: Kế hoạch nhóm 4 người

- `FIX-ML-01` (DONE): chuẩn hóa JSON contract về LF và sửa hash baseline đã xác minh chỉ khác CRLF/LF; giữ kiểm tra SHA-256 nghiêm ngặt.

- `SETUP-06` (DONE, leader): lập danh sách công cụ/thư viện và hướng dẫn macOS, Ubuntu, Windows WSL tại `docs/SETUP.md`. Việc xác minh trên máy từng thành viên vẫn thuộc `SETUP-05`.
- `LINUX-01` (DONE, leader + Linux/MLOps): chuyển repo sang Linux-first; có host check, runbook và ranh giới triển khai tại `scripts/linux-check.sh`, `docs/LINUX.md` và `infra/README.md`.
- `LINUX-02` (DOING, leader): self-host dashboard bằng Node standalone và Docker Compose; có `Dockerfile.web`, `infra/compose.web.yaml`, healthcheck, env mẫu và Ubuntu CI; chờ Docker build/smoke test trên Ubuntu.

| ID | Công việc | Owner | Trạng thái | Tiêu chí hoàn thành |
|---|---|---|---|---|
| SETUP-01 | Xác nhận 4 thành viên và quyền repository | Leader | DOING | Hảo, BauThai04, hiep-hiep186 và Hoanglv253 clone/pull/push được |
| SETUP-02 | Chuẩn hóa context cho Codex trong repository | Cả hai | DONE | Có `AGENTS.md` và bộ tài liệu trong `docs/` |
| SETUP-03 | Chốt tên 4 thành viên và trách nhiệm | Leader | DONE | Có trong `PLAN.md` và `docs/TEAM.md` |
| SETUP-04 | Chốt API transaction schema v1 | Leader + Backend | TODO | Có request/response mẫu được review |
| SETUP-05 | Chạy project hiện tại và xác nhận môi trường | Linux/MLOps | TODO | Có hướng dẫn chạy tái lập được |

## P0 - Nghiệm thu Linux

| ID | Công việc | Owner | Trạng thái |
|---|---|---|---|
| OPS-01 | VM Ubuntu, tài khoản vận hành, SSH và cổng dịch vụ | Hoanglv253 | DOING (leader hỗ trợ bootstrap; chờ khởi động/xác nhận OS của VM UTM) |
| OPS-02 | Cấu hình full stack API/worker/PostgreSQL/Redis/MLflow | Hảo + các owner | TODO |
| OPS-03 | Log, healthcheck, restart, lưu dữ liệu và rollback model | Hoanglv253 + các owner | TODO |
| OPS-04 | Tái triển khai trên Ubuntu sạch, ghi số liệu và minh chứng | Hảo | TODO |
| WEB-QA | Sửa các lỗi hooks/accessibility cũ của giao diện | Owner từng module | TODO |

## P0 – MVP

| ID | Công việc | Owner | Trạng thái |
|---|---|---|---|
| ML-01 | EDA PaySim và data dictionary | Hảo | DONE |
| ML-02 | Temporal split và preprocessing pipeline | Hảo | DONE |
| ML-03 | Logistic Regression baseline | Hảo | DONE |
| ML-04 | LightGBM model v1 | Hảo | TODO |
| ML-05 | Threshold và reason codes | Hảo | TODO |
| SIM-01 | Transaction simulator | Hảo | TODO |
| API-01 | Transaction ingestion API | hiep-hiep186 | TODO |
| API-02 | Alert và feedback API | hiep-hiep186 | TODO |
| DB-01 | Schema và migration | hiep-hiep186 | TODO |
| RT-01 | Scoring worker | BauThai04 + hiep-hiep186 | TODO |
| RT-02 | WebSocket event stream | hiep-hiep186 | TODO |
| WEB-01 | Dashboard KPI và biểu đồ | Hảo + hiep-hiep186 | TODO |
| WEB-02 | Bảng giao dịch và bộ lọc | hiep-hiep186 | TODO |
| WEB-03 | Chi tiết cảnh báo và analyst workflow | hiep-hiep186 | TODO |
| QA-01 | End-to-end test | Hảo + cả nhóm | TODO |
| QA-02 | Model evaluation và latency test | BauThai04 + Hoanglv253 | TODO |
| DOC-01 | Hướng dẫn chạy và tài liệu bàn giao | Hảo + cả nhóm | TODO |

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
- **Task tiếp theo:** `ML-04` — LightGBM model v1 phải được đánh giá trên cùng split và cải thiện rõ PR-AUC/khả năng xếp hạng.

## Quy tắc cập nhật

- Chỉ một người giữ một task ở trạng thái `DOING`.
- Khi bắt đầu, ghi branch hoặc pull request vào task nếu có.
- Khi `BLOCKED`, ghi nguyên nhân và bước cần người khác hỗ trợ trong `docs/HANDOFF.md`.
- Không bắt đầu P1 khi P0 chưa có demo end-to-end ổn định.
