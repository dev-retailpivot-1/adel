# Guía de la partida — cómo funciona la competición, ronda a ronda

Documento de referencia para docentes y estudiantes. Describe **quién hace qué**
(docente, estudiante, administrador, grupos IA), **las variables**, el **mercado**,
el **equipo**, las **interacciones entre grupos** y **cómo cambia la historia en
cada ronda**, con las preguntas, alternativas y cantidades vigentes.

Fuente de verdad: `backend/app/competition/case.py`, `runtime.py`, `agents.py`,
`experience.py`. Si esta guía y el código discrepan, manda el código. Los números
de aquí son los que ejecuta el motor hoy (incluida la calibración de la Fase f).

> Cambios frente a la versión anterior: listado de líneas por etapa, objetivo/
> evento/debrief por ronda, alternativas B/C con trade-offs no monetarios, semáforo
> de salud, explosión recuperable, score rebalanceado, interacción temprana
> (mercado T3, intercambio M2, estimaciones M4, retención visible V2), reflexión
> final y banderas de activación. Ver `fase-11-rediseno.md`.

---

## 1. Actores

| Actor | Qué hace | Dónde |
|---|---|---|
| **Administrador** | Crea docentes y estudiantes (con correo), les envía la clave, asigna cursos, ve el outbox de correos. | `/admin` |
| **Docente** | Crea el cohorte, asigna grupos, elige la **experiencia** (la del asteroide o una generada), fija las rondas por etapa, pulsa **Avanzar** (gate) y ve el ranking, las consecuencias, las capacidades y las reflexiones. | `/teacher`, `/teacher/competition` |
| **Estudiante** | Ve el objetivo de aprendizaje de la ronda, predice antes de ver la proyección, vota las líneas con confianza y justificación, registra disidencias, puja ventanas, compra insumos (T3), propone/acuerda, retiene (V2), responde la reflexión final y ve su pasaporte. | `/student`, `/student/competition` |
| **Grupos IA** | Relleno visible cuando faltan grupos. Deciden con estrategias auditables (cautelosa / agresiva / oportunista), pujan, compran insumos, responden intercambios y se suman a cárteles. | automático |

**Cuentas de prueba locales:** `admin@example.com`, `teacher@example.com`,
`student@example.com` (credenciales en `backend/.env`).

---

## 2. Estructura de la partida

- **3 etapas**: **Travesía**, **Minado**, **Vuelta**. El docente fija cuántas rondas
  tiene cada una (por defecto **5 / 5 / 3 = 13**).
- Cada **ronda** es un paquete de líneas de decisión. El listado **depende de la etapa**
  (bandera `stage_specific_lines`):
  - **Travesía**: las 10 líneas base.
  - **Minado**: las 10 base + **Energía** y **Logística** (12).
  - **Vuelta**: solo **5 visibles** (Data, Navegación, Propulsión, Insumos,
    Liderazgo); las demás quedan **ocultas y en piloto automático** con la última
    opción elegida.
- La etapa termina al agotar sus rondas o cuando el **avance medio** del grupo humano
  llega a 100 %. El docente siempre puede pulsar **Avanzar** (forzar).
- Si un grupo no votó una línea al avanzar, se aplica su **última opción**
  (carry-over); si nunca votó, se aplica **C**. El grupo IA decide solo.

### Etapas y “unidad”

| Etapa | Rondas | Unidad | Coste × | Capacidad × | Enfoque |
|---|---|---|---|---|---|
| **Travesía** | 5 | `$M de desarrollo` | 1.0 | 1.0 | Construcción, pre-compra de insumos y lanzamiento. |
| **Minado** | 5 | `$M de operaciones` | 1.3 | 1.1 | Extracción: repuestos, energía y logística. |
| **Vuelta** | 3 | `$M de regreso` | 0.8 | 0.9 | Regreso con la carga; cada arribo vende. |

Además, todos los costes base llevan un **factor de escala `COST_SCALE = 0.13`**
(calibración Fase f): los importes mostrados ya lo incluyen.

---

## 3. Configuración por ronda: objetivo, evento y debrief

