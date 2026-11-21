# AI/Data workspace

Phần này do Hảo phụ trách. `ML-01` đã hoàn thành EDA; `ML-02` đã khóa temporal split/preprocessing; `ML-03` đã tạo Logistic Regression baseline.

## Cấu trúc

- `notebooks/`: khám phá dữ liệu; không đặt logic duy nhất chỉ tồn tại trong notebook.
- `src/`: code xử lý dữ liệu, feature engineering, train và evaluate có thể chạy lại.
- `reports/`: kết quả EDA và đánh giá dùng cho báo cáo đồ án.
- `artifacts/`: model/preprocessor sinh local; không commit artifact lớn.

## Quy tắc AI

- Chia train/validation/test theo `step`, không random split toàn bộ.
- Không dùng `isFraud` làm feature và loại `isFlaggedFraud` khỏi mô hình chính.
- Metric chính là PR-AUC; báo cáo thêm Precision, Recall, F1 và confusion matrix.
- Mọi rolling feature chỉ được dùng các giao dịch xảy ra trước giao dịch hiện tại.

## Chạy ML-01 trên Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ml\requirements.txt
.\.venv\Scripts\python.exe -m pytest ml\tests -q
.\.venv\Scripts\python.exe ml\scripts\run_eda.py
.\.venv\Scripts\python.exe ml\scripts\prepare_ml02.py
.\.venv\Scripts\python.exe ml\scripts\train_logistic_baseline.py
```

Kết quả nằm tại:

- `ml/reports/eda_summary.md` và `ml/reports/data_dictionary.md`.
- `ml/reports/ml02_temporal_preprocessing.md`.
- `ml/config/temporal_split_v1.json` và `ml/config/preprocessor_v1.json`.
- `ml/config/logistic_baseline_v1.json`, `ml/reports/ml03_logistic_baseline.md` và hai biểu đồ ML-03.

ML-02 chỉ dùng stateless feature có thể tạo giống nhau offline/online. Rolling behavioral feature sẽ được thêm cùng scoring worker, với state chỉ chứa giao dịch quá khứ.

Logistic baseline đạt PR-AUC 0,0640 trên validation và 0,1105 trên test, nhưng ngưỡng recall 80% có precision validation chỉ 0,2974% và alert rate 16,00%. Vì vậy model này chỉ là mốc so sánh cho ML-04, không dùng làm ngưỡng web cuối cùng.

ML-05 đã được người dùng xác nhận hoàn tất trong phạm vi offline: threshold
validation của ML-04, risk score/policy utility tại `src/fraud_ml/reasons.py`
và TreeSHAP explainer tại `src/fraud_ml/lightgbm_scoring.py`. Score hiển thị
0–100 vẫn chưa calibration. Tích hợp API và review operational/block threshold
trước khi bật quyết định tiếp tục trong RT-01/API-02.

Để kiểm tra readiness cho ML-04 trên máy mới, dùng Python trong môi trường ML:
`.venv/bin/python ml/scripts/check_ml04_ready.py`. Lệnh kiểm tra runtime
LightGBM 4.7.0, hash CSV và contract split/preprocessor/baseline; không train.

ML-04 đã hoàn thành bằng:

```bash
.venv/bin/python -m pip install -r ml/requirements.txt
.venv/bin/python ml/scripts/check_ml04_ready.py
.venv/bin/python ml/scripts/train_lightgbm.py
```

Kết quả nằm tại `ml/reports/ml04_lightgbm.md`; model text/JSON nằm trong
`ml/artifacts/` và bị Git ignore. LightGBM dùng `scale_pos_weight=1` vì đây là
cấu hình tốt hơn trong validation so với class-weight cân bằng; lựa chọn này
được ghi trong báo cáo và không được hiểu là calibration.

## MLflow tracking và model registry (MLOPS-02, tùy chọn)

Không đặt `MLFLOW_TRACKING_URI` thì training chạy y như cũ và không cần cài
MLflow. Khi muốn ghi run/registry (DEC-023):

```bash
bash scripts/mlflow-service.sh init   # tạo infra/.env.mlflow (bị Git ignore)
bash scripts/mlflow-service.sh up     # MLflow + PostgreSQL riêng, cổng 127.0.0.1:5050
.venv/bin/python -m pip install -r ml/requirements-mlflow.txt
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
.venv/bin/python ml/scripts/train_logistic_baseline.py   # run logistic_baseline_v1
.venv/bin/python ml/scripts/train_lightgbm.py            # run lightgbm_v1 + đăng ký model lightgbm_v1
.venv/bin/python ml/scripts/log_mlflow_runs.py           # hoặc: ghi artifact đã khóa, không train lại
bash scripts/mlflow-service.sh smoke
```

Run ghi PR-AUC/Precision/Recall/F1/alert rate/confusion matrix theo từng split
(không ghi Accuracy), tham số training, hash dataset/contract và file artifact.
Model version được gắn tag `model_sha256` của đúng file `.txt` mà API tải.
`--mlflow-register-name ""` bỏ bước đăng ký. Lỗi MLflow không xóa artifact local
nhưng lệnh trả exit code 3.
