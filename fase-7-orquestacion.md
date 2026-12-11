# Fase 7 — Orquestación docente y competición grupal

**Estado:** Diseñado (pendiente de implementar).
**Fecha:** 2026-11-14
**Depende de:** Fases 0–6 (completadas).
**Responsable:** Equipo de producto + docente del piloto.

> **Aviso:** esta fase **no está implementada**. El MVP actual cubre el ciclo individual con un LO fijo (`lo_asteroid_01`). La Fase 7 añade la competición entre grupos de estudiantes y la orquestación del docente.

---

## 1. Objetivo

Que el docente sea quien **orquesta** el aprendizaje: define el LO (de una biblioteca), matricula estudiantes, asigna grupos, genera el ecosistema (mentor IA + quiz + caso) y controla el avance de la simulación por etapas.

La simulación pasa de ser **individual y automática** a ser una **competencia grupal** donde las decisiones de cada grupo afectan al propio grupo y a los demás.

---

## 2. Decisiones de diseño (confirmadas)

| Decisión | Valor |
|---|---|
| LOs | **Biblioteca** (inicialmente `lo_asteroid_01`); autoría con LLM para después |
| Ecosistema | **Mentor IA (persona/tono) + quiz + caso**, reutilizando el LO Pack |
| Oponentes | Estudiantes reales + **relleno IA** cuando falta un grupo |
| Grupos IA | **Visibles como "Grupo IA"** |
| Decisión grupal | **Consenso con confirmación** (propuesta → confirmaciones; si no hay consenso, mayoría) |
| Sincronía | **Asíncrono con límite de tiempo** por ronda |
| Deadline | **Configurable por el docente** al iniciar la competencia |
| Formación de grupos | **Asignación aleatoria** (con opción de reordenar) |
| Evidencia | **Grupal uniforme**: todos los miembros reciben la misma evidencia |
| Gate de etapa | El docente pulsa **"Avanzar etapa"**; si un grupo no entregó, **se mantiene la decisión de la ronda anterior** |

---

## 3. Modelo de datos (ampliación)

```
Cohort ──< Group (group_id, name, members[], is_ai)
   │
   └──< Competition (competition_id, lo_id, case_id, status,
                     current_round, deadline_minutes, teacher_id)
            │
            ├──< Round (round_id, decision_id, status, deadline)
            │       └──< Submission (group_id, option_key, proposed_by,
            │                        confirmations[], rejections[], consensus)
            │
            ├── GroupState   (budget, rocket_risk, team_trust, production, transport_capacity)
            ├── SharedState  (fuel_stock, market_price, launch_window, relationships_matrix)
            └── Ecosystem    (mentor_persona, quiz_items, case_config) — generado por LO
```

Nuevas tablas SQLAlchemy: `Cohort`, `Group`, `Competition`, `Round`, `Submission`, `Ecosystem`.

---

## 4. Flujo del docente

```
1. Panel docente: crear cohorte -> elegir LO de la biblioteca.
2. Agregar estudiantes al cohorte.
3. Asignar grupos aleatoriamente (reordenar si hace falta).
4. El sistema genera el ecosistema (mentor IA + quiz + caso) para el LO.
5. Los estudiantes practican (quiz + tutor) y entran en la competencia.
6. La simulación se ejecuta por rondas (11 decisiones, 3 actos).
7. Al cierre de cada ronda, el docente pulsa "Avanzar etapa":
   - Si todos los grupos entregaron -> se aplican las decisiones y avanza.
   - Si algún grupo no entregó -> se mantiene su decisión anterior (carry_over) y avanza.
8. Al completar las 11 rondas, se calcula el outcome por grupo.
```

---

## 5. Flujo de una ronda

1. Se abre la ronda con el `deadline_minutes` configurado por el docente.
2. En cada grupo:
   - Un miembro **propone** una opción.
   - Los demás **confirman** o **rechazan**.
   - Si hay consenso (o mayoría), la propuesta se envía.
   - Si hay rechazo mayoritario, cae y se puede proponer otra (máx. 2 intentos).
3. La ronda se cierra cuando todos los grupos confirmaron o expira el plazo.
4. El motor aplica los efectos combinados:
   - Sobre `SharedState` (combustible, precios, relaciones).
   - Sobre cada `GroupState` (presupuesto, riesgo, confianza, producción).
5. Se registra la evidencia (uniforme por grupo) y se habilita el botón "Avanzar etapa".

---

## 6. Consenso con confirmación

- `proposed_by`: miembro que propone.
- `confirmations[]` / `rejections[]`: los demás miembros.
- **Consenso** = todos confirman. **Mayoría** = >50 % confirman. **Rechazo** = >50 % rechazan → nueva propuesta.
- Queda registrado en el ledger para auditoría (quién propuso, quiénes confirmaron).

---

## 7. Agentes IA (relleno)

- Grupos sin estudiantes o con todos inactivos → agente IA.
- **Visibles como "Grupo IA"** en la interfaz.
- Estrategias auditables: *cautelosa*, *agresiva*, *oportunista* (reacciona al mercado).
- Deciden automáticamente cuando el grupo no envía antes del deadline.

---

## 8. Ecosistema por LO (generación)

Al crear la competencia, el sistema instancia el ecosistema para el LO elegido:

