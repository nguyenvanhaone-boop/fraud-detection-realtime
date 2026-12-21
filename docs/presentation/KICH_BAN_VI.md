# FraudShield — Kịch bản báo cáo đồ án cơ sở (tiếng Việt, ~15 phút)

Đi kèm `docs/presentation/SLIDES_VI.md`. Người nói ghi theo vai trò; nhóm điền tên thật
vào cột "Người nói" trước buổi tập.

## Phân bổ thời gian

| Phần | Slide | Thời lượng | Người nói |
|---|---|---|---|
| Mở đầu, bài toán, 5 môn | 1–3 | 1:30 | Leader (Hảo) |
| Kiến trúc | 4 | 0:45 | Leader (Hảo) |
| AI | 5–6 | 2:15 | `[TBD: phụ trách AI]` |
| Thuật toán | 7–8 | 2:00 | `[TBD: phụ trách Thuật toán]` |
| Lập trình mạng | 9 | 1:15 | `[TBD: phụ trách Lập trình mạng]` |
| Đồ họa | 10 | 1:00 | `[TBD: phụ trách Đồ họa]` |
| Linux, kiểm thử | 11–12 | 1:15 | `[TBD: phụ trách Linux]` |
| **Demo trực tiếp** | — | 4:00 | Leader điều khiển, mỗi người nói phần mình |
| Hạn chế, kết | 13 | 0:30 | Leader (Hảo) |
| **Tổng** | | **14:30** | |

## Lời nói theo slide

**Slide 1–2.** "Nhóm em làm FraudShield, một hệ thống phát hiện giao dịch gian lận gần
thời gian thực. Gian lận rất hiếm — trong bộ dữ liệu PaySim chỉ khoảng một phần nghìn
giao dịch — nên khó phát hiện, và khi phát hiện rồi thì người kiểm tra cần biết vì sao.
Mục tiêu của nhóm là một luồng chạy thật từ đầu đến cuối: nhận giao dịch, chấm điểm,
tạo cảnh báo, giải thích, nhận phản hồi và theo dõi vận hành. Đây là đồ án demo trên
dữ liệu công khai và mô phỏng, không phải hệ thống ngân hàng thật."

**Slide 3.** "Điểm chính của đồ án là: một hệ thống, năm môn học. Mỗi môn không phải
một bài riêng ghép vào, mà là một tầng mà giao dịch thật sự đi qua. Trong phần demo,
thầy cô sẽ thấy một giao dịch đi qua cả năm tầng này."

**Slide 4.** "Giao dịch từ simulator hoặc form demo vào API FastAPI, được chấm điểm
ngay trong request và lưu vào PostgreSQL. Dashboard nhận sự kiện qua WebSocket. Module
đồ thị cập nhật sau mỗi giao dịch. Phía trước là Nginx, systemd tự khởi động hệ thống,
MLflow quản lý model, Prometheus và Grafana giám sát. Redis Streams là hướng phát triển,
nhóm ghi rõ là chưa làm."

**Slide 5.** "Về AI, dữ liệu có hơn 6,3 triệu giao dịch, chỉ 8.213 giao dịch gian lận.
Vì vậy Accuracy vô nghĩa: đoán tất cả là 'không gian lận' đã đúng 99,87%. Nhóm dùng
PR-AUC và chia dữ liệu theo thời gian, để mô hình không được nhìn thấy tương lai."

**Slide 6.** "LightGBM đạt PR-AUC 0,34 trên validation và 0,24 trên test, gấp khoảng
2 lần baseline Logistic Regression trên test. Ở ngưỡng vận hành, nhóm ưu tiên bắt được
84% gian lận; đổi lại precision thấp. Nếu analyst chỉ xem 0,5% giao dịch có điểm cao
nhất thì precision lên 32%. Mỗi cảnh báo có giải thích TreeSHAP. Và nhóm chứng minh được
model đang chạy chính là model đã train: train lại cho ra cùng mã SHA-256, đã đăng ký
trong MLflow."

