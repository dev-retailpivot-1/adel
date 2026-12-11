"use client";

import { useState } from "react";
import Link from "next/link";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/auth/forgot-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      if (!res.ok) throw new Error("No se pudo enviar el correo");
      setSent(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-sm mx-auto mt-10 space-y-6">
      <div className="border-b border-line pb-4">
        <span className="label">Recuperar acceso</span>
        <h1 className="text-2xl font-semibold tracking-tightest mt-1">Restablecer contraseña</h1>
      </div>
      <div className="border border-line rounded-lg bg-surface p-5 space-y-4">
        {sent ? (
          <p className="text-[12px] text-muted">
            Si el correo existe, recibirás un enlace para restablecer la contraseña.
          </p>
        ) : (
          <form onSubmit={submit} className="space-y-4">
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
            {error && (
              <div className="border-l-2 border-danger bg-bg px-3 py-2 text-[12px] text-danger">{error}</div>
            )}
            <button className="btn btn-accent w-full" disabled={busy}>
              {busy ? "Enviando…" : "Enviar enlace"}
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
