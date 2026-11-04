# FraudShield - Project Report

## 1. Mục tiêu

FraudShield là hệ thống demo hỗ trợ analyst phát hiện giao dịch đáng ngờ gần
thời gian thực. Hệ thống nhận giao dịch synthetic, chấm điểm bằng mô hình ML,
đưa giao dịch cần chú ý vào cảnh báo, hiển thị lý do và lưu kết luận của analyst
cùng audit log.

Hệ thống không kết nối ngân hàng, không xử lý dữ liệu khách hàng thật và không
chặn tiền thật. `BLOCK_SIMULATED` chỉ là nhãn mô phỏng trong kịch bản demo.

## 2. Luồng chính

```text
Simulator -> FastAPI/auth -> LightGBM -> demo policy -> PostgreSQL
                                      -> REST/WebSocket dashboard
                                      -> Alert + TreeSHAP + analyst feedback/audit
```

Scoring hiện chạy đồng bộ theo quyết định MVP DEC-004. PostgreSQL bảo đảm
idempotency: replay cùng payload trả lại kết quả cũ, payload khác cùng ID trả
`409`. WebSocket gửi snapshot gần realtime mỗi hai giây và client tự reconnect.

## 3. Mô hình và policy

- PaySim được chia theo thời gian; không dùng nhãn fraud, balance hậu giao dịch
  hoặc `isFlaggedFraud` làm feature runtime.
- LightGBM v1 dùng artifact kiểm SHA-256 và TreeSHAP explanation.
- Score là `uncalibrated_ranking_score`, dùng để xếp hạng chứ chưa phải xác suất.
- Demo policy dùng review `0.0011758743211919232` và block mô phỏng `0.5`.
  Đây là threshold minh họa, không phải policy ngân hàng production.
- Chế độ mặc định của API vẫn có thể tắt policy để giữ `decision=null`.

## 4. Luồng analyst

1. Mở Dashboard và theo dõi giao dịch mới.
2. Mở Alerts để xem REVIEW/BLOCK_SIMULATED.
3. Xem score, risk score và các đóng góp TreeSHAP.
4. Nhận xử lý bằng tài khoản analyst.
5. Lưu `INVESTIGATING` hoặc `RESOLVED` với kết luận `FRAUD`/`LEGITIMATE`.
6. Kiểm tra lịch sử trước/sau trong Audit.

## 5. Bằng chứng nghiệm thu Ubuntu

- API Docker: `111 passed + 48 subtests`.
- ML suite: `124 passed`; simulator: `24/24`.
- Web: lint, TypeScript, build và rendered route smoke đạt.
- UI happy path: ingest CASH_OUT 10,000,000 tại step 350 → score `0.935456`
  → `BLOCK_SIMULATED` → TreeSHAP → feedback v1/v2 → audit.
- Concurrent smoke: 80 created, 80 replayed, race cùng ID `1 x 201 + 7 x 200`;
  WebSocket nhận giao dịch mới trong khoảng hai giây.
- Fresh database: 60 created/replayed, `20/20/20` quyết định; đổi
  LightGBM → baseline → LightGBM không làm đổi records.
- Reboot VM: 86 transactions, 3 feedback và 4 audit fingerprints giữ nguyên;
  API/PostgreSQL/web tự healthy sau reboot.

## 6. Demo bảo vệ 5 phút

1. Mở `/settings`, nói mục tiêu và năm bước của pipeline.
2. Mở `/`, gửi PAYMENT 100 để minh họa APPROVE.
3. Gửi TRANSFER 100 để minh họa REVIEW, sau đó gửi CASH_OUT 10,000,000 để
   minh họa BLOCK_SIMULATED.
4. Mở Alerts, chọn giao dịch, giải thích TreeSHAP.
5. Nhận xử lý, lưu kết luận và mở Audit.
6. Mở Metrics, nói PR-AUC/Precision/Recall và giới hạn score chưa calibration.

## 7. Giới hạn và hướng mở rộng

Bổ sung 2026-10-09: source build trong thư mục sạch và database tmpfs riêng đã
đạt; tải demo 120 giây đạt 4744 giao dịch, 0 lỗi, p95 HTTP 91.46 ms. Restart API
giữ nguyên fingerprints. Xem [báo cáo release](reports/2026-10-09-release-check.md)
và [kịch bản bảo vệ 6 phút](DEFENSE_WALKTHROUGH.md).

Bổ sung 2026-10-24: tải tăng dần 1→32 client, 0 lỗi, trần khoảng 130 giao dịch/giây
tại 4 client; xem [báo cáo capacity](reports/2026-10-24-capacity.md).

## 8. Chốt MVP 2026-11-04

- Leader chấp nhận contract/schema DEC-011 đến DEC-021; owner Backend/AI không
  ký riêng ([CONTRACT_REVIEW.md](CONTRACT_REVIEW.md)).
- Gói `outputs/final-handoff-20261104` từ `main` `e70e7c9`: giải nén sạch và
  `release-check.sh` PASS trên MacBook/Docker Desktop, 120 giây/8 client 4720
  giao dịch, 0 lỗi, p95 77.43 ms ([báo cáo](reports/2026-11-04-release-check.md)).
- Kiểm thử cuối trên Mac (code trùng `e70e7c9`): API Docker `111 passed + 48
  subtests`, ML `124 passed`, simulator `24/24`, web lint/typecheck/build/render đạt.
- Release tag `v1.0.0` đặt trên merge commit chốt MVP.
- Còn mở: chạy gói trên host Ubuntu khác (FINAL-04), máy Ubuntu mới cài (OPS-04).

MVP chưa triển khai Redis worker, MLflow, calibration production, tự động retrain,
Kubernetes hoặc soak test dài hạn. Đây là hướng mở rộng sau khi chốt ngưỡng vận
hành phù hợp nghiệp vụ.
