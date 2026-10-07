"use client";

import { useEffect, useState } from "react";
import { apiFetch, getApiUrl } from "@/lib/api";

export function useApiResource<T>(path: string, refreshMs = 10000) {
  const [state, setState] = useState<{ path: string; data: T | null; error: string; updatedAt: string }>({
    path, data: null, error: "", updatedAt: "",
  });
  useEffect(() => {
    let disposed = false;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();
    async function refresh() {
      try {
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]);
        const base = await getApiUrl(signal);
        const response = await apiFetch(`${base}${path}`, { signal });
        if (!response.ok) throw new Error(response.status === 404 ? "Không tìm thấy giao dịch đã lưu." : `Không tải được dữ liệu (HTTP ${response.status}).`);
        const data: T = await response.json();
        if (!disposed) setState({ path, data, error: "", updatedAt: new Date().toLocaleTimeString("vi-VN") });
      } catch (cause) {
        if (!disposed) setState((previous) => ({
          path, data: previous.path === path ? previous.data : null,
          updatedAt: previous.path === path ? previous.updatedAt : "",
          error: cause instanceof Error ? cause.message : "Không kết nối được API.",
        }));
      }
      if (!disposed) timer = setTimeout(() => void refresh(), refreshMs);
    }
    void refresh();
    return () => { disposed = true; controller.abort(); clearTimeout(timer); };
  }, [path, refreshMs]);
  return state.path === path ? state : { path, data: null, error: "", updatedAt: "" };
}
