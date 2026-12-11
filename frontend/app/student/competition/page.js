"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { useStudent } from "../layout";
import { EASE } from "../../../components/motion";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

const STAGE_LABELS = { travesia: "Travesía", minado: "Minado", vuelta: "Vuelta" };

const FLAG_LABELS = {
  assembly_failed: "Fallo de ensamblado",
  crew_not_ready: "Tripulación no lista",
  rocket_destroyed: "Cohete destruido",
  comms_lost: "Comunicaciones perdidas",
  returned_early: "Regreso anticipado",
  fuel_shortage: "Escasez de combustible",
  lost_on_return: "Deriva en el regreso",
  grave_damage: "Daño grave (misión continua)",
  prebuy_insumos: "Insumos pre-comprados",
};

const HEALTH_COLORS = { green: "bg-ok", yellow: "bg-accent", red: "bg-danger" };
const HEALTH_LABELS = { green: "verde", yellow: "amarillo", red: "rojo" };

const CAP_LABELS = {
  data: "Data",
  talento: "Talento",
  propulsion: "Propulsión",
  estructura: "Estructura",
  navegacion: "Navegación",
  comunicaciones: "Comunicaciones",
  centro_control: "Centro de control",
  estacion: "Estación",
  liderazgo: "Liderazgo",
  insumos: "Insumos",
  energia: "Energía",
  logistica: "Logística",
};

