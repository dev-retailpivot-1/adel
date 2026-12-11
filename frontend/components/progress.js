"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { EASE, stagger, staggerChild } from "./motion";

const STATUS_LABEL = {
  completed: "Completado",
  in_progress: "En curso",
  pending: "Pendiente",
};

const STATUS_COLOR = {
  completed: "bg-emerald-50 text-emerald-800",
  in_progress: "bg-amber-50 text-amber-900",
  pending: "bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400",
};

export default function ProgressChecklist({ steps }) {
  if (!steps || steps.length === 0) return null;

  const completed = steps.filter((s) => s.status === "completed").length;

  return (
    <section className="surface p-6">
      <div className="flex items-center justify-between mb-5">
        <div>
          <span className="label">Progreso del ciclo</span>
          <div className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            {completed} de {steps.length} pasos completados
          </div>
        </div>
        <span className="font-mono text-2xl font-semibold tracking-tighter">
          {Math.round((completed / steps.length) * 100)}%
        </span>
      </div>

      <div className="h-1.5 rounded-full bg-zinc-100 dark:bg-zinc-800 overflow-hidden mb-6">
        <motion.div
          className="h-full rounded-full bg-accent"
          initial={{ width: 0 }}
          animate={{ width: `${(completed / steps.length) * 100}%` }}
          transition={{ duration: 0.9, ease: EASE }}
        />
      </div>

      <motion.ul
        className="grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3"
        variants={stagger}
        initial="initial"
        animate="animate"
      >
        {steps.map((step) => (
          <motion.li key={step.id} variants={staggerChild}>
            <Link
              href={step.href}
              className="block h-full rounded-xl border-zinc-100 p-4 hover:border-zinc-200 dark:border-[var(--line)] hover:bg-zinc-50 dark:hover:bg-[var(--surface-soft)] transition-all group"
            >
              <div className="flex items-start justify-between gap-2 mb-2">
                <span
                  className={`h-5 w-5 rounded-full flex items-center justify-center text-[10px] font-mono ${
                    step.status === "completed"
                      ? "bg-accent text-white"
                      : step.status === "in_progress"
                      ? "bg-amber-100 text-amber-700"
                      : "bg-zinc-100 dark:bg-zinc-800 text-zinc-500 dark:text-zinc-400"
                  }`}
                >
                  {step.status === "completed" ? "✓" : step.progress}
                </span>
                <span className={`badge ${STATUS_COLOR[step.status]}`}>
                  {STATUS_LABEL[step.status]}
                </span>
              </div>
              <div className="text-sm font-medium leading-snug">{step.label}</div>
              <div className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">{step.description}</div>
              {step.total > 1 && (
                <div className="mt-3 h-1 rounded-full bg-zinc-100 dark:bg-zinc-800 overflow-hidden">
                  <motion.div
                    className="h-full rounded-full bg-zinc-300"
                    initial={{ width: 0 }}
                    animate={{ width: `${(step.progress / step.total) * 100}%` }}
                    transition={{ duration: 0.6, ease: EASE }}
                  />
                </div>
              )}
            </Link>
          </motion.li>
        ))}
      </motion.ul>
    </section>
  );
}