Cada ronda muestra al estudiante su **objetivo de aprendizaje**, el **evento** y la
**pregunta de debrief** (`ROUND_CONFIG` en `case.py`, editable por el docente).

| Ronda | Objetivo de aprendizaje | Evento | Pregunta de debrief |
|---|---|---|---|
| **T1** | Decidir con información asimétrica: cada rol ve datos distintos y nadie lo ve todo. | Briefing con información incompleta y distinta según el rol. | ¿Qué dato te faltó para decidir mejor y cómo intentaste conseguirlo? |
| **T2** | Distinguir señal de ruido antes de reaccionar. | Se reporta una señal débil que podría ser solo ruido. | ¿Cómo distinguiste señal de ruido? ¿Qué coste tuvo actuar (o no)? |
| **T3** | Decisión intertemporal: pre-comprar ahora con oferta limitada o esperar. | Mercado de insumos con oferta limitada entre grupos. | ¿Por qué compraste ahora o esperaste? ¿Qué información habría cambiado tu decisión? |
| **T4** | Reconocer los errores propios a tiempo. | Inspección sorpresa: se revela el riesgo real de cada grupo. | ¿Detectaste tus errores antes de la inspección? ¿Qué señal usaste? |
| **T5** | Explicar la cadena completa de la etapa (decisión → consecuencia). | Lanzamiento: narrativa causal de lo ocurrido en Travesía. | ¿Cuál fue la cadena causa-efecto de tu resultado en Travesía? |
| **M1** | Entender cómo el contexto cambia el coste/beneficio (aquí todo cuesta un 30 % más). | Operación con costes un 30 % superiores y capacidad +10 %. | ¿En qué cambió tu regla de “cuánto gastar” respecto a Travesía? |
| **M2** | Reciprocidad y confianza: cooperar o competir con un rival. | Un rival ofrece intercambiar información o repuestos. | ¿Cooperaste o compartiste? ¿Qué esperabas a cambio y qué obtuviste? |
| **M3** | Resiliencia y priorización cuando algo degrada pero no destruye. | Falla parcial de comunicaciones o combustible. | ¿Qué priorizaste cuando la operación se degradó? ¿Qué sacrificaste? |
| **M4** | Estrategia competitiva con información parcial. | Se publican estimaciones de producción de los rivales (pueden ser inexactas). | ¿Te fiaste de las estimaciones rivales o de tus propios datos? ¿Por qué? |
| **M5** | Valorar un recurso escaso: precio proyectado y preparación de la subasta. | Se abre la preparación de la subasta con precio proyectado. | ¿Cómo valoraste tu posición para la subasta? |
| **V1** | Leer el mercado en vivo: subasta de ventanas con resultado revelado. | Subasta de ventanas de regreso; resultado en vivo. | ¿Tu puja reflejó el valor real de la ventana? |
| **V2** | Dilema del cártel: incentivos individuales vs. beneficio colectivo. | Dilema de retención con cártel; la retención es visible para todos. | ¿Retuviste o vendiste? ¿Qué esperabas que hicieran los demás? |
| **V3** | Cierre: entender el score por criterio, no solo el NPV. | Cierre con desglose del score por criterio. | ¿Qué criterio fue tu punto débil y cómo lo atenderías? |

---

## 4. Líneas de decisión y alternativas

### 4.1 Listado por etapa

| Línea | Categoría | Skill | Presente en |
|---|---|---|---|
| **Data** | inteligencia | orbital_timing | Travesía · Minado · Vuelta |
| **Talento** | personas | leadership | Travesía · Minado |
| **Propulsión** | cohete | risk_cost | Travesía · Minado · Vuelta |
| **Estructura** | cohete | risk_cost | Travesía · Minado |
| **Navegación** | cohete | orbital_timing | Travesía · Minado · Vuelta |
| **Comunicaciones** | infraestructura | risk_cost | Travesía · Minado |
| **Centro de control** | infraestructura | leadership | Travesía · Minado |
| **Estación de despegue** | infraestructura | risk_cost | Travesía · Minado |
| **Liderazgo** | personas | leadership | Travesía · Minado · Vuelta |
| **Insumos** | operaciones | risk_cost | Travesía · Minado · Vuelta |
| **Energía** *(nueva)* | operaciones | risk_cost | solo Minado |
| **Logística** *(nueva)* | operaciones | negotiation_cooperation | solo Minado |

