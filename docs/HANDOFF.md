# Team Handoff

## Trạng thái hiện tại

- Project đã có kế hoạch 8 tuần tại `KE_HOACH_DU_AN_FRAUD_DETECTION.md`.
- Đã thêm context dùng chung cho Codex: `AGENTS.md` và bộ tài liệu trong `docs/`.
- Repository private đã được tạo tại `https://github.com/nguyenvanhaone-boop/fraud-detection-realtime`.
- Local repository đã gắn remote `origin`; branch `main` đang theo dõi `origin/main`.
- Commit khởi tạo đã được push thành công.
- Đã gửi lời mời collaborator cho `NgocThai-source`; GitHub đang hiển thị `Pending Invite`.
- Đã chốt phân công: Hảo làm AI/Data; Thái làm Web/System.
- Hảo đã nhận task đầu tiên `ML-01` trên branch `feat/ml-01-paysim-eda`.
- Project web hiện là starter; chưa triển khai giao diện Fraud Detection.

## Việc tiếp theo

1. `NgocThai-source` chấp nhận lời mời collaborator trên GitHub.
2. Thành viên còn lại clone repository và mở đúng thư mục đó trong Codex.
3. Xác nhận máy thứ hai pull và push được trên một branch thử nghiệm.
4. Hảo chuẩn bị PaySim và hoàn thành EDA/data dictionary cho `ML-01`.

## Việc AI cần làm trước

1. Đặt file PaySim vào `data/raw/` ở máy local; không commit CSV lên GitHub.
2. Kiểm tra schema, dữ liệu thiếu, trùng lặp và tỷ lệ `isFraud`.
3. Phân tích fraud theo `step`, `type` và `amount`.
4. Lập bảng feature availability; loại `isFraud` và `isFlaggedFraud` khỏi feature model.
5. Ghi kết quả tái lập được vào `ml/reports/eda_summary.md`.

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
