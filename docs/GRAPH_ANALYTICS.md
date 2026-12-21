# Phân tích Mạng lưới Giao dịch & Đồ thị (Graph Analytics & Network Visualization)

Tài liệu thiết kế, thuật toán và hướng dẫn vận hành cho module **Graph Analytics & Network Visualization** do **`Hoanglv253` (Long Văn Hoàng)** đảm nhiệm theo phân công nhiệm vụ đồ án Topic 14.

> **Lưu ý dữ liệu mô phỏng & phạm vi chấm điểm:**
> - Contract API hiện tại không chứa `account_id`, nên các nút tài khoản trên đồ thị được **sinh xác định từ hash của `transaction_id`** (`derive_accounts`), và các vòng `C_RING_0..3` là **vòng tự cấy sẵn để minh họa thuật toán** trên đồ thị mô phỏng (không phải phát hiện rửa tiền thật).
> - Điểm bổ trợ `graph_risk_boost` trên trang `/network` và `/api/graph/accounts/{id}/features` **chỉ phục vụ tham khảo**, **không cộng vào `risk_score` và không làm thay đổi quyết định (`APPROVE` / `REVIEW` / `BLOCK_SIMULATED`)** của mô hình chính.

---

## 1. Tổng quan ma trận công việc 5 mảng

| Mảng công việc | Yêu cầu phân công | Giải pháp kỹ thuật đã triển khai | File mã nguồn chính |
|---|---|---|---|
| **1. AI** | Dùng đặc trưng đồ thị cho mô hình xếp hạng rủi ro | Trích xuất các chỉ số topology đồ thị (In-degree, Out-degree, Flow ratio, liên kết tài khoản cảnh báo, cờ chu trình rửa tiền) làm điểm bổ trợ rủi ro (`graph_risk_boost`) và sinh reason codes tự động. | `backend/app/graph.py` (`extract_node_features`) |
| **2. Linux** | Triển khai dịch vụ phân tích đồ thị, job định kỳ và log | Script vận hành `scripts/graph-service.sh` hỗ trợ đồng bộ, phân tích định kỳ (daemon), quản lý tiến trình bằng PID file, ghi log `logs/graph-service.log` phân quyền mode 600. | `scripts/graph-service.sh`, `scripts/test-graph-analytics.sh` |
| **3. Thuật toán** | Adjacency list, BFS/DFS, thành phần liên thông hoặc chu trình | Cài đặt cấu trúc danh sách kề `AdjacencyList` có hướng; thuật toán `BFS` trích xuất đồ thị con k-hop; thuật toán `DFS` liệt kê chu trình đơn có giới hạn độ dài `max_length` (xem 2.3); thuật toán tìm cụm liên thông (Connected Components). | `backend/app/graph.py`, `backend/tests/test_graph.py` |
| **4. Lập trình mạng** | API truy vấn đồ thị con, phân trang/giới hạn dữ liệu và cập nhật | Bổ sung các REST endpoint trong FastAPI: `/api/graph/subgraph`, `/api/graph/cycles`, `/api/graph/stats`, `/api/graph/sync`, `/api/graph/accounts/{id}/features`. Tự động cập nhật đồ thị thời gian thực khi có giao dịch mới. | `backend/app/main.py` |
| **5. Đồ họa máy tính** | Vẽ đồ thị bằng Canvas/WebGL, bố trí nút, zoom/pan và chọn nút/cạnh | Component `NetworkGraphCanvas.tsx` dựng bằng HTML5 Canvas 2D thuần, mô phỏng lực vật lý (Force-Directed Graph: Coulomb repulsion + Hooke spring), hỗ trợ zoom, pan, kéo thả nút, chọn node/cạnh, phân màu trạng thái rủi ro. | `app/components/graph/NetworkGraphCanvas.tsx`, `app/network/page.tsx` |

---

## 2. Kiến trúc thuật toán đồ thị (`backend/app/graph.py`)

### 2.1. Cấu trúc dữ liệu Danh sách kề (`AdjacencyList`)
* **Đỉnh (`GraphNode`)**: Đại diện cho tài khoản ngân hàng (`account_id`), lưu trữ bậc vào (`in_degree`), bậc ra (`out_degree`), tổng tiền chuyển đến/đi, quyết định rủi ro cao nhất (`BLOCK_SIMULATED`, `REVIEW`, `APPROVE`), và cờ tham gia chu trình (`is_in_cycle`).
* **Cạnh (`GraphEdge`)**: Đại diện cho giao dịch chuyển tiền có hướng (`source` ➔ `target`), lưu mã giao dịch `transaction_id`, số tiền `amount`, loại giao dịch `type`, bước thời gian `step`, và trạng thái xử lý.

### 2.2. Thuật toán BFS trích xuất đồ thị con (k-hop Ego Network)
* **Mục đích**: Từ một tài khoản hoặc giao dịch nghi vấn, trích xuất mạng lưới lân cận trong bán kính $k$ bước (mặc định $k=2$), giới hạn tối đa $N$ đỉnh để không làm quá tải băng thông và render.
* **Độ phức tạp**: Thời gian $O(V_{sub} + E_{sub})$, Không gian bộ nhớ $O(V_{sub})$.