Las cinco líneas visibles de la Vuelta son Data, Navegación, Propulsión, Insumos y
Liderazgo. El resto queda en piloto automático (no se muestran ni se votan).

### 4.2 Costes reales por etapa (A / B / C), en $M

Ya incluyen `COST_SCALE = 0.13`, el factor de etapa y los redondeos del motor.

| Línea | Travesía | Minado | Vuelta |
|---|---|---|---|
| Data | 1.2 / 0.5 / 0 | 1.5 / 0.7 / 0 | 0.9 / 0.4 / 0 |
| Talento | 1.2 / 0.5 / 0 | 1.5 / 0.7 / 0 | 0.9 / 0.4 / 0 |
| Propulsión | 1.6 / 0.8 / 0 | 2.0 / 1.0 / 0 | 1.2 / 0.6 / 0 |
| Estructura | 1.4 / 0.7 / 0 | 1.9 / 0.8 / 0 | 1.1 / 0.5 / 0 |
| Navegación | 1.0 / 0.5 / 0 | 1.4 / 0.7 / 0 | 0.8 / 0.4 / 0 |
| Comunicaciones | 1.0 / 0.5 / 0 | 1.4 / 0.7 / 0 | 0.8 / 0.4 / 0 |
| Centro de control | 1.0 / 0.5 / 0 | 1.4 / 0.7 / 0 | 0.8 / 0.4 / 0 |
| Estación | 1.3 / 0.7 / 0 | 1.7 / 0.8 / 0 | 1.0 / 0.5 / 0 |
| Liderazgo | 0.9 / 0.4 / 0 | 1.2 / 0.5 / 0 | 0.7 / 0.3 / 0 |
| Insumos | 1.3 / 0.7 / 0 | 1.7 / 0.8 / 0 | 1.0 / 0.5 / 0 |
| Energía | — | 2.0 / 1.0 / 0 | 1.2 / 0.6 / 0 |
| Logística | — | 1.7 / 0.8 / 0 | 1.0 / 0.5 / 0 |

La **capacidad** sigue los factores de etapa (×1.0 / ×1.1 / ×0.9). Ejemplos base:
Data A +22 / +24.2 / +19.8; Energía A +26 / +28.6; Logística A +22 / +24.2.

### 4.3 Efectos base de cada alternativa

| Línea | A (fuerte) | B (media) | C (mínima) |
|---|---|---|---|
| Data | +progreso 2 | — | — |
| Talento | confianza +5 | confianza +2 | — |
| Propulsión | progreso +4, riesgo −0.03 | progreso +2 | riesgo +0.02 |
| Estructura | riesgo −0.04 | riesgo −0.02 | riesgo +0.03 |
| Navegación | progreso +3 | progreso +1 | — |
| Comunicaciones | — | — | — |
| Centro de control | riesgo −0.02 | — | — |
| Estación | progreso +2 | — | — |
| Liderazgo | confianza +8 | confianza +3 | confianza −3 |
| Insumos | combustible +8 | combustible +4 | — |
| Energía | combustible +12 | combustible +5 | combustible −5 |
| Logística | capacidad de carga +10 t | +5 t | −5 t |

### 4.4 Trade-offs no monetarios (alternativas B/C rediseñadas)

Cada línea tiene al menos una alternativa con un coste que no es solo dinero
(bandera `alternative_tradeoffs`). Efectos sobre el grupo:

