"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useTeacher } from "../layout";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

async function api(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  return data;
}

export default function TeacherExperiencesPage() {
  const { teacherId } = useTeacher();
  const [items, setItems] = useState([]);
  const [form, setForm] = useState({ lo_id: "lo_asteroid_01", title: "", description: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(null);

  const load = useCallback(async () => {
    try {
      const data = await api("/api/teacher/experiences");
      setItems(data.experiences || []);
    } catch (e) {
      setError(String(e));
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function generate(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api("/api/teacher/experiences/generate", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setForm({ lo_id: "lo_asteroid_01", title: "", description: "" });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function transition(id, action, body) {
    setBusy(true);
    setError(null);
    try {
      const url =
        action === "publish"
          ? `/api/teacher/experiences/${id}/publish`
          : `/api/teacher/experiences/${id}`;
      await api(url, { method: action === "publish" ? "POST" : "PATCH", body: JSON.stringify(body) });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id) {
    if (!confirm("¿Eliminar esta experiencia?")) return;
    setBusy(true);
    try {
      await api(`/api/teacher/experiences/${id}`, { method: "DELETE" });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function loadDetail(id) {
    try {
      setOpen(await api(`/api/teacher/experiences/${id}`));
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <span className="label">Docente · Experiencias</span>
          <h1 className="text-2xl font-semibold tracking-tightest mt-1">Biblioteca de experiencias</h1>
        </div>
        <Link href="/teacher" className="btn btn-ghost text-[11px]">
          Volver al panel
        </Link>
      </div>

      {error && (
        <div className="border-l-2 border-danger bg-surface px-4 py-3 text-[12px] text-danger">{error}</div>
      )}

      {/* Generar */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Nueva experiencia (LLM + revisión humana)</span>
        </div>
        <form onSubmit={generate} className="p-5 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="label block mb-1.5">LO</label>
            <input
              className="input font-mono text-[11px]"
              value={form.lo_id}
              onChange={(e) => setForm({ ...form, lo_id: e.target.value })}
            />
          </div>
          <div>
            <label className="label block mb-1.5">Título</label>
            <input
              className="input"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="label block mb-1.5">Descripción</label>
            <input
              className="input"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
          <button className="btn btn-accent" disabled={busy || !form.title}>
            Generar borrador
          </button>
        </form>
        <p className="px-5 pb-5 text-[11px] text-faint">
          El LLM propone el contenido; la mecánica (3 etapas, 10 líneas, mercado, subasta, roles) es la
          estructura base. Revisa antes de publicar.
        </p>
      </section>

      {/* Lista */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Mis experiencias</span>
        </div>
        <div className="divide-y divide-line">
          {items.length === 0 && <p className="px-5 py-6 text-[12px] text-faint">Sin experiencias.</p>}
          {items.map((e) => (
            <div key={e.experience_id} className="px-5 py-3">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-[13px] font-medium">{e.title}</div>
                  <div className="font-mono text-[10px] text-faint">
                    {e.experience_id} · {e.lo_id}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`chip ${
                      e.status === "published"
                        ? "text-ok"
                        : e.status === "in_review"
                        ? "text-accent"
                        : "text-faint"
                    }`}
                  >
                    {e.status}
                  </span>
                  <button className="btn btn-ghost text-[11px]" disabled={busy} onClick={() => loadDetail(e.experience_id)}>
                    Revisar
                  </button>
                  {e.status !== "published" && (
                    <button
                      className="btn btn-ghost text-[11px]"
                      disabled={busy}
                      onClick={() => transition(e.experience_id, "patch", { status: "in_review" })}
                    >
                      A revisión
                    </button>
                  )}
                  <button
                    className="btn btn-accent text-[11px]"
                    disabled={busy}
                    onClick={() => transition(e.experience_id, "publish", {})}
                  >
                    Publicar
                  </button>
                  <button className="btn btn-ghost text-[11px]" disabled={busy} onClick={() => remove(e.experience_id)}>
                    Eliminar
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Detalle */}
      {open && (
        <section className="border border-line rounded-lg bg-surface">
          <div className="flex items-center justify-between px-5 py-3 border-b border-line">
            <span className="label">Revisión · {open.title}</span>
            <button className="btn btn-ghost text-[11px]" onClick={() => setOpen(null)}>
              Cerrar
            </button>
          </div>
          <div className="p-5 space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {(open.case?.stages || []).map((s) => (
                <div key={s.id} className="border border-line rounded-md px-3 py-2.5">
                  <div className="font-mono text-[10px] text-faint">{s.id}</div>
                  <div className="text-[13px] font-medium">{s.title}</div>
                  <div className="text-[11px] text-muted">{s.description}</div>
                </div>
              ))}
            </div>
            <div>
              <div className="label mb-2">Líneas de decisión</div>
              <div className="divide-y divide-line border border-line rounded-lg">
                {(open.case?.lines || []).map((l) => (
                  <div key={l.id} className="px-4 py-2 grid grid-cols-12 gap-3 items-baseline">
                    <span className="col-span-3 font-mono text-[10px] text-faint">{l.id}</span>
                    <span className="col-span-3 text-[12px] font-medium">{l.label}</span>
                    <span className="col-span-6 text-[11px] text-muted">{l.question}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
