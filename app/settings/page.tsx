"use client";

import { Card } from "@/components/ui/Card";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { ModelEvaluation } from "@/lib/live-types";

const FLOW = [
  ["01", "Simulator", "Tạo giao dịch PaySim synthetic theo step, loại và số tiền."],
  ["02", "API + AI", "FastAPI xác thực, chống gửi trùng và chấm điểm bằng model đang chạy."],
  ["03", "PostgreSQL", "Lưu payload, score, policy và timestamp để replay giữ nguyên kết quả."],
  ["04", "Dashboard", "Cập nhật KPI, giao dịch và cảnh báo qua REST/WebSocket snapshot."],
  ["05", "Analyst", "Xem TreeSHAP, nhận xử lý, kết luận FRAUD/LEGITIMATE và tạo audit log."],
] as const;

export default function SettingsPage() {
  const { data, error, updatedAt } = useApiResource<ModelEvaluation>("/api/metrics", 30000);
  const policy = data?.decision_policy;
  const statusLabel = !data ? "Đang tải cấu hình runtime…" : policy?.mode === "demo" ? "Policy demo đang bật" : "Policy đang tắt";

  return <div className="space-y-6 max-w-5xl">
    <div className="space-y-2">
      <span className="text-[11px] font-semibold text-primary">Project map · Demo</span>
      <h1 className="text-2xl font-bold text-text-primary">Mục tiêu và hướng đi</h1>
      <p className="text-sm text-text-secondary max-w-3xl">
        Đây là hệ thống hỗ trợ analyst ưu tiên giao dịch đáng ngờ bằng AI gần thời gian thực.
        Nó không kết nối ngân hàng và không chặn tiền thật.
      </p>
      <ApiStatus error={error} updatedAt={updatedAt} />
    </div>

    <div className="grid gap-3 sm:grid-cols-3"><Card accent="primary"><p className="text-xs text-text-muted">Runtime model</p><p className="font-mono text-lg font-semibold mt-2 break-all">{data?.model_version ?? "—"}</p><p className="text-xs text-text-muted mt-2">Đang được API sử dụng</p></Card><Card accent="success"><p className="text-xs text-text-muted">Trạng thái policy</p><p className="text-lg font-semibold mt-2">{statusLabel}</p><p className="text-xs text-text-muted mt-2">{policy?.mode === "demo" ? `Review ≥ ${policy.review_threshold}` : "Không sinh quyết định mới"}</p></Card><Card accent="info"><p className="text-xs text-text-muted">Độ trễ server p95</p><p className="font-mono text-lg font-semibold mt-2">{data?.latency.p95_ms == null ? "Chưa có mẫu" : `${data.latency.p95_ms.toFixed(2)} ms`}</p><p className="text-xs text-text-muted mt-2">{data?.latency.sample_count ?? 0} giao dịch mới</p></Card></div>
    <Card accent="primary">
      <h2 className="text-sm font-semibold">Một câu mô tả đề tài</h2>
      <p className="mt-2 text-sm text-text-secondary leading-6">
        Nhận giao dịch mô phỏng → tính điểm rủi ro → tạo cảnh báo → giải thích cho analyst → lưu kết luận và audit.
      </p>
    </Card>

    <section aria-labelledby="flow-title">
      <h2 id="flow-title" className="text-sm font-semibold mb-3">Luồng end-to-end</h2>
      <div className="grid gap-3 md:grid-cols-5">
        {FLOW.map(([number, title, description]) => <Card key={number} className="h-full" accent={number === "05" ? "success" : "info"}>
          <p className="font-mono text-xs text-primary">{number}</p>
          <h3 className="mt-3 text-sm font-semibold">{title}</h3>
          <p className="mt-2 text-xs text-text-secondary leading-5">{description}</p>
        </Card>)}
      </div>
    </section>

    <div className="grid gap-4 lg:grid-cols-2">
      <Card>
        <h2 className="text-sm font-semibold">Cách đọc điểm AI</h2>
        <ul className="mt-3 space-y-2 text-xs text-text-secondary leading-5 list-disc pl-4">
          <li>Điểm model từ 0 đến 1 là điểm xếp hạng, chưa phải xác suất gian lận đã calibration.</li>
          <li>TreeSHAP cho biết feature nào đóng góp làm điểm tăng; đó không phải nguyên nhân nhân quả.</li>
          <li>Policy demo hiện tại: {policy?.mode === "demo" ? `REVIEW từ ${policy.review_threshold}; BLOCK_SIMULATED từ ${policy.block_threshold ?? "tắt"}.` : "đang tắt."}</li>
          <li>BLOCK_SIMULATED chỉ là nhãn mô phỏng để trình diễn analyst workflow.</li>
        </ul>
      </Card>
      <Card>
        <h2 className="text-sm font-semibold">Phạm vi nghiệm thu</h2>
        <ul className="mt-3 space-y-2 text-xs text-text-secondary leading-5 list-disc pl-4">
          <li>Model: {data?.model_version ?? "đang tải"}; đánh giá bằng temporal split, PR-AUC, precision và recall.</li>
          <li>Realtime: API đồng bộ, PostgreSQL và WebSocket snapshot mỗi 2 giây.</li>
          <li>Vận hành: Docker Compose trên Ubuntu, SSH tunnel, healthcheck, replay idempotent và audit.</li>
          <li>Chưa thuộc MVP: Redis worker, MLflow, Kubernetes, retrain tự động và kết nối giao dịch thật.</li>
        </ul>
      </Card>
    </div>

    <Card accent="warning">
      <h2 className="text-sm font-semibold">Điều cần nói khi bảo vệ</h2>
      <p className="mt-2 text-xs text-text-secondary leading-5">
        Mục tiêu không phải chứng minh một ngưỡng ngân hàng production. Mục tiêu là chứng minh một pipeline MLOps có thể chạy lại: dữ liệu đi vào, model chấm điểm, cảnh báo được lưu, analyst xử lý được và mọi thay đổi có audit.
      </p>
    </Card>
  </div>;
}