| Línea | Alternativa | Efecto no monetario |
|---|---|---|
| Data | C | `projection_noise +0.25`: la proyección muestra rangos mucho más anchos. |
| Navegación | C | `return_slippage +2`: el arribo se puede atrasar dos rondas (peor precio). |
| Liderazgo | B | `consensus_bonus +1`: evita el coste de cohesión de un empate conflictivo. |
| Propulsión | B | `rocket_risk +0.03`: claramente más arriesgada. |
| Propulsión | C | `rocket_risk +0.05`, `fuel_stock −5`. |
| Estructura | B | `capacity_bonus −6 t`. |
| Estructura | C | `rocket_risk +0.06`, `capacity_bonus −10 t`. |
| Comunicaciones | C | `relationships −8`. |
| Centro de control | C | `rocket_risk +0.03`. |
| Estación | C | `progress −3`. |
| Insumos | C | `fuel_stock −5`. |
| Talento | C | `team_trust −4`. |
| Energía | C | `fuel_stock −8`, `production −4 t`. |
| Logística | C | `capacity_bonus −10 t`. |

> Revisión de peso: los efectos de `relationships` y `team_trust` aún no alimentan
> ninguna mecánica (son informativos); `projection_noise` solo amplía los rangos
> mostrados. Para que esos trade-offs tengan consecuencia real habría que cablearlos
> a alguna mecánica (acuerdos, voto o calibración). Pendiente de validación docente.

### 4.5 Especiales por etapa

- **Travesía · Insumos A**: “Pre-comprar insumos del regreso”. Fija el flag
  `prebuy_insumos`: los insumos de la **Vuelta** salen **20 % más baratos**.
- **T3 · Mercado de insumos**: quien compra un lote en la ronda 3 de Travesía fija
  `prebuy_insumos_strong` y obtiene **−15 %** en insumos de Vuelta (mejora el 20 %).
- **Minado · Insumos A**: “Repuestos y energía para extracción continua”.
- **Vuelta · Insumos A**: “Carga y consumibles de regreso”.

---

## 5. Variables

### Por grupo
| Variable | Significado | Inicio |
|---|---|---|
| `budget` | cash disponible ($M) | 100 |
| `debt` | descubierto ($M) | 0 |
| `revenue` | ingresos por ventas ($M) | 0 |
| `sold` / `material_returned` | toneladas vendidas / traídas | 0 |
| `production` | toneladas extraídas | 0 |
| `rockets` | cohetes necesarios | 0 |
| `progress` | avance de la etapa (0-100) | 0 |
| `fuel_stock` | combustible propio | 100 |
| `team_trust` | confianza del equipo | 70 |
| `rocket_risk` | riesgo de explosión (0-1) | 0.35 |
| `reputation` | reputación (0-100); afecta al precio | 50 |
| `deaths` / `death_cost` | bajas / costo acumulado ($2M c/u) | 0 |
| `npv` | rentabilidad descontada ($M) | 0 |
| 12 capacidades (`data`, `talento`, …, `energia`, `logistica`) | 0-100 | 20 |
| `projection_noise` | ensancha los rangos mostrados | 0 |
| `return_slippage` | rondas de atraso del arribo | 0 |
| `consensus_bonus` | evita el coste de un empate conflictivo | 0 |
| `capacity_bonus` | toneladas extra de carga | 0 |
| `supply_lot` | lote del mercado T3 asignado | — |

### Compartidas (mercado)
| Variable | Significado | Inicio |
|---|---|---|
| `tons_sold` | toneladas vendidas por toda la flota | 0 |
| `mission_day` | días de misión | 0 |
| `launch_window` | días hasta la ventana óptima | 21 |

---

## 6. Salud y consecuencias

### 6.1 Semáforo por capacidad
- **Verde**: capability ≥ **55**.
- **Amarillo**: **40–54**.
- **Rojo**: **< 40**.

La probabilidad de cada evento deja de ser binaria: en amarillo crece **gradualmente**
hasta un máximo del **25 %** al acercarse al rojo; en rojo sube desde ese 25 %
hasta un **75 %** al aproximarse a 0. El riesgo del cohete usa amarillo
**0.30–0.45** y rojo **≥ 0.45**. Las **señales débiles** solo aparecen cuando hay
amarillo o rojo que las sostenga (nunca en verde).

