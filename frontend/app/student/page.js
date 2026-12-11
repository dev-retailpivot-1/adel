"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useStudent } from "./layout";
import { motion, AnimatePresence } from "framer-motion";
import { EASE } from "../../components/motion";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

const SKILLS = [
  "skill_orbital_timing",
  "skill_risk_cost",
  "skill_leadership",
  "skill_negotiation_cooperation",
  "skill_strategic_justification",
];

export default function PassportPage() {
  const { studentId } = useStudent();
  const [passport, setPassport] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [challenge, setChallenge] = useState(null);
  const [reflection, setReflection] = useState({ strategy: "", worked: "", change: "" });
  const [initialModel, setInitialModel] = useState("");
  const [competitionReflection, setCompetitionReflection] = useState(null);
  const [diagLoading, setDiagLoading] = useState(false);

  async function completeDiagnostic() {
    setDiagLoading(true);
    try {
      for (const skillId of SKILLS) {
        await fetch(`${API_URL}/api/quiz/lo_asteroid_01/diagnostic`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ learner_id: studentId, session_id: `sess_${Date.now()}`, skill_id: skillId }),
        });
        await fetch(`${API_URL}/api/quiz/lo_asteroid_01/content-viewed`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ learner_id: studentId, session_id: `sess_${Date.now()}`, skill_id: skillId }),
        });
      }
      await load();
    } finally {
      setDiagLoading(false);
    }
  }

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/learner/${studentId}/passport`);
      if (!res.ok) throw new Error(`Error ${res.status}`);
      setPassport(await res.json());
      try {
        const compRes = await fetch(`${API_URL}/api/learner/${studentId}/competition`);
        if (compRes.ok) {
          const comp = await compRes.json();
          const rf = await fetch(`${API_URL}/api/competition/${comp.competition_id}/reflections`);
          if (rf.ok) {
            const all = (await rf.json()).reflections || [];
            setCompetitionReflection(all.find((r) => r.learner_id === studentId) || null);
          }
        }
      } catch {
        /* el estudiante puede no tener competición */
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (studentId) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId]);

  async function requestChallenge() {
    const res = await fetch(`${API_URL}/api/learner/challenge`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ learner_id: studentId, lo_id: "lo_asteroid_01" }),
    });
    setChallenge(await res.json());
  }

  async function submitReflection() {
    await fetch(`${API_URL}/api/learner/reflection`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ learner_id: studentId, lo_id: "lo_asteroid_01", ...reflection }),
    });
    await load();
  }

  if (loading) {
    return (
      <div className="space-y-3 animate-pulse">
        <div className="h-40 border border-line rounded-lg bg-surface" />
        <div className="h-64 border border-line rounded-lg bg-surface" />
      </div>
    );
  }
  if (error) {
    return <div className="text-sm text-danger">{error}</div>;
  }
  if (!passport) return null;

  const needsDiagnostic = passport.lo_state === "Expuesto" && passport.evidence.length === 0;

  return (
    <div className="space-y-8">
      {/* Checklist de progreso */}
      {passport.checklist && (
        <section className="border border-line rounded-lg bg-surface">
          <div className="flex items-center justify-between px-5 py-3 border-b border-line">
            <span className="text-[12px] font-medium tracking-tight">Progreso del ciclo</span>
            <span className="font-mono text-[12px] tnum text-muted">
              {passport.checklist.filter((s) => s.status === "completed").length}/{passport.checklist.length}
            </span>
          </div>
          <div className="divide-y divide-line">
            {passport.checklist.map((step) => (
              <div key={step.id} className="flex items-center gap-3 px-5 py-3">
                <span
                  className={`h-2 w-2 rounded-full ${
                    step.status === "completed" ? "bg-ok" : step.status === "in_progress" ? "bg-accent" : "bg-line-strong"
                  }`}
                />
                <span className="text-[12px] font-medium tracking-tight">{step.label}</span>
                <span className="ml-auto font-mono text-[10px] text-faint">
                  {step.total > 1 ? `${step.progress}/${step.total}` : step.status === "completed" ? "ok" : "—"}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Diagnóstico */}
      {needsDiagnostic && (
        <section className="border border-line rounded-lg bg-surface p-5">
          <div className="label">Paso 1 · Diagnóstico inicial</div>
          <p className="mt-2 text-[12px] text-muted max-w-[70ch]">
            Cuéntanos tu modelo mental inicial. No es una prueba: sirve para comparar antes y después.
          </p>
          <textarea
            className="input min-h-[80px] mt-3"
            placeholder="Ej.: Creo que el primero en llegar siempre gana porque acapara los recursos…"
            value={initialModel}
            onChange={(e) => setInitialModel(e.target.value)}
          />
          <button className="btn btn-accent mt-3" onClick={completeDiagnostic} disabled={diagLoading}>
            {diagLoading ? "Guardando…" : "Comenzar diagnóstico y contenido"}
          </button>
        </section>
      )}

      {/* Lectura principal */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <div className="lg:col-span-5 bg-surface p-6 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="label">Estado del LO</span>
            <span className={`chip badge-${passport.lo_state.toLowerCase()}`}>
              <span className="chip-dot" />
              {passport.lo_state}
            </span>
          </div>
          <div className="mt-8">
            <div className="text-6xl font-semibold tracking-tightest tnum">{studentId}</div>
            <div className="mt-2 font-mono text-[11px] text-faint">{passport.lo_id}</div>
          </div>
          <div className="mt-8">
            <button className="btn btn-accent" onClick={requestChallenge} disabled={!passport.challenge_available}>
              Botón de desafío
            </button>
          </div>
        </div>
        <div className="lg:col-span-7 bg-bg p-6">
          <div className="label mb-4">Lectura por skill</div>
          <div className="divide-y divide-line">
            {passport.skills.map((s) => (
              <div key={s.skill_id} className="py-3 grid grid-cols-12 gap-3 items-baseline">
                <span className="col-span-5 font-mono text-[10px] text-faint">{s.skill_id}</span>
                <span className="col-span-3 text-[12px] text-muted">{s.name}</span>
                <span className="col-span-2 text-right">
                  <span className={`chip badge-${s.state.toLowerCase()}`}>
                    <span className="chip-dot" />
                    {s.state}
                  </span>
                </span>
                <span className="col-span-2 text-right font-mono text-[12px] tnum">{s.score.toFixed(2)}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <AnimatePresence>
        {challenge && (
          <motion.div
            className="border-l-2 border-accent bg-surface px-5 py-4 text-[13px]"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
          >
            {challenge.message}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Antes/después + reflexión */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <div className="bg-surface p-6">
          <div className="label">Antes / después</div>
          <div className="mt-4 space-y-3">
            <div>
              <div className="label mb-1">Modelo inicial</div>
              <div className="text-[12px] text-muted">{passport.before_after.initial_model || "Sin registro"}</div>
            </div>
            <div className="h-px bg-line" />
            <div>
              <div className="label mb-1">Estado final</div>
              <span className={`chip badge-${passport.lo_state.toLowerCase()}`}>
                <span className="chip-dot" />
                {passport.lo_state}
              </span>
            </div>
          </div>
        </div>
        <div className="bg-surface p-6">
          <div className="label">Reflexión metacognitiva</div>
          {passport.reflection ? (
            <div className="mt-4 space-y-2 text-[12px]">
              <Row k="Estrategia" v={passport.reflection.strategy} />
              <Row k="¿Funcionó?" v={passport.reflection.worked} />
              <Row k="Cambio" v={passport.reflection.change} />
            </div>
          ) : (
            <div className="mt-4 space-y-2">
              <input className="input" placeholder="¿Qué estrategia usaste?" value={reflection.strategy} onChange={(e) => setReflection({ ...reflection, strategy: e.target.value })} />
              <input className="input" placeholder="¿Funcionó?" value={reflection.worked} onChange={(e) => setReflection({ ...reflection, worked: e.target.value })} />
              <input className="input" placeholder="¿Qué cambiarías?" value={reflection.change} onChange={(e) => setReflection({ ...reflection, change: e.target.value })} />
              <button className="btn" onClick={submitReflection} disabled={!reflection.strategy || !reflection.worked || !reflection.change}>
                Guardar reflexión
              </button>
            </div>
          )}
        </div>
        {competitionReflection && (
          <div className="bg-surface p-6 border-t border-line">
            <div className="label">Reflexión final de la competición · tres decisiones que cambiaría</div>
            <ol className="mt-4 space-y-2 text-[12px] list-decimal list-inside">
              {competitionReflection.decisions.map((d, i) => (
                <li key={i}>
                  <span className="font-medium">{d.decision}</span>
                  <span className="text-muted"> — {d.why}</span>
                </li>
              ))}
            </ol>
            {competitionReflection.badges?.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-2">
                {competitionReflection.badges.map((b) => (
                  <span key={b.id} className="chip text-accent">{b.label}</span>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      {/* Línea de evidencia */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="flex items-center justify-between px-5 py-3 border-b border-line">
          <span className="text-[12px] font-medium tracking-tight">Evidencia reciente</span>
          <span className="label">{passport.evidence.length} eventos</span>
        </div>
        {passport.evidence.length === 0 ? (
          <div className="px-5 py-8 text-[12px] text-faint">
            Aún no hay evidencia. Practica con el quiz, el tutor o la simulación.
          </div>
        ) : (
          <div className="divide-y divide-line">
            {passport.evidence.map((e) => (
              <div key={e.event_id} className="px-5 py-3 grid grid-cols-12 gap-3 items-baseline">
                <span className="col-span-3 font-mono text-[10px] text-faint">{e.event_type}</span>
                <span className="col-span-3 font-mono text-[10px] text-faint">{e.evidence_type}</span>
                <span className="col-span-2">
                  <span className={`chip ${e.result === "correct" ? "text-ok" : "text-muted"}`}>{e.result}</span>
                </span>
                <span className="col-span-4 text-right font-mono text-[10px] text-faint">
                  {new Date(e.timestamp).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function Row({ k, v }) {
  return (
    <div className="grid grid-cols-12 gap-3">
      <span className="col-span-4 label">{k}</span>
      <span className="col-span-8 text-muted">{v}</span>
    </div>
  );
}
