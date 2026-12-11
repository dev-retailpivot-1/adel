"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "../../components/auth-provider";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user = await login(email, password);
      const roles = user.roles || [];
      if (roles.includes("admin")) router.push("/admin");
      else if (roles.includes("teacher")) router.push("/teacher");
      else router.push("/student");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-sm mx-auto mt-10 space-y-6">
      <div className="border-b border-line pb-4">
        <span className="label">Acceso</span>
        <h1 className="text-2xl font-semibold tracking-tightest mt-1">Entrar</h1>
      </div>
      <form onSubmit={submit} className="border border-line rounded-lg bg-surface p-5 space-y-4">
        <div>
          <label className="label block mb-1.5">Correo</label>
          <input
            className="input"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
          />
        </div>
        <div>
          <label className="label block mb-1.5">Contraseña</label>
          <input
            className="input"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </div>
        {error && (
          <div className="border-l-2 border-danger bg-bg px-3 py-2 text-[12px] text-danger">{error}</div>
        )}
        <button className="btn btn-accent w-full" disabled={busy}>
          {busy ? "Entrando…" : "Entrar"}
        </button>
        <Link href="/forgot-password" className="block text-center text-[11px] text-muted hover:text-ink">
          ¿Olvidaste tu contraseña?
        </Link>
      </form>
    </div>
  );
}