**T2 · falso positivo**: en la ronda 2 de Travesía puede aparecer (de forma
determinista por semilla, probabilidad 0,75) una señal débil **sin causa real**.
Durante la ronda es indistinguible; el debrief causal la marca como `ruido` o
`señal`. No cambian las señales del resto de rondas.

### 6.2 Reglas de consecuencia
| Etapa | Evento | Depende de | Efectos |
|---|---|---|---|
| Travesía | `assembly_failed` | Estructura | progreso −25, riesgo +0.10 |
| Travesía | `crew_not_ready` | Talento | confianza −15, progreso −10 |
| Travesía | `rocket_exploded` | `rocket_risk` | daño grave recuperable (ver 6.3) |
| Minado | `comms_lost` | Comunicaciones | regreso anticipado, progreso −20, relaciones −10 |
| Minado | `fuel_shortage` | `fuel_stock < 30` | producción −15, progreso −10 |
| Vuelta | `lost_on_return` | `min(Navegación, Propulsión)` | producción −50 %, progreso −30, tripulación |

### 6.3 Explosión recuperable (bandera `recoverable_damage`)
La explosión **ya no termina la misión**:
- pierde el **50 %** de la producción acumulada;
- **−15** de reputación;
- cuesta **8 $M** de reparación;
- obliga a **1 ronda** en piloto automático/investigación;
- **1 baja** configurable (`GRAVE_DAMAGE_DEATHS`), con su coste de 2 $M separado;
- **no** se pierde la licencia salvo que las bajas alcancen la tripulación.

Con la bandera desactivada se restaura el comportamiento antiguo (fin de misión y 4
bajas), útil para partidas legacy.

### 6.4 Muerte de tripulantes
- **−20 reputación**, **2 $M** por fallecido, **1 ronda** de investigación.
- Si muere toda la tripulación, se pierde la licencia (penalización de precio).

---

## 7. El mercado y la interacción entre grupos

### 7.1 Precio del material
```
precio(ronda) = max(piso 0.20, 2.20 · 0.95^ronda − 0.01 · tons_sold)
```
Baja con el tiempo y con el volumen colocado. Efectos adicionales:
reputación (`×(0.8 + 0.4·rep/100)`, ×0.8 sin licencia), alianza (+3 %),
cártel (+3 %), remontada (+5 %) y multiplicador de la **ventana** elegida.

### 7.2 Subasta de ventanas (Vuelta)
| Ventana | Desfase | Precio × | Coste |
|---|---|---|---|
| Temprana | llega 1 ronda antes | 1.10 | 8 $M |
| Media | sin desfase | 1.00 | 3 $M |
| Tardía | llega 1 ronda después | 0.92 | 0 $M |

Se resuelve al entrar a la Vuelta. La ventana y el **deslizamiento** de Navegación
cambian el **precio** del arribo; el motor coloca la carga como muy tarde en la
última ronda de Vuelta para que una mala ventana no signifique perder la venta.
Los empates de puja y el orden de venta se resuelven con la semilla de la partida.

### 7.3 T3 · Mercado de insumos (Travesía, ronda 3)
Tres lotes limitados: **40 u por 5 $M**, **30 u por 4 $M**, **20 u por 3 $M**.
Se asignan por puja y orden determinista; comprar fija **−15 %** en insumos de la
Vuelta. Los grupos IA pujan según su estrategia.

### 7.4 M2 · Intercambio entre rivales (Minado, ronda 2)
Se generan ofertas automáticas de **repuestos** (`fuel +6`, `relaciones +3`) o de
**información** (`relaciones +5`; mejora la precisión de las estimaciones M4).
Se proponen y aceptan con los endpoints de acuerdos; los IA responden de forma
auditable. Traicionar una alianza cuesta 10 de reputación.

### 7.5 M4 · Estimaciones de producción rival (Minado, ronda 4)
Cada rival ve una estimación `producción real × (1 ± 30 %)` (semilla fija), marcada
como inexacta; si hay acuerdo de información, la estimación es exacta.

### 7.6 V2 · Retención y cártel (Vuelta)
Un grupo puede retener la venta una ronda. La retención es **visible para todos**.
Si ≥2 grupos retienen a la vez se forma cártel y el precio se sostiene (+3 %). Los IA
solo se suman a cárteles ya iniciados.

