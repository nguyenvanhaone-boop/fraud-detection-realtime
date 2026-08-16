# ML-02 — Temporal Split & Preprocessing

Trạng thái: hoàn thành tự động bằng `ml/scripts/prepare_ml02.py`.

## 1. Dữ liệu và nguyên tắc

- File: `PS_20174392719_1491204439457_log.csv`
- SHA-256: `16910F90577B0D981BF8FF289714510BB89BC71BFF7D3F220F024E287E4EEA6B`
- Runtime: Python 3.13.1, pandas 2.3.3, NumPy 2.5.2
- Chunk size: 250,000 dòng
- Tỷ lệ mục tiêu theo số dòng: train 70.00%, validation 15.00%, test 15.00%; chỉ cắt tại ranh giới giữa hai `step`.
- Preprocessor chỉ fit trên train; validation/test/stress tuyệt đối không cập nhật mean, scale hoặc category.

## 2. Split manifest v1

| Split | Step | Số dòng | % tập chính | Fraud | Fraud rate |
|---|---|---|---|---|---|
| train | 1–323 | 4,463,587 | 70.1565% | 3,643 | 0.081616% |
| validation | 324–377 | 943,289 | 14.8262% | 560 | 0.059367% |
| test | 378–718 | 955,448 | 15.0173% | 3,714 | 0.388718% |
| stress | 719–743 | 296 | stress riêng | 296 | 100.000000% |

Stress slice không dùng để chọn model, threshold hoặc báo headline metric vì chỉ chứa fraud do artifact cuối mô phỏng. Nó chỉ dùng cho kiểm thử khả năng phản ứng với tình huống cực đoan.

## 3. Phân bố loại giao dịch

Mỗi ô có dạng `tổng giao dịch / fraud`.

| Type | train | validation | test | stress |
|---|---|---|---|---|
| CASH_IN | 977,376 / 0 | 209,945 / 0 | 211,963 / 0 | 0 / 0 |
| CASH_OUT | 1,582,647 / 1,831 | 329,968 / 280 | 324,737 / 1,857 | 148 / 148 |
| DEBIT | 27,764 / 0 | 6,903 / 0 | 6,765 / 0 | 0 / 0 |
| PAYMENT | 1,506,552 / 0 | 316,004 / 0 | 328,939 / 0 | 0 / 0 |
| TRANSFER | 369,248 / 1,812 | 80,469 / 280 | 83,044 / 1,857 | 148 / 148 |

## 4. Feature contract v1

- Raw field được phép: `step`, `type`, `amount`.
- Feature sinh ra: `log1p(amount)`, chu kỳ giờ và chu kỳ thứ trong tuần mô phỏng.
- Output sau chuẩn hóa/one-hot: `amount_log1p`, `hour_sin`, `hour_cos`, `weekday_sin`, `weekday_cos`, `type_CASH_IN`, `type_CASH_OUT`, `type_DEBIT`, `type_PAYMENT`, `type_TRANSFER`.
- Số dòng dùng fit preprocessing: **4,463,587**.
- ID raw, nhãn, rule flag và các balance PaySim không đi vào model.
- Behavioral rolling feature chưa nằm trong stateless v1; khi thêm phải có state chỉ chứa giao dịch quá khứ và test offline/online parity.

## 5. Artifact tái lập

- Split manifest: `ml/config/temporal_split_v1.json`.
- Fitted preprocessing: `ml/config/preprocessor_v1.json`.
- Cả hai JSON nhỏ được commit; CSV và processed matrix vẫn chỉ nằm local.

## 6. Bước tiếp theo

ML-03 dùng đúng manifest và preprocessor này để huấn luyện Logistic Regression baseline; chọn model/threshold trên validation và chỉ mở test khi chốt pipeline.

## Chạy lại

```powershell
.\.venv\Scripts\python.exe ml\scripts\prepare_ml02.py
```
