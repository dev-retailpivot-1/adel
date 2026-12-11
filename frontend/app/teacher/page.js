"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { EASE, Stagger, StaggerItem } from "../../components/motion";
import { useTeacher } from "./layout";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

export default function TeacherPage() {
  const { teacherId } = useTeacher();
  const [cohort, setCohort] = useState(null);
  const [detail, setDetail] = useState(null);
  const [override, setOverride] = useState({ skill_id: "", new_state: "Dominado", justification: "" });
  const [error, setError] = useState(null);

  async function load() {
    try {
      const res = await fetch(`${API_URL}/api/teacher/cohort`);
      setCohort(await res.json());
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function showDetail(learnerId) {
    const res = await fetch(`${API_URL}/api/teacher/student/${learnerId}`);
    setDetail(await res.json());
  }

  async function applyOverride(learnerId) {
    setError(null);
    try {
      await fetch(`${API_URL}/api/teacher/override`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          teacher_id: teacherId,
          learner_id: learnerId,
          lo_id: "lo_asteroid_01",
          skill_id: override.skill_id || null,
          new_state: override.new_state,
          justification: override.justification,
        }),
      });
      setOverride({ skill_id: "", new_state: "Dominado", justification: "" });
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  if (!cohort) {
    return (
      <div className="space-y-3 animate-pulse">
        <div className="h-20 border border-line rounded-lg bg-surface" />
        <div className="grid grid-cols-1 md:grid-cols-4 gap-px bg-line border border-line rounded-lg overflow-hidden">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="h-20 bg-surface" />
          ))}
        </div>
      </div>
    );
  }

  const total = cohort.total || 1;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <span className="label">Panel docente</span>
          <h1 className="text-2xl font-semibold tracking-tightest mt-1">Cohorte</h1>
        </div>
        <Link href="/teacher/experiences" className="btn btn-ghost text-[11px]">
          Experiencias
        </Link>
        <Link href="/teacher/competition" className="btn btn-accent text-[11px]">
          Competición grupal →
        </Link>
      </div>

      {/* Lecturas */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <Stat label="Estudiantes" value={cohort.total} delay={0} />
        <Stat label="Dominados" value={cohort.state_distribution.Dominado || 0} accent="ok" delay={0.05} />
        <Stat label="Transferidos" value={cohort.state_distribution.Transferido || 0} accent="info" delay={0.1} />
        <Stat label="Alertas" value={cohort.alerts.length} accent="danger" delay={0.15} />
      </div>

      {/* Alertas */}
      {cohort.alerts.length > 0 && (
        <section className="border border-line rounded-lg bg-surface">
          <div className="px-5 py-3 border-b border-line">
            <span className="text-[12px] font-medium tracking-tight">Alertas</span>
          </div>
          <div className="divide-y divide-line">
            {cohort.alerts.map((a, i) => (
              <div key={i} className="px-5 py-3 flex items-center gap-3">
                <span className={`h-2 w-2 ${a.severity === "high" ? "bg-danger" : "bg-accent"}`} />
                <span className="font-mono text-[10px] text-faint">{a.learner_id}</span>
                <span className="text-[12px] text-muted flex-1">{a.message}</span>
                <span className="chip">{a.type}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Distribución + misconceptions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <div className="lg:col-span-2 bg-surface p-5">
          <div className="label mb-4">Distribución por estado</div>
          <div className="space-y-3">
            {Object.entries(cohort.state_distribution).map(([state, count]) => {
              const pct = Math.round((count / total) * 100);
              return (
                <div key={state} className="grid grid-cols-12 gap-3 items-baseline">
                  <span className="col-span-3 text-[12px] text-muted">{state}</span>
                  <div className="col-span-7 h-1.5 bg-raised overflow-hidden">
                    <motion.div
                      className={`h-full ${state === "Dominado" ? "bg-ok" : state === "Transferido" ? "bg-info" : state === "Retenido" ? "bg-accent" : "bg-line-strong"}`}
                      initial={{ width: 0 }}
                      animate={{ width: `${pct}%` }}
                      transition={{ duration: 0.6, ease: EASE }}
                    />
                  </div>
                  <span className="col-span-2 text-right font-mono text-[12px] tnum">{count}</span>
                </div>
              );
            })}
          </div>
        </div>
        <div className="bg-surface p-5">
          <div className="label mb-4">Misconceptions por cohorte</div>
          {cohort.misconceptions.length === 0 ? (
            <div className="text-[12px] text-faint">Sin misconceptions detectadas.</div>
          ) : (
            <div className="space-y-2">
              {cohort.misconceptions.map((m) => (
                <div key={m.misconception_id} className="flex items-center justify-between">
                  <span className="font-mono text-[10px] text-muted">{m.misconception_id}</span>
                  <span className="chip">{m.count}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Estudiantes */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="text-[12px] font-medium tracking-tight">Estudiantes</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr>
                <th className="th pl-5">Estudiante</th>
                <th className="th">Estado del LO</th>
                <th className="th text-right pr-5">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {cohort.students.map((s) => (
                <tr key={s.learner_id} className="border-t border-line">
                  <td className="py-3 pl-5 font-mono text-[12px]">{s.learner_id}</td>
                  <td className="py-3">
                    <span className={`chip badge-${s.lo_state.toLowerCase()}`}>
                      <span className="chip-dot" />
                      {s.lo_state}
                    </span>
                  </td>
                  <td className="py-3 pr-5 text-right">
                    <button className="btn btn-ghost text-[11px]" onClick={() => showDetail(s.learner_id)}>
                      Ver detalle
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Override */}
      {detail && (
        <section className="border border-line rounded-lg bg-surface p-5">
          <div className="flex items-center justify-between mb-4">
            <span className="label">Override docente</span>
            <button className="btn btn-ghost text-[11px]" onClick={() => setDetail(null)}>
              Cerrar
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
            {Object.entries(detail.skills).map(([skillId, s]) => (
              <div key={skillId} className="border border-line rounded-md p-3">
                <div className="font-mono text-[10px] text-faint">{skillId}</div>
                <div className="mt-2 flex items-center gap-2">
                  <span className={`chip badge-${s.state.toLowerCase()}`}>
                    <span className="chip-dot" />
                    {s.state}
                  </span>
                  <span className="font-mono text-[11px] tnum text-muted">{s.score.toFixed(2)}</span>
                </div>
              </div>
            ))}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              className="input"
              placeholder="Skill (opcional)"
              value={override.skill_id}
              onChange={(e) => setOverride({ ...override, skill_id: e.target.value })}
            />
            <select
              className="input"
              value={override.new_state}
              onChange={(e) => setOverride({ ...override, new_state: e.target.value })}
            >
              {["Expuesto", "Practicado", "Demostrado", "Transferido", "Retenido", "Dominado"].map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <button
              className="btn btn-accent"
              onClick={() => applyOverride(detail.learner_id)}
              disabled={override.justification.length < 5}
            >
              Aplicar override
            </button>
          </div>
          <input
            className="input mt-3"
            placeholder="Justificación (mínimo 5 caracteres)"
            value={override.justification}
            onChange={(e) => setOverride({ ...override, justification: e.target.value })}
          />
          {error && <div className="mt-2 font-mono text-[10px] text-danger">{error}</div>}
        </section>
      )}
    </div>
  );
}

function Stat({ label, value, accent, delay = 0 }) {
  const color =
    accent === "ok" ? "text-ok" : accent === "info" ? "text-info" : accent === "danger" ? "text-danger" : "text-ink";
  return (
    <motion.div
      className="bg-bg px-5 py-4"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay, ease: EASE }}
    >
      <div className="label">{label}</div>
      <div className={`mt-1 font-mono text-3xl tnum ${color}`}>{value}</div>
    </motion.div>
  );
}