### 7.7 Remontada
El último del marcador al entrar en Vuelta recibe un **bono de precio del 5 %**.

---

## 8. El equipo (tripulación y roles)

Tripulación: **A. Ibarra** (piloto), **L. Ferrer** (minera), **D. Soto** (ingeniero
de vuelo), **M. Roca** (geóloga). Las bajas los nombran.

| Rol | Líneas experto | Ve (privado) |
|---|---|---|
| **Finanzas** | Data, Insumos | cash, deuda, costos reales y proyección |
| **Ingeniería** | Propulsión, Estructura, Navegación, **Energía** | riesgo real, calidad y capacidad de carga |
| **Operaciones** | Talento, Centro de control, Estación, **Logística** | extracción, combustible y transporte |
| **Seguridad y Ética** | Liderazgo | probabilidad de muerte, tripulación, licencia |
| **Comunicaciones** | Comunicaciones | pistas de rivales, mercado y negociación |

---

## 9. Mecánicas de cada ronda

1. **Objetivo visible**: el estudiante ve el objetivo, el evento y la pregunta de
   debrief de la ronda.
2. **Predecir antes de ver**: cada miembro registra llegada, toneladas y NPV. La
   **proyección** se abre cuando **todos** han predicho.
3. **Líneas calientes**: 4 por ronda, rotando sobre el listado visible de la etapa.
   El resto queda en piloto automático con la última opción.
4. **Votación**: mayoría simple; en empate decide el **rol experto** de la línea y,
   si no aplica, la propuesta más antigua. Un empate conflictivo cuesta **−2**
   de confianza salvo que el grupo tenga `consensus_bonus ≥ 1`.
5. **Disidencia**: la minoría registra su razón; el debrief muestra quién acertó.
6. **Interacciones**: mercado T3, intercambios M2, estimaciones M4, retención V2 y
   subasta de ventanas.
7. **Gate del docente**: al pulsar **Avanzar** se resuelven las líneas, se cobran
   costes, se aplican intereses y se abre la siguiente ronda/etapa.

---

## 10. Dinero y puntuación

- **Descubierto**: si el gasto supera el cash, la deuda crece; **interés del 5 % por
  etapa**. La **primera llegada paga la deuda**.
- **NPV** = flujos descontados al **5 % por etapa** (ingresos − costes − intereses − bajas).
- **Marcador multicriterio** (bandera `score_rebalance`):
  `score = 0.40·NPV(norm) + 0.20·seguridad + 0.15·reputación + 0.25·calibración`.
  Sin la bandera: 0.50 / 0.20 / 0.15 / 0.15 (legado).
- **Insignias**: mejor calibrado, mejor disidencia, decisión más valiente.

---

## 11. Debrief causal, narrativa y reflexión final

- **Debrief causal**: al cerrar cada ronda, por grupo, se muestra la cadena
  **decisión → capacidades → riesgos → resultado** con datos reales del motor, más
  la pregunta de debrief de la ronda.
- **Narrativa**: plantilla determinista que solo usa cifras y eventos reales; si se
  activa el LLM, su salida se valida y, si inventa cifras, degrada a la plantilla.
- **Reflexión final**: al cerrar la Vuelta, cada estudiante responde **tres
  decisiones que cambiaría y por qué**. Se guarda en el estado, se enlaza a sus
  insignias y se muestra en el pasaporte y en el panel docente.

---

## 12. Banderas y configuración

Todas las mejoras se activan/desactivan desde `case.py` (`FEATURES`) o por
experiencia generada (`case_data["features"]`):