**Slide 7.** "Về thuật toán, nhóm coi tài khoản là đỉnh và giao dịch là cạnh có hướng,
lưu bằng danh sách kề tự cài. Khi có giao dịch nghi vấn, BFS lấy mạng lưới trong k bước
quanh nó, độ phức tạp O(V + E) trên phần đồ thị con, có giới hạn số đỉnh. BFS cũng dùng
để gom các cụm tài khoản liên thông."

**Slide 8.** "Dấu hiệu rửa tiền là tiền đi vòng: A sang B, B sang C, C quay về A. Nhóm
liệt kê chu trình đơn có giới hạn độ dài. Mỗi chu trình chỉ được tìm từ đỉnh nhỏ nhất
của nó, nên không bị đếm trùng khi xoay vòng và không bỏ sót các vòng chồng nhau. Liệt
kê chu trình không phải tuyến tính — trường hợp xấu là O(V·d^L) — nên nhóm giới hạn độ
dài từ 3 đến 8. Đo thực tế sau 5.000 giao dịch, mỗi lần cập nhật dưới 1 mili giây. Lưu ý:
tài khoản trên đồ thị là mô phỏng, và 4 vòng tìm được là vòng nhóm cấy sẵn để minh họa."

**Slide 9.** "Về mạng, dashboard nhận sự kiện qua WebSocket. Mất kết nối thì tự kết nối
lại, trong lúc đó chuyển sang gọi REST. Mỗi giao dịch có mã riêng nên gửi lại không tạo
trùng: gửi lại 60 lần, cả 60 lần đều trả bản cũ. Nhóm còn tự tìm ra một lỗi: sau Nginx
mọi người dùng chung một IP, nên chỉ cần một người đăng nhập sai 50 lần là khóa tất cả.
Nhóm sửa bằng cách lấy IP thật và giới hạn ngay ở Nginx."

**Slide 10.** "Về đồ họa, mạng lưới được vẽ bằng Canvas 2D thuần. Vị trí các nút do mô
phỏng lực quyết định: các nút đẩy nhau như điện tích, cạnh kéo như lò xo, có lực kéo về
tâm và giảm chấn để hình ổn định. Người dùng zoom tại con trỏ, kéo, thả và chọn nút để
xem chi tiết."

**Slide 11–12.** "Toàn bộ chạy trên Ubuntu như một dịch vụ: systemd tự khởi động, Nginx
phía trước, tường lửa chỉ mở SSH và cổng 80. Nhóm đã khởi động lại máy để thử, khoảng
1 phút sau hệ thống tự chạy lại. Về hiệu năng: 4.744 giao dịch liên tục, không lỗi, p95
91 mili giây; cao nhất khoảng 130 giao dịch mỗi giây."

**Slide 13.** "Hạn chế lớn nhất là precision còn thấp và đồ thị đang dùng tài khoản mô
phỏng. Hướng phát triển là đưa đặc trưng đồ thị vào mô hình, thêm hàng đợi Redis và
triển khai có HTTPS. Nhóm em xin cảm ơn, mời thầy cô đặt câu hỏi."

## Demo trực tiếp (4 phút)

Chuẩn bị trước buổi báo cáo (không làm trước mặt hội đồng):

```bash
# Trên Ubuntu VM đã cài bằng fraudshield-host.sh, hoặc trên máy demo:
bash scripts/demo-service.sh ps                  # postgres, api, web: healthy
curl http://127.0.0.1:8000/health/ready          # "status":"ready", model paysim-lightgbm-v1
bash scripts/monitoring-service.sh check         # Prometheus/Grafana sẵn sàng
```

Mở sẵn các tab: dashboard Tổng quan, trang `/network`, Grafana.

