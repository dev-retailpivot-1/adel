/**
 * Ensayo general del piloto (Fase 9).
 *
 * Recorre el flujo completo contra la API en marcha:
 *   cohorte -> grupos -> competición corta -> predicción -> voto con confianza
 *   -> disidencia -> puja de ventana -> acuerdo -> gate de etapa -> ranking/debrief.
 *
 * Uso:
 *   node piloto/ensayo_general.js
 *   API_URL=http://localhost:8000 LEARNERS=stu_a1,stu_a2,... STAGE_ROUNDS='{"travesia":2,"minado":2,"vuelta":2}' node piloto/ensayo_general.js
 *
 * Requisitos: el stack Docker arriba (`docker compose up -d --build`) y Node 18+.
 * Sale con código 1 si algún chequeo falla. Escribe `piloto/ensayo_general_state.json`.
 */
const fs = require("fs");
const path = require("path");

const API = process.env.API_URL || "http://localhost:8000";
const LEARNERS = (process.env.LEARNERS || "stu_a1,stu_a2,stu_b1,stu_b2,stu_c1,stu_c2")
  .split(",")
  .map((s) => s.trim())
  .filter(Boolean);
const NUM_GROUPS = Number(process.env.NUM_GROUPS || 3);
const STAGE_ROUNDS = JSON.parse(process.env.STAGE_ROUNDS || '{"travesia":2,"minado":2,"vuelta":2}');
const LINE_IDS = [
  "data", "talento", "propulsion", "estructura", "navegacion",
  "comunicaciones", "centro_control", "estacion", "liderazgo", "insumos",
];

