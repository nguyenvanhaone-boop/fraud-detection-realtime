# Team Handoff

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

## Việc tiếp theo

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
