"use client";

import { useEffect, useRef, useState, useCallback } from "react";

type ConnectionStatus = "connecting" | "connected" | "reconnecting" | "disconnected";

interface WebSocketMessage {
  type: string;
  data: unknown;
}

interface UseWebSocketOptions {
  url: string;
  onMessage?: (msg: WebSocketMessage) => void;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
}

export function useWebSocket({
  url,
  onMessage,
  reconnectInterval = 2000,
  maxReconnectAttempts = 10,
}: UseWebSocketOptions) {
  const [status, setStatus] = useState<ConnectionStatus>("connecting");
  const wsRef = useRef<WebSocket | null>(null);
  const onMessageRef = useRef(onMessage);

  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    let disposed = false;
    let attempts = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let socket: WebSocket | null = null;

    function retry() {
      if (disposed) return;
      setStatus("disconnected");
      if (attempts < maxReconnectAttempts) {
        attempts += 1;
        timer = setTimeout(() => {
          if (disposed) return;
          setStatus("reconnecting");
          connect();
        }, reconnectInterval * Math.min(attempts, 5));
      }
    }

    function connect() {
      if (disposed) return;
      try {
        const ws = new WebSocket(url);
        socket = ws;
        wsRef.current = ws;
        ws.onopen = () => {
          if (disposed) return;
          attempts = 0;
          setStatus("connected");
        };
        ws.onmessage = (event) => {
          if (disposed) return;
          try {
            const msg = JSON.parse(event.data) as WebSocketMessage;
            onMessageRef.current?.(msg);
          } catch {
            // Ignore non-JSON messages.
          }
        };
        ws.onclose = retry;
        ws.onerror = () => ws.close();
      } catch {
        timer = setTimeout(retry, 0);
      }
    }

    connect();
    return () => {
      disposed = true;
      clearTimeout(timer);
      if (socket) {
        socket.onopen = socket.onmessage = socket.onclose = socket.onerror = null;
        socket.close();
      }
      if (wsRef.current === socket) wsRef.current = null;
    };
  }, [url, reconnectInterval, maxReconnectAttempts]);

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  return { status, send };
}