async function api(route, options = {}) {
  const res = await fetch(`${API}${route}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(`${route} -> ${res.status}: ${JSON.stringify(data)}`);
  return data;
}

function check(label, cond) {
  console.log(`${cond ? "  ok " : "  FALLO"} · ${label}`);
  if (!cond) process.exitCode = 1;
}

async function chooseAll(group, option) {
  for (const lineId of LINE_IDS) {
    for (const member of group.members) {
      await api(`/api/competition/${group.competition_id}/choose`, {
        method: "POST",
        body: JSON.stringify({ group_id: group.group_id, learner_id: member, line_id: lineId, option_key: option }),
      });
    }
  }
}

(async () => {
  console.log(`\n=== ENSAYO GENERAL · API ${API} ===`);
  console.log(`aprendices: ${LEARNERS.join(", ")} · grupos: ${NUM_GROUPS} · rondas: ${JSON.stringify(STAGE_ROUNDS)}`);

  const health = await api("/health");
  check("health", health.database === "postgres" || health.database === "memoria");

  // 1. Cohorte y grupos
  const cohort = await api("/api/teacher/cohort", {
    method: "POST",
    body: JSON.stringify({ teacher_id: "tea_ensayo", name: "Ensayo general", lo_id: "lo_asteroid_01" }),
  });
  check("cohorte creada", cohort.cohort_id.startsWith("coh_"));

  const groupsRes = await api(`/api/teacher/cohort/${cohort.cohort_id}/groups`, {
    method: "POST",
    body: JSON.stringify({ cohort_id: cohort.cohort_id, learners: LEARNERS, num_groups: NUM_GROUPS, ai_fill: true }),
  });
  const groups = groupsRes.groups.filter((g) => !g.is_ai);
  check("grupos con estudiantes", groups.length >= 2);

  // 2. Competencia corta
  const comp = await api("/api/teacher/competition/start", {
    method: "POST",
    body: JSON.stringify({
      cohort_id: cohort.cohort_id,
      teacher_id: "tea_ensayo",
      group_ids: groupsRes.groups.map((g) => g.group_id),
      stage_rounds: STAGE_ROUNDS,
    }),
  });
  const cid = comp.competition_id;
  check("competición activa", comp.state.status === "active");

  const attach = (g) => ({ ...g, competition_id: cid });
  const humans = groups.map(attach);

  // 3. Recorrer etapas
  const stageOrder = ["travesia", "minado", "vuelta"];
  for (const stageId of stageOrder) {
    console.log(`\n-- ${stageId} --`);
    // Predicción por miembro (desbloquea la proyección)
    for (const g of humans) {
      for (const m of g.members) {
        await api(`/api/competition/${cid}/predict`, {
          method: "POST",
          body: JSON.stringify({
            group_id: g.group_id, learner_id: m, stage_id: stageId,
            arrival_round: 8, tons: 120, npv: 60,
          }),
        });
      }
    }
    // Voto con confianza y justificación (opción alternada para variedad)
    for (const g of humans) {
      for (const lineId of LINE_IDS) {
        for (const m of g.members) {
          await api(`/api/competition/${cid}/choose`, {
            method: "POST",
            body: JSON.stringify({
              group_id: g.group_id, learner_id: m, line_id: lineId,
              option_key: "ABC"[lineId.length % 3], confidence: 0.6, justification: "Ensayo.",
            }),
          });
        }
      }
      // Disidencia de un miembro en una línea
      if (g.members[1]) {
        await api(`/api/competition/${cid}/dissent`, {
          method: "POST",
          body: JSON.stringify({
            group_id: g.group_id, learner_id: g.members[1], line_id: "data", reason: "Prefiero A.",
          }),
        });
      }
    }
    // Puja de ventana antes de la Vuelta
    if (stageId === "minado" && humans[0].members[0]) {
      await api(`/api/competition/${cid}/bid`, {
        method: "POST",
        body: JSON.stringify({
          group_id: humans[0].group_id, learner_id: humans[0].members[0],
          window_id: "temprana", amount: 6,
        }),
      });
      // Acuerdo formal con el segundo grupo
      if (humans[1]) {
        const ag = await api(`/api/competition/${cid}/agreements`, {
          method: "POST",
          body: JSON.stringify({
            from_group_id: humans[0].group_id, learner_id: humans[0].members[0],
            target_group_id: humans[1].group_id, kind: "alianza",
          }),
        });
        await api(`/api/competition/${cid}/agreements/respond`, {
          method: "POST",
          body: JSON.stringify({
            group_id: humans[1].group_id, learner_id: humans[1].members[0],
            agreement_id: ag.id, accept: true,
          }),
        });
        check("acuerdo aceptado", ag.id);
      }
    }

    const rounds = Number(STAGE_ROUNDS[stageId] || 1);
    for (let i = 0; i < rounds; i++) {
      await api(`/api/teacher/competition/${cid}/advance`, {
        method: "POST",
        body: JSON.stringify({ teacher_id: "tea_ensayo" }),
      });
    }
  }

  // 4. Verificaciones finales
  console.log("\n-- comprobaciones --");
  const state = await api(`/api/competition/${cid}`);
  check("competencia finalizada", state.status === "finished");
  check("rondas resueltas", state.rounds.every((r) => r.status === "resolved"));

  const ranking = await api(`/api/competition/${cid}/ranking`);
  check("ranking con score", ranking.ranking.length > 0 && "score" in ranking.ranking[0]);

  const debrief = await api(`/api/competition/${cid}/debrief?group_id=${humans[0].group_id}`);
  check("debrief con predicciones", debrief.comparisons.length > 0);

  const badges = await api(`/api/competition/${cid}/badges`);
  check("insignias", badges.badges.length === 3);

  const windows = Object.values(state.groups).map((g) => g.window && g.window.id);
  check("ventanas asignadas", windows.every(Boolean));
  console.log(`  ventanas: ${JSON.stringify(windows)}`);

  // 5. Volcar estado
  const out = path.join(__dirname, "ensayo_general_state.json");
  fs.writeFileSync(out, JSON.stringify({ competition_id: cid, state, ranking, debrief, badges }, null, 2));
  console.log(`\nestado volcado en ${out}`);

  if (process.exitCode === 1) {
    console.error("\nENSAYO CON FALLOS");
  } else {
    console.log("\nENSAYO GENERAL OK · listo para estudiantes reales.");
  }
})().catch((e) => {
  console.error("\nENSAYO FALLÓ:", e.message);
  process.exit(1);
});
