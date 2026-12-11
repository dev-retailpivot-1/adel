"use client";

import { useEffect, useRef, useState } from "react";
import { useStudent } from "../layout";
import { motion, AnimatePresence } from "framer-motion";
import { EASE } from "../../../components/motion";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "");

export default function TutorPage() {
  const { studentId } = useStudent();
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const bottomRef = useRef(null);

  async function startSession() {
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/tutor/session/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ learner_id: studentId, lo_id: "lo_asteroid_01", skill_id: "skill_orbital_timing" }),
      });
      const data = await res.json();
      setSessionId(data.session_id);
      setMessages([]);
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    if (studentId) startSession();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send() {
    if (!input.trim() || loading) return;
    const text = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "student", content: text }]);
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/tutor/${sessionId}/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ learner_id: studentId, message: text }),
      });
      const data = await res.json();
      setMessages((m) => [
        ...m,
        {
          role: "tutor",
          content: data.reply_text,
          scaffold_level: data.scaffold_level,
          misconception: data.detected_misconception,
          integrity: data.integrity_flag,
        },
      ]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function teachback() {
    const text = prompt("Explicación para el teach-back:");
    if (!text) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/tutor/${sessionId}/teachback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ learner_id: studentId, explanation: text }),
      });
      const data = await res.json();
      setMessages((m) => [
        ...m,
        { role: "system", content: `Teach-back ${data.approved ? "aprobado" : "no aprobado"}` },
        { role: "tutor", content: data.evaluation?.justification || data.reply_text },
      ]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-3xl">
      <div className="flex items-center justify-between border-b border-line pb-3 mb-4">
        <div>
          <span className="label">Tutor conversacional</span>
          <div className="font-mono text-[11px] text-faint mt-1">
            {sessionId ? sessionId.slice(0, 13) : "—"}
          </div>
        </div>
        <div className="flex gap-2">
          <button className="btn btn-ghost text-[11px]" onClick={startSession}>
            Reiniciar
          </button>
          <button className="btn text-[11px]" onClick={teachback} disabled={!sessionId || loading}>
            Teach-back
          </button>
        </div>
      </div>

      <div
        className="border border-line rounded-lg bg-surface flex flex-col min-h-[420px] max-h-[560px]"
        aria-live="polite"
        aria-label="Conversación con el tutor"
      >
        <div className="flex-1 overflow-y-auto px-5 py-5 space-y-4">
          {messages.length === 0 && (
            <div className="text-[12px] text-faint">Escribe tu primera pregunta o comenta tu decisión.</div>
          )}
          <AnimatePresence initial={false}>
            {messages.map((m, i) => (
              <Message key={i} message={m} />
            ))}
          </AnimatePresence>
          {loading && (
            <motion.div
              className="flex gap-2 items-center"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              <span className="h-1.5 w-1.5 bg-faint" />
              <span className="h-1.5 w-1.5 bg-faint" />
              <span className="h-1.5 w-1.5 bg-faint" />
            </motion.div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="border-t border-line px-4 py-3">
          {error && <div className="mb-2 font-mono text-[10px] text-danger">{error}</div>}
          <div className="flex gap-2">
            <input
              className="input flex-1"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder="Escribe tu mensaje…"
              disabled={!sessionId || loading}
            />
            <button className="btn" onClick={send} disabled={!input.trim() || loading}>
              Enviar
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function Message({ message }) {
  if (message.role === "student") {
    return (
      <motion.div
        className="flex justify-end"
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2, ease: EASE }}
      >
        <div className="max-w-[80%] bg-ink text-bg border border-ink rounded-md px-3 py-2 text-[13px] leading-relaxed">
          {message.content}
        </div>
      </motion.div>
    );
  }
  if (message.role === "system") {
    return (
      <motion.div
        className="flex justify-center"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.2 }}
      >
        <span className="chip">{message.content}</span>
      </motion.div>
    );
  }
  return (
    <motion.div
      className="flex gap-3"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2, ease: EASE }}
    >
      <span className="mt-1.5 h-1.5 w-1.5 bg-accent shrink-0" />
      <div className="max-w-[85%]">
        <div className="text-[13px] leading-relaxed">{message.content}</div>
        {(message.scaffold_level || message.misconception || message.integrity) && (
          <div className="flex gap-2 mt-1.5 font-mono text-[10px]">
            {message.scaffold_level && <span className="text-faint">scaffold {message.scaffold_level}</span>}
            {message.misconception && <span className="text-accent">{message.misconception}</span>}
            {message.integrity && <span className="text-danger">{message.integrity}</span>}
          </div>
        )}
      </div>
    </motion.div>
  );
}
