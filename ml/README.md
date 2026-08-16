# AI/Data workspace

Phần này do Hảo phụ trách. `ML-01` đã hoàn thành EDA; `ML-02` đã khóa temporal split và preprocessing chống leakage.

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
```

Kết quả nằm tại:

- `ml/reports/eda_summary.md` và `ml/reports/data_dictionary.md`.
- `ml/reports/ml02_temporal_preprocessing.md`.
- `ml/config/temporal_split_v1.json` và `ml/config/preprocessor_v1.json`.

ML-02 chỉ dùng stateless feature có thể tạo giống nhau offline/online. Rolling behavioral feature sẽ được thêm cùng scoring worker, với state chỉ chứa giao dịch quá khứ.