### 2.3. Thuật toán phát hiện chu trình đơn có giới hạn độ dài (`Cycle Detection`)
* **Mục đích**: Phát hiện các chu trình luân chuyển tiền khép kín (Circular transaction routing: $A \rightarrow B \rightarrow C \rightarrow A$).
* **Giải thuật**: Liệt kê chu trình đơn có giới hạn độ dài `max_length` xuất phát từ từng đỉnh gốc theo thứ tự chuẩn hóa (`nxt >= start`, chỉ dùng `on_path` trên nhánh đệ quy hiện tại thay vì `visited` dùng chung), giúp phát hiện đầy đủ các chu trình chồng nhau mà không bỏ sót hay trùng lặp hoán vị. Kết quả được cache theo `max_length` và đồng bộ tự động sau mỗi `add_transaction()`.
* **Độ phức tạp**: liệt kê mọi chu trình đơn **không** phải $O(V+E)$: số chu trình có thể tăng theo hàm mũ. Nhờ giới hạn độ dài $L$ = `max_length` (API cho phép 3–8), mỗi gốc duyệt tối đa các đường đi đơn dài $\le L$, nên chi phí xấu nhất khoảng $O(V \cdot d^{L})$ với $d$ là bậc ra lớn nhất; bộ nhớ $O(L)$ cho đường đi hiện tại cộng với kết quả. Chỉ *kiểm tra có chu trình hay không* mới là $O(V+E)$ (DFS ba màu). Trên dữ liệu mô phỏng hiện tại, tài khoản dạng C→M hầu như không có cạnh ra từ M nên mỗi lần duyệt rất ngắn.
* **An toàn luồng (`Thread-safety`)**: Các thao tác đọc/ghi đồ thị trong RAM được bảo vệ bởi `threading.RLock()` để tránh race condition khi FastAPI chạy nhiều request đồng thời trong threadpool.

---

## 3. Đặc trưng AI bổ trợ xếp hạng rủi ro

Khi phân tích một tài khoản `account_id`, hàm `extract_node_features()` tính toán các chỉ số:
1. `flow_ratio`: Tỷ lệ giữa tổng tiền nhận vào và tổng tiền chuyển đi. Tỷ lệ đột biến chỉ nhận hoặc chỉ chuyển phân tán là dấu hiệu gom tiền/rút tiền.
2. `is_in_cycle`: Cộng thêm tới +25.0 điểm rủi ro nếu tài khoản nằm trong vòng quay tiền khép kín.
3. `neighbor_fraud_count`: Số lượng đối tác lân cận trực tiếp đã bị đánh dấu `REVIEW` hoặc `BLOCK_SIMULATED`.
4. Sinh tự động các mã nguyên nhân AI:
   * `GRAPH_CYCLE_DETECTED`: Tài khoản nằm trong chu trình luân chuyển tiền khép kín.
   * `GRAPH_HIGH_OUT_DEGREE`: Phân tán tiền tới nhiều tài khoản nhận khác nhau.
   * `GRAPH_FRAUD_RING_LINK`: Liên kết trực tiếp với các tài khoản rủi ro cao.

---

## 4. Giao diện Đồ họa Canvas tương tác (`app/network/page.tsx`)

* Màn hình điều tra mạng lưới được tích hợp trực tiếp vào thanh điều hướng bên trái (`/network`).
* **Canvas tương tác**:
  * Mô phỏng lực vật lý: Lực đẩy Coulomb giữa các node, lực kéo Hooke dọc theo giao dịch, trọng lực kéo về tâm và giảm chấn êm dịu (damping 0.82).
  * Điều khiển: Phóng to (Zoom In), thu nhỏ (Zoom Out), đặt lại vị trí (Reset), tạm dừng/tiếp tục mô phỏng vật lý.
  * Tương tác chuột: Cuộn chuột để zoom tại tâm con trỏ, kéo nền để pan, kéo thả node để xem cấu trúc cụm.
  * Bảng thanh tra bên phải: Xem chi tiết tài khoản được chọn, các chỉ số bậc, phân tích dòng tiền và các mã cảnh báo AI.

---

## 5. Hướng dẫn vận hành trên Linux (`scripts/graph-service.sh`)

```bash
# 1. Chạy phân tích offline và in báo cáo cấu trúc đồ thị ra terminal
bash scripts/graph-service.sh analyze

# 2. Đồng bộ hóa đồ thị với cơ sở dữ liệu qua API backend
bash scripts/graph-service.sh sync

# 3. Khởi động tiến trình daemon chạy ngầm phân tích định kỳ mỗi 30 giây
bash scripts/graph-service.sh daemon 30 &

# 4. Kiểm tra trạng thái tiến trình daemon
bash scripts/graph-service.sh status

# 5. Xem nhật ký log vận hành (phân quyền mode 600)
bash scripts/graph-service.sh logs 20

# 6. Dừng tiến trình daemon
bash scripts/graph-service.sh stop

# 7. Chạy bộ kiểm thử tự động toàn bộ module đồ thị
bash scripts/test-graph-analytics.sh
```