| Componente | Fuente | Generación |
|---|---|---|
| **Mentor IA** | `SYSTEM_PROMPT_TUTOR` + LO Pack | Persona y tono derivados del LO (reutiliza el prompt base). |
| **Quiz** | `quiz/items.py` | Los 12 ítems del LO Pack, etiquetados por skill. |
| **Caso** | `simulation/cases.py` | Simulación de 3 actos con variables y reglas. |

**Regla:** el ecosistema se instancia **por competencia**, no por contenedor. Hoy el LO Pack es estático; la Fase 7 lo convierte en una plantilla instanciable.

---

## 9. Gate de etapa (detalle)

- Botón **"Avanzar etapa"** en el panel docente.
- Condición normal: todos los grupos tienen `Submission` confirmada.
- Si falta algún grupo:
  - Se toma la **decisión de la ronda anterior** para ese grupo (`carry_over`).
  - La etapa avanza igualmente.
- El docente siempre puede forzar el avance (no hay bloqueo duro).
- Cada avance queda registrado en el ledger (`stage_advanced`, `carry_over`).

---

## 10. Evidencia

- Cada decisión grupal genera evidencia de la skill correspondiente para **todos los miembros** del grupo, con el mismo peso (**grupal uniforme**).
- El ledger registra además `group_id`, `proposed_by`, `consensus` y el outcome de la ronda.
- El pasaporte individual no cambia.

---

## 11. Impacto

**Backend**
- Modelos: `Cohort`, `Group`, `Competition`, `Round`, `Submission`, `Ecosystem` en `app/db.py`.
- Runtime: `CompetitionRuntime` (rondas, consenso, agentes IA, deadlines, gate de etapa).
- Endpoints: cohorte, grupos, competencia, propuestas/confirmaciones, avanzar etapa, estado.
- Ledger: `group_decision_made`, `consensus_reached`, `stage_advanced`, `competition_round_resolved`.

**Frontend**
- Vista de competencia: estado del grupo, propuesta actual, confirmaciones, otros grupos, outcome.
- Panel docente: crear cohorte, asignar grupos, fijar deadline, generar ecosistema, gate de etapa.
- El pasaporte individual se mantiene.

**Documentación**
- Actualizar `fase-1-lo-pack.md` (ecosistema instanciable) y `fase-1-modelo-evidencia.md` (evidencia grupal).
- Actualizar `AGENTS.md` con los nuevos endpoints y el modelo de competición.

---

## 12. Fases de implementación

| Fase | Contenido | Depende de |
|---|---|---|
| **7.1** | Modelo de datos (`Cohort`, `Group`, `Competition`, `Round`, `Submission`, `Ecosystem`) + seed de biblioteca de LOs | — |
| **7.2** | `CompetitionRuntime`: rondas, consenso, agentes IA, resolución por deadline, carry_over | 7.1 |
| **7.3** | Endpoints: cohorte, grupos, competencia, propuestas/confirmaciones, avanzar etapa | 7.2 |
| **7.4** | Frontend estudiante: vista de competencia (propuesta, confirmaciones, otros grupos, outcome) | 7.3 |
| **7.5** | Panel docente: crear cohorte, asignar grupos, generar ecosistema, gate de etapa | 7.3 |
| **7.6** | Pruebas y documentación | 7.4, 7.5 |
| **7.6b** | Persistencia de rondas y submissions en PostgreSQL | 7.3 |

**Estado:** 7.1–7.6 **completadas** (modelos + seed + `CompetitionRuntime` + endpoints + panel docente + vista del estudiante + persistencia y **reconstrucción del estado** en `competition.state_json`, 137 pruebas, demos `demo_fase7.py` y E2E Playwright). **Fase 7 cerrada.**

**Orden recomendado:** 7.1 → 7.2 → 7.3 → 7.5 → 7.4 → 7.6 (el gate docente es más simple que la vista del estudiante).

---

## 13. Riesgos y trade-offs

- **Gate docente + rondas asíncronas** es lo más complejo: el `carry_over` evita bloqueos, pero hay que decidir cuándo se aplica.
- **Ecosistema instanciable**: el LO Pack pasa de estático a plantilla; afecta al seed y a los endpoints.
- **Evidencia grupal uniforme**: el dominio individual puede depender de las decisiones de otros. Documentarlo con claridad.
- **La simulación individual actual** se conserva como modo de práctica (fallback).
- **Esfuerzo:** es la parte más grande del proyecto; 7.1–7.3 son el núcleo.

---

## 14. Pendiente de decidir

- [ ] Semilla de asignación aleatoria de grupos (y registro de quién reordenó).
- [x] Estrategias de los agentes IA (cautelosa / agresiva / oportunista) y sus reglas.
- [x] Formato del `Ecosystem` (mentor persona, tono, quiz, caso) por LO.
- [x] ¿Conservar la simulación individual como modo de práctica? (Recomendado: sí.)
- [x] Actualizar `fase-1-lo-pack.md` y `fase-1-modelo-evidencia.md` antes de implementar 7.1.
- [x] Reconstrucción del estado de competición tras reinicio (`competition.state_json` + `load_competition`).

---

*Documento de planificación de la Fase 7. No implementado todavía.*
