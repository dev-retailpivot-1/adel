"use client";

import { motion, useMotionValue, useSpring } from "framer-motion";

// Variantes reutilizables con física de resorte premium.
export const EASE = [0.16, 1, 0.3, 1];

export const fadeUp = {
  initial: { opacity: 0, y: 16 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.55, ease: EASE },
};

export const stagger = {
  initial: {},
  animate: { transition: { staggerChildren: 0.07, delayChildren: 0.05 } },
};

export const staggerChild = {
  initial: { opacity: 0, y: 18 },
  animate: { opacity: 1, y: 0, transition: { duration: 0.55, ease: EASE } },
};

export const scaleIn = {
  initial: { opacity: 0, scale: 0.96 },
  animate: { opacity: 1, scale: 1, transition: { duration: 0.4, ease: EASE } },
};

export const spring = { type: "spring", stiffness: 100, damping: 20 };

// Contenedor con reveal escalonado.
export function Stagger({ children, className }) {
  return (
    <motion.div
      className={className}
      variants={stagger}
      initial="initial"
      animate="animate"
    >
      {children}
    </motion.div>
  );
}

export function StaggerItem({ children, className }) {
  return (
    <motion.div className={className} variants={staggerChild}>
      {children}
    </motion.div>
  );
}

// Botón con física de resorte y feedback táctil.
export function MotionButton({ children, className, ...props }) {
  return (
    <motion.button
      className={className}
      whileHover={{ y: -1 }}
      whileTap={{ scale: 0.97 }}
      transition={spring}
      {...props}
    >
      {children}
    </motion.button>
  );
}

// Tarjeta con elevación al hover y entrada animada.
export function MotionCard({ children, className, delay = 0 }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.55, delay, ease: EASE }}
      whileHover={{ y: -2 }}
    >
      {children}
    </motion.div>
  );
}

// Barra de progreso animada.
export function ProgressBar({ value }) {
  return (
    <div className="h-1.5 rounded-full bg-zinc-100 dark:bg-zinc-800 overflow-hidden">
      <motion.div
        className="h-full rounded-full bg-accent"
        initial={{ width: 0 }}
        animate={{ width: `${Math.round(value * 100)}%` }}
        transition={{ duration: 0.9, ease: EASE }}
      />
    </div>
  );
}

// Botón magnético: se atrae ligeramente hacia el cursor.
export function MagneticButton({ children, className, href, ...props }) {
  const x = useMotionValue(0);
  const y = useMotionValue(0);
  const sx = useSpring(x, { stiffness: 200, damping: 15 });
  const sy = useSpring(y, { stiffness: 200, damping: 15 });

  function handleMouse(e) {
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = e.clientX - (rect.left + rect.width / 2);
    const relY = e.clientY - (rect.top + rect.height / 2);
    x.set(relX * 0.18);
    y.set(relY * 0.18);
  }

  function reset() {
    x.set(0);
    y.set(0);
  }

  const Tag = href ? motion.a : motion.button;

  return (
    <Tag
      className={className}
      href={href}
      style={{ x: sx, y: sy }}
      onMouseMove={handleMouse}
      onMouseLeave={reset}
      whileTap={{ scale: 0.97 }}
      transition={spring}
      {...props}
    >
      {children}
    </Tag>
  );
}

// Indicador de estado con pulso continuo.
export function PulseDot({ className }) {
  return (
    <motion.span
      className={className}
      animate={{ opacity: [1, 0.4, 1] }}
      transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
    />
  );
}
