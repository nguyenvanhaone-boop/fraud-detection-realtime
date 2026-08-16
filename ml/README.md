# AI/Data workspace

Phần này do Hảo phụ trách. Mục tiêu đầu tiên là hoàn thành `ML-01`: EDA PaySim và data dictionary mà không gây data leakage.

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
```

Kết quả nằm tại `ml/reports/eda_summary.md`, `ml/reports/data_dictionary.md` và `ml/reports/figures/`.
