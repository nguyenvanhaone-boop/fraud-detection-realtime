"use client";

import { apiFetch } from "@/lib/api";

import { useEffect, useState } from "react";
import type { DashboardSnapshot } from "@/lib/live-types";

export function useRealtimeData() {
  const [snapshot, setSnapshot] = useState<DashboardSnapshot | null>(null);
  const [status, setStatus] = useState("Đang kết nối");
  const [error, setError] = useState("");
  const [apiUrl, setApiUrl] = useState("");
  const [updatedAt, setUpdatedAt] = useState("");

  useEffect(() => {
    let disposed = false;
    let socket: WebSocket | null = null;
    let retry: ReturnType<typeof setTimeout>;
    let polling: ReturnType<typeof setTimeout>;
    let heartbeat: ReturnType<typeof setInterval>;
    let attempts = 0;
    let revision = 0;
    let lastMessage = 0;
    const controller = new AbortController();

    function accept(data: DashboardSnapshot) {
      if (disposed) return;
      if (!Number.isInteger(data.total) || !Array.isArray(data.transactions)) throw new Error("Invalid snapshot");
      revision += 1;
      setSnapshot(data);
      setError("");
      setUpdatedAt(new Date().toLocaleTimeString("vi-VN"));
    }

    async function start() {
      try {
        const response = await fetch("/api/config", { signal: controller.signal });
        if (!response.ok) throw new Error("Không tải được cấu hình API");
        const config = await response.json();
        const base = new URL(config.apiUrl || `${window.location.protocol}//${window.location.hostname}:8000`);
        if (!["http:", "https:"].includes(base.protocol)) throw new Error("URL API không hợp lệ");
        if (disposed) return;
        const url = base.href.replace(/\/$/, "");
        setApiUrl(url);

        async function refresh() {
          const before = revision;
          try {
            const result = await apiFetch(`${url}/api/dashboard`, {
              signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]),
            });
            if (!result.ok) throw new Error(`API HTTP ${result.status}`);
            const data = await result.json();
            if (!disposed && revision === before) {
              accept(data);
              if (socket?.readyState !== WebSocket.OPEN) setStatus("REST · đang nối lại realtime");
            }
          } catch {
            if (!disposed && revision === before) {
              setStatus("Mất kết nối");
              setError("Không truy cập được API. Dữ liệu đang hiển thị có thể đã cũ; hệ thống sẽ tự thử lại.");
            }
          }
          if (!disposed) polling = setTimeout(() => {
            if (socket?.readyState !== WebSocket.OPEN) void refresh();
            else polling = setTimeout(() => void refresh(), 10000);
          }, 5000);
        }

        function connect() {
          if (disposed) return;
          const wsUrl = new URL(`${url}/ws/events`);
          wsUrl.protocol = base.protocol === "https:" ? "wss:" : "ws:";
          const ws = new WebSocket(wsUrl);
          socket = ws;
          lastMessage = Date.now();
          ws.onmessage = (event) => {
            if (disposed || socket !== ws) return;
            try {
              const message = JSON.parse(event.data);
              if (message.type === "transactions.snapshot") {
                accept(message.data);
                lastMessage = Date.now();
                attempts = 0;
                setStatus("Realtime đang kết nối");
              }
            } catch { ws.close(); }
          };
          ws.onerror = () => ws.close();
          ws.onclose = () => {
            if (disposed || socket !== ws) return;
            setStatus("Đang nối lại realtime");
            retry = setTimeout(connect, Math.min(1000 * 2 ** attempts++, 15000));
          };
        }
        void refresh();
        connect();
        heartbeat = setInterval(() => {
          if (Date.now() - lastMessage > 10000) socket?.close();
        }, 3000);
      } catch (cause) {
        if (!disposed) {
          setStatus("Mất kết nối");
          setError(cause instanceof Error ? cause.message : "Không kết nối được API");
          retry = setTimeout(() => void start(), 5000);
        }
      }
    }
    void start();
    return () => {
      disposed = true;
      controller.abort();
      clearTimeout(retry);
      clearTimeout(polling);
      clearInterval(heartbeat);
      socket?.close();
    };
  }, []);

  return { snapshot, status, error, apiUrl, updatedAt };
}
