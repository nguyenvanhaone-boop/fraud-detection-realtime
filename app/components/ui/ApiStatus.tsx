export function ApiStatus({ error, updatedAt }: { error: string; updatedAt: string }) {
  return <div className="space-y-1 text-xs text-text-muted">
    <p role="status">{updatedAt ? `Đồng bộ API lúc ${updatedAt}` : "Đang tải dữ liệu từ API…"}</p>
    {error && <p role="alert" className="text-warning">{error} {updatedAt ? "Dữ liệu bên dưới có thể đã cũ. " : ""}Tự thử lại sau vài giây.</p>}
  </div>;
}
