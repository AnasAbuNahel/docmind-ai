import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Logo } from "../components/Logo";
import { useAuth } from "../context/Auth";
import { ApiError } from "../lib/api";

export default function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "", name: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const login = mode === "login";

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await signIn(mode, login ? { email: form.email, password: form.password } : form);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="relative grid min-h-dvh place-items-center overflow-hidden px-4">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(45rem_30rem_at_50%_0%,rgba(139,92,246,.25),transparent),radial-gradient(35rem_25rem_at_80%_100%,rgba(6,182,212,.12),transparent)]" />
      <div className="glass relative w-full max-w-md rounded-3xl p-8 shadow-2xl shadow-black/50">
        <div className="flex flex-col items-center text-center">
          <Logo size="size-12" />
          <h1 className="mt-5 text-2xl font-extrabold tracking-tight">{login ? "Welcome back" : "Create your workspace"}</h1>
          <p className="mt-1 text-sm text-zinc-400">{login ? "Sign in to chat with your documents" : "Upload documents and get cited answers in seconds"}</p>
        </div>
        <form onSubmit={submit} className="mt-8 space-y-4">
          {!login && (
            <input className="field" placeholder="Your name" autoComplete="name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} aria-label="Name" />
          )}
          <input className="field" type="email" required placeholder="Email" autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} aria-label="Email" />
          <input className="field" type="password" required minLength={8} placeholder="Password (8+ characters)" autoComplete={login ? "current-password" : "new-password"} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} aria-label="Password" />
          {error && <p role="alert" className="rounded-lg bg-rose-500/10 px-3 py-2 text-sm text-rose-300">{error}</p>}
          <button className="btn-gradient w-full py-3" disabled={busy}>{busy ? "Please wait…" : login ? "Sign in" : "Create account"}</button>
        </form>
        <p className="mt-6 text-center text-sm text-zinc-400">
          {login ? "New to DocMind? " : "Already have an account? "}
          <Link to={login ? "/register" : "/login"} className="font-semibold text-violet-300 hover:text-violet-200">{login ? "Create an account" : "Sign in"}</Link>
        </p>
      </div>
    </div>
  );
}
