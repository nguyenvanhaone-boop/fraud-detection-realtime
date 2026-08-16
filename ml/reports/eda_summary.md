# PaySim EDA Summary

Trạng thái: hoàn thành tự động bằng `ml/scripts/run_eda.py`.

## 1. Dataset

- Nguồn: [Synthetic Financial Datasets For Fraud Detection — Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1/data)
- File: `PS_20174392719_1491204439457_log.csv`
- SHA-256: `16910F90577B0D981BF8FF289714510BB89BC71BFF7D3F220F024E287E4EEA6B`
- Kích thước CSV: 493,534,783 bytes
- Số dòng/cột: **6,362,620 / 11**
- Khoảng thời gian mô phỏng: step **1–743**
- Số tài khoản gửi khác nhau (KMV estimate): **6,352,753**
- Số tài khoản nhận khác nhau (KMV estimate): **2,682,764**
- Runtime: Python 3.13.1, pandas 2.3.3, NumPy 2.5.2, Matplotlib 3.11.1
- Tham số EDA: chunk size 250,000; legitimate hash sample tối đa 200,000 dòng

PaySim là dữ liệu tổng hợp. Kết quả trên bộ này không được diễn giải là chất lượng của một hệ thống ngân hàng production.

## 2. Chất lượng dữ liệu

| Kiểm tra | Số lượng | Ghi chú |
|---|---|---|
| Ô bị thiếu | 0 | Tổng trên toàn bộ 11 cột |
| Dòng trùng | 0 | Đếm theo hash 64-bit của toàn dòng |
| Numeric không parse được | 0 | Ngoài ô vốn đã thiếu |
| Numeric NaN/Infinity | 0 | Không tính ô thiếu |
| Amount âm | 0 | Không hợp lệ nếu > 0 |
| Balance âm | 0 | Tổng trên bốn cột balance |
| Step không dương | 0 | Không hợp lệ nếu > 0 |
| Nhãn ngoài 0/1 | 0 | isFraud |
| Flag ngoài 0/1 | 0 | isFlaggedFraud |
| Loại giao dịch lạ | 0 | Ngoài 5 loại PaySim |

## 3. Mất cân bằng nhãn

- Fraud: **8,213/6,362,620 (0.1291%)**.
- Legitimate: **6,354,407/6,362,620 (99.8709%)**.
- `isFlaggedFraud = 1`: **16** giao dịch.
- Accuracy không phù hợp làm KPI chính; các bước model sẽ dùng PR-AUC và Precision/Recall tại threshold vận hành.

![Phân bố nhãn](figures/01_class_distribution.png)

## 4. Fraud theo loại giao dịch

| Type | Tổng | Fraud | Fraud rate |
|---|---|---|---|
| CASH_IN | 1,399,284 | 0 | 0.0000% |
| CASH_OUT | 2,237,500 | 4,116 | 0.1840% |
| DEBIT | 41,432 | 0 | 0.0000% |
| PAYMENT | 2,151,495 | 0 | 0.0000% |
| TRANSFER | 532,909 | 4,097 | 0.7688% |

![Số lượng theo loại](figures/02_transactions_by_type.png)

![Fraud rate theo loại](figures/03_fraud_rate_by_type.png)

## 5. Fraud theo thời gian

![Fraud rate theo ngày mô phỏng](figures/04_fraud_rate_over_time.png)

Luồng giao dịch legitimate kết thúc ở step 718; phần đuôi step 719–743 có 296/296 fraud. Riêng ngày cuối không đầy đủ (step 721–743) có 272/272 fraud (100.0%). Đây là artifact biên do mẫu số co lại, không phải xu hướng vận hành bình thường. ML-02 phải xử lý và ghi rõ phần đuôi này trước khi chốt temporal split.

Temporal split ở ML-02 phải giữ nguyên thứ tự `step` và kiểm tra mỗi tập vẫn có đủ fraud; không random split toàn bộ.

## 6. Phân bố số tiền

Median và p95 của legitimate được ước lượng bằng mẫu hash xác định gồm 200,000 dòng, ổn định khi đổi chunk size; fraud dùng toàn bộ bản ghi fraud. Count/mean/max là số liệu toàn bộ dữ liệu.

| Nhãn | Số dòng | Mean | Median (sample) | P95 (sample) | Max |
|---|---|---|---|---|---|
| Legitimate | 6,354,407 | 178,197.04 | 74,931.75 | 521,806.14 | 92,445,516.64 |
| Fraud | 8,213 | 1,467,967.30 | 441,423.44 | 8,006,429.04 | 10,000,000.00 |

![Phân bố amount](figures/05_amount_distribution.png)

## 7. Luật gắn cờ có sẵn

| isFraud | isFlaggedFraud | Số giao dịch |
|---|---|---|
| 0 | 0 | 6,354,407 |
| 0 | 1 | 0 |
| 1 | 0 | 8,197 |
| 1 | 1 | 16 |

![isFlaggedFraud so với nhãn](figures/06_flagged_vs_label.png)

`isFlaggedFraud` là đầu ra của một luật có sẵn, nên chỉ dùng để phân tích và bị loại khỏi model chính.

## 8. Feature leakage và khả năng dùng realtime

- Chỉ dùng `isFraud` làm target.
- Loại `isFlaggedFraud`, `newbalanceOrig` và `newbalanceDest` khỏi feature.
- Model chính cũng loại các balance gốc để tránh artifact riêng của PaySim.
- Không encode trực tiếp `nameOrig`/`nameDest`; chỉ dùng chúng để tạo rolling feature từ các giao dịch trước thời điểm hiện tại.
- Feature chi tiết được ghi tại [data_dictionary.md](data_dictionary.md).

## 9. Kết luận ML-01

- Dữ liệu lệch lớp rất mạnh, nên PR-AUC và Precision–Recall là trọng tâm.
- Cần temporal split và pipeline feature tuần tự để tránh nhìn thấy dữ liệu tương lai.
- PaySim là synthetic và pattern fraud có tính mô phỏng; điểm model cao không đồng nghĩa bank-grade.
- Bước tiếp theo là ML-02: temporal split, preprocessing và kiểm thử offline/online feature parity.

## Chạy lại

```powershell
.\.venv\Scripts\python.exe ml\scripts\run_eda.py
```
