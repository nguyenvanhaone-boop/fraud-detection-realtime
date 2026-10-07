export async function getApiUrl(signal: AbortSignal): Promise<string> {
  const response = await fetch("/api/config", { signal });
  if (!response.ok) throw new Error("Không tải được cấu hình API");
  const config = await response.json();
  const fallback = new URL(window.location.origin);
  fallback.port = "8000";
  const base = new URL(config.apiUrl || fallback.href);
  if (!["http:", "https:"].includes(base.protocol)) throw new Error("URL API không hợp lệ");
  return base.href.replace(/\/$/, "");
}

export async function apiFetch(url: string, options: RequestInit = {}) {
  const headers = new Headers(options.headers);
  if (options.method && options.method !== "GET") headers.set("X-Requested-With", "FraudShield");
  const response = await fetch(url, { ...options, headers, credentials: "include" });
  if (response.status === 401 && !options.signal?.aborted) window.dispatchEvent(new Event("fraud-session-expired"));
  return response;
}
