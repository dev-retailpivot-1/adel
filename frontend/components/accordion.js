"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

// Acordeón horizontal: secciones que se expanden al hover/focus.
export default function HorizontalAccordion({ items }) {
  const [active, setActive] = useState(0);

  return (
    <div className="flex gap-2 h-[420px] overflow-hidden rounded-2xl border-zinc-200 dark:border-[var(--line)] bg-white dark:bg-[var(--surface)]">
      {items.map((item, i) => {
        const isActive = active === i;
        return (
          <motion.div
            key={item.id}
            onMouseEnter={() => setActive(i)}
            onFocus={() => setActive(i)}
            tabIndex={0}
            animate={{ flexGrow: isActive ? 4 : 1 }}
            transition={{ type: "spring", stiffness: 120, damping: 22 }}
            className={`relative overflow-hidden rounded-2xl cursor-pointer outline-none ${
              isActive ? "bg-zinc-50 dark:bg-[var(--surface-soft)]" : "bg-zinc-100/60 dark:bg-zinc-900/40"
            }`}
          >
            <div className="absolute inset-0 p-6 flex-col justify-between">
              <div>
                <span className="font-mono text-xs text-zinc-400 dark:text-zinc-500">{item.id}</span>
                <h3 className="mt-2 text-lg font-semibold tracking-tight">{item.title}</h3>
              </div>
              <AnimatePresence>
                {isActive && (
                  <motion.div
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 8 }}
                    transition={{ duration: 0.35 }}
                    className="space-y-3"
                  >
                    <p className="text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
                      {item.description}
                    </p>
                    {item.image && (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        src={item.image}
                        alt={item.title}
                        className="w-full h-40 object-cover rounded-xl"
                      />
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}
