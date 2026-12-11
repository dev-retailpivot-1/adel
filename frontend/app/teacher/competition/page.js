"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import { useTeacher } from "../layout";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

const STAGES = [
  { id: "travesia", label: "Travesía" },
  { id: "minado", label: "Minado" },
  { id: "vuelta", label: "Vuelta" },
];

const CAP_LABELS = {
  propulsion: "Propulsión",
  estructura: "Estructura",
  navegacion: "Navegación",
  comunicaciones: "Com.",
  centro_control: "Control",
  estacion: "Estación",
  data: "Data",
  talento: "Talento",
  liderazgo: "Liderazgo",
  insumos: "Insumos",
  energia: "Energía",
  logistica: "Logística",
};

const ROLE_OPTIONS = [
  { id: "finanzas", label: "Finanzas" },
  { id: "ingenieria", label: "Ingeniería" },
  { id: "operaciones", label: "Operaciones" },
  { id: "seguridad", label: "Seguridad y Ética" },
  { id: "comunicaciones", label: "Comunicaciones" },
];

export default function TeacherCompetitionPage() {
  const { teacherId } = useTeacher();
  const [cohorts, setCohorts] = useState([]);
  const [cohortId, setCohortId] = useState("");
  const [name, setName] = useState("");
  const [learners, setLearners] = useState("");
  const [numGroups, setNumGroups] = useState(3);
  const [stageRounds, setStageRounds] = useState({ travesia: 5, minado: 5, vuelta: 3 });
  const [groups, setGroups] = useState([]);
  const [competition, setCompetition] = useState(null);
  const [ranking, setRanking] = useState(null);
  const [experiences, setExperiences] = useState([]);
  const [experienceId, setExperienceId] = useState("");
  const [roles, setRoles] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function api(path, options) {
    const res = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options?.headers || {}) },
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
    return data;
  }

  async function loadCohorts() {
    try {
      const data = await api("/api/teacher/cohorts");
      setCohorts(data.cohorts || []);
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    loadCohorts();
    api("/api/experiences")
      .then((d) => setExperiences(d.experiences || []))
      .catch(() => {});
  }, []);

  async function createCohort(e) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const c = await api("/api/teacher/cohort", {
        method: "POST",
        body: JSON.stringify({ teacher_id: teacherId, name, lo_id: "lo_asteroid_01" }),
      });
      setCohortId(c.cohort_id);
      await loadCohorts();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function assignGroups() {
    setError(null);
    setBusy(true);
    try {
      const list = learners.split(",").map((s) => s.trim()).filter(Boolean);
      const data = await api(`/api/teacher/cohort/${cohortId}/groups`, {
        method: "POST",
        body: JSON.stringify({ cohort_id: cohortId, learners: list, num_groups: numGroups }),
      });
      setGroups(data.groups || []);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function loadRanking(cid) {
    if (!cid) return;
    try {
      setRanking(await api(`/api/competition/${cid}/ranking`));
    } catch {
      /* sin ranking todavía */
    }
  }

  async function assignRole(group_id, learner_id, role) {
    setError(null);
    try {
      const mapping = { ...(roles[group_id] || {}), [learner_id]: role };
      const res = await api(`/api/teacher/competition/${competition.competition_id}/roles`, {
        method: "POST",
        body: JSON.stringify({ group_id, mapping }),
      });
      setRoles({ ...roles, [group_id]: res.roles });
    } catch (e) {
      setError(String(e));
    }
  }

  async function startCompetition() {
    setError(null);
    setBusy(true);
    try {
      const data = await api("/api/teacher/competition/start", {
        method: "POST",
        body: JSON.stringify({
          cohort_id: cohortId,
          teacher_id: teacherId,
          group_ids: groups.map((g) => g.group_id),
          stage_rounds: stageRounds,
          experience_id: experienceId || undefined,
        }),
      });
      setCompetition(data.state);
      setRoles({});
      loadRanking(data.state.competition_id);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function advance() {
    if (!competition) return;
    setError(null);
    setBusy(true);
    try {
      await api(`/api/teacher/competition/${competition.competition_id}/advance`, {
        method: "POST",
        body: JSON.stringify({ teacher_id: teacherId }),
      });
      const st = await api(`/api/competition/${competition.competition_id}`);
      setCompetition(st);
      loadRanking(competition.competition_id);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  const round = competition?.rounds?.[competition.rounds.length - 1];

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <span className="label">Panel docente · Competición</span>
          <h1 className="text-2xl font-semibold tracking-tightest mt-1">Orquesta la competencia grupal</h1>
        </div>
        <Link href="/teacher" className="btn btn-ghost text-[11px]">
          Volver al panel
        </Link>
      </div>

      {error && (
        <div className="border-l-2 border-danger bg-surface px-4 py-3 text-[12px] text-danger">{error}</div>
      )}

      {/* Paso 1 · Cohorte */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Paso 1 · Cohorte</span>
        </div>
        <div className="p-5 grid grid-cols-1 md:grid-cols-3 gap-3">
          <input className="input" placeholder="Nombre del cohorte" value={name} onChange={(e) => setName(e.target.value)} />
          <select className="input" value={cohortId} onChange={(e) => setCohortId(e.target.value)}>
            <option value="">O elige un cohorte existente</option>
            {cohorts.map((c) => (
              <option key={c.cohort_id} value={c.cohort_id}>
                {c.name}
              </option>
            ))}
          </select>
          <button className="btn" onClick={createCohort} disabled={busy || !name}>
            Crear cohorte
          </button>
        </div>
      </section>

      {/* Paso 2 · Grupos */}
      <section className={`border border-line rounded-lg bg-surface ${!cohortId ? "pointer-events-none" : ""}`}>
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Paso 2 · Grupos</span>
        </div>
        <div className="p-5 grid grid-cols-1 md:grid-cols-4 gap-3">
          <input
            className="input md:col-span-2 font-mono text-[12px]"
            placeholder="Estudiantes (separados por comas): s1, s2, s3"
            value={learners}
            onChange={(e) => setLearners(e.target.value)}
          />
          <input
            className="input"
            type="number"
            min={1}
            value={numGroups}
            onChange={(e) => setNumGroups(parseInt(e.target.value) || 1)}
            aria-label="Número de grupos"
          />
          <button className="btn" onClick={assignGroups} disabled={busy || !learners}>
            Asignar grupos
          </button>
        </div>
        {groups.length > 0 && (
          <div className="px-5 pb-5 grid grid-cols-1 md:grid-cols-3 gap-px bg-line border border-line rounded-lg overflow-hidden">
            {groups.map((g) => (
              <div key={g.group_id} className="bg-bg px-4 py-3">
                <div className="flex items-center justify-between">
                  <span className="text-[12px] font-medium">{g.name}</span>
                  {g.is_ai && <span className="chip">IA</span>}
                </div>
                <div className="mt-1 font-mono text-[10px] text-faint">
                  {g.members.length > 0 ? g.members.join(", ") : "Sin miembros"}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Paso 3 · Competencia */}
      <section className={`border border-line rounded-lg bg-surface ${groups.length === 0 ? "pointer-events-none" : ""}`}>
        <div className="px-5 py-3 border-b border-line">
          <span className="label">Paso 3 · Competencia</span>
        </div>
        <div className="p-5 flex flex-wrap items-end gap-4">
          <div>
            <label className="label block mb-1.5">Experiencia</label>
            <select
              className="input max-w-[220px] text-[12px]"
              value={experienceId}
              onChange={(e) => setExperienceId(e.target.value)}
              aria-label="Experiencia de competición"
            >
              <option value="">Base (asteroide)</option>
              {experiences.map((e) => (
                <option key={e.experience_id} value={e.experience_id}>
                  {e.title}
                </option>
              ))}
            </select>
          </div>
          {STAGES.map((s) => (
            <div key={s.id}>
              <label className="label block mb-1.5">{s.label}</label>
              <input
                className="input max-w-[80px] tnum"
                type="number"
                min={1}
                max={10}
                value={stageRounds[s.id]}
                onChange={(e) =>
                  setStageRounds({ ...stageRounds, [s.id]: parseInt(e.target.value) || 1 })
                }
                aria-label={`Rondas de ${s.label}`}
              />
            </div>
          ))}
          <button className="btn btn-accent" onClick={startCompetition} disabled={busy}>
            Iniciar competencia
          </button>
        </div>

        <AnimatePresence>
          {competition && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="px-5 pb-6 space-y-5"
            >
              <div className="flex items-center justify-between border border-line rounded-lg px-4 py-3">
                <div>
                  <div className="font-mono text-[10px] text-faint">{competition.competition_id}</div>
                  <div className="mt-1 flex items-center gap-2">
                    <span className={`chip ${competition.status === "finished" ? "text-ok" : "text-accent"}`}>
                      <span className="chip-dot" />
                      {competition.status}
                    </span>
                    <span className="text-[12px] text-muted">
                      Etapa {competition.stage_index + 1}/3 · Ronda {competition.stage_round + 1}
                    </span>
                  </div>
                  {competition.current_round_config && (
                    <div className="mt-2 space-y-1">
                      <p className="text-[12px] font-medium tracking-tight">
                        {competition.current_round_config.learning_goal}
                      </p>
                      <p className="text-[11px] text-muted">
                        {competition.current_round_config.event}
                      </p>
                      <p className="text-[11px] text-accent">
                        Debrief: {competition.current_round_config.debrief_question}
                      </p>
                    </div>
                  )}
                </div>
                <button className="btn" onClick={advance} disabled={busy || competition.status === "finished"}>
                  Avanzar
                </button>
              </div>

              {/* Consecuencias */}
              {competition.events?.length > 0 && (
                <div className="border border-line rounded-lg bg-bg">
                  <div className="px-4 py-2.5 border-b border-line">
                    <span className="label">Consecuencias</span>
                  </div>
                  <div className="divide-y divide-line">
                    {competition.events.map((ev, i) => (
                      <div key={i} className="px-4 py-2.5 flex items-center gap-3">
                        <span className={`h-2 w-2 ${ev.severity === "critical" ? "bg-danger" : ev.severity === "high" ? "bg-accent" : "bg-line-strong"}`} />
                        <span className="font-mono text-[10px] text-faint">{ev.group_id}</span>
                        <span className="text-[12px] text-muted flex-1">{ev.message}</span>
                        <span className="chip">{ev.type}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Roles */}
              <div className="border border-line rounded-lg bg-bg">
                <div className="px-4 py-2.5 border-b border-line">
                  <span className="label">Roles asimétricos</span>
                </div>
                <div className="divide-y divide-line">
                  {Object.values(competition.groups || {})
                    .filter((g) => !g.is_ai)
                    .map((g) => (
                      <div key={g.group_id} className="px-4 py-3">
                        <div className="text-[12px] font-medium mb-2">{g.name}</div>
                        <div className="flex flex-wrap gap-3">
                          {g.members.map((m) => (
                            <div key={m} className="flex items-center gap-2">
                              <span className="font-mono text-[11px] text-muted">{m}</span>
                              <select
                                className="input max-w-[160px] text-[11px]"
                                value={roles[g.group_id]?.[m] || g.roles?.[m] || ""}
                                onChange={(e) => assignRole(g.group_id, m, e.target.value)}
                                aria-label={`Rol de ${m}`}
                              >
                                <option value="">—</option>
                                {ROLE_OPTIONS.map((r) => (
                                  <option key={r.id} value={r.id}>
                                    {r.label}
                                  </option>
                                ))}
                              </select>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                </div>
              </div>

              {/* Ranking por rentabilidad */}
              {ranking && (
                <div className="border border-line rounded-lg bg-bg overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr>
                        <th className="th pl-5">#</th>
                        <th className="th">Grupo</th>
                        <th className="th text-right">Score</th>
                        <th className="th text-right">NPV</th>
                        <th className="th text-right">Deuda</th>
                        <th className="th text-right pr-5">Vendido</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ranking.ranking.map((row) => (
                        <tr key={row.group_id} className="border-t border-line">
                          <td className="py-3 pl-5 font-mono text-[12px] tnum text-faint">{row.rank}</td>
                          <td className="py-3 text-[12px] font-medium">{row.name}</td>
                          <td className="py-3 text-right font-mono text-[12px] tnum text-accent">
                            {row.score.toFixed(1)}
                          </td>
                          <td className="py-3 text-right font-mono text-[12px] tnum">
                            ${row.npv.toFixed(1)}M
                          </td>
                          <td className="py-3 text-right font-mono text-[12px] tnum text-danger">
                            ${row.debt.toFixed(1)}M
                          </td>
                          <td className="py-3 pr-5 text-right font-mono text-[12px] tnum text-muted">
                            {row.sold.toFixed(0)} t
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* Reflexiones finales */}
              {(competition.reflections || []).length > 0 && (
                <div className="border border-line rounded-lg bg-bg">
                  <div className="px-4 py-2.5 border-b border-line">
                    <span className="label">Reflexión final · tres decisiones que cambiaría</span>
                  </div>
                  <div className="divide-y divide-line">
                    {competition.reflections.map((r) => (
                      <div key={r.learner_id} className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-[11px] text-muted">{r.learner_id}</span>
                          {(r.badges || []).map((b) => (
                            <span key={b.id} className="chip text-accent">{b.label}</span>
                          ))}
                        </div>
                        <ol className="mt-2 space-y-1 text-[12px] list-decimal list-inside">
                          {r.decisions.map((d, i) => (
                            <li key={i}>
                              <span className="font-medium">{d.decision}</span>
                              <span className="text-muted"> — {d.why}</span>
                            </li>
                          ))}
                        </ol>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Grupos: progreso y capacidades */}
              <div className="border border-line rounded-lg overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr>
                      <th className="th pl-5">Grupo</th>
                      <th className="th text-right">Avance</th>
                      <th className="th text-right">Presupuesto</th>
                      <th className="th text-right">Riesgo</th>
                      <th className="th text-right pr-5">Debilidades</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.values(competition.groups || {}).map((g) => {
                      const v = g.variables || {};
                      const weak = Object.entries(CAP_LABELS)
                        .filter(([k]) => (v[k] ?? 0) < 40)
                        .map(([, label]) => label);
                      return (
                        <tr key={g.group_id} className="border-t border-line">
                          <td className="py-3 pl-5 text-[12px] font-medium">
                            {g.name}
                            {g.is_ai ? <span className="chip ml-2">IA</span> : null}
                          </td>
                          <td className="py-3 text-right font-mono text-[12px] tnum">
                            {(v.progress ?? 0).toFixed(0)}%
                          </td>
                          <td className="py-3 text-right font-mono text-[12px] tnum">
                            ${(v.budget ?? 0).toFixed(0)}M
                          </td>
                          <td className="py-3 text-right font-mono text-[12px] tnum">
                            {((v.rocket_risk ?? 0) * 100).toFixed(0)}%
                          </td>
                          <td className="py-3 pr-5 text-right text-[11px] text-faint">
                            {weak.length > 0 ? weak.join(", ") : "—"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Ganadoras de la ronda por grupo */}
              {round && (
                <div className="border border-line rounded-lg overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr>
                        <th className="th pl-5">Grupo</th>
                        {Object.entries(CAP_LABELS).map(([k, label]) => (
                          <th key={k} className="th text-right">{label}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {Object.values(competition.groups || {}).map((g) => {
                        const lines = round.lines?.[g.group_id] || {};
                        return (
                          <tr key={g.group_id} className="border-t border-line">
                            <td className="py-3 pl-5 text-[12px] font-medium">{g.name}</td>
                            {Object.keys(CAP_LABELS).map((k) => (
                              <td key={k} className="py-3 text-right font-mono text-[11px] tnum">
                                {lines[k]?.winner ?? "—"}
                              </td>
                            ))}
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </section>
    </div>
  );
}
