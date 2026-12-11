"use client";

import { useEffect, useState } from "react";
import { useStudent } from "../layout";
import { motion, AnimatePresence } from "framer-motion";
import { EASE } from "../../../components/motion";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

export default function QuizPage() {
  const { studentId } = useStudent();
  const [items, setItems] = useState([]);
  const [current, setCurrent] = useState(0);
  const [confidence, setConfidence] = useState(0.8);
  const [answer, setAnswer] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  async function loadItems() {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/quiz/lo_asteroid_01/items`);
      const data = await res.json();
      setItems(data.items);
      setCurrent(0);
      setResult(null);
      setAnswer(null);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadItems();
  }, []);

  async function submit() {
    if (!answer) return;
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/quiz/lo_asteroid_01/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          learner_id: studentId,
          session_id: `sess_${Date.now()}`,
          item_id: items[current].id,
          answer_key: answer,
          confidence_declared: confidence,
        }),
      });
      setResult(await res.json());
    } catch (e) {
      setError(e.message);
    }
  }

  function next() {
    setResult(null);
    setAnswer(null);
    if (current + 1 < items.length) setCurrent(current + 1);
    else loadItems();
  }

  if (loading) {
    return (
      <div className="border border-line rounded-lg bg-surface p-6 animate-pulse space-y-4">
        <div className="h-3 w-24 bg-raised" />
        <div className="h-5 w-3/4 bg-raised" />
        <div className="h-28 bg-raised" />
      </div>
    );
  }

  const item = items[current];

  return (
    <div className="max-w-3xl">
      <div className="flex items-baseline justify-between border-b border-line pb-3 mb-5">
        <span className="label">Quiz adaptativo</span>
        <span className="font-mono text-[12px] tnum text-muted">
          {current + 1} / {items.length}
        </span>
      </div>

      {error && (
        <div className="mb-4 border-l-2 border-danger bg-surface px-4 py-3 text-[12px] text-danger">
          {error}
        </div>
      )}

      <AnimatePresence mode="wait">
        {item && !result && (
          <motion.div
            key="q"
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -12 }}
            transition={{ duration: 0.25, ease: EASE }}
            className="border border-line rounded-lg bg-surface p-6"
          >
            <div className="flex items-center gap-3 mb-4">
              <span className="chip">{item.difficulty}</span>
              <span className="font-mono text-[10px] text-faint">{item.skill_id}</span>
            </div>
            <h2 className="text-lg font-medium tracking-tight leading-snug mb-6">{item.question}</h2>

            <div className="space-y-2 mb-6">
              {item.options.map((o) => {
                const active = answer === o.key;
                return (
                  <label
                    key={o.key}
                    className={`flex items-start gap-3 border px-4 py-3 cursor-pointer transition-colors ${
                      active ? "border-accent bg-accent-soft" : "border-line hover:border-linestrong"
                    }`}
                  >
                    <input
                      type="radio"
                      name="answer"
                      value={o.key}
                      checked={active}
                      onChange={() => setAnswer(o.key)}
                      className="mt-0.5 accent-[var(--accent)]"
                    />
                    <span className="text-[13px] leading-relaxed">
                      <span className="font-mono text-[10px] text-faint mr-2">{o.key}</span>
                      {o.text}
                    </span>
                  </label>
                );
              })}
            </div>

            <div className="border-t border-line pt-4 mb-5">
              <div className="flex items-center justify-between mb-2">
                <span className="label">Confianza declarada</span>
                <span className="font-mono text-[12px] tnum">{confidence.toFixed(2)}</span>
              </div>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={confidence}
                onChange={(e) => setConfidence(parseFloat(e.target.value))}
                className="w-full accent-[var(--accent)]"
                aria-label="Confianza declarada"
              />
            </div>

            <div className="flex gap-3">
              <button className="btn btn-accent" onClick={submit} disabled={!answer}>
                Responder
              </button>
              <button className="btn btn-ghost" onClick={loadItems}>
                Reiniciar
              </button>
            </div>
          </motion.div>
        )}

        {result && (
          <motion.div
            key="r"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.25, ease: EASE }}
            className="border border-line rounded-lg bg-surface p-6"
          >
            <div className="flex items-center gap-3 mb-4">
              <span className={`h-2 w-2 ${result.correct ? "bg-ok" : "bg-danger"}`} />
              <span className={`text-[13px] font-medium ${result.correct ? "text-ok" : "text-danger"}`}>
                {result.correct ? "Correcto" : "Incorrecto"}
              </span>
              {result.misconception_detected && (
                <span className="font-mono text-[10px] text-danger">{result.misconception_detected}</span>
              )}
            </div>
            <p className="text-[13px] text-muted leading-relaxed mb-5">{result.feedback}</p>

            <div className="grid grid-cols-12 gap-3 items-baseline border-y border-line py-3 mb-4">
              <span className="col-span-4 label">Estado</span>
              <span className="col-span-4 font-mono text-[11px] text-faint">{result.previous_state}</span>
              <span className="col-span-4 text-right">
                <span className={`chip badge-${result.state.toLowerCase()}`}>
                  <span className="chip-dot" />
                  {result.state}
                </span>
              </span>
            </div>
            <p className="font-mono text-[10px] text-faint mb-6">{result.explanation}</p>
            <button className="btn" onClick={next}>
              Siguiente ítem
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
