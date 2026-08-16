# Team Handoff

## Trạng thái hiện tại

- Project đã có kế hoạch 8 tuần tại `KE_HOACH_DU_AN_FRAUD_DETECTION.md`.
- Đã thêm context dùng chung cho Codex: `AGENTS.md` và bộ tài liệu trong `docs/`.
- Repository private đã được tạo tại `https://github.com/nguyenvanhaone-boop/fraud-detection-realtime`.
- Local repository đã gắn remote `origin`; branch `main` đang theo dõi `origin/main`.
- Commit khởi tạo đã được push thành công.
- Đã gửi lời mời collaborator cho `NgocThai-source`; GitHub đang hiển thị `Pending Invite`.
- Đã chốt phân công: Hảo làm AI/Data; Thái làm Web/System.
- Hảo đã hoàn thành `ML-01` trên branch `feat/ml-01-paysim-eda`: loader, schema guard, data dictionary, báo cáo EDA và 6 biểu đồ.
- PaySim local đã xác minh: 6.362.620 dòng, 8.213 fraud (0,1291%), 0 ô thiếu và 0 dòng trùng.
- Artifact cần xử lý ở ML-02: step 719–743 chỉ chứa 296 fraud vì luồng legitimate kết thúc ở step 718; riêng ngày 31 (step 721–743) có 272/272 fraud. Không dùng phần đuôi này một cách ngây thơ khi chốt temporal split.
- Đề xuất cho ML-02: dùng step ≤718 cho train/validation/test chính, giữ 719–743 thành stress/artifact slice riêng; không bao giờ cắt đôi các giao dịch cùng một step và phải báo prevalence từng tập.
- File CSV/ZIP nằm trong `data/raw/` và được Git ignore; không được push lên GitHub.
- Project web hiện là starter; chưa triển khai giao diện Fraud Detection.

## Việc tiếp theo

1. `NgocThai-source` chấp nhận lời mời collaborator trên GitHub.
2. Thành viên còn lại clone repository và mở đúng thư mục đó trong Codex.
3. Xác nhận máy thứ hai pull và push được trên một branch thử nghiệm.
4. Hảo bắt đầu `ML-02`: temporal split và preprocessing pipeline sau khi merge/review ML-01.

## Việc AI đã hoàn thành

1. Đặt và xác minh PaySim trong `data/raw/`; dataset không xuất hiện trong Git.
2. Kiểm tra schema, dữ liệu thiếu, trùng lặp và tỷ lệ `isFraud`.
3. Phân tích fraud theo `step`, `type`, `amount` và `isFlaggedFraud`.
4. Chốt feature policy chống leakage trong `DEC-005`.
5. Tạo báo cáo tái lập được tại `ml/reports/eda_summary.md`.
6. Chạy 23 test schema/loader/feature guard và EDA smoke test thành công.

### 2026-08-16 — Hảo — `feat/ml-01-paysim-eda`

- Đã làm: hoàn thành ML-01 và môi trường Python local.
- File/contract đã thay đổi: `ml/`, `data/README.md`, DEC-005 và task board.
- Kiểm thử đã chạy: `23 passed`; full EDA trên 6.362.620 dòng.
- Việc chưa xong: chưa làm temporal split/model.
- Blocker: không có.
- Người tiếp theo nên làm: Hảo mở ML-02; Thái review feature availability khi bắt đầu API schema.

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
