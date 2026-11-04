# Release candidate verification — 2026-11-04

Source: `main` tại `e70e7c9` (sau PR #7 gỡ model zip/báo cáo khỏi Git). Gói
`outputs/final-handoff-20261104/` tạo bằng `scripts/create-release-handoff.py
--ref main`, kiểm `SHA256SUMS`, giải nén source + model vào thư mục mới ngoài
repo rồi chạy `bash scripts/release-check.sh` từ thư mục đó. Đây là MacBook dev
(Docker Desktop), không phải Ubuntu: không thay thế nghiệm thu độc lập trên
host Ubuntu khác (FINAL-04) hay máy mới cài (OPS-04).

## Gói

```text
3f73fa0c2bb9be729886d3848e3f6bc60e88d18045c07535f475f2eada03aba9  source.tar.gz
08706c9a610c6e0542671d4eabe7aaf841e91f17c4879f1bd8cdd385d3f1a566  model.tar.gz
fc964c0747cf460a2107cec66233bc899ca3b072a1e68918b43a10e43aa58862  manifest.json
```

- Source 280 file; không có `lightgbm_v1.*`, zip chứa model, `.env`, báo cáo
  thực tập hay `.dev-server.log`. Zip duy nhất là `deliverables/PlantUML_UML_UI_Assets.zip`.
- Model 2 file, mode 644; `model_sha256` E0B19BF1…AEEE9 khớp nghiệm thu 2026-10-09
  và `2026-10-24-ai-review.md`.

## Kết quả

- macOS arm64 (Darwin 25.6.0), Docker 29.8.0, Compose v5.5.1; Docker Desktop
  11 CPU, ~7.7 GiB.
- Build API LightGBM và web từ source: PASS; web/API/PostgreSQL healthy.
- Sáu route web trả HTTP thành công; `/api/config` trả cổng kiểm thử 18000.
- Acceptance: 60 created, 60 replayed, 20 quyết định mỗi loại; HTTP ingest
  p95 14.35 ms, server ingest p95 13.72 ms, WS reconnect snapshot 12.17 ms.
  Xem [2026-11-04-release-acceptance.json](2026-11-04-release-acceptance.json).
- Sustained demo: 8 client, tối đa 5 request/s/client, 120 giây, 4720 created
  và persisted, 0 lỗi, 39.33 completed/s; p95 77.43 ms, max 106.33 ms.
  Xem [2026-11-04-sustained.json](2026-11-04-sustained.json). Không phải soak test.
- Docker stats: 18 mẫu/service; CPU cao nhất API 132.14%, PostgreSQL 39.61%,
  web 6.4%. Bộ nhớ mẫu cuối 353.4, 194, 141.2 MiB; không phải peak.
- Restart API: healthy, readiness `paysim-lightgbm-v1`; fingerprint trước/sau khớp:

```text
transactions: 4780 | 65110810ccf96a2498533aaf9b61930f
feedback:        1 | 86db1cdac646e25b645d2cd7e9f53ce8
audit:           1 | fb82822f4e7283fce327e3bb4daf1804
```

Stack/network tạm `fraud-release-97376` đã dọn; PostgreSQL dùng tmpfs, demo
chính không bị chạm. Số liệu Mac không so sánh trực tiếp với Ubuntu VM 2026-10-09.
