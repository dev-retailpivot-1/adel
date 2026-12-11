"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "../../components/auth-provider";
import RequireRole from "../../components/require-role";

const StudentCtx = createContext(null);

export function useStudent() {
  return useContext(StudentCtx);
}

const tabs = [
  { href: "/student", label: "Pasaporte" },
  { href: "/student/quiz", label: "Quiz" },
  { href: "/student/tutor", label: "Tutor" },
  { href: "/student/simulation", label: "Simulación" },
  { href: "/student/transfer", label: "Transferencia" },
  { href: "/student/competition", label: "Competencia" },
];

export default function StudentLayout({ children }) {
  const { user } = useAuth();
  const [studentId, setStudentId] = useState("");
  const pathname = usePathname();

  useEffect(() => {
    setStudentId(user?.id || "");
  }, [user]);

  const reload = useCallback(() => {}, []);

  return (
    <RequireRole roles={["student", "admin", "teacher"]}>
      <StudentCtx.Provider value={{ studentId, setStudentId, reload }}>
        <div className="space-y-6">
          <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4 border-b border-line pb-5">
            <div>
              <div className="label">Estudiante</div>
              <h1 className="text-2xl font-semibold tracking-tightest mt-1">
                {user?.display_name || studentId || "—"}
              </h1>
              <div className="font-mono text-[11px] text-faint mt-1">{studentId}</div>
            </div>
          </div>

          <nav className="flex gap-0 overflow-x-auto border-b border-line">
            {tabs.map((t) => {
              const active = pathname === t.href;
              return (
                <Link
                  key={t.href}
                  href={t.href}
                  className={`px-3 py-2 text-[12px] font-medium whitespace-nowrap border-b -mb-px transition-colors ${
                    active
                      ? "border-accent text-ink"
                      : "border-transparent text-muted hover:text-ink"
                  }`}
                >
                  {t.label}
                </Link>
              );
            })}
          </nav>

          {children}
        </div>
      </StudentCtx.Provider>
    </RequireRole>
  );
}
