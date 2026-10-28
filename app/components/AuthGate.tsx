"use client";

import { createContext, useContext, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { ShieldCheck, Lock, User as UserIcon } from "lucide-react";
import { apiFetch, getApiUrl } from "@/lib/api";

type User = { username: string; role: "viewer" | "analyst" };
type Session = { user: User | null; logout: () => void; busy: boolean; error: string };
const AuthContext = createContext<Session | null>(null);
export function useUser() { return useContext(AuthContext)?.user ?? null; }
export function useSession() { return useContext(AuthContext); }

// Every page link is a full document load (vinext beta Link is unreliable), so remember the last
// verified user for this tab and render the dashboard immediately while /api/auth/me re-checks it.
// This is display-only: the API still authorises every request with the session cookie.
const CACHE_KEY = "fraudshield-session-user";
function readCachedUser(): User | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(CACHE_KEY) ?? "null");
    return value && typeof value.username === "string" && (value.role === "viewer" || value.role === "analyst") ? value : null;
  } catch { return null; }
}
function cacheUser(user: User | null) {
  try {
    if (user) sessionStorage.setItem(CACHE_KEY, JSON.stringify({ username: user.username, role: user.role }));
    else sessionStorage.removeItem(CACHE_KEY);
  } catch { /* storage disabled: fall back to waiting for the API check */ }
}

/**
 * `frame` wraps both the loading skeleton and the real page, so the sidebar and header DOM stay
 * mounted when the session check finishes; only the page body is swapped. Replacing the whole
 * tree there used to swallow clicks made right after a page load.
 */
export function AuthGate({ children, fallback, frame }: { children: ReactNode; fallback?: ReactNode; frame?: (content: ReactNode) => ReactNode }) {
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
          if (valid()) { setUser(result); setError(""); cacheUser(result); }
        } else if (response.status === 401) { if (valid()) { setUser(null); cacheUser(null); } }
        else throw new Error("Không kiểm tra được phiên đăng nhập.");
      } catch { if (valid()) setError("Không kết nối được API. Kiểm tra dịch vụ rồi thử đăng nhập lại."); }
      finally { if (!controller.signal.aborted) setLoading(false); }
    }
    const expire = () => { generation.current++; setUser(null); cacheUser(null); setError("Vui lòng đăng nhập để tiếp tục."); };
    window.addEventListener("fraud-session-expired", expire);
    queueMicrotask(() => {
      const cached = readCachedUser();
      if (cached && !controller.signal.aborted) { setUser(cached); setLoading(false); }
    });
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
      form.reset(); setUser(result); cacheUser(result);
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
      setUser(null); cacheUser(null);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Không đăng xuất được."); }
    finally { changingSession.current = false; setBusy(false); }
  }

  const session = { user, logout: () => void logout(), busy, error };
  if (frame && (loading || user)) return <AuthContext.Provider value={session}>{frame(loading
    ? <>{fallback}<span className="sr-only" role="status">FraudShield · Chế độ demo · Đang kiểm tra đăng nhập…</span></>
    : children)}</AuthContext.Provider>;
  if (loading) return <div className="grid min-h-screen place-items-center bg-bg-base p-8" role="status">
    <div className="flex items-center gap-3 text-sm text-text-muted">
      <span className="grid size-8 place-items-center rounded-lg gradient-primary text-white"><ShieldCheck className="size-4" /></span>
      FraudShield · Chế độ demo · Đang kiểm tra đăng nhập…
    </div>
  </div>;
  if (!user) return <LoginScreen busy={busy} error={error} onSubmit={login} />;
  return <AuthContext.Provider value={session}>{children}</AuthContext.Provider>;
}

function LoginScreen({ busy, error, onSubmit }: { busy: boolean; error: string; onSubmit: (event: FormEvent<HTMLFormElement>) => void }) {
  return <div className="grid min-h-screen bg-bg-base lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
    <aside className="relative hidden overflow-hidden bg-[#0B1220] p-12 text-white lg:flex lg:flex-col lg:justify-between">
      <div className="absolute inset-0 opacity-[0.07]" aria-hidden="true" style={{ backgroundImage: "linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px)", backgroundSize: "36px 36px" }} />
      <div className="relative flex items-center gap-3">
        <span className="grid size-10 place-items-center rounded-xl gradient-primary"><ShieldCheck className="size-5" /></span>
        <div><p className="text-base font-semibold">FraudShield</p><p className="text-xs text-white/60">Realtime fraud analyst console</p></div>
      </div>
      <div className="relative max-w-md space-y-5">
        <h2 className="text-3xl font-semibold leading-tight tracking-tight">Ưu tiên giao dịch đáng ngờ. Analyst ra quyết định cuối cùng.</h2>
        <ol className="space-y-3 text-sm text-white/75">
          {["Giao dịch đi qua API và được LightGBM chấm điểm", "Policy demo gắn nhãn Review / Chặn mô phỏng", "Analyst xem TreeSHAP, kết luận và lưu audit log"].map((step, index) => <li key={step} className="flex gap-3">
            <span className="grid size-6 shrink-0 place-items-center rounded-full border border-white/25 font-mono text-[11px]">{index + 1}</span>{step}
          </li>)}
        </ol>
      </div>
      <p className="relative text-xs text-white/50">Dữ liệu PaySim mô phỏng · Không kết nối ngân hàng thật · Không chặn tiền thật</p>
    </aside>
    <main className="flex items-center justify-center p-6">
      <div className="w-full max-w-sm space-y-6">
        <div className="flex items-center gap-3 lg:hidden">
          <span className="grid size-9 place-items-center rounded-xl gradient-primary text-white"><ShieldCheck className="size-5" /></span>
          <span className="font-semibold">FraudShield</span>
        </div>
        <div className="space-y-1.5">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-warning-soft px-2 py-0.5 text-[11px] font-semibold text-warning"><span className="size-1.5 rounded-full bg-current" />Chế độ demo</span>
          <h1 className="text-2xl font-semibold tracking-tight">Đăng nhập</h1>
          <p className="text-sm text-text-muted">Viewer chỉ xem dữ liệu. Analyst được gửi giao dịch demo và lưu phản hồi.</p>
        </div>
        <form onSubmit={onSubmit} className="space-y-4">
          <label className="block space-y-1.5 text-[13px] font-medium text-text-secondary">Tên tài khoản
            <span className="relative block"><UserIcon className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-text-disabled" /><input name="username" required maxLength={80} autoComplete="username" className="field !pl-9" /></span>
          </label>
          <label className="block space-y-1.5 text-[13px] font-medium text-text-secondary">Mật khẩu
            <span className="relative block"><Lock className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-text-disabled" /><input name="password" type="password" required maxLength={256} autoComplete="current-password" className="field !pl-9" /></span>
          </label>
          <button disabled={busy} className="w-full rounded-lg bg-primary py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-primary-hover disabled:opacity-50">{busy ? "Đang đăng nhập…" : "Đăng nhập"}</button>
        </form>
        {error && <p role="alert" className="rounded-lg bg-warning-soft px-3 py-2 text-sm text-warning">{error}</p>}
        <p className="text-xs text-text-muted">Liên hệ người vận hành để được cấp tài khoản.</p>
      </div>
    </main>
  </div>;
}
