"use client";

import { createContext, useContext, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { apiFetch, getApiUrl } from "@/lib/api";

type User = { username: string; role: "viewer" | "analyst" };
const AuthContext = createContext<User | null>(null);
export function useUser() { return useContext(AuthContext); }

export function AuthGate({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const generation = useRef(0);
  const changingSession = useRef(false);
  useEffect(() => {
    const controller = new AbortController();
    async function check() {
      if (changingSession.current) return;
      const current = generation.current;
      const valid = () => !controller.signal.aborted && current === generation.current;
      try {
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]);
        const base = await getApiUrl(signal);
        const response = await fetch(`${base}/api/auth/me`, { signal, credentials: "include" });
        if (response.ok) {
          const result: User = await response.json();
          if (valid()) { setUser(result); setError(""); }
        } else if (response.status === 401) { if (valid()) setUser(null); }
        else throw new Error("Không kiểm tra được phiên đăng nhập.");
      } catch { if (valid()) setError("Không kết nối được API. Kiểm tra dịch vụ rồi thử đăng nhập lại."); }
      finally { if (!controller.signal.aborted) setLoading(false); }
    }
    const expire = () => { generation.current++; setUser(null); setError("Vui lòng đăng nhập để tiếp tục."); };
    window.addEventListener("fraud-session-expired", expire);
    void check();
    const timer = setInterval(() => void check(), 30000);
    return () => { controller.abort(); clearInterval(timer); window.removeEventListener("fraud-session-expired", expire); };
  }, []);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    generation.current++; changingSession.current = true;
    setBusy(true); setError("");
    try {
      const signal = AbortSignal.timeout(15000);
      const base = await getApiUrl(signal);
      const response = await fetch(`${base}/api/auth/login`, { method: "POST", signal, credentials: "include",
        headers: { "Content-Type": "application/json", "X-Requested-With": "FraudShield" }, body: JSON.stringify({ username: values.get("username"), password: values.get("password") }) });
      if (!response.ok) throw new Error(response.status === 429 ? "Thử đăng nhập quá nhiều lần. Hãy thử lại sau 15 phút." : response.status === 401 ? "Sai tên tài khoản hoặc mật khẩu." : "Đăng nhập thất bại. Kiểm tra API và cấu hình origin.");
      const result: User = await response.json();
      form.reset(); setUser(result);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Không đăng nhập được."); }
    finally { changingSession.current = false; setBusy(false); }
  }

  async function logout() {
    generation.current++; changingSession.current = true;
    setBusy(true); setError("");
    try {
      const signal = AbortSignal.timeout(10000);
      const base = await getApiUrl(signal);
      const response = await apiFetch(`${base}/api/auth/logout`, { method: "POST", signal });
      if (!response.ok && response.status !== 401) throw new Error("Không đăng xuất được. Hãy thử lại.");
      setUser(null);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Không đăng xuất được."); }
    finally { changingSession.current = false; setBusy(false); }
  }

  if (loading) return <div className="p-8 text-text-muted" role="status">FraudShield · Chế độ demo · Đang kiểm tra đăng nhập…</div>;
  if (!user) return <div className="min-h-screen flex items-center justify-center p-6 bg-bg-base"><div className="glass-card p-7 w-full max-w-md space-y-4">
    <p className="text-xs text-primary">FraudShield · Chế độ demo</p><h1 className="text-2xl font-bold">Đăng nhập</h1>
    <p className="text-sm text-text-muted">Viewer chỉ xem dữ liệu. Analyst được gửi giao dịch demo và lưu phản hồi.</p>
    <form onSubmit={login} className="space-y-4">
      <label className="block text-sm">Tên tài khoản<input name="username" required maxLength={80} autoComplete="username" className="block mt-1 w-full p-2 rounded-lg border border-border-default bg-bg-elevated" /></label>
      <label className="block text-sm">Mật khẩu<input name="password" type="password" required maxLength={256} autoComplete="current-password" className="block mt-1 w-full p-2 rounded-lg border border-border-default bg-bg-elevated" /></label>
      <button disabled={busy} className="w-full py-2 rounded-lg bg-primary text-white disabled:opacity-50">{busy ? "Đang đăng nhập…" : "Đăng nhập"}</button>
    </form>
    {error && <p role="alert" className="text-sm text-warning">{error}</p>}
    <p className="text-xs text-text-muted">Liên hệ người vận hành để được cấp tài khoản.</p>
  </div></div>;
  return <AuthContext.Provider value={user}><div className="px-4 py-2 flex flex-wrap items-center gap-4 text-xs bg-bg-surface border-b border-border-default"><span>Đăng nhập: <strong>{user.username}</strong> · {user.role}</span><button disabled={busy} onClick={logout} className="text-primary">Đăng xuất</button>{error && <span role="alert" className="text-warning">{error}</span>}</div>{children}</AuthContext.Provider>;
}
