# PaySim Data Dictionary

Quy ước `Có về thời điểm` nghĩa là trường tồn tại trước quyết định, nhưng vẫn bị loại khỏi model chính do artifact riêng của bộ PaySim.

| Cột | Kiểu | Ý nghĩa | Có tại lúc scoring? | Quyết định dùng model |
|---|---|---|---|---|
| step | int | Giờ mô phỏng kể từ khi bắt đầu (1 step = 1 giờ). | Có | Có, chuyển thành đặc trưng thời gian. |
| type | category | Loại giao dịch. | Có | Có, one-hot encode. |
| amount | float | Số tiền giao dịch. | Có | Có, dùng log1p(amount). |
| nameOrig | string | Mã tài khoản gửi. | Có | Không encode trực tiếp; chỉ tạo lịch sử trước giao dịch. |
| oldbalanceOrg | float | Số dư tài khoản gửi trước giao dịch. | Có về thời điểm | Loại khỏi model chính vì artifact cân bằng của PaySim. |
| newbalanceOrig | float | Số dư tài khoản gửi sau giao dịch. | Không | Loại: thông tin hậu giao dịch. |
| nameDest | string | Mã tài khoản nhận. | Có | Không encode trực tiếp; chỉ tạo lịch sử trước giao dịch. |
| oldbalanceDest | float | Số dư tài khoản nhận trước giao dịch. | Có về thời điểm | Loại khỏi model chính vì artifact cân bằng của PaySim. |
| newbalanceDest | float | Số dư tài khoản nhận sau giao dịch. | Không | Loại: thông tin hậu giao dịch. |
| isFraud | binary | Nhãn gian lận. | Không | Chỉ làm target, tuyệt đối không làm feature. |
| isFlaggedFraud | binary | Kết quả luật gắn cờ sẵn có của PaySim. | Không | Chỉ dùng EDA; loại khỏi model chính. |

## Feature được phép cho model v1

- `step` dưới dạng giờ trong ngày/ngày mô phỏng.
- `type`.
- `log1p(amount)`.
- Đặc trưng lịch sử sinh từ `nameOrig`/`nameDest`, nhưng chỉ dùng các giao dịch xảy ra trước giao dịch hiện tại.

## Feature bị cấm

- Target `isFraud` và luật có sẵn `isFlaggedFraud`.
- `newbalanceOrig`, `newbalanceDest` vì là thông tin hậu giao dịch.
- Các balance gốc trong model chính vì PaySim có artifact liên quan giao dịch fraud bị hủy.
- Mã tài khoản raw hoặc thống kê được tính bằng dữ liệu tương lai.
