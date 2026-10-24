import { AuditHistory } from "@/components/alerts/AuditHistory";
import { PageHeader } from "@/components/ui/PageHeader";

export default function AuditPage() {
  return <div className="space-y-5">
    <PageHeader title="Lịch sử xử lý giao dịch" description="Mọi thay đổi phản hồi analyst theo thứ tự mới nhất. Bản ghi mới xác định người thao tác từ phiên đăng nhập; lịch sử cũ ghi rõ tên tự khai." />
    <AuditHistory />
  </div>;
}
