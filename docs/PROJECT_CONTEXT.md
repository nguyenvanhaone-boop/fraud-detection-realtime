# Project Context

## Tên đề tài

Hệ thống AI phát hiện giao dịch gian lận theo thời gian thực cho ngân hàng số.

## Môi trường chuẩn

- Ubuntu 24.04 LTS là môi trường triển khai và là nơi thu thập minh chứng cho Topic 14.
- macOS và Windows/WSL2 chỉ là môi trường phát triển hoặc kiểm tra cục bộ.
- Dịch vụ mục tiêu chạy bằng Docker Compose; không cài PostgreSQL/Redis/MLflow thủ công khi Compose tương ứng đã được bàn giao.

## Nhóm

- 4 thành viên làm việc trên các máy khác nhau.
- Nguyễn Văn Hảo (`nguyenvanhaone-boop`) là leader, phụ trách phần chung và tích hợp.
- `BauThai04` phụ trách AI/Data.
- `hiep-hiep186` phụ trách Backend/Realtime.
- `Hoanglv253` phụ trách Linux/MLOps/Graph.
- Git repository là nguồn thông tin chung; lịch sử chat Codex của mỗi người không phải nguồn sự thật của dự án.

## Sản phẩm cần đạt

Một web dashboard dành cho nhân viên giám sát giao dịch, có khả năng:

1. Nhận luồng giao dịch từ simulator.
2. Chấm điểm rủi ro từ 0 đến 100.
3. Phân loại `APPROVE`, `REVIEW` hoặc `BLOCK_SIMULATED`.
4. Cập nhật dashboard gần thời gian thực.
5. Tạo cảnh báo và trình bày các nguyên nhân chính.
6. Lưu kết luận `FRAUD` hoặc `LEGITIMATE`, ghi chú và audit log.
7. Báo cáo chất lượng mô hình và độ trễ hệ thống.

## Kịch bản demo chuẩn

1. Simulator phát các giao dịch bình thường.
2. Dashboard cập nhật KPI và bảng giao dịch trực tiếp.
3. Simulator phát một giao dịch bất thường.
4. Mô hình chấm điểm cao và tạo cảnh báo.
5. Analyst xem lý do, nhận xử lý và xác nhận gian lận.
6. Trang đánh giá hiển thị PR-AUC, Precision–Recall và p95 latency.

## MVP bắt buộc

- Simulator.
- AI scoring.
- REST API và WebSocket.
- Dashboard realtime.
- Cảnh báo và giải thích.
- Analyst feedback và audit log.
- Báo cáo AI và hiệu năng.
- Hướng dẫn chạy lại dự án trên máy khác.

## Không thuộc MVP

- Kết nối ngân hàng hoặc thanh toán thật.
- Chặn tiền thật, SMS/email thật.
- Kubernetes, GNN, tự động retrain hoặc bảo mật chuẩn ngân hàng.

Kế hoạch hiện hành nằm tại `PLAN.md`; vận hành theo `docs/LINUX.md`. `KE_HOACH_DU_AN_FRAUD_DETECTION.md` là kế hoạch cũ để tham khảo.
