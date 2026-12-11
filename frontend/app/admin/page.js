import RequireRole from "../../components/require-role";
import UsersClient from "./users-client";

const API_URL = process.env.API_URL || "http://backend:8000";

async function api(path) {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Error ${res.status}`);
  return res.json();
}

export default async function AdminPage() {
  const lo = await api("/api/lo");

  return (
    <RequireRole roles={["admin"]}>
      <UsersClient />
      <div className="space-y-8">
      <div className="border-b border-line pb-4">
        <span className="label">Administración de contenido</span>
        <h1 className="text-2xl font-semibold tracking-tightest mt-1">LO Pack</h1>
      </div>

      <section className="border border-line rounded-lg bg-surface">
        <div className="flex items-center justify-between px-5 py-3 border-b border-line">
          <span className="text-[12px] font-medium tracking-tight">Objetivo de aprendizaje</span>
          <span className="chip">v1</span>
        </div>
        <div className="p-5">
          <div className="font-mono text-[11px] text-faint">{lo.lo.id}</div>
          <h2 className="text-lg font-semibold tracking-tight mt-1">{lo.lo.title}</h2>
          <p className="mt-2 text-[12px] text-muted max-w-[70ch]">
            Decisión estratégica bajo incertidumbre con liderazgo, negociación y cooperación.
          </p>
        </div>
        <div className="px-5 pb-5">
          <div className="label mb-3">Skills componentes</div>
          <div className="divide-y divide-line border border-line rounded-lg">
            {lo.lo.skills.map((s) => (
              <div key={s.id} className="px-4 py-2.5 grid grid-cols-12 gap-3 items-baseline">
                <span className="col-span-4 font-mono text-[10px] text-faint">{s.id}</span>
                <span className="col-span-8 text-[12px] text-muted">{s.name}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-px bg-line border border-line rounded-lg overflow-hidden">
        <section className="bg-bg p-5">
          <div className="label mb-2">Configuración versionada</div>
          <p className="text-[12px] text-muted leading-relaxed">
            Los pesos, umbrales y calendario de repasos viven en la tabla{" "}
            <span className="font-mono text-[11px]">Configuration</span> de PostgreSQL, no en el
            código. Se ajustan sin redeploy.
          </p>
        </section>
        <section className="bg-bg p-5">
          <div className="label mb-2">Revisión humana</div>
          <p className="text-[12px] text-muted leading-relaxed">
            El contenido generado por el LLM (ítems, casos de transferencia) debe pasar por revisión
            humana antes de usarse como evidencia de dominio.
          </p>
        </section>
      </div>
      </div>
    </RequireRole>
  );
}