export default function StudentCompetitionPage() {
  const { studentId } = useStudent();
  const [competition, setCompetition] = useState(null);
  const [round, setRound] = useState(null);
  const [ranking, setRanking] = useState(null);
  const [badges, setBadges] = useState(null);
  const [debrief, setDebrief] = useState(null);
  const [reflections, setReflections] = useState([]);
  const [reflectionForm, setReflectionForm] = useState([
    { decision: "", why: "" },
    { decision: "", why: "" },
    { decision: "", why: "" },
  ]);
  const [error, setError] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [busy, setBusy] = useState(false);
  const [now, setNow] = useState(Date.now());

  const load = useCallback(async () => {
    if (!studentId) return;
    try {
      const compRes = await fetch(`${API_URL}/api/learner/${studentId}/competition`);
      if (!compRes.ok) {
        if (compRes.status === 404) {
          setNotFound(true);
          return;
        }
        throw new Error(`Error ${compRes.status}`);
      }
      const comp = await compRes.json();
      setCompetition(comp);
      const r = await fetch(
        `${API_URL}/api/competition/${comp.competition_id}/round?learner_id=${studentId}`
      );
      if (r.ok) setRound(await r.json());
      const rk = await fetch(`${API_URL}/api/competition/${comp.competition_id}/ranking`);
      if (rk.ok) setRanking(await rk.json());
      const gid = Object.values(comp.groups).find((g) =>
        g.members.includes(studentId)
      )?.group_id;
      if (gid) {
        const bd = await fetch(`${API_URL}/api/competition/${comp.competition_id}/badges`);
        if (bd.ok) setBadges(await bd.json());
        const rf = await fetch(`${API_URL}/api/competition/${comp.competition_id}/reflections`);
        if (rf.ok) setReflections((await rf.json()).reflections || []);
        const db = await fetch(
          `${API_URL}/api/competition/${comp.competition_id}/debrief?group_id=${gid}`
        );
        if (db.ok) setDebrief(await db.json());
      }
    } catch (e) {
      setError(String(e));
    }
  }, [studentId]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [load]);

  useEffect(() => {
    const clock = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(clock);
  }, []);

  async function choose(lineId, optionKey, confidence, justification) {
    if (!round?.group || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(
        `${API_URL}/api/competition/${competition.competition_id}/choose`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            group_id: round.group.group_id,
            learner_id: studentId,
            line_id: lineId,
            option_key: optionKey,
            confidence,
            justification,
          }),
        }
      );
      if (!res.ok) {
        throw new Error((await res.json().catch(() => ({}))).detail || `Error ${res.status}`);
      }
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function dissent(lineId, reason) {
    if (!round?.group || busy || !reason.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await fetch(`${API_URL}/api/competition/${competition.competition_id}/dissent`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          group_id: round.group.group_id,
          learner_id: studentId,
          line_id: lineId,
          reason: reason.trim(),
        }),
      });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function predict(arrival, tons, npv) {
    if (!round?.group || busy) return;
    setBusy(true);
    setError(null);
    try {
      await fetch(`${API_URL}/api/competition/${competition.competition_id}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          group_id: round.group.group_id,
          learner_id: studentId,
          stage_id: round.stage_id,
          arrival_round: Number(arrival),
          tons: Number(tons),
          npv: Number(npv),
        }),
      });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function toggleWithhold(withhold) {
    if (!round?.group || busy) return;
    setBusy(true);
    setError(null);
    try {
      await fetch(`${API_URL}/api/competition/${competition.competition_id}/withhold`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          group_id: round.group.group_id,
          learner_id: studentId,
          withhold,
        }),
      });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function placeBid(windowId, amount) {
    if (!round?.group || busy) return;
    setBusy(true);
    setError(null);
    try {
      await fetch(`${API_URL}/api/competition/${competition.competition_id}/bid`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          group_id: round.group.group_id,
          learner_id: studentId,
          window_id: windowId,
          amount: Number(amount),
        }),
      });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function placeSupplyBid(lotId) {
    if (!round?.group || busy) return;
    setBusy(true);
    setError(null);
    try {
      await fetch(`${API_URL}/api/competition/${competition.competition_id}/supply-market`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          group_id: round.group.group_id,
          learner_id: studentId,
          lot_id: lotId,
        }),
      });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function proposeAgreement(targetGroupId, kind) {
    if (!round?.group || busy) return;
    setBusy(true);
    setError(null);
    try {
      await fetch(`${API_URL}/api/competition/${competition.competition_id}/agreements`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from_group_id: round.group.group_id,
          learner_id: studentId,
          target_group_id: targetGroupId,
          kind,
        }),
      });
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function respondAgreement(agreement, accept) {
    if (!round?.group || busy) return;
    setBusy(true);
    setError(null);
    try {
      await fetch(
        `${API_URL}/api/competition/${competition.competition_id}/agreements/respond`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            group_id: round.group.group_id,
            learner_id: studentId,
            agreement_id: agreement.id,
            accept,
          }),
        }
      );
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function submitFinalReflection() {
    if (!round?.group || busy) return;
    const decisions = reflectionForm.filter((d) => d.decision.trim() && d.why.trim());
    if (decisions.length !== 3) {
      setError("Completa las tres decisiones y sus razones.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(
        `${API_URL}/api/competition/${competition.competition_id}/reflection`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            group_id: round.group.group_id,
            learner_id: studentId,
            decisions: reflectionForm.map((d) => ({ decision: d.decision, why: d.why })),
          }),
        }
      );
      if (!res.ok) {
        throw new Error((await res.json().catch(() => ({}))).detail || `Error ${res.status}`);
      }
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  if (notFound) {
    return (
      <div className="border border-line rounded-lg bg-surface p-10 text-center">
        <h2 className="text-base font-semibold tracking-tight">Aún no estás en una competición</h2>
        <p className="mt-2 text-[12px] text-muted">
          El docente te asignará a un grupo y iniciará la competencia. Cuando esté lista, esta página se activará.
        </p>
        <Link href="/student" className="btn mt-6 inline-flex">
          Volver al pasaporte
        </Link>
      </div>
    );
  }

  if (!competition || !round) {
    return (
      <div className="space-y-3 animate-pulse">
        <div className="h-24 border border-line rounded-lg bg-surface" />
        <div className="h-64 border border-line rounded-lg bg-surface" />
        <div className="h-96 border border-line rounded-lg bg-surface" />
      </div>
    );
  }

  const flags = round.group?.flags || {};

  return (
    <div className="space-y-8">
      {/* Estado de la misión */}
      <section className="border border-line rounded-lg bg-surface">
        <div className="flex items-center justify-between px-5 py-3 border-b border-line">
          <div className="flex items-center gap-3">
            <span className="text-[12px] font-medium tracking-tight">{round.group?.name}</span>
            {round.role_label && <span className="chip text-accent">{round.role_label}</span>}
          </div>
          <span className={`chip ${competition.status === "finished" ? "text-ok" : "text-accent"}`}>
            <span className="chip-dot" />
            {competition.status === "finished" ? "finalizada" : "en curso"}
          </span>
        </div>
        <div className="px-5 py-4 grid grid-cols-2 md:grid-cols-5 gap-3">
          <Readout label="Etapa" value={STAGE_LABELS[round.stage_id] ?? round.stage_id} />
          <Readout label="Unidad" value={round.stage_unit ?? "$M"} />
          <Readout label="Ronda" value={`${round.stage_round + 1} / ${round.stage_rounds_total}`} />
          <Readout label="Avance" value={`${round.stage_progress.toFixed(0)}%`} />
          <Readout label="NPV" value={`$${round.group?.npv?.toFixed(1) ?? "—"}M`} />
        </div>
        {Object.keys(flags).length > 0 && (
          <div className="px-5 pb-4 flex flex-wrap gap-2">
            {Object.entries(flags)
              .filter(([, v]) => v)
              .map(([k]) => (
                <span key={k} className="chip text-accent">
                  {FLAG_LABELS[k] ?? k}
                </span>
              ))}
          </div>
        )}
      </section>

      {/* Objetivo de aprendizaje, evento y pregunta de debrief de la ronda */}
      {(round.learning_goal || round.event || round.debrief_question) && (
        <section className="border border-line rounded-lg bg-bg p-5">
          <div className="label mb-3">Objetivo de aprendizaje de esta ronda</div>
          <p className="text-[13px] font-medium tracking-tight">
            {round.learning_goal || "—"}
          </p>
          {round.event && (
            <p className="mt-2 text-[12px] text-muted">
              <span className="font-mono text-[10px] text-faint mr-2">EVENTO</span>
              {round.event}
            </p>
          )}
          {round.debrief_question && (
            <p className="mt-2 text-[12px] text-accent">
              <span className="font-mono text-[10px] text-faint mr-2">DEBRIEF</span>
              {round.debrief_question}
            </p>
          )}
        </section>
      )}

      {/* Salud por capacidad: verde >=55 · amarillo 40-54 · rojo <40 */}
      {round.group?.health && (
        <section className="border border-line rounded-lg bg-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="label">Salud de capacidades</span>
            <span className="label">verde ≥55 · amarillo 40–54 · rojo &lt;40</span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            {Object.entries(round.group.health).map(([lineId, h]) => (
              <div key={lineId} className="flex items-center gap-2">
                <span className={`h-1.5 w-1.5 rounded-full ${HEALTH_COLORS[h.status] || "bg-line-strong"}`} />
                <span className="text-[12px] text-muted">{CAP_LABELS[lineId] ?? lineId}</span>
                <span className="ml-auto font-mono text-[11px] tnum text-faint">
                  {Math.round(h.value)} · {HEALTH_LABELS[h.status] ?? h.status}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {error && (
        <div className="border-l-2 border-danger bg-surface px-4 py-3 text-[12px] text-danger">{error}</div>
      )}

      {/* Panel privado del rol */}
      {round.private && (
        <section className="border border-line rounded-lg bg-bg">
          <div className="px-5 py-3 border-b border-line flex items-center justify-between">
            <span className="label">Tu información privada · {round.role_label}</span>
            <span className="label">no visible para el resto</span>
          </div>
          <div className="px-5 py-4 grid grid-cols-2 md:grid-cols-4 gap-3">
            {Object.entries(round.private).map(([k, v]) => (
              <Readout key={k} label={k} value={typeof v === "number" ? v.toFixed(2) : String(v)} />
            ))}
          </div>
        </section>
      )}

      {/* Predicción y proyección */}
      <ProjectionPanel round={round} studentId={studentId} busy={busy} onPredict={predict} />

      {/* Señales y narrativa en vivo */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <div className="bg-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="label">Señales débiles</span>
            <Countdown deadline={round.deadline} now={now} />
          </div>
          {round.signals?.length ? (
            <div className="space-y-2">
              {round.signals.map((s) => (
                <div key={s.type} className="flex items-start gap-2">
                  <span className="mt-1 h-1.5 w-1.5 bg-accent shrink-0" />
                  <span className="text-[12px] text-muted flex-1">{s.signal}</span>
                  <span className="font-mono text-[10px] tnum text-faint">
                    {Math.round(s.probability * 100)}%
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[12px] text-faint">Sin señales de alarma por ahora.</p>
          )}
        </div>
        <div className="bg-bg p-5">
          <div className="label mb-3">Noticias de misión</div>
          <div className="space-y-2">
            {(round.news || []).map((n, i) => (
              <p key={i} className="text-[12px] text-muted">
                <span className="font-mono text-[10px] text-faint mr-2">■</span>
                {n}
              </p>
            ))}
          </div>
        </div>
      </section>

      {/* Rivales y tripulación */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <div className="bg-surface p-5">
          <div className="label mb-3">Rivales · información parcial</div>
          <div className="space-y-2">
            {(round.rivals || []).map((r) => (
              <div key={r.group_id} className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-[12px] font-medium">{r.name}</div>
                  {typeof r.production_estimate === "number" && (
                    <div className="font-mono text-[10px] text-faint">
                      est. {r.production_estimate} t{r.production_estimate_exact ? " · exacta" : " · ±30 %"}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {r.withhold && <span className="chip text-accent">retiene</span>}
                  <span className="chip">{r.clue}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-surface p-5">
          <div className="label mb-3">Tripulación</div>
          <div className="grid grid-cols-2 gap-2">
            {(round.crew || []).map((m) => (
              <div key={m.name} className="flex items-center gap-2">
                <span className={`h-1.5 w-1.5 ${m.alive === false ? "bg-danger" : "bg-ok"}`} />
                <span className="text-[12px] text-muted">
                  {m.name} <span className="text-faint">· {m.role}</span>
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Retención / posible cártel */}
      {round.stage_id === "vuelta" && competition.status !== "finished" && (
        <section className="border border-line rounded-lg bg-surface p-5 flex items-center justify-between gap-4">
          <div>
            <div className="label">Retener la venta de esta ronda</div>
            <p className="mt-1 text-[12px] text-muted">
              Si al menos dos grupos retienen, el precio se sostiene (cártel). Si solo tú retienes, pierdes la venta.
            </p>
          </div>
          <button
            className={`btn ${round.withhold ? "btn-accent" : "btn-ghost"}`}
            disabled={busy}
            onClick={() => toggleWithhold(!round.withhold)}
          >
            {round.withhold ? "Reteniendo" : "Vender"}
          </button>
        </section>
      )}

      {/* Subasta de ventanas de lanzamiento */}
      <AuctionPanel round={round} studentId={studentId} busy={busy} onBid={placeBid} />

      {/* T3 · Mercado de insumos con oferta limitada */}
      <SupplyMarketPanel
        round={round}
        studentId={studentId}
        busy={busy}
        onBid={placeSupplyBid}
      />

      {/* Negociación formal entre grupos */}
      <AgreementsPanel
        round={round}
        busy={busy}
        onPropose={proposeAgreement}
        onRespond={respondAgreement}
      />

      {competition.status === "finished" ? (
        <section className="border border-line rounded-lg bg-surface p-10 text-center">
          <div className="h-2 w-2 bg-ok rounded-full mx-auto mb-4" />
          <h3 className="text-base font-semibold tracking-tight">Competencia finalizada</h3>
          <p className="mt-2 text-[12px] text-muted">Revisa el ranking y el debrief.</p>
          <Link href="/student" className="btn mt-6 inline-flex">
            Ir al pasaporte
          </Link>
        </section>
      ) : (
        <section className="space-y-4">
          <div className="flex items-baseline justify-between">
            <h2 className="text-sm font-medium tracking-tight">Paquete de decisiones</h2>
            <span className="label">vota con confianza y justificación · gana la mayoría</span>
          </div>
          {round.lines.map((line) => (
            <LineCard
              key={line.line_id}
              line={line}
              studentId={studentId}
              busy={busy}
              hot={(round.hot_lines || []).includes(line.line_id)}
              onChoose={choose}
              onDissent={dissent}
            />
          ))}
        </section>
      )}

      {/* Debrief causal por ronda */}
      {debrief?.causal?.length > 0 && (
        <section className="border border-line rounded-lg bg-surface">
          <div className="px-5 py-3 border-b border-line">
            <span className="text-[12px] font-medium tracking-tight">
              Debrief causal · decisión → capacidad → riesgo → resultado
            </span>
          </div>
          <div className="divide-y divide-line">
            {debrief.causal.map((c) => (
              <div key={c.round_index} className="px-5 py-4 space-y-2">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-[12px] font-medium">
                    Ronda {c.round_index + 1} · {STAGE_LABELS[c.stage_id] ?? c.stage_id}
                  </span>
                  <span className="font-mono text-[10px] tnum text-faint">
                    gasto ${c.result.spend}M
                  </span>
                </div>
                {c.learning_goal && (
                  <p className="text-[11px] text-muted">{c.learning_goal}</p>
                )}
                {c.event && <p className="text-[11px] text-faint">{c.event}</p>}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                  <div>
                    <div className="label mb-1">Decisiones</div>
                    <div className="font-mono text-[10px] text-muted break-words">
                      {Object.entries(c.decisions || {}).map(([lid, w]) => `${lid}:${w}`).join(" · ") || "—"}
                    </div>
                  </div>
                  <div>
                    <div className="label mb-1">Capacidades</div>
                    <div className="font-mono text-[10px] text-muted break-words">
                      {Object.entries(c.capabilities || {})
                        .filter(([lid]) => (c.decisions || {})[lid] !== undefined)
                        .map(([lid, val]) => `${lid} ${val}`)
                        .join(" · ") || "—"}
                    </div>
                  </div>
                  <div>
                    <div className="label mb-1">Riesgo / resultado</div>
                    {c.risks.length ? (
                      <div className="space-y-1">
                        {c.risks.map((r, i) => (
                          <div key={i} className="font-mono text-[10px] text-accent">
                            {r.type} · p={r.probability}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <span className="font-mono text-[10px] text-faint">sin eventos</span>
                    )}
                  </div>
                </div>
                {c.debrief_question && (
                  <p className="text-[11px] text-accent">{c.debrief_question}</p>
                )}
                {c.narrative?.what_happened && (
                  <p className="text-[11px] text-muted border-t border-line pt-2">
                    {c.narrative.what_happened}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Reflexión final: tres decisiones que cambiaría */}
      {competition.status === "finished" && (
        <section className="border border-line rounded-lg bg-surface p-5">
          <div className="label mb-3">Reflexión final · tres decisiones que cambiaría</div>
          {(() => {
            const mine = reflections.find((r) => r.learner_id === studentId);
            if (mine) {
              return (
                <div className="space-y-3">
                  <ol className="space-y-2">
                    {mine.decisions.map((d, i) => (
                      <li key={i} className="text-[12px]">
                        <span className="font-medium">{d.decision}</span>
                        <span className="text-muted"> — {d.why}</span>
                      </li>
                    ))}
                  </ol>
                  {mine.badges?.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                      {mine.badges.map((b) => (
                        <span key={b.id} className="chip text-accent">{b.label}</span>
                      ))}
                    </div>
                  )}
                </div>
              );
            }
            return (
              <div className="space-y-3">
                {reflectionForm.map((item, i) => (
                  <div key={i} className="grid grid-cols-1 md:grid-cols-2 gap-2">
                    <input
                      className="input"
                      placeholder={`Decisión ${i + 1} que cambiarías`}
                      value={item.decision}
                      onChange={(e) =>
                        setReflectionForm((prev) =>
                          prev.map((p, j) => (j === i ? { ...p, decision: e.target.value } : p))
                        )
                      }
                    />
                    <input
                      className="input"
                      placeholder="¿Por qué?"
                      value={item.why}
                      onChange={(e) =>
                        setReflectionForm((prev) =>
                          prev.map((p, j) => (j === i ? { ...p, why: e.target.value } : p))
                        )
                      }
                    />
                  </div>
                ))}
                <button
                  className="btn btn-accent"
                  disabled={busy || reflectionForm.some((d) => !d.decision.trim() || !d.why.trim())}
                  onClick={submitFinalReflection}
                >
                  Guardar reflexión
                </button>
              </div>
            );
          })()}
        </section>
      )}

      {/* Ranking */}
      {ranking && (
        <section className="border border-line rounded-lg bg-surface">
          <div className="px-5 py-3 border-b border-line flex items-center justify-between">
            <span className="text-[12px] font-medium tracking-tight">Ranking por rentabilidad</span>
            <span className="label">precio ${ranking.market_price.toFixed(2)}/t</span>
          </div>
          <div className="divide-y divide-line">
            {ranking.ranking.map((row) => (
              <div key={row.group_id} className="px-5 py-3 grid grid-cols-12 gap-3 items-baseline">
                <span className="col-span-1 font-mono text-[12px] tnum text-faint">#{row.rank}</span>
                <span className="col-span-3 text-[12px] font-medium">{row.name}</span>
                <span className="col-span-2 text-right font-mono text-[12px] tnum text-accent">
                  {row.score.toFixed(1)}
                </span>
                <span className="col-span-2 text-right font-mono text-[12px] tnum">
                  ${row.npv.toFixed(1)}M
                </span>
                <span className="col-span-2 text-right font-mono text-[11px] tnum text-muted">
                  {row.sold.toFixed(0)} t
                </span>
                <span className="col-span-2 text-right font-mono text-[11px] tnum text-danger">
                  {row.deaths > 0 ? `${row.deaths} bajas` : "—"}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Insignias de aprendizaje */}
      {badges && badges.badges?.length > 0 && (
        <section className="border border-line rounded-lg bg-surface p-5">
          <div className="label mb-3">Insignias de aprendizaje</div>
          <div className="flex flex-wrap gap-3">
            {badges.badges.map((b) => (
              <div key={b.id} className="flex items-center gap-2">
                <span className="h-1.5 w-1.5 bg-accent" />
                <span className="text-[12px] text-muted">{b.label}</span>
                <span className="font-mono text-[11px] text-ink">{b.learner_id ?? "—"}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Debrief: predicción vs realidad + línea de tiempo */}
      {debrief && (
        <section className="border border-line rounded-lg bg-surface">
          <div className="px-5 py-3 border-b border-line">
            <span className="text-[12px] font-medium tracking-tight">Debrief · predicción vs realidad</span>
          </div>
          <div className="px-5 py-4 space-y-3">
            {debrief.comparisons.length === 0 ? (
              <p className="text-[12px] text-faint">Aún no hay predicciones registradas.</p>
            ) : (
              debrief.comparisons.map((c, i) => (
                <div key={i} className="grid grid-cols-12 gap-3 items-baseline">
                  <span className="col-span-3 font-mono text-[11px] text-muted">{c.learner_id}</span>
                  <span className="col-span-3 font-mono text-[11px] text-faint">
                    predijo ${c.predicted.npv}M
                  </span>
                  <span className="col-span-3 font-mono text-[11px] text-faint">
                    realidad ${c.actual.npv.toFixed(1)}M
                  </span>
                  <span
                    className={`col-span-3 text-right font-mono text-[11px] tnum ${
                      Math.abs(c.error.npv) <= 10 ? "text-ok" : "text-accent"
                    }`}
                  >
                    Δ {c.error.npv > 0 ? "+" : ""}
                    {c.error.npv.toFixed(1)}
                  </span>
                </div>
              ))
            )}
          </div>
          {debrief.timeline?.length > 0 && (
            <div className="px-5 pb-5">
              <div className="label mb-2">Línea de tiempo</div>
              <div className="space-y-1.5">
                {debrief.timeline.map((t, i) => (
                  <div key={i} className="flex items-center gap-2 font-mono text-[10px] text-faint">
                    <span>{t.event ? "◆" : "·"}</span>
                    {t.event ? (
                      <span className="text-muted">{t.event.message}</span>
                    ) : (
                      <span>
                        ronda {t.round_index + 1} · {t.stage_id}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}

function ProjectionPanel({ round, studentId, busy, onPredict }) {
  const [arrival, setArrival] = useState("");
  const [tons, setTons] = useState("");
  const [npv, setNpv] = useState("");
  const mine = round.predictions?.[round.stage_id]?.[studentId];
  const members = round.group?.members ?? [];
  const predicted = members.filter((m) => round.predictions?.[round.stage_id]?.[m]);

  if (!round.projection_unlocked) {
    return (
      <section className="border border-line rounded-lg bg-surface p-5">
        <div className="flex items-center justify-between mb-3">
          <span className="label">Predice antes de ver la proyección</span>
          <span className="label">
            {predicted.length}/{members.length} han predicho
          </span>
        </div>
        {mine ? (
          <p className="text-[12px] text-muted">
            Tu predicción: llegada ronda {mine.arrival_round}, {mine.tons} t, NPV ${mine.npv}M.
            La proyección se abre cuando todo el grupo predice.
          </p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <div>
              <label className="label block mb-1.5">Llegada (ronda)</label>
              <input className="input tnum" type="number" value={arrival} onChange={(e) => setArrival(e.target.value)} />
            </div>
            <div>
              <label className="label block mb-1.5">Toneladas</label>
              <input className="input tnum" type="number" value={tons} onChange={(e) => setTons(e.target.value)} />
            </div>
            <div>
              <label className="label block mb-1.5">NPV ($M)</label>
              <input className="input tnum" type="number" value={npv} onChange={(e) => setNpv(e.target.value)} />
            </div>
            <div className="flex items-end">
              <button
                className="btn btn-accent w-full"
                disabled={busy || arrival === "" || tons === "" || npv === ""}
                onClick={() => onPredict(arrival, tons, npv)}
              >
                Registrar predicción
              </button>
            </div>
          </div>
        )}
      </section>
    );
  }

  const p = round.projection;
  return (
    <section className="border border-line rounded-lg bg-surface p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="label">Proyección de la misión</span>
        <span className="label">estimación · no es una promesa</span>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Readout
          label="Costos futuros"
          value={`$${p.cost_forecast.min}–${p.cost_forecast.max}M`}
        />
        <Readout label="Producción" value={`${p.production_forecast} t`} />
        <Readout label="Cohetes" value={`${p.rockets} · ${p.capacity} t c/u`} />
        <Readout label="Llegada" value={`ronda ${p.arrival_round}`} />
        <Readout label="Precio esperado" value={`$${p.price_forecast}/t`} />
        <Readout
          label="Ingreso"
          value={`$${p.revenue_forecast.min}–${p.revenue_forecast.max}M`}
        />
        <Readout
          label="NPV proyectado"
          value={`$${p.npv_forecast.min}–${p.npv_forecast.max}M`}
        />
        <Readout label="Deuda" value={`$${p.debt}M`} />
      </div>
    </section>
  );
}

function LineCard({ line, studentId, busy, hot, onChoose, onDissent }) {
  const [selected, setSelected] = useState(line.votes[studentId] || null);
  const [confidence, setConfidence] = useState(line.confidence[studentId] ?? 0.8);
  const [justification, setJustification] = useState(line.justifications[studentId] || "");
  const [dissent, setDissent] = useState("");

  const voteCounts = {};
  for (const opt of Object.values(line.votes)) {
    voteCounts[opt] = (voteCounts[opt] || 0) + 1;
  }
  const myVote = line.votes[studentId];
  const proposers = [...new Set(line.proposals.map((p) => p.learner_id))];
  const losing = line.winner && myVote && myVote !== line.winner;

  return (
    <motion.div
      layout
      className="border border-line rounded-lg bg-surface p-5"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2, ease: EASE }}
    >
      <div className="flex items-baseline justify-between gap-4 mb-1">
        <div className="flex items-baseline gap-3">
          <span className="font-mono text-[10px] text-faint">{line.line_id}</span>
          <span className="text-[13px] font-medium tracking-tight">{line.label}</span>
          <span className="chip">{line.category}</span>
          <span className={`chip ${hot ? "text-accent" : "text-faint"}`}>
            {hot ? "caliente" : "automático"}
          </span>
        </div>
        {line.winner ? (
          <span className={`chip ${line.majority ? "text-ok" : "text-accent"}`}>
            <span className="chip-dot" />
            {line.majority ? "mayoría" : "empate"}
          </span>
        ) : (
          <span className="label">pendiente</span>
        )}
      </div>
      <p className="text-[12px] text-muted mb-4">{line.question}</p>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-2 mb-4">
        {line.options.map((opt) => {
          const active = selected === opt.key;
          const winner = line.winner === opt.key;
          const count = voteCounts[opt.key] || 0;
          return (
            <button
              key={opt.key}
              onClick={() => setSelected(opt.key)}
              disabled={busy || !hot}
              className={`text-left border px-3 py-2.5 transition-colors disabled:opacity-50 ${
                winner
                  ? "border-accent bg-accent-soft"
                  : active
                  ? "border-linestrong bg-raised"
                  : "border-line hover:border-linestrong"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] text-faint">{opt.key}</span>
                <span className="font-mono text-[10px] tnum text-muted">
                  {opt.cost > 0 ? `-$${opt.cost}M` : "gratis"}
                </span>
              </div>
              <div className="mt-1 text-[12px] leading-snug">{opt.text}</div>
              <div className="mt-1 font-mono text-[10px] text-faint">
                efecto +{opt.capability_low}–{opt.capability_high}
              </div>
              {count > 0 && (
                <div className="mt-1.5 font-mono text-[10px] text-faint">
                  {count} voto{count === 1 ? "" : "s"}
                </div>
              )}
            </button>
          );
        })}
      </div>

      {/* Voto con confianza y justificación */}
      <div className="border-t border-line pt-3 mb-3">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
          <div>
            <label className="label block mb-1.5">Confianza</label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={confidence}
              onChange={(e) => setConfidence(parseFloat(e.target.value))}
              className="w-full accent-[var(--accent)]"
              aria-label="Confianza del voto"
            />
            <div className="font-mono text-[10px] tnum text-muted text-right">{confidence.toFixed(2)}</div>
          </div>
          <div>
            <label className="label block mb-1.5">Justificación</label>
            <input
              className="input"
              value={justification}
              onChange={(e) => setJustification(e.target.value)}
              placeholder="¿Por qué esa opción?"
            />
          </div>
          <button
            className="btn btn-accent"
            disabled={busy || !selected}
            onClick={() => onChoose(line.line_id, selected, confidence, justification)}
          >
            {myVote ? "Cambiar voto" : "Votar"}
          </button>
        </div>
      </div>

      <div className="flex items-center gap-2 font-mono text-[10px] text-faint">
        <span>propuestas:</span>
        {proposers.length === 0 ? (
          <span>—</span>
        ) : (
          proposers.map((p) => (
            <span key={p} className={p === studentId ? "text-accent" : ""}>
              {p}
              {p === studentId ? " (tú)" : ""}
            </span>
          ))
        )}
        {myVote && <span className="ml-auto text-muted">tu voto: {myVote}</span>}
      </div>

      {(losing || line.dissent[studentId]) && (
        <div className="mt-3 border-t border-line pt-3">
          <label className="label block mb-1.5">Disidencia</label>
          {line.dissent[studentId] ? (
            <p className="text-[12px] text-muted">«{line.dissent[studentId]}»</p>
          ) : (
            <div className="flex gap-2">
              <input
                className="input flex-1"
                value={dissent}
                onChange={(e) => setDissent(e.target.value)}
                placeholder="Registra tu razón (la minoría)"
              />
              <button
                className="btn btn-ghost"
                disabled={busy || !dissent.trim()}
                onClick={() => onDissent(line.line_id, dissent)}
              >
                Registrar
              </button>
            </div>
          )}
        </div>
      )}
    </motion.div>
  );
}

