# Công cụ và hướng dẫn chuẩn bị môi trường

Tài liệu dành cho nhóm 4 người, đi cùng [PLAN.md](../PLAN.md). Cập nhật: 2026-10-07.

Để chạy bản MVP đã nghiệm thu, bắt đầu với [runbook demo](DEMO_RUNBOOK.md)
và [hướng dẫn nhận bản bàn giao](RELEASE_HANDOFF.md). Phần dưới dành cho setup
môi trường phát triển; các dịch vụ mở rộng không bắt buộc để chạy MVP.

## 1. Những gì cần cài ngay

Ubuntu 24.04 LTS là môi trường triển khai chuẩn. macOS dùng để phát triển; Windows
dùng WSL2 Ubuntu khi cần chạy script Linux.

| Công cụ | Phiên bản/khuyến nghị | Ai cần | Mục đích |
|---|---|---|---|
| Git | Bản ổn định | Cả nhóm | Clone, branch, commit, pull và push |
| Tài khoản GitHub | Đã chấp nhận lời mời repository | Cả nhóm | Cộng tác và review PR |
| VS Code hoặc IDE tương đương | Bản ổn định | Cả nhóm | Viết và debug code |
| Node.js + npm | Node 22.x, ít nhất 22.13.0; npm đi kèm | Cả nhóm | Chạy giao diện và phần đồ họa |
| Python + pip + venv | Thống nhất Python 3.12.x | Cả nhóm | AI, simulator, API và thuật toán |
| Docker + Compose v2 | Docker Desktop trên Mac/Windows; Engine + Compose plugin trên Ubuntu | Cả nhóm | Chạy dịch vụ khi có Compose |
| Chrome/Firefox/Edge | Có DevTools | Cả nhóm | Kiểm tra UI, HTTP, WebSocket và đồ họa |
| Ubuntu 24.04 LTS | WSL2/VM hoặc máy Linux | Môi trường tích hợp chung; mỗi bạn cần thực hành Linux | Kiểm chứng triển khai môn Linux |

Python 3.12 là môi trường nhóm đề xuất; chưa có lockfile Python hoặc kiểm chứng trên cả ba hệ điều hành. `ml/requirements.txt` hiện quy định khoảng phiên bản, vì vậy các lần cài khác ngày có thể nhận phiên bản khác nhau. Owner phải kiểm thử và khóa dependency khi bàn giao module.

### Công cụ hỗ trợ, không bắt buộc

- **GitHub CLI (`gh`):** tạo PR và xem trạng thái repository từ terminal.
- **Postman hoặc Bruno:** kiểm thử API; có thể dùng curl và Swagger UI khi backend đã có.
- **DBeaver:** xem PostgreSQL sau khi dịch vụ đã được triển khai.
- **JupyterLab:** khám phá dữ liệu; logic chính vẫn phải nằm trong script/module.
- **VS Code extensions:** Python, Pylance, ESLint, Docker; WSL nếu dùng Windows.
- **Wireshark:** phục vụ bài phân tích giao thức khi cần; không cần để chạy dự án.

Không cần GPU/CUDA, TensorFlow, PyTorch, Kafka, RabbitMQ, Kubernetes hoặc OpenStack cho phạm vi hiện tại. Queue đã chọn là Redis Streams; mô hình chính đã chọn là LightGBM.

## 2. Cài công cụ theo hệ điều hành

### Windows: dùng WSL2 Ubuntu

Trong PowerShell với quyền quản trị:

```powershell
wsl --install -d Ubuntu-24.04
```

