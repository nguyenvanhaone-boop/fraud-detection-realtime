export function ApiStatus({ error, updatedAt }: { error: string; updatedAt: string }) {
  return <div className="space-y-1.5 text-xs">
    <p role="status" className="flex items-center gap-1.5 text-text-muted">
      <span className={`size-1.5 rounded-full ${error ? "bg-warning" : updatedAt ? "bg-success" : "bg-text-disabled"}`} aria-hidden="true" />
      {updatedAt ? `Đồng bộ API lúc ${updatedAt}` : "Đang tải dữ liệu từ API…"}
    </p>
    {error && <p role="alert" className="rounded-lg bg-warning-soft px-3 py-2 text-warning">{error} {updatedAt ? "Dữ liệu bên dưới có thể đã cũ. " : ""}Tự thử lại sau vài giây.</p>}
  </div>;
}
