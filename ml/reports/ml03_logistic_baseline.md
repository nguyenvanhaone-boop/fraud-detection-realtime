# ML-03 — Logistic Regression Baseline

Trạng thái: hoàn thành tự động bằng `ml/scripts/train_logistic_baseline.py`.

## 1. Contract và cấu hình

- Dataset: `PS_20174392719_1491204439457_log.csv` — SHA-256 `16910F90577B0D981BF8FF289714510BB89BC71BFF7D3F220F024E287E4EEA6B`.
- Split: train 1–323, validation 324–377, test 378–718; stress 719–743 chỉ dùng kiểm thử cực đoan.
- Feature: 10 feature stateless từ preprocessor v1; không dùng label, rule flag, raw ID hay balance hậu giao dịch.
- Estimator: scikit-learn `LogisticRegression`, solver `newton-cholesky`, L2 (`l1_ratio=0`), `C=1.0`, class weight chỉ tính từ train.
- `fit_intercept=False` vì 5 cột one-hot loại giao dịch đã phủ toàn bộ category; cách này loại quan hệ tuyến tính dư thừa giữa intercept và tổng các cột one-hot.
- Train: 4,463,587 dòng / 3,643 fraud; hội tụ sau 10 iteration.
- Runtime: Python 3.13.1, scikit-learn 1.9.0.
- Artifact portable: `ml/config/logistic_baseline_v1.json`.

Model dùng class weight nên output được gọi là **model score**, chưa phải xác suất fraud đã calibration. Risk score 0–100 và ngưỡng web cuối cùng thuộc ML-05.

## 2. Chọn ngưỡng không nhìn test

- Nguồn chọn: **validation only**.
- Mục tiêu recall tối thiểu: 80.0000%.
- Ngưỡng model score: `0.4511245440`.
- Precision/recall tại điểm chọn trên validation: 0.2974% / 80.1786%.
- Sau khi khóa ngưỡng, giá trị này được áp dụng nguyên trạng cho test; stress không tham gia chọn ngưỡng.

## 3. Kết quả validation

| Metric | Giá trị |
|---|---:|
| Số dòng | 943,289 |
| Số fraud | 560 |
| Prevalence | 0.0594% |
| PR-AUC (Average Precision) | 0.064035 |
| AP lift so với prevalence | 107.86× |
| ROC-AUC (phụ) | 0.911557 |
| Precision | 0.2974% |
| Recall | 80.1786% |
| F1 | 0.005927 |
| Alert rate | 16.0035% |
| Amount-weighted recall | 93.0029% |
| TN / FP / FN / TP | 792,219 / 150,510 / 111 / 449 |

Tại ngân sách review top 0.5000%: precision 2.8196%, recall 23.7500%.

## 4. Kết quả test

| Metric | Giá trị |
|---|---:|
| Số dòng | 955,448 |
| Số fraud | 3,714 |
| Prevalence | 0.3887% |
| PR-AUC (Average Precision) | 0.110490 |
| AP lift so với prevalence | 28.42× |
| ROC-AUC (phụ) | 0.907124 |
| Precision | 1.1875% |
| Recall | 89.8492% |
| F1 | 0.023441 |
| Alert rate | 29.4107% |
| Amount-weighted recall | 97.6804% |
| TN / FP / FN / TP | 674,067 / 277,667 / 377 / 3,337 |

Tại ngân sách review top 0.5000%: precision 14.0645%, recall 18.0937%.

## 5. Stress slice

- 296/296 giao dịch là fraud do artifact cuối PaySim.
- Score min / mean / median / max: 0.094850 / 0.833548 / 0.898621 / 0.994590.
- Tỷ lệ vượt ngưỡng validation: 95.2703%.
- Không báo PR-AUC/ROC-AUC cho slice một lớp này.

## 6. Hệ số mô hình

| Feature | Hệ số |
|---|---:|
| `type_CASH_IN` | -10.963428 |
| `type_PAYMENT` | -10.614223 |
| `type_DEBIT` | -7.456275 |
| `type_TRANSFER` | 0.907846 |
| `hour_cos` | 0.710377 |
| `hour_sin` | 0.620468 |
| `amount_log1p` | 0.501907 |
| `type_CASH_OUT` | -0.426354 |
| `weekday_cos` | -0.288689 |
| `weekday_sin` | 0.239067 |

![Precision–Recall](figures/07_logistic_pr_curve.png)

![Hệ số Logistic Regression](figures/08_logistic_coefficients.png)

## 7. Kết luận và giới hạn

- Baseline dùng đúng temporal split và cùng contract sẽ được dùng để so sánh LightGBM ở ML-04.
- Ngưỡng recall 80% chưa phù hợp vận hành: validation phải cảnh báo 16.0035% giao dịch nhưng precision chỉ 0.2974%. Không dùng baseline này làm ngưỡng web.
- Ngay cả tại ngân sách review top 0.5000%, precision validation mới đạt 2.8196%; ML-04 cần cải thiện rõ rệt khả năng xếp hạng.
- Stateless feature chưa mô tả lịch sử hành vi tài khoản; đây là giới hạn có chủ đích của baseline.
- PaySim là dữ liệu mô phỏng, nên điểm số không đại diện hiệu quả bank-grade.
- Test chỉ được đánh giá sau khi model và ngưỡng đã khóa bằng train/validation.

## Chạy lại

```powershell
.\.venv\Scripts\python.exe ml\scripts\train_logistic_baseline.py
```
