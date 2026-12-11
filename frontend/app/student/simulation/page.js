"use client";

import { useEffect, useState } from "react";
import { useStudent } from "../layout";
import { motion, AnimatePresence } from "framer-motion";
import { EASE, Stagger, StaggerItem } from "../../../components/motion";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

const VARS = [
  { label: "Presupuesto", key: "budget", unit: "$M" },
  { label: "Combustible", key: "fuel_stock", unit: "" },
  { label: "Riesgo", key: "rocket_risk", unit: "%" },
  { label: "Confianza", key: "team_trust", unit: "" },
  { label: "Producción", key: "production", unit: "t" },
  { label: "Transporte", key: "transport_capacity", unit: "t" },
  { label: "Relaciones", key: "relationships", unit: "" },
  { label: "Día", key: "mission_day", unit: "" },
];

export default function SimulationPage() {
  const { studentId } = useStudent();
  const [sessionId, setSessionId] = useState(`sim_${Date.now()}`);
  const [decision, setDecision] = useState(null);
  const [variables, setVariables] = useState(null);
  const [prediction, setPrediction] = useState("");
  const [option, setOption] = useState(null);
  const [outcome, setOutcome] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function start() {
    setError(null);
    setOutcome(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/simulation/lo_asteroid_01/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ learner_id: studentId, lo_id: "lo_asteroid_01", session_id: sessionId }),
      });
      const data = await res.json();
      setDecision(data.decision);
      setVariables(data.state.variables);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (studentId) start();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId]);

  async function submit() {
    if (!option) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/simulation/${sessionId}/decision`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ learner_id: studentId, option_key: option, prediction: prediction || null }),
      });
      const data = await res.json();
      setVariables(data.variables_after);
      if (data.simulation_completed) {
        setOutcome(true);
        setDecision(null);
      } else {
        setDecision(data.next_decision);
        setOption(null);
        setPrediction("");
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center justify-between border-b border-line pb-3">
        <div>
          <span className="label">Simulación de caso</span>
          <h2 className="text-lg font-semibold tracking-tight mt-1">Misión: minería de asteroide</h2>
        </div>
        <button className="btn btn-ghost text-[11px]" onClick={start}>
          Reiniciar
        </button>
      </div>

      {error && (
        <div className="border-l-2 border-danger bg-surface px-4 py-3 text-[12px] text-danger">{error}</div>
      )}

      {variables && (
        <Stagger className="grid grid-cols-2 sm:grid-cols-4 gap-px bg-line border border-line rounded-lg overflow-hidden">
          {VARS.map((v) => (
            <StaggerItem key={v.key} className="bg-bg px-3 py-2.5">
              <div className="label">{v.label}</div>
              <div className="font-mono text-[13px] tnum mt-1">
                {v.key === "rocket_risk"
                  ? (variables[v.key] * 100).toFixed(0)
                  : Number(variables[v.key]).toFixed(0)}
                {v.unit}
              </div>
            </StaggerItem>
          ))}
        </Stagger>
      )}

      <AnimatePresence mode="wait">
        {decision && !outcome && (
          <motion.div
            key={decision.id}
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -12 }}
            transition={{ duration: 0.25, ease: EASE }}
            className="border border-line rounded-lg bg-surface p-6"
          >
            <div className="flex items-center justify-between mb-4">
              <span className="font-mono text-[10px] text-faint">{decision.id}</span>
              <span className="label">Acto {decision.act ?? ""}</span>
            </div>
            <h3 className="text-lg font-medium tracking-tight mb-5">{decision.text}</h3>

            <div className="space-y-2 mb-6">
              {decision.options.map((o) => {
                const active = option === o.key;
                return (
                  <label
                    key={o.key}
                    className={`flex items-start gap-3 border px-4 py-3 cursor-pointer transition-colors ${
                      active ? "border-accent bg-accent-soft" : "border-line hover:border-linestrong"
                    }`}
                  >
                    <input
                      type="radio"
                      name="option"
                      value={o.key}
                      checked={active}
                      onChange={() => setOption(o.key)}
                      className="mt-0.5 accent-[var(--accent)]"
                    />
                    <span className="text-[13px] leading-relaxed">
                      <span className="font-mono text-[10px] text-faint mr-2">{o.key}</span>
                      {o.text}
                      {o.high_risk && <span className="chip ml-2">alto riesgo</span>}
                    </span>
                  </label>
                );
              })}
            </div>

            <div className="border-t border-line pt-4 mb-5">
              <label className="label block mb-2">{decision.prediction_prompt}</label>
              <input
                className="input"
                value={prediction}
                onChange={(e) => setPrediction(e.target.value)}
                placeholder="Predice las consecuencias…"
                aria-label="Predicción de consecuencias"
              />
            </div>

            <button className="btn btn-accent" onClick={submit} disabled={!option || loading}>
              Tomar decisión
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {outcome && (
        <div className="border border-line rounded-lg bg-surface p-10 text-center">
          <div className="h-2 w-2 bg-ok rounded-full mx-auto mb-4" />
          <h3 className="text-base font-semibold tracking-tight">Misión completada</h3>
          <p className="mt-2 text-[12px] text-muted">Revisa tu pasaporte para ver la evidencia.</p>
          <button className="btn mt-6" onClick={start}>
            Volver a intentar
          </button>
        </div>
      )}
    </div>
  );
}
