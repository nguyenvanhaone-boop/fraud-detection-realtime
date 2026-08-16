# Dữ liệu local

Đặt dữ liệu PaySim tại `data/raw/` trên từng máy. File dữ liệu không được commit lên GitHub.

Tên file mặc định mà pipeline AI sẽ tìm:

```text
data/raw/PS_20174392719_1491204439457_log.csv
```

Thư mục `data/processed/` dùng cho dữ liệu trung gian được tạo lại từ script.

Sau khi tải, ghi lại trong báo cáo ML-01: URL nguồn, ngày tải, tên file, SHA-256, kích thước file và số dòng/cột. Không lưu token Kaggle hoặc credential trong repository.