| Thời gian | Thao tác | Nói | Kết quả mong đợi |
|---|---|---|---|
| 0:00–0:30 | Giao dịch → Gửi giao dịch demo → PAYMENT 100, step 350 | "Một giao dịch thanh toán nhỏ bình thường." | Dòng mới hiện ngay không cần tải lại, quyết định `APPROVE` |
| 0:30–1:00 | CASH_OUT 10.000.000, step 350 → gửi | "Một giao dịch rút tiền rất lớn." | `BLOCK_SIMULATED` (mô phỏng, không chặn tiền thật) |
| 1:00–1:45 | Mở cảnh báo vừa tạo → xem TreeSHAP → Nhận xử lý → Kết luận | (AI) "Đây là các yếu tố đẩy điểm rủi ro lên." | Có giải thích, có lịch sử audit |
| 1:45–2:45 | Trang `/network` → tìm `C_RING_0_A` → zoom, kéo nút | (Thuật toán + Đồ họa) "BFS lấy mạng lưới quanh tài khoản, DFS tìm ra vòng A→B→C→A; vị trí nút do mô phỏng lực." | Vòng được tô nổi, bảng bên phải hiện chỉ số đồ thị |
| 2:45–3:15 | Chạy simulator 10 giao dịch | (Mạng) "Các giao dịch đẩy lên qua WebSocket." | Bảng tự cập nhật |
| 3:15–4:00 | Mở Grafana | (Linux) "Độ trễ p95, số giao dịch, tỷ lệ cảnh báo, CPU/RAM." | Biểu đồ có dữ liệu mới |

Lệnh simulator:

```bash
python3 -m simulator.run --username analyst_demo --run-id bao-cao-01 --count 10 --interval 1
```

Dự phòng: nếu demo trực tiếp lỗi, chuyển sang ảnh chụp đã chuẩn bị `[TBD: ảnh dashboard,
cảnh báo + TreeSHAP, /network, Grafana]` và nói rõ đó là ảnh từ lần chạy trước.

## Câu hỏi phản biện thường gặp

1. **Precision chỉ 2,5% có phải mô hình kém?** Dữ liệu chỉ 0,13% là gian lận. Nhóm chọn
   ngưỡng ưu tiên recall vì bỏ sót gian lận tốn hơn nhiều so với cho analyst xem thêm.
   Xét 0,5% giao dịch điểm cao nhất thì precision 32%, recall 42%. PR-AUC 0,24 trên test,
   trong khi đoán ngẫu nhiên chỉ được khoảng 0,004 (tỉ lệ gian lận trên tập test: 3.714/955.448).
2. **Sao không dùng Accuracy?** Đoán tất cả là bình thường đã đúng 99,87% mà không bắt
   được gian lận nào.
3. **Sao chia theo thời gian mà không chia ngẫu nhiên?** Chia ngẫu nhiên làm mô hình học
   từ giao dịch "tương lai", kết quả đẹp giả.
4. **TreeSHAP là gì?** Cách tính đóng góp của từng đặc trưng vào điểm của một giao dịch,
   chính xác cho mô hình cây như LightGBM.
5. **Vì sao liệt kê chu trình không phải O(V+E)?** Số chu trình đơn có thể tăng theo hàm
   mũ. Kiểm tra *có hay không* chu trình mới là O(V+E). Nhóm giới hạn độ dài để chặn chi phí.
6. **Làm sao không đếm trùng một chu trình?** Chỉ nhận chu trình khi đỉnh xuất phát là đỉnh
   nhỏ nhất trong chu trình, nên A→B→C và B→C→A chỉ tính một lần.
7. **Đồ thị có phát hiện rửa tiền thật không?** Không. PaySim trong API không có mã tài
   khoản, nên tài khoản sinh từ hash, các vòng là vòng cấy sẵn. Điểm đồ thị chỉ tham
   khảo, không đổi quyết định của mô hình.
8. **WebSocket mất kết nối thì sao?** Tự kết nối lại với thời gian chờ tăng dần 1–15 giây,
   trong lúc đó gọi REST mỗi 5 giây nên không mất dữ liệu.
9. **Gửi trùng giao dịch thì sao?** `transaction_id` là khóa duy nhất; gửi lại trả bản đã
   lưu, gửi cùng mã mà nội dung khác thì báo xung đột.
10. **Mô phỏng lực có chậm khi nhiều nút?** Lực đẩy tính giữa mọi cặp nút nên O(n²) mỗi
    khung hình; nhóm giới hạn đồ thị con tối đa 200 nút.
11. **Sao không dùng Redis Streams như kế hoạch?** Luồng đồng bộ đã đạt 130 giao dịch/giây
    và p95 91 ms, đủ cho demo; Redis là hướng phát triển (DEC-026).
