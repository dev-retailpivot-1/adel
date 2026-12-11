"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

// Carrusel de testimonios con retratos y citas.
export default function FeedbackCarousel({ items }) {
  const [index, setIndex] = useState(0);
  const item = items[index];

  return (
    <div className="relative overflow-hidden rounded-2xl border-zinc-200 dark:border-[var(--line)] bg-white dark:bg-[var(--surface)] p-8 md:p-12">
      <div className="absolute top-0 left-0 w-full h-1 bg-zinc-100 dark:bg-zinc-800">
        <motion.div
          className="h-full bg-accent"
          animate={{ width: `${((index + 1) / items.length) * 100}%` }}
          transition={{ duration: 0.4 }}
        />
      </div>

      <AnimatePresence mode="wait">
        <motion.div
          key={item.id}
          initial={{ opacity: 0, x: 24 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -24 }}
          transition={{ duration: 0.45, ease: [0.16, 1, 0.3, 1] }}
          className="flex-col md:flex-row gap-8 items-start"
        >
          <div className="shrink-0">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={item.avatar}
              alt={item.name}
              className="h-20 w-20 rounded-2xl object-cover grayscale contrast-125"
            />
          </div>
          <div className="flex-1">
            <p className="text-xl md:text-2xl font-medium tracking-tight leading-snug">
              “{item.quote}”
            </p>
            <div className="mt-4">
              <div className="text-sm font-semibold">{item.name}</div>
              <div className="text-xs text-zinc-500 dark:text-zinc-400">{item.role}</div>
            </div>
          </div>
        </motion.div>
      </AnimatePresence>

      <div className="mt-8 flex items-center justify-between">
        <div className="flex gap-2">
          {items.map((it, i) => (
            <button
              key={it.id}
              onClick={() => setIndex(i)}
              aria-label={`Testimonio ${i + 1}`}
              className={`h-2 rounded-full transition-all ${
                i === index ? "w-8 bg-accent" : "w-2 bg-zinc-200 dark:bg-zinc-700"
              }`}
            />
          ))}
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setIndex((index - 1 + items.length) % items.length)}
            aria-label="Anterior"
            className="h-10 w-10 rounded-full border-zinc-200 dark:border-[var(--line-strong)] flex items-center justify-center hover:bg-zinc-50 dark:hover:bg-[var(--surface-soft)] transition-colors"
          >
            ←
          </button>
          <button
            onClick={() => setIndex((index + 1) % items.length)}
            aria-label="Siguiente"
            className="h-10 w-10 rounded-full border-zinc-200 dark:border-[var(--line-strong)] flex items-center justify-center hover:bg-zinc-50 dark:hover:bg-[var(--surface-soft)] transition-colors"
          >
            →
          </button>
        </div>
      </div>
    </div>
  );
}