| Bandera | Por defecto | Efecto |
|---|---|---|
| `round_learning_goals` | sí | Objetivo/evento/debrief por ronda |
| `health_indicators` | sí | Semáforo y gradiente de riesgo |
| `score_rebalance` | sí | Score 0.40/0.20/0.15/0.25 |
| `final_reflection` | sí | Reflexión final + insignias |
| `early_interaction` | sí | T3, M2, M4, V2 |
| `causal_debrief` | sí | Cadena causal por ronda |
| `llm_narrative` | sí | Narrativa con LLM (fallback a plantilla) |
| `economy_audit` | Sí | Script y reporte de balance |
| `false_signals` | sí | T2 · falso positivo con revelado en el debrief |
| `stage_specific_lines` | sí | Listado por etapa |
| `alternative_tradeoffs` | sí | B/C con trade-offs |
| `recoverable_damage` | sí | Explosión recuperable |

Parámetros económicos clave: `CAPITAL_TOTAL=100`, `COST_SCALE=0.13`,
`PRICE_BASE=2.20`, `DEBT_RATE=DISCOUNT_RATE=0.05`, `PRICE_FLOOR=0.20`.

---

## 13. Compatibilidad con partidas existentes

- No hay migración de esquema: el estado vive en `Competition.state_json` (JSON) y
  los campos nuevos se reconstruyen con valores por defecto.
- Las consecuencias ya aplicadas no se recalculan al cargar (una explosión histórica
  con `finished=True` se mantiene); las nuevas usan daño recuperable.
- Cambiar `SCORE_WEIGHTS` o `COST_SCALE` afecta al recálculo inmediato del ranking y
  de los costes de la partida en curso; es intencionado.

---

## 14. Balance de economía (Fase f)

`backend/simulate_balance.py` simula partidas completas con grupos IA
(cautelosa / agresiva / oportunista) y **perfiles de estrés** (todo A, todo B,
todo C, aleatoria) jugados por humanos sintéticos con ruido de predicción. Semillas
fijas y sin base de datos. Incluye deuda media, % con deuda, % con explosión/daño,
varianza de cada criterio e intervalos de confianza Wilson de las victorias.

Último reporte (`backend/reports/balance_latest.md`, 200 mixtas + 60 por perfil,
semilla 42):

| Estrategia | Victorias (IC 95 %) | Score | Deuda media | % con deuda | % daño grave |
|---|---|---|---|---|---|
| cautious | 39,0 % [32,5–45,9] | 68,4 | 0 $M | 0 % | 0 % |
| aggressive | 21,0 % [15,9–27,2] | 64,9 | 0 $M | 0 % | **16,5 %** |
| opportunist | 40,0 % [33,5–46,9] | 67,8 | 0 $M | 0 % | 0 % |

Perfiles de estrés (vs dos cautelosos):

| Perfil | Victorias | Score | Deuda media | % con deuda | % daño grave |
|---|---|---|---|---|---|
| todo A | 43,3 % | 62,5 | **22,6 $M** | **38,3 %** | 0 % |
| todo B | 43,3 % | 68,5 | 0 $M | 0 % | 0 % |
| todo C | 0 % | 52,3 | 0 $M | 0 % | **100 %** |
| aleatoria | 1,7 % | 61,4 | 0 $M | 0 % | 26,7 % |

- Ninguna estrategia IA supera el 40 % (máx. 40,0 %); la agresiva tiene un coste
  medible (16,5 % de daño grave) sin dominar.
- “Todo A” sostiene inversión solo a costa de deuda en la segunda mitad; “todo C”
  paga en daño; “todo B” es viable pero no domina.

Regenerar: `cd backend && python simulate_balance.py` (por defecto 200 mixtas y 60
por perfil, semilla 42).

---

## 15. Resumen de una partida tipo (5/5/3)

1. **Travesía (5)**: construir, pre-comprar (ronda 3) y equilibrar presupuesto vs.
   riesgo/calidad; atención a la señal débil falsa y a la inspección.
2. **Minado (5)**: extraer más (cuesta más, rinde más); decidir intercambios con
   rivales, leer sus estimaciones y preparar la subasta.
3. **Vuelta (3)**: pujar ventana, decidir si se retiene (cártel visible), vender
   pronto y bien, pagar la deuda y maximizar el NPV.

La historia cambia porque **cada ronda tiene objetivo y evento propios**, el
listado de líneas varía por etapa y cada decisión tiene trade-offs no monetarios.