function Readout({ label, value }) {
  return (
    <div>
      <div className="label">{label}</div>
      <div className="mt-1 font-mono text-[13px] tnum text-ink">{value}</div>
    </div>
  );
}

function Countdown({ deadline, now }) {
  if (!deadline) return null;
  const ms = Math.max(0, new Date(deadline).getTime() - now);
  const total = Math.floor(ms / 1000);
  const m = Math.floor(total / 60);
  const s = total % 60;
  return (
    <span
      className={`font-mono text-[11px] tnum ${total < 300 ? "text-danger" : "text-muted"}`}
      aria-label="Tiempo restante de la ronda"
    >
      {String(m).padStart(2, "0")}:{String(s).padStart(2, "0")}
    </span>
  );
}

function SupplyMarketPanel({ round, studentId, busy, onBid }) {
  const [lotId, setLotId] = useState("");
  if (!round.supply_market?.active) return null;
  const lots = round.supply_market.lots || [];
  const myBid = round.group?.supply_bids?.[studentId];
  const assigned = round.group?.supply_lot;
  return (
    <section className="border border-line rounded-lg bg-surface p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="label">Mercado de insumos · oferta limitada</span>
        {assigned && <span className="chip text-ok">lote asignado: {assigned}</span>}
      </div>
      <p className="text-[12px] text-muted mb-4">
        Compra insumos ahora y fija un −15 % en los insumos de la Vuelta. Los lotes son limitados:
        se asignan por precio y orden de grupo.
      </p>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-2 mb-3">
        {lots.map((lot) => (
          <button
            key={lot.id}
            onClick={() => setLotId(lot.id)}
            disabled={busy || Boolean(myBid)}
            className={`text-left border px-3 py-2.5 transition-colors disabled:opacity-50 ${
              lotId === lot.id ? "border-accent bg-raised" : "border-line hover:border-linestrong"
            }`}
          >
            <div className="text-[12px] font-medium">{lot.units} unidades</div>
            <div className="mt-1 font-mono text-[10px] tnum text-faint">${lot.price}M</div>
          </button>
        ))}
      </div>
      <div className="flex items-center justify-between gap-3">
        <span className="font-mono text-[11px] text-muted">
          {myBid ? `Tu puja: ${myBid}` : "Sin puja"}
        </span>
        <button
          className="btn btn-accent"
          disabled={busy || !lotId || Boolean(myBid)}
          onClick={() => onBid(lotId)}
        >
          Comprar lote
        </button>
      </div>
    </section>
  );
}

