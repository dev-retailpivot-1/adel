# Fase 8 · Competición grupal por paquetes de decisión

Rediseño de la competición (Fase 7.2–7.6). La simulación individual
(`/student/simulation`) no cambia: sigue con el caso de 3 actos y 11 decisiones.

## Problema que resuelve

- Antes, una ronda era **una sola pregunta**. Ahora cada ronda es un **paquete
  de 10 líneas de decisión** que el grupo reparte como inversión.
- Antes, `propose()` sobrescribía la propuesta del grupo y la vista no se
  refrescaba: un compañero no veía la propuesta del otro. Ahora las propuestas
  coexisten y la vista se actualiza sola (polling 3 s).
- Antes, el consenso era confirmación binaria. Ahora, si hay varias propuestas,
  se **vota por mayoría**; gana la más votada y el empate lo resuelve la propuesta
  más antigua (si persiste, la más prudente).

## Etapas y rondas

Tres etapas, con rondas configurables por el docente (por defecto **5 / 5 / 3**):

| Etapa | Rondas | Unidad | Enfoque |
|---|---|---|---|
| Travesía | 5 | `$M de desarrollo` | Construcción, pre-compra de insumos, lanzamiento |
| Minado | 5 | `$M de operaciones` | Extracción, repuestos, energía, logística |
| Vuelta | 3 | `$M de regreso` | Carga, navegación, combustible, tripulación |

La etapa termina al agotar sus rondas o cuando el avance medio del grupo humano
alcanza el 100 %.

## Las 10 líneas fijas

El listado no cambia; cambian **montos, unidades y efectos** por etapa.

| Línea | Categoría | Skill |
|---|---|---|
| Data | inteligencia | `skill_orbital_timing` |
| Talento | personas | `skill_leadership` |
| Propulsión | cohete | `skill_risk_cost` |
| Estructura | cohete | `skill_risk_cost` |
| Navegación | cohete | `skill_orbital_timing` |
| Comunicaciones | infraestructura | `skill_risk_cost` |
| Centro de control | infraestructura | `skill_leadership` |
| Estación de despegue | infraestructura | `skill_risk_cost` |
| Liderazgo | personas | `skill_leadership` |
| Insumos | operaciones | `skill_risk_cost` |

Cada línea tiene tres opciones (A inversión fuerte, B media, C mínima). Cada
opción cuesta presupuesto y añade capacidad a su línea; algunas también mueven
`progress`, `rocket_risk`, `team_trust` o `fuel_stock`.

**Pre-compra:** en Travesía, Insumos A fija el precio del regreso (`prebuy_insumos`)
y abarata los insumos de Vuelta.

## Votación

- Cada miembro elige una opción por línea (`choose`): propone y vota a la vez.
- La línea se decide cuando votan todos los miembros (o vencido el deadline).
- Ganadora: la opción con más votos. `majority` indica si superó el 50 %.
- Si un grupo no votó una línea al forzar el cierre, se aplica su última ganadora
  o la opción C (prudente). Los grupos IA deciden con su estrategia.

## Consecuencias (deterministas)

Al cierre de cada etapa se evalúan umbrales:

| Etapa | Evento | Condición | Efecto |
|---|---|---|---|
| Travesía | `assembly_failed` | Estructura < 30 | −25 progreso, +0.10 riesgo |
| Travesía | `crew_not_ready` | Talento < 30 | −15 confianza, −10 progreso |
| Travesía | `rocket_exploded` | riesgo ≥ 0.70 | −100 progreso (fin) |
| Minado | `comms_lost` | Comunicaciones < 30 | regreso anticipado, −20 progreso |
| Minado | `fuel_shortage` | combustible < 20 | −15 producción, −10 progreso |
| Vuelta | `lost_on_return` | Navegación < 30 o Propulsión < 30 | −50 producción, −30 progreso |

## Modelo de datos

- `competition/case.py` — caso, etapas, 10 líneas, opciones por etapa, reglas.
- `competition/runtime.py` — `LineState`, `GroupState`, `RoundState`,
  `CompetitionState`, votación, resolución, consecuencias.
- `competition/service.py` — persistencia y reconstrucción desde `state_json`.
- `db.py` — nueva tabla `RoundDecision` (una fila por ronda/grupo/línea).
- La simulación individual sigue usando `simulation/cases.py`.

## API

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/teacher/competition/start` | `stage_rounds` opcional (p. ej. `{"travesia":5,"minado":5,"vuelta":3}`) |
| GET | `/api/competition/{id}/round?group_id=` | Paquete de la ronda (10 líneas, propuestas, votos, ganadora) |
| POST | `/api/competition/{id}/choose` | `{group_id, learner_id, line_id, option_key}` |
| POST | `/api/teacher/competition/{id}/advance` | Gate de etapa (resuelve y abre la siguiente) |
| GET | `/api/learner/{id}/competition` | Competición del estudiante |

## Verificación

- 143 pruebas backend (`pytest`), incluidas votación, empate, pre-compra,
  consecuencias, reconstrucción y persistencia.
- E2E de la API: mayoría, empate, consecuencias y evidencia grupal.
- UI: 0 violaciones axe (dark/light, 1440 y 390), 0 overflow.
