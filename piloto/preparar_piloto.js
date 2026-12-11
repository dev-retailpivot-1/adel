/**
 * Verificación de preparación del piloto (Fase 9).
 *
 * Uso: node piloto/preparar_piloto.js
 * Opcional: ADMIN_EMAIL=... ADMIN_PASSWORD=... node piloto/preparar_piloto.js
 *
 * Comprueba: stack arriba, seed del LO, auth y (si hay credenciales) login de admin.
 * No crea datos de estudiantes.
 */
const WEB = process.env.WEB_URL || "http://localhost:3000";
const BACKEND = process.env.BACKEND_URL || "http://localhost:8000";

async function api(path, { method = "GET", body, cookie } = {}) {
  const res = await fetch(`${WEB}${path}`, {
    method,
    headers: { "Content-Type": "application/json", ...(cookie ? { cookie } : {}) },
    body: body ? JSON.stringify(body) : undefined,
    redirect: "manual",
  });
  const setCookie = res.headers.get("set-cookie");
  const data = await res.json().catch(() => ({}));
  return { status: res.status, data, cookie: setCookie ? setCookie.split(";")[0] : null };
}

function check(label, ok, extra = "") {
  console.log(`${ok ? "  ok  " : "  FALLO"} · ${label}${extra ? " · " + extra : ""}`);
  if (!ok) process.exitCode = 1;
}

(async () => {
  console.log(`\n=== PREPARACIÓN DEL PILOTO · ${WEB} ===`);

  const health = await fetch(`${BACKEND}/health`).then((r) => r.json()).catch(() => ({ status: 0 }));
  check("backend health", health.status === "ok" || health.status === 200, `db=${health.database}`);

  const lo = await api("/api/lo");
  check("LO Pack cargado", lo.status === 200 && lo.data?.lo?.skills?.length === 5, lo.data?.lo?.id);

  const me = await api("/api/auth/me");
  check("auth exigida sin sesión", me.status === 401);

  const email = process.env.ADMIN_EMAIL;
  const password = process.env.ADMIN_PASSWORD;
  if (email && password) {
    const login = await api("/api/auth/login", { method: "POST", body: { email, password } });
    check("login admin", login.status === 200, email);
    if (login.cookie) {
      const users = await api("/api/admin/users", { cookie: login.cookie });
      check("panel admin", users.status === 200, `${users.data?.users?.length ?? 0} usuarios`);
    }
  } else {
    console.log("  ---- · login admin (pon ADMIN_EMAIL y ADMIN_PASSWORD para verificar)");
  }

  console.log("\nChecklist operativo (piloto/05-checklist-operativo.md):");
  console.log("  [ ] Población definida (nivel, tamaño, disciplina)");
  console.log("  [ ] Docente y experto designados");
  console.log("  [ ] Consentimientos listos (piloto/02)");
  console.log("  [ ] Estudiantes con seudónimo (piloto/03)");
  console.log("  [ ] Ensayo general superado: node piloto/ensayo_general.js");
  if (process.exitCode === 1) console.log("\nPREPARACIÓN CON FALLOS");
  else console.log("\nSTACK LISTO para el piloto.");
})().catch((e) => {
  console.error("\nFALLÓ:", e.message);
  process.exit(1);
});
