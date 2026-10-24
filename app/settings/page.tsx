"use client";

import { Card } from "@/components/ui/Card";
import { PageHeader, Stat } from "@/components/ui/PageHeader";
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
  const statusLabel = !data ? "Đang tải…" : policy?.mode === "demo" ? "Policy demo đang bật" : "Policy đang tắt";

  return <div className="max-w-6xl space-y-5">
    <PageHeader title="Pipeline & cấu hình demo"
      description="Hệ thống hỗ trợ analyst ưu tiên giao dịch đáng ngờ bằng AI gần thời gian thực. Không kết nối ngân hàng và không chặn tiền thật."
      meta={<ApiStatus error={error} updatedAt={updatedAt} />} />

    <div className="grid gap-3 sm:grid-cols-3">
      <Stat label="Runtime model" value={<span className="text-base">{data?.model_version ?? "—"}</span>} hint="Đang được API sử dụng" />
      <Stat label="Trạng thái policy" tone={policy?.mode === "demo" ? "warning" : undefined} value={<span className="font-sans text-base">{statusLabel}</span>} hint={policy?.mode === "demo" ? `Review ≥ ${policy.review_threshold} · chặn ≥ ${policy.block_threshold ?? "tắt"}` : "Không sinh quyết định mới"} />
      <Stat label="Độ trễ server p95" value={data?.latency.p95_ms == null ? "—" : `${data.latency.p95_ms.toFixed(2)} ms`} hint={`${data?.latency.sample_count ?? 0} giao dịch mới`} />
    </div>

    <Card title="Luồng end-to-end" description="Nhận giao dịch mô phỏng → tính điểm rủi ro → tạo cảnh báo → giải thích cho analyst → lưu kết luận và audit.">
      <ol className="grid gap-3 md:grid-cols-5">
        {FLOW.map(([number, title, description], index) => <li key={number} className="relative rounded-lg border border-border-default bg-bg-elevated/50 p-4">
          <div className="flex items-center gap-2">
            <span className="grid size-6 place-items-center rounded-full bg-primary-soft font-mono text-[11px] font-semibold text-primary">{number}</span>
            <h3 className="text-[13px] font-semibold">{title}</h3>
          </div>
          <p className="mt-2 text-xs leading-5 text-text-secondary">{description}</p>
          {index < FLOW.length - 1 && <span aria-hidden="true" className="absolute -right-2.5 top-1/2 z-10 hidden -translate-y-1/2 text-text-disabled md:block">›</span>}
        </li>)}
      </ol>
    </Card>

    <div className="grid gap-4 lg:grid-cols-2">
      <Card title="Cách đọc điểm AI">
        <ul className="list-disc space-y-2 pl-4 text-xs leading-5 text-text-secondary">
          <li>Điểm model từ 0 đến 1 là điểm xếp hạng, chưa phải xác suất gian lận đã calibration.</li>
          <li>TreeSHAP cho biết feature nào đóng góp làm điểm tăng; đó không phải nguyên nhân nhân quả.</li>
          <li>Policy demo hiện tại: {policy?.mode === "demo" ? `REVIEW từ ${policy.review_threshold}; BLOCK_SIMULATED từ ${policy.block_threshold ?? "tắt"}.` : "đang tắt."}</li>
          <li>BLOCK_SIMULATED chỉ là nhãn mô phỏng để trình diễn analyst workflow.</li>
        </ul>
      </Card>
      <Card title="Phạm vi nghiệm thu">
        <ul className="list-disc space-y-2 pl-4 text-xs leading-5 text-text-secondary">
          <li>Model: {data?.model_version ?? "đang tải"}; đánh giá bằng temporal split, PR-AUC, precision và recall.</li>
          <li>Realtime: API đồng bộ, PostgreSQL và WebSocket snapshot mỗi 2 giây.</li>
          <li>Vận hành: Docker Compose trên Ubuntu, SSH tunnel, healthcheck, replay idempotent và audit.</li>
          <li>Chưa thuộc MVP: Redis worker, MLflow, Kubernetes, retrain tự động và kết nối giao dịch thật.</li>
        </ul>
      </Card>
    </div>

    <Card title="Điều cần nói khi bảo vệ">
      <p className="text-xs leading-5 text-text-secondary">
        Mục tiêu không phải chứng minh một ngưỡng ngân hàng production. Mục tiêu là chứng minh một pipeline MLOps có thể chạy lại: dữ liệu đi vào, model chấm điểm, cảnh báo được lưu, analyst xử lý được và mọi thay đổi có audit.
      </p>
    </Card>
  </div>;
}
