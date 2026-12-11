"use client";

import { useCallback, useEffect, useState } from "react";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "") + "";

async function api(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  return data;
}

const ROLE_OPTIONS = [
  { id: "student", label: "Estudiante" },
  { id: "teacher", label: "Docente" },
  { id: "admin", label: "Administrador" },
];

export default function UsersClient() {
  const [users, setUsers] = useState([]);
  const [courses, setCourses] = useState([]);
  const [outbox, setOutbox] = useState([]);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ email: "", display_name: "", roles: ["student"], course_id: "" });
  const [courseForm, setCourseForm] = useState({ name: "", lo_id: "lo_asteroid_01", teacher_id: "" });

  const load = useCallback(async () => {
    try {
      const [u, c, o] = await Promise.all([
        api("/api/admin/users"),
        api("/api/admin/courses"),
        api("/api/admin/outbox"),
      ]);
      setUsers(u.users || []);
      setCourses(c.courses || []);
      setOutbox(o.emails || []);
    } catch (e) {
      setError(String(e));
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function createUser(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          email: form.email,
          display_name: form.display_name,
          roles: form.roles,
          course_id: form.course_id || null,
        }),
      });
      setForm({ email: "", display_name: "", roles: ["student"], course_id: "" });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function createCourse(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api("/api/admin/courses", {
        method: "POST",
        body: JSON.stringify(courseForm),
      });
      setCourseForm({ name: "", lo_id: "lo_asteroid_01", teacher_id: "" });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function toggleRole(user, role) {
    const roles = (user.roles || []).includes(role)
      ? user.roles.filter((r) => r !== role)
      : [...(user.roles || []), role];
    await api(`/api/admin/users/${user.id}`, { method: "PATCH", body: JSON.stringify({ roles }) });
    await load();
  }

  async function toggleActive(user) {
    await api(`/api/admin/users/${user.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !user.is_active }),
    });
    await load();
  }

  return (
    <div className="space-y-8">
      {error && (
        <div className="border-l-2 border-danger bg-surface px-4 py-3 text-[12px] text-danger">{error}</div>
      )}

      {/* Crear usuario */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Nuevo usuario</span>
        </div>
        <form onSubmit={createUser} className="p-5 grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
          <div>
            <label className="label block mb-1.5">Correo</label>
            <input
              className="input"
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="label block mb-1.5">Nombre</label>
            <input
              className="input"
              value={form.display_name}
              onChange={(e) => setForm({ ...form, display_name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="label block mb-1.5">Roles</label>
            <div className="flex gap-3 h-[38px] items-center">
              {ROLE_OPTIONS.map((r) => (
                <label key={r.id} className="flex items-center gap-1.5 text-[12px] text-muted">
                  <input
                    type="checkbox"
                    checked={form.roles.includes(r.id)}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        roles: e.target.checked
                          ? [...form.roles, r.id]
                          : form.roles.filter((x) => x !== r.id),
                      })
                    }
                    className="accent-[var(--accent)]"
                  />
                  {r.label}
                </label>
              ))}
            </div>
          </div>
          <div>
            <label className="label block mb-1.5">Curso</label>
            <select
              className="input"
              value={form.course_id}
              onChange={(e) => setForm({ ...form, course_id: e.target.value })}
            >
              <option value="">—</option>
              {courses.map((c) => (
                <option key={c.course_id} value={c.course_id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <button className="btn btn-accent" disabled={busy}>
            Crear y enviar clave
          </button>
        </form>
      </section>

      {/* Usuarios */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Usuarios</span>
        </div>
        <div className="divide-y divide-line">
          {users.length === 0 && <p className="px-5 py-6 text-[12px] text-faint">Sin usuarios.</p>}
          {users.map((u) => (
            <div key={u.id} className="px-5 py-3 grid grid-cols-12 gap-3 items-center">
              <span className="col-span-4 font-mono text-[11px] text-muted">{u.email}</span>
              <span className="col-span-2 text-[12px]">{u.display_name}</span>
              <span className="col-span-4 flex gap-2">
                {ROLE_OPTIONS.map((r) => (
                  <button
                    key={r.id}
                    onClick={() => toggleRole(u, r.id)}
                    className={`chip ${
                      (u.roles || []).includes(r.id) ? "text-accent border-accent" : "text-faint"
                    }`}
                  >
                    {r.label}
                  </button>
                ))}
              </span>
              <span className="col-span-2 text-right">
                <button className="btn btn-ghost text-[11px]" onClick={() => toggleActive(u)}>
                  {u.is_active ? "Activo" : "Inactivo"}
                </button>
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* Cursos */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Cursos</span>
        </div>
        <form onSubmit={createCourse} className="p-5 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="label block mb-1.5">Nombre</label>
            <input
              className="input"
              value={courseForm.name}
              onChange={(e) => setCourseForm({ ...courseForm, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="label block mb-1.5">LO</label>
            <input
              className="input font-mono text-[11px]"
              value={courseForm.lo_id}
              onChange={(e) => setCourseForm({ ...courseForm, lo_id: e.target.value })}
            />
          </div>
          <div>
            <label className="label block mb-1.5">Docente (id)</label>
            <input
              className="input font-mono text-[11px]"
              value={courseForm.teacher_id}
              onChange={(e) => setCourseForm({ ...courseForm, teacher_id: e.target.value })}
            />
          </div>
          <button className="btn" disabled={busy}>
            Crear curso
          </button>
        </form>
        <div className="px-5 pb-5 divide-y divide-line border-t border-line">
          {courses.length === 0 && <p className="py-4 text-[12px] text-faint">Sin cursos.</p>}
          {courses.map((c) => (
            <div key={c.course_id} className="py-2.5 flex items-center justify-between">
              <span className="text-[12px]">{c.name}</span>
              <span className="font-mono text-[10px] text-faint">
                {c.course_id} · {c.lo_id} · {c.teacher_id}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* Outbox */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Correos (outbox)</span>
        </div>
        <div className="divide-y divide-line">
          {outbox.length === 0 && <p className="px-5 py-6 text-[12px] text-faint">Sin correos.</p>}
          {outbox.map((e) => (
            <div key={e.id} className="px-5 py-2.5 flex items-center justify-between">
              <span className="font-mono text-[11px] text-muted">{e.to}</span>
              <span className="text-[12px] flex-1 px-3">{e.subject}</span>
              <span
                className={`chip ${
                  e.status === "sent" ? "text-ok" : e.status === "failed" ? "text-danger" : "text-accent"
                }`}
              >
                {e.status}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
