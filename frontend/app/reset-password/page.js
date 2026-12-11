"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

export default function ResetPasswordPage() {
  const router = useRouter();
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setToken(new URLSearchParams(window.location.search).get("token") || "");
  }, []);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, password }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || "No se pudo restablecer");
      setDone(true);
      setTimeout(() => router.push("/login"), 1500);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-sm mx-auto mt-10 space-y-6">
      <div className="border-b border-line pb-4">
        <span className="label">Nueva contraseña</span>
        <h1 className="text-2xl font-semibold tracking-tightest mt-1">Restablecer</h1>
      </div>
      <div className="border border-line rounded-lg bg-surface p-5 space-y-4">
        {!token ? (
          <p className="text-[12px] text-danger">Enlace inválido o expirado.</p>
        ) : done ? (
          <p className="text-[12px] text-ok">Contraseña actualizada. Redirigiendo…</p>
        ) : (
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="label block mb-1.5">Nueva contraseña (mín. 8)</label>
              <input
                className="input"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password"
                minLength={8}
                required
              />
            </div>
            {error && (
              <div className="border-l-2 border-danger bg-bg px-3 py-2 text-[12px] text-danger">{error}</div>
            )}
            <button className="btn btn-accent w-full" disabled={busy}>
              {busy ? "Guardando…" : "Guardar"}
            </button>
          </form>
        )}
        <Link href="/login" className="block text-center text-[11px] text-muted hover:text-ink">
          Volver a entrar
        </Link>
      </div>
    </div>
  );
}