Khởi động lại nếu Windows yêu cầu, mở Ubuntu và tạo user Linux. Cài [Docker Desktop cho Windows](https://docs.docker.com/desktop/setup/install/windows-install/), bật WSL integration cho Ubuntu. Cài [VS Code](https://code.visualstudio.com/) và extension WSL.

Sau đó chạy các lệnh Ubuntu bên dưới **trong terminal WSL**. Clone vào `~/projects`, giữ Node, Python, `.venv` và `node_modules` trong cùng môi trường Linux. Mở repo bằng `code .` nếu dùng VS Code.

Các script vận hành hiện dùng Bash cho kiểm tra/vận hành, nên dùng WSL cho quy trình Linux. Không cài thêm Docker Engine trong WSL nếu đã dùng Docker Desktop integration.

### Ubuntu 24.04 hoặc Ubuntu trong WSL

```bash
sudo apt update
sudo apt install -y git curl ca-certificates build-essential python3 python3-pip python3-venv
```

Cài nvm theo [hướng dẫn chính thức](https://github.com/nvm-sh/nvm#installing-and-updating), mở lại terminal rồi chạy:

```bash
nvm install 22
nvm use 22
node --version
npm --version
python3 --version
```

Ubuntu 24.04 cung cấp Python 3.12. Không dựa vào `apt install nodejs` mặc định vì có thể không đạt yêu cầu Node của repo.

Với Ubuntu độc lập/VM, cài Docker Engine và Compose plugin theo [hướng dẫn Docker cho Ubuntu](https://docs.docker.com/engine/install/ubuntu/). Với WSL dùng Docker Desktop như trên. Kiểm tra khi Docker đã chạy:

```bash
docker version
docker compose version
docker run --rm hello-world
```

Nếu user Ubuntu chưa có quyền Docker, dùng `sudo docker ...` theo cấu hình máy; không đổi quyền Docker socket thành cho mọi người ghi.

### macOS

Cài [Homebrew](https://brew.sh/) nếu chưa có, sau đó:

```bash
brew install git node@22 python@3.12
export PATH="$(brew --prefix node@22)/bin:$PATH"
brew install --cask docker
```

Mở Docker Desktop để khởi động engine. Dòng `export` áp dụng cho terminal hiện tại; thêm dòng đó vào `~/.zshrc` nếu muốn dùng Node 22 cho các terminal mới. Tạo venv bằng `python3.12` ở bước tiếp theo.

Mac Apple Silicon dùng bản Docker và Ubuntu VM ARM64. Nếu cần thực hành Ubuntu, dùng VM đang có hoặc UTM/Parallels; không phải cài cả hai. Kiểm tra image dịch vụ hỗ trợ kiến trúc CPU trước khi chốt Compose.

Khi bắt đầu dùng LightGBM trên macOS, có thể cần OpenMP:

```bash
brew install libomp
```

## 3. Clone và cấu hình Git

Sau khi chấp nhận lời mời GitHub, chạy trong terminal macOS/Linux/WSL:

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/nguyenvanhaone-boop/fraud-detection-realtime.git
cd fraud-detection-realtime
git config user.name "TEN_CUA_BAN"
git config user.email "EMAIL_GITHUB_HOAC_NOREPLY_CUA_BAN"
git switch -c chore/setup-ten-cua-ban
```

Thay tên/email trước khi chạy; cấu hình trên chỉ áp dụng cho repo này. Nếu đã clone, mở bản clone hiện có. Dùng Git credential manager hoặc `gh auth login` rồi `gh auth setup-git` để xác thực HTTPS; mật khẩu tài khoản GitHub không dùng làm mật khẩu Git HTTPS.

## 4. Thư viện hiện có: cài từ manifest của repo

### Frontend và đồ họa: cả nhóm

Chạy từ thư mục gốc repo:

```bash
npm ci
npm run dev:web
```

Mở URL terminal in ra. Dừng dev server bằng Ctrl+C. Các lệnh kiểm tra có sẵn:

```bash
npm run lint
npm run build
npm test
```

`npm test` đã bao gồm build. Chạy nó khi cần kiểm tra render; không cần build lặp lại ngay trước đó. Chưa xác nhận toàn bộ các lệnh đều thành công trên máy mới.

`npm ci` dùng `package-lock.json`, tự cài React, TypeScript, vinext/Vite, Tailwind CSS, Recharts, Lucide React và ESLint. Không cài riêng từng thư viện hoặc cài global Vite/TypeScript.

Canvas 2D, SVG và WebSocket client có sẵn trong trình duyệt. Không cần cài package để dùng chúng; Recharts đã có cho biểu đồ. Thêm Three.js/D3 chỉ khi chức năng thực sự cần và được review.

### AI baseline: cả nhóm để kiểm tra nền tảng chung

Trên Ubuntu/WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Trên macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Sau khi kích hoạt venv, chạy từ thư mục gốc:

```bash
python -m pip install --upgrade pip
python -m pip install -r ml/requirements.txt
python -m pip check
python -m pytest ml/tests -q
```

Các dependency hiện có:

| Package | Khoảng phiên bản trong repo | Công dụng |
|---|---|---|
| numpy | >=1.26, <3.0 | Tính toán số và scoring |
| pandas | >=2.2, <3.0 | Đọc, xử lý dữ liệu |
| matplotlib | >=3.9, <4.0 | Vẽ kết quả EDA/đánh giá |
| scikit-learn | >=1.8, <2.0 | Baseline và metrics |
| lightgbm | ==4.7.0 | Model chính và TreeSHAP |
| pytest | >=8.0, <9.0 | Kiểm thử Python |

Chạy test trước; các script EDA/train toàn bộ cần PaySim đặt theo [data/README.md](../data/README.md). Dữ liệu CSV không đi kèm clone. Không commit `.venv`, dữ liệu thô hoặc model lớn. Không dùng `sudo pip install` vào Python hệ thống.

## 5. Phần bổ sung theo người và nhiệm vụ

API baseline đã có dependency khóa phiên bản trong `backend/requirements.txt`
và chạy bằng Docker, không cần cài Python trên host. Xem [API runbook](../backend/README.md).
Các thư viện trong bảng sau là dự kiến cho phạm vi hoàn chỉnh; chỉ cài những
gì manifest của module hiện tại yêu cầu. Owner kiểm thử và gửi PR khi bổ sung.

| Người | Công cụ/thư viện bổ sung khi làm task | Phần cần bàn giao |
|---|---|---|
| Hảo - leader | Simulator hiện dùng Python standard library, không cần httpx; GitHub CLI tùy chọn; MLflow client khi tích hợp | Contract, simulator, cấu hình chung và kiểm thử tích hợp |
| BauThai04 | `lightgbm`, `mlflow`; `jupyterlab` tùy chọn | Training/scoring, experiment, dependency có phiên bản và model metadata |
| hiep-hiep186 | `fastapi`, `uvicorn[standard]`, `pydantic-settings`, `sqlalchemy`, `alembic`, `psycopg[binary]`, `redis`, `httpx`, `pytest-asyncio` | API, PostgreSQL migration, Redis consumer, kiểm thử mạng và manifest backend |
| Hoanglv253 | `prometheus-client` khi bổ sung metrics; `networkx` nếu cần đối chiếu thuật toán graph; Docker/Compose | Hạ tầng, monitoring và graph module; phối hợp leader về Compose chung |

FastAPI sử dụng Pydantic để validate request; `pydantic-settings` phục vụ cấu hình môi trường. Thư viện Python `redis` là client, không thay thế Redis server. Nếu làm I/O bất đồng bộ thì thống nhất dùng client/driver async và kiểm thử tương ứng.

Với môn thuật toán, tự cài đặt phần BFS/DFS/sliding window cần đánh giá và so sánh; không chỉ gọi NetworkX rồi coi là hoàn thành yêu cầu môn học. Với môn đồ họa, có phần dựng hình/tương tác Canvas/SVG phù hợp yêu cầu giảng viên.

## 6. Dịch vụ chung chạy qua Docker

| Dịch vụ | Mục đích | Ai chuẩn bị cấu hình |
|---|---|---|
| PostgreSQL | Lưu giao dịch, kết quả và audit log | hiep-hiep186 + Hoanglv253 |
| Redis | Redis Streams cho luồng giao dịch | hiep-hiep186 + Hoanglv253 |
| MLflow server | Experiment/model metadata và artifact storage | BauThai04 + Hoanglv253 |
| Prometheus + Grafana | Thu thập metrics và dashboard vận hành | Hoanglv253 |
| API/worker/frontend | Chạy các module ứng dụng | Mỗi owner viết Dockerfile; leader tích hợp |

Đã có `Dockerfile.web`/`infra/compose.web.yaml` cho dashboard và
`Dockerfile.api`/`infra/compose.api.yaml` cho API baseline + PostgreSQL.
MVP demo dùng thêm `infra/compose.lightgbm.yaml` và `infra/compose.demo.yaml`:
API LightGBM/PostgreSQL và dashboard REST/WebSocket đã nghiệm thu trên Ubuntu VM,
gồm luồng analyst/audit và giữ dữ liệu qua reboot. Redis, worker riêng, MLflow
và Prometheus/Grafana trong bảng là hướng mở rộng, chưa được triển khai.
Xem [quy trình vận hành Linux](LINUX.md).

Leader và owner hạ tầng cần chốt image tag cụ thể, volume lưu dữ liệu, healthcheck, cổng dịch vụ và `.env.example`. MLflow client/server dùng phiên bản tương thích. Không dùng tag `latest` làm mốc demo. Các file legacy D1/Drizzle chỉ còn để tham khảo; chưa phải PostgreSQL nghiệp vụ và không được dùng làm backend Linux.

## 7. Checklist mỗi người gửi lại leader

```text
GitHub username:
Hệ điều hành / kiến trúc CPU:
RAM / dung lượng trống:
git --version:
node --version: (22.x, >=22.13.0)
npm --version:
python --version: (3.12.x trong venv)
docker version:
docker compose version:
npm ci + mở giao diện: PASS / lỗi cụ thể
python -m pip check: PASS / lỗi cụ thể
python -m pytest ml/tests -q: kết quả
Branch setup đã push:
Vướng mắc:
```

Máy 16 GB RAM phù hợp hơn khi chạy cả training và nhiều container; máy ít RAM dùng dữ liệu mẫu và bật dịch vụ theo nhu cầu. Ghi cấu hình máy thực tế khi đo hiệu năng. Chỉ đánh dấu setup hoàn thành sau khi người dùng chạy kiểm tra trên máy của mình.
