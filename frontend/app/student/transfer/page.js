"use client";

import { useEffect, useState } from "react";
import { useStudent } from "../layout";
import { motion } from "framer-motion";
import { EASE } from "../../../components/motion";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

const CASES = [
  { id: "transfer_t1_marte", title: "Misión a una luna de Marte", surface: "Espacial" },
  { id: "transfer_t2_submarina", title: "Minería submarina profunda", surface: "Terrestre" },
];

export default function TransferPage() {
  const { studentId } = useStudent();
  const [caseId, setCaseId] = useState(CASES[0].id);
  const [sessionId, setSessionId] = useState(null);
  const [caseData, setCaseData] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function start() {
    setError(null);
    setResult(null);
    setAnswers({});
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/transfer/lo_asteroid_01/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ learner_id: studentId, lo_id: "lo_asteroid_01", case_id: caseId }),
      });
      const data = await res.json();
      setSessionId(data.session_id);
      setCaseData(data.case);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (studentId) start();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId, caseId]);

  async function submit() {
    if (Object.keys(answers).length < caseData.decisions.length) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/transfer/${sessionId}/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          learner_id: studentId,
          decisions: Object.entries(answers).map(([decision_id, option_key]) => ({ decision_id, option_key })),
        }),
      });
      setResult(await res.json());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div className="border-b border-line pb-3">
        <span className="label">Caso de transferencia</span>
        <h2 className="text-lg font-semibold tracking-tight mt-1">Aplica lo aprendido a una superficie distinta</h2>
      </div>

      <div className="flex gap-px bg-line border border-line rounded-lg overflow-hidden w-fit">
        {CASES.map((c) => (
          <button
            key={c.id}
            onClick={() => setCaseId(c.id)}
            className={`px-4 py-2 text-[12px] transition-colors ${
              caseId === c.id ? "bg-ink text-bg" : "bg-surface text-muted hover:text-ink"
            }`}
          >
            {c.title}
          </button>
        ))}
      </div>

      {error && <div className="border-l-2 border-danger bg-surface px-4 py-3 text-[12px] text-danger">{error}</div>}

      {caseData && !result && (
        <div className="space-y-6">
          <div className="border border-line rounded-lg bg-surface p-5">
            <div className="label mb-2">Contexto</div>
            <p className="text-[13px] text-muted leading-relaxed">{caseData.description}</p>
          </div>

          {caseData.decisions.map((d) => (
            <div key={d.id} className="border border-line rounded-lg bg-surface p-5">
              <div className="text-[13px] font-medium mb-4">{d.text}</div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {d.options.map((opt) => (
                  <button
                    key={opt}
                    onClick={() => setAnswers({ ...answers, [d.id]: opt })}
                    className={`px-3 py-2.5 border text-[12px] text-left transition-colors ${
                      answers[d.id] === opt
                        ? "border-accent bg-accent-soft text-ink"
                        : "border-line text-muted hover:border-linestrong hover:text-ink"
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </div>
          ))}

          <button
            className="btn btn-accent"
            onClick={submit}
            disabled={Object.keys(answers).length < caseData.decisions.length || loading}
          >
            Enviar decisiones
          </button>
        </div>
      )}

      {result && (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: EASE }}
          className="border border-line rounded-lg bg-surface p-10 text-center"
        >
          <div className={`h-2 w-2 rounded-full mx-auto mb-4 ${result.passed ? "bg-ok" : "bg-accent"}`} />
          <h3 className="text-base font-semibold tracking-tight">
            {result.passed ? "Transferencia superada" : "Transferencia no superada"}
          </h3>
          <div className="mt-3 font-mono text-2xl tnum">
            {result.correct_count} / {result.total}
          </div>
          <p className="mt-2 text-[12px] text-muted">{result.feedback}</p>
          <button className="btn mt-6" onClick={start}>
            Volver a intentar
          </button>
        </motion.div>
      )}
    </div>
  );
}