function AuctionPanel({ round, studentId, busy, onBid }) {
  const [amount, setAmount] = useState(10);
  const [windowId, setWindowId] = useState(round.windows?.[0]?.id || "");
  const myBid = round.bids?.[studentId];
  return (
    <section className="border border-line rounded-lg bg-surface p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="label">Subasta de ventanas de lanzamiento</span>
        {round.window && (
          <span className="chip text-accent">
            asignada: {round.window.label} · +{Math.round((round.window.price_multiplier - 1) * 100)}%
          </span>
        )}
      </div>
      <p className="text-[12px] text-muted mb-4">
        Pujas por una ventana de regreso. La más alta se lleva la que pide; se cobra al entrar a la Vuelta.
      </p>
      {myBid && (
        <p className="text-[12px] text-muted mb-3">
          Tu puja: <span className="font-mono text-ink">${myBid.amount}M</span> por{" "}
          <span className="font-mono text-ink">{myBid.window_id}</span>
        </p>
      )}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-2 mb-3">
        {(round.windows || []).map((w) => (
          <div key={w.id} className="border border-line rounded-md px-3 py-2.5">
            <div className="text-[12px] font-medium">{w.label}</div>
            <div className="mt-1 font-mono text-[10px] text-faint">
              llegada {w.arrival_offset > 0 ? `+${w.arrival_offset}` : w.arrival_offset} · precio ×
              {w.price_multiplier}
            </div>
          </div>
        ))}
      </div>
      <div className="flex flex-wrap gap-2 items-end">
        <div>
          <label className="label block mb-1.5">Ventana</label>
          <select
            className="input max-w-[160px] text-[11px]"
            value={windowId}
            onChange={(e) => setWindowId(e.target.value)}
            aria-label="Ventana de lanzamiento"
          >
            {(round.windows || []).map((w) => (
              <option key={w.id} value={w.id}>
                {w.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="label block mb-1.5">Puja ($M)</label>
          <input
            className="input max-w-[120px] tnum"
            type="number"
            min="0"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
        </div>
        <button
          className="btn btn-accent"
          disabled={busy || amount === "" || !windowId}
          onClick={() => onBid(windowId, amount)}
        >
          Pujar
        </button>
      </div>
    </section>
  );
}

function AgreementsPanel({ round, busy, onPropose, onRespond }) {
  const [target, setTarget] = useState("");
  const [kind, setKind] = useState("alianza");
  const agreements = round.agreements || [];
  const myGroupId = round.group?.group_id;
  const pending = agreements.filter((a) => a.to === myGroupId && a.status === "pending");
  return (
    <section className="border border-line rounded-lg bg-surface p-5">
      <div className="label mb-3">Negociación formal entre grupos</div>
      {agreements.length === 0 && (
        <p className="text-[12px] text-faint">No hay acuerdos propuestos.</p>
      )}
      <div className="space-y-2 mb-4">
        {agreements.map((a) => (
          <div key={a.id} className="flex items-center justify-between gap-3 border border-line rounded-md px-3 py-2">
            <div className="text-[12px]">
              <span className="font-mono text-faint mr-2">
                {a.kind}
                {a.meta?.offer_kind ? ` · ${a.meta.offer_kind}` : ""}
              </span>
              <span className="text-muted">
                {a.from === myGroupId ? `tú → ${a.to}` : `${a.from} → tú`}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <span
                className={`chip ${
                  a.status === "accepted" ? "text-ok" : a.status === "rejected" ? "text-danger" : "text-accent"
                }`}
              >
                {a.status}
              </span>
              {a.to === myGroupId && a.status === "pending" && (
                <>
                  <button className="btn btn-ghost text-[11px]" disabled={busy} onClick={() => onRespond(a, true)}>
                    Aceptar
                  </button>
                  <button className="btn btn-ghost text-[11px]" disabled={busy} onClick={() => onRespond(a, false)}>
                    Rechazar
                  </button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>
      <div className="flex flex-wrap gap-2 items-end">
        <div>
          <label className="label block mb-1.5">Grupo</label>
          <select
            className="input max-w-[160px] text-[11px]"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            aria-label="Grupo destino"
          >
            <option value="">—</option>
            {(round.rivals || []).map((r) => (
              <option key={r.group_id} value={r.group_id}>
                {r.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="label block mb-1.5">Tipo</label>
          <select
            className="input max-w-[160px] text-[11px]"
            value={kind}
            onChange={(e) => setKind(e.target.value)}
            aria-label="Tipo de acuerdo"
          >
            <option value="alianza">Alianza (+precio)</option>
            <option value="cartel">Cártel (retener juntos)</option>
            <option value="intercambio">Intercambio (repuestos o información)</option>
          </select>
        </div>
        <button
          className="btn"
          disabled={busy || !target}
          onClick={() => onPropose(target, kind)}
        >
          Proponer
        </button>
      </div>
    </section>
  );
}
