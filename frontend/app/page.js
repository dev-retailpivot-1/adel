import Link from "next/link";
import { motion } from "framer-motion";
import { EASE } from "../components/motion";

const API_URL = process.env.API_URL || "http://backend:8000";

async function api(path) {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Error ${res.status}`);
  return res.json();
}

export default async function Home() {
  const lo = await api("/api/lo");
  const health = await api("/health");

  const skills = lo.lo.skills;

  return (
    <div className="space-y-10">
      {/* Lectura principal de instrumento */}
      <section className="border-b border-line pb-8">
        <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6">
          <div>
            <div className="label">Objetivo de aprendizaje</div>
            <h1 className="mt-2 text-4xl md:text-5xl font-semibold tracking-tightest leading-[1.02]">
              {lo.lo.title}
            </h1>
            <p className="mt-3 text-sm text-muted max-w-[62ch]">
              Decisión estratégica bajo incertidumbre: liderazgo, negociación y
              cooperación en una competencia por recursos.
            </p>
          </div>
          <div className="flex items-center gap-6">
            <Readout label="Base de datos" value={health.database === "postgres" ? "POSTGRES" : "MEMORIA"} />
            <Readout label="Entorno" value={health.env.toUpperCase()} />
          </div>
        </div>
      </section>

      {/* Estado del LO como lectura de instrumento */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <div className="lg:col-span-5 bg-surface p-6 flex flex-col justify-between">
          <div className="label">Estado del LO</div>
          <div className="mt-6">
            <div className="text-6xl font-semibold tracking-tightest tnum">—</div>
            <div className="mt-2 text-xs text-muted">
              El pasaporte del estudiante calcula el estado desde el ledger.
            </div>
          </div>
          <Link href="/student" className="btn btn-accent mt-8 self-start">
            Abrir pasaporte de evidencia
          </Link>
        </div>
        <div className="lg:col-span-7 bg-bg p-6">
          <div className="label mb-4">Skills componentes</div>
          <div className="divide-y divide-line">
            {skills.map((s) => (
              <div key={s.id} className="py-3 flex items-baseline justify-between gap-4">
                <span className="font-mono text-[11px] text-faint">{s.id}</span>
                <span className="text-[13px] text-muted text-right">{s.name}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Línea de evidencia / registro de telemetría */}
      <section>
        <div className="flex items-baseline justify-between mb-3">
          <h2 className="text-sm font-medium tracking-tight">Línea de evidencia</h2>
          <span className="label">registro de telemetría</span>
        </div>
        <div className="panel p-5">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-5">
            {[
              { k: "reconocimiento", v: "quiz" },
              { k: "aplicación guiada", v: "simulación" },
              { k: "explicación propia", v: "tutor" },
              { k: "transferencia", v: "caso isomorfo" },
            ].map((e) => (
              <div key={e.k} className="border-l border-line pl-3">
                <div className="label">{e.k}</div>
                <div className="mt-1 text-[12px] text-muted">{e.v}</div>
              </div>
            ))}
          </div>
          <div className="border-t border-line pt-4 space-y-2 font-mono text-[11px] text-faint">
            <div className="flex justify-between"><span>00:00:00</span><span>ledger append-only · evento</span></div>
            <div className="flex justify-between"><span>00:00:01</span><span>estado calculado desde evidencia</span></div>
            <div className="flex justify-between"><span>00:00:02</span><span>docente puede auditar y corregir</span></div>
          </div>
        </div>
      </section>

      {/* Superficies */}
      <section>
        <h2 className="text-sm font-medium tracking-tight mb-3">Superficies de práctica</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-px bg-line border border-line rounded-lg overflow-hidden">
          {[
            { href: "/student/quiz", t: "Quiz adaptativo", d: "Ítems con confianza declarada y detección de misconceptions." },
            { href: "/student/tutor", t: "Tutor conversacional", d: "Andamiaje decreciente, teach-back y retroalimentación." },
            { href: "/student/simulation", t: "Simulación de caso", d: "Tres actos con variables críticas y predicción de consecuencias." },
            { href: "/student/competition", t: "Competencia grupal", d: "Grupos de estudiantes compartiendo un estado de misión." },
          ].map((s) => (
            <Link
              key={s.href}
              href={s.href}
              className="group bg-surface p-5 hover:bg-raised transition-colors"
            >
              <div className="flex items-center justify-between">
                <span className="font-medium text-[13px] tracking-tight">{s.t}</span>
                <span className="text-faint group-hover:text-accent group-hover:translate-x-0.5 transition-all">→</span>
              </div>
              <p className="mt-2 text-[12px] text-muted">{s.d}</p>
            </Link>
          ))}
        </div>
      </section>

      {/* Paneles */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <Link href="/teacher" className="group bg-bg p-5 hover:bg-surface transition-colors">
          <div className="flex items-center justify-between">
            <span className="font-medium text-[13px] tracking-tight">Panel docente</span>
            <span className="text-faint group-hover:text-accent group-hover:translate-x-0.5 transition-all">→</span>
          </div>
          <p className="mt-2 text-[12px] text-muted">Cohorte, alertas, misconceptions y overrides.</p>
        </Link>
        <Link href="/teacher/competition" className="group bg-bg p-5 hover:bg-surface transition-colors">
          <div className="flex items-center justify-between">
            <span className="font-medium text-[13px] tracking-tight">Orquestación de competición</span>
            <span className="text-faint group-hover:text-accent group-hover:translate-x-0.5 transition-all">→</span>
          </div>
          <p className="mt-2 text-[12px] text-muted">Cohortes, grupos, gate de etapa y outcomes.</p>
        </Link>
      </section>
    </div>
  );
}

function Readout({ label, value }) {
  return (
    <div>
      <div className="label">{label}</div>
      <div className="mt-1 font-mono text-[12px] tnum text-ink">{value}</div>
    </div>
  );
}
