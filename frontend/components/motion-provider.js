"use client";

import { MotionConfig } from "framer-motion";

// Respeta la preferencia de movimiento del usuario (WCAG 2.3.3).
export default function MotionProvider({ children }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
