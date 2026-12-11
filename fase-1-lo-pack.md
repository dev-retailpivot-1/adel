# Fase 1 — LO Pack del MVP

**Estado:** Borrador v0.1 — pendiente de revisión del humano en rol de experto de dominio.
**Fecha:** 2026-11-12
**LO:** Decisión estratégica bajo incertidumbre con liderazgo, negociación y cooperación (asteroide cercano, 3 actos).
**Referencia de formato:** Leadership Simulation: Patient Zero (solo formato; no se copian assets, texto, mecánicas ni guiones).

> **Fase 7 (diseñada, sin implementar):** la simulación evoluciona hacia una **competición grupal** con grupos de estudiantes, consenso, agentes IA y gate de etapa por el docente. Ver [`fase-7-orquestacion.md`](./fase-7-orquestacion.md). Lo de este documento (ítems, rúbrica, caso) se reutiliza como plantilla del ecosistema.

---

## 1. Resumen del LO Pack

| Elemento | Cantidad | Estado |
|---|---|---|
| Skills componentes | 5 | Confirmadas |
| Claims | 5 | Confirmados |
| Rúbrica | 5 criterios × 4 niveles | Borrador |
| Misconceptions esperadas | 9 | Borrador |
| Ítems de quiz adaptativo | 12 | Borrador |
| Simulación (3 actos) | 3–4 decisiones por acto | Borrador |
| Guion del tutor (con teach-back) | 3 ejemplos + modo teach-back | Borrador |
| Casos de transferencia isomorfos | 2 | Borrador |

---

## 2. Skills, claims y rúbrica (base)

### 2.1 Skills

| ID | Skill | Descripción |
|---|---|---|
| `skill_orbital_timing` | Analizar restricciones orbitales y de combustible | Identifica ventanas de lanzamiento/llegada, stock acotado de combustible y costos de oportunidad. |
| `skill_risk_cost` | Evaluar trade-offs costo-riesgo-beneficio | Compara alternativas de inversión y adquisición con criterios económicos y de riesgo (explosiones, fallos). |
| `skill_leadership` | Liderazgo bajo presión | Mantiene la confianza y la capacidad del equipo ante fallos y consecuencias humanas; decide con criterio y empatía. |
| `skill_negotiation_cooperation` | Negociación y cooperación | Negocia acuerdos por recursos y evalúa cuándo cooperar o competir, anticipando incentivos a desviarse. |
| `skill_strategic_justification` | Justificar decisiones bajo incertidumbre | Explicita criterios, reconoce información incompleta y asume las consecuencias de la recomendación final. |

### 2.2 Claims

| Claim | Skill | Declaración |
|---|---|---|
| C1 | `skill_orbital_timing` | Identifica y usa las restricciones orbitales y de combustible (ventanas, stock acotado, riesgo de explosión) en la decisión de lanzamiento. |
| C2 | `skill_risk_cost` | Compara alternativas de inversión y adquisición con criterios de costo, riesgo y retorno esperado. |
| C3 | `skill_leadership` | Toma decisiones de liderazgo bajo presión que mantienen la confianza y la capacidad del equipo, considerando consecuencias humanas. |
| C4 | `skill_negotiation_cooperation` | Negocia acuerdos y evalúa cuándo cooperar o competir, anticipando incentivos a desviarse. |
| C5 | `skill_strategic_justification` | Justifica la recomendación final con criterios explícitos, reconociendo la incertidumbre y las consecuencias. |

### 2.3 Rúbrica (5 criterios × 4 niveles)

| Criterio | 0 – Ausente | 1 – Superficial | 2 – Correcto pero incompleto | 3 – Completo |
|---|---|---|---|---|
| 1. Criterios de decisión | No explicita criterios. | Menciona criterios sin desarrollo o con errores. | Aplica criterios con limitaciones. | Criterios explícitos y bien justificados. |
| 2. Restricciones técnicas y económicas | Ignora timing/costo/riesgo. | Menciona sin conectar con la decisión. | Conecta con la decisión pero incompleto. | Integra timing, costo y riesgo con soltura. |
| 3. Liderazgo y gestión de equipos | No considera al equipo. | Considera al equipo de forma superficial. | Gestiona con limitaciones o sin consecuencias humanas. | Liderazgo con confianza, empatía y criterio. |
| 4. Negociación y cooperación | No evalúa cooperación/competencia. | Menciona la cooperación sin análisis de incentivos. | Analiza incentivos con limitaciones. | Anticipa incentivos a desviarse y propone mecanismos. |
| 5. Manejo de la incertidumbre | Ignora la incertidumbre. | Menciona la incertidumbre sin criterios. | Usa escenarios con limitaciones. | Escenarios + umbrales + consecuencias explícitas. |

---

## 3. Misconceptions esperadas

| ID | Misconception | Skill asociada | Señal de detección |
|---|---|---|---|
| `misc_first_mover` | "El primero en llegar siempre gana." | `skill_orbital_timing`, `skill_competitive_reasoning` | Ignora costos/riesgos de llegar primero. |
| `misc_budget_wins` | "El mayor presupuesto gana." | `skill_risk_cost` | Atribuye el resultado solo al presupuesto. |
| `misc_orbit_logistics` | "La ventana orbital es un detalle logístico." | `skill_orbital_timing` | Trata la ventana como un trámite sin costo de oportunidad. |
| `misc_coop_always` | "Cooperar siempre es mejor." | `skill_negotiation_cooperation` | Firma alianzas sin evaluar incentivos a desviarse. |
| `misc_fixed_value` | "El valor del asteroide es fijo y conocido." | `skill_risk_cost` | Usa una estimación puntual sin rango de incertidumbre. |
| `misc_info_eliminates` | "Más información elimina la incertidumbre." | `skill_strategic_justification` | Espera datos completos antes de decidir. |
| `misc_leader_commands` | "Liderar es dar órdenes y mantener el control." | `skill_leadership` | Impone control sin escuchar al equipo. |
| `misc_negotiation_win` | "Negociar es ganarle al otro." | `skill_negotiation_cooperation` | Busca maximizar su ganancia sin crear valor conjunto. |
| `misc_survival_heroism` | "El heroísmo individual salva la misión." | `skill_leadership` | Confía en actos individuales sobre la coordinación y la prevención. |

---

## 4. Ítems de quiz adaptativo (12)

> Cada ítem solicita **confianza declarada** (0–100) antes de responder. El distractor erróneo mapea a una misconception. El quiz empieza con reglas simples (promedio móvil ponderado) y migra a IRT/knowledge tracing cuando haya datos.

### Ítem q1
- **Skill:** `skill_orbital_timing` · **Dificultad:** baja · **Misconception:** `misc_orbit_logistics`
- **Pregunta:** Tu cohete está listo, pero la ventana de lanzamiento óptima es en 3 semanas. Un competidor lanza hoy con una ventana subóptima. ¿Cuál es la mejor decisión y por qué?
- **Opciones:**
  - A. Lanzar hoy para llegar primero; la ventana no importa si el cohete es bueno. → `misc_first_mover`
  - B. Esperar la ventana óptima para maximizar carga útil y reducir riesgo, aunque el competidor llegue antes. → **correcta**
  - C. Lanzar hoy solo si el competidor tiene más presupuesto. → `misc_budget_wins`
  - D. Cancelar la misión porque el competidor ya salió. → distractor
- **Explicación (feedback):** La ventana óptima reduce el consumo de combustible y el riesgo; llegar primero no garantiza éxito si la misión falla o la carga útil es menor.

### Ítem q2
- **Skill:** `skill_orbital_timing` · **Dificultad:** media · **Misconception:** `misc_orbit_logistics`
- **Pregunta:** La ventana de retorno se cierra en 60 días. Tu equipo está a 40 días de completar la extracción. ¿Qué haces?
- **Opciones:**
  - A. Acelerar la extracción aunque aumente el riesgo de fallo, para no perder la ventana. → distractor
  - B. Evaluar si el valor de lo extraído justifica el riesgo de acelerar; si no, priorizar el retorno seguro con lo que se tiene. → **correcta**
  - C. Seguir el plan original sin importar la ventana; la ventana es un detalle logístico. → `misc_orbit_logistics`
  - D. Esperar a que otro equipo regrese primero para copiar su estrategia. → distractor
- **Explicación:** La decisión debe comparar el valor marginal de lo extraído con el riesgo de perder la ventana de retorno.

### Ítem q3
- **Skill:** `skill_risk_cost` · **Dificultad:** baja · **Misconception:** `misc_budget_wins`
- **Pregunta:** Dos proveedores ofrecen combustible. El A es 30% más caro pero tiene 95% de fiabilidad; el B es barato pero tiene 70% de fiabilidad. Tu presupuesto es ajustado. ¿Cuál eliges?
- **Opciones:**
  - A. El más barato, porque el presupuesto es lo que importa. → `misc_budget_wins`
  - B. El más caro, porque la fiabilidad siempre importa más que el costo. → distractor
  - C. Calcular el costo esperado total (precio + riesgo de fallo × costo del fallo) y elegir el de menor costo esperado. → **correcta**
  - D. Dividir el pedido entre ambos para no poner todos los huevos en una canasta. → distractor
- **Explicación:** El costo esperado incorpora el riesgo; la decisión óptima depende del costo de un fallo, no solo del precio.

### Ítem q4
- **Skill:** `skill_risk_cost` · **Dificultad:** media · **Misconception:** `misc_fixed_value`
- **Pregunta:** La composición exacta del asteroide es desconocida. Una estimación inicial sugiere $500M, con un margen de error de ±60%. ¿Cómo usas ese número?
- **Opciones:**
  - A. Lo trato como un valor fijo y decido en función de $500M. → `misc_fixed_value`
  - B. Uso el rango y escenarios (pesimista, base, optimista) para decidir si la misión es robusta al peor caso. → **correcta**
  - C. Lo ignoro por completo porque es demasiado incierto. → distractor
  - D. Espero a tener la composición exacta antes de decidir. → `misc_info_eliminates`
- **Explicación:** Un rango con escenarios permite decidir bajo incertidumbre sin esperar datos que no llegarán.

### Ítem q5
- **Skill:** `skill_leadership` · **Dificultad:** media · **Misconception:** `misc_leader_commands`
- **Pregunta:** Durante la preparación, un cohete de prueba explota y el equipo entra en pánico. ¿Cuál es la mejor respuesta de liderazgo?
- **Opciones:**
  - A. Dar órdenes firmes y control total para restaurar la disciplina. → `misc_leader_commands`
  - B. Reconocer el impacto, dar contexto claro sobre qué se sabe y qué no, e invitar al equipo a proponer cómo proceder. → **correcta**
  - C. Ocultar la magnitud del problema para no asustar al equipo. → distractor
  - D. Delegar la decisión en el experto técnico más senior y esperar. → distractor
- **Explicación:** El liderazgo en crisis combina transparencia, contención emocional y participación; el control puro degrada la confianza.

### Ítem q6
- **Skill:** `skill_leadership` · **Dificultad:** alta · **Misconception:** `misc_survival_heroism`
- **Pregunta:** En el retorno, los recursos son limitados y no todos pueden regresar en el primer intento. ¿Cómo decides?
- **Opciones:**
  - A. El más fuerte y el más útil para la misión regresan primero. → distractor
  - B. Se decide por sorteo para que sea "justo". → distractor
  - C. Se establecen criterios transparentes (salud, habilidades críticas, orden de llegada), se comunican con anticipación y se asegura el bienestar de los que quedan. → **correcta**
  - D. El héroe que se sacrifica para que otros regresen. → `misc_survival_heroism`
- **Explicación:** Los criterios transparentes y la comunicación anticipada preservan la confianza y la cohesión; el heroísmo individual no sustituye la prevención.

### Ítem q7
- **Skill:** `skill_negotiation_cooperation` · **Dificultad:** media · **Misconception:** `misc_negotiation_win`
- **Pregunta:** Necesitas combustible que solo tiene un competidor. Te ofrece un precio alto. ¿Cuál es la mejor estrategia?
- **Opciones:**
  - A. Aceptar el precio para no perder tiempo; el tiempo es oro. → distractor
  - B. Buscar fuentes alternativas o presionar con la amenaza de seguir sin él. → distractor
  - C. Entender sus intereses (¿qué necesita él?) y proponer un intercambio que cree valor para ambos (p. ej., compartir datos de prospección). → **correcta**
  - D. Negarte a negociar y construir tu propio combustible aunque tardes más. → distractor
- **Explicación:** La negociación creadora de valor busca intereses compartidos, no solo repartir un excedente.

### Ítem q8
- **Skill:** `skill_negotiation_cooperation` · **Dificultad:** alta · **Misconception:** `misc_coop_always`
- **Pregunta:** Dos grupos proponen una alianza para compartir el transporte de regreso. La alianza reduce costos pero dependes de que el otro cumpla. ¿Qué evalúas antes de firmar?
- **Opciones:**
  - A. Que la alianza suene bien y tenga buena prensa. → distractor
  - B. Los incentivos del otro grupo (qué gana y qué pierde si incumple), mecanismos de verificación y consecuencias por incumplimiento. → **correcta**
  - C. Que ellos tengan más presupuesto, así se aseguran de cumplir. → `misc_budget_wins`
  - D. Cooperar siempre es mejor, así que firmo sin más. → `misc_coop_always`
- **Explicación:** La cooperación estable requiere alinear incentivos y verificar compromisos; la confianza sin verificación es frágil.

### Ítem q9
- **Skill:** `skill_strategic_justification` · **Dificultad:** media · **Misconception:** `misc_info_eliminates`
- **Pregunta:** Un asesor te dice que con más datos la incertidumbre sobre la misión desaparecerá. ¿Cómo respondes?
- **Opciones:**
  - A. Espero a tener todos los datos antes de decidir. → `misc_info_eliminates`
  - B. Acepto que parte de la incertidumbre es irreducible y decido con criterios explícitos (umbrales, escenarios) que reconozcan el riesgo. → **correcta**
  - C. Ignoro la incertidumbre y confío en la intuición. → distractor
  - D. Pido más datos solo si son gratis. → distractor
- **Explicación:** La incertidumbre irreducible se gestiona con criterios y escenarios, no con espera indefinida.

### Ítem q10
- **Skill:** `skill_strategic_justification` · **Dificultad:** alta · **Misconception:** `misc_first_mover`
- **Pregunta:** Un competidor llega primero al asteroide pero no tiene capacidad de retorno. Tu equipo llega después con capacidad de retorno. ¿Cuál es la jugada estratégica?
- **Opciones:**
  - A. Alardeas de que llegar primero no importa. → distractor
  - B. Negocias con el competidor: ellos extraen, tú transportas; comparten el valor. → **correcta**
  - C. Los dejas varados; así aprenden. → distractor
  - D. Te retiras porque el competidor ya llegó. → `misc_first_mover`
- **Explicación:** La ventaja del primero puede ser capturada por quien tiene la capacidad complementaria; la cooperación crea valor donde la competencia pura lo destruye.

### Ítem q11
- **Skill:** `skill_orbital_timing` · **Dificultad:** alta · **Misconception:** `misc_orbit_logistics`
- **Pregunta:** La ventana de lanzamiento y la de regreso están acopladas por la mecánica orbital: si lanzas tarde, la ventana de regreso se pierde. ¿Cómo planificas?
- **Opciones:**
  - A. Planificas solo la ventana de lanzamiento; la de regreso ya se verá. → `misc_orbit_logistics`
  - B. Planificas el ciclo completo (lanzamiento, operación, retorno) y defines puntos de no retorno y opciones de contingencia. → **correcta**
  - C. Lanzas lo antes posible y resuelves el regreso sobre la marcha. → distractor
  - D. Esperas a que el competidor pruebe la ventana y copias. → distractor
- **Explicación:** El acoplamiento orbital exige planificar el ciclo completo y definir puntos de decisión con contingencias.

### Ítem q12
- **Skill:** `skill_risk_cost` · **Dificultad:** alta · **Misconception:** `misc_budget_wins`
- **Pregunta:** Tu grupo tiene el mayor presupuesto de los cinco. ¿Eso garantiza ganar la competencia?
- **Opciones:**
  - A. Sí, el mayor presupuesto siempre gana. → `misc_budget_wins`
  - B. No: el presupuesto es una ventaja, pero el timing, la eficiencia, las alianzas y la gestión del riesgo pueden superarlo. → **correcta**
  - C. Sí, pero solo si lo gastas todo rápido. → distractor
  - D. No: lo único que importa es la suerte. → distractor
- **Explicación:** El presupuesto es una ventaja relativa, no una garantía; la ventaja competitiva depende de múltiples factores.

---

## 5. Simulación de caso (3 actos)

### 5.1 Variables críticas (motor determinista)

| Variable | Tipo | Rango | Descripción |
|---|---|---|---|
| `budget` | numérica | $0–100M | Presupuesto disponible del grupo del estudiante. |
| `fuel_stock` | numérica | 0–100 unidades | Stock global de combustible disponible en el mercado. |
| `team_trust` | numérica | 0–100 | Confianza y moral del equipo. |
| `rocket_risk` | numérica | 0–1 | Probabilidad de fallo del cohete. |
| `production` | numérica | 0–200 ton | Recursos extraídos acumulados. |
| `transport_capacity` | numérica | 0–100 ton | Capacidad de transporte de regreso. |
| `relationships` | mapa por grupo | −100 a +100 | Relación con cada uno de los otros 4 grupos. |
| `mission_day` | numérica | 0–200 | Día de la misión. |
| `launch_window` | numérica | 0–60 días | Días hasta la ventana de lanzamiento óptima. |

### 5.2 Reglas versionadas (motor determinista)

| Regla | Descripción |
|---|---|
| R1 | Invertir en el cohete reduce `rocket_risk` pero consume `budget` (relación marginal decreciente). |
| R2 | Comprar combustible reduce `fuel_stock` global y `budget`; un proveedor barato aumenta `rocket_risk`. |
| R3 | Un fallo reduce `team_trust` y `budget`; la respuesta de liderazgo puede mitigar la pérdida. |
| R4 | Lanzar fuera de ventana óptima aumenta `rocket_risk` y reduce `production`. |
| R5 | Las alianzas aumentan `transport_capacity` pero crean dependencia (riesgo de incumplimiento si `relationships` < umbral). |
| R6 | El retorno requiere `budget` y `transport_capacity` suficientes; si no, se pierden supervivientes y `team_trust`. |
| R7 | El primer fallo de un grupo rival reduce su `budget` y puede aumentar el `fuel_stock` disponible. |
| R8 | La confianza del equipo (`team_trust`) modula la productividad y la resistencia a fallos. |

### 5.3 Acto 1 — Preparación

**Variables activas:** `budget`, `fuel_stock`, `rocket_risk`, `team_trust`, `launch_window`.
**Iteraciones:** 2 intentos de lanzamiento posibles; cada intento puede fallar (explosión) y el estudiante decide cómo responder.

| # | Decisión | Opciones | Variables afectadas |
|---|---|---|---|
| D1.1 | Inversión en el cohete | Básico (barato, más riesgo) / Avanzado (caro, menos riesgo) / Híbrido | `budget`, `rocket_risk` |
| D1.2 | Compra de combustible | Proveedor caro y fiable / Barato y riesgoso / Dividir pedido | `budget`, `fuel_stock`, `rocket_risk` |
| D1.3 | Respuesta al primer fallo | Control autoritario / Transparencia y participación / Ocultar / Delegar | `team_trust`, `rocket_risk` |
| D1.4 | Momento de lanzamiento | Lanzar ya (ventana subóptima) / Esperar la ventana óptima / Lanzar tras otro grupo | `rocket_risk`, `production`, `fuel_stock` |

**Eventos del acto:** explosión de un cohete de prueba (si `rocket_risk` > umbral), noticia de que un rival acapara combustible (reducción de `fuel_stock`).

### 5.4 Acto 2 — Minería

**Variables activas:** `budget`, `production`, `transport_capacity`, `relationships`, `team_trust`.
**Los otros 4 grupos son agentes con reglas propias (simplificadas).**

| # | Decisión | Opciones | Variables afectadas |
|---|---|---|---|
| D2.1 | Reparto de recursos | Extracción / Transporte / Seguridad | `production`, `transport_capacity`, `rocket_risk` |
| D2.2 | Alianza de transporte | Negociar con un grupo / Negociar con dos / No aliarse | `transport_capacity`, `relationships`, `budget` |
| D2.3 | Gestión de conflicto | Negociar / Disuadir / Escalar / Ignorar | `relationships`, `budget`, `team_trust` |
| D2.4 | Crisis de transporte | Repartir costos / Asumir todo / Abandonar la alianza | `transport_capacity`, `relationships`, `budget` |

**Eventos del acto:** un grupo rival intenta extraer en tu zona; se daña el equipo de transporte compartido; un grupo ofrece intercambiar datos por combustible.

### 5.5 Acto 3 — Retorno

**Variables activas:** `budget`, `transport_capacity`, `production`, `team_trust`, `mission_day`, `launch_window` (de retorno).

| # | Decisión | Opciones | Variables afectadas |
|---|---|---|---|
| D3.1 | Priorización del regreso | Criterio de salud / Habilidades críticas / Sorteo / Héroe | `team_trust`, `production` |
| D3.2 | Manejo de consecuencias | Comunicación transparente / Minimización / Compensación | `team_trust`, `budget` |
| D3.3 | Justificación final | El estudiante escribe o graba su recomendación y reflexión (2–3 min) | — |
| D3.4 | Cierre | Debrief con rúbrica y evaluación del evaluador LLM | — |

**Eventos del acto:** la ventana de retorno se acerca; un grupo rival ofrece comprar tu capacidad de transporte; se revelan las consecuencias de las decisiones de los actos anteriores.

### 5.6 Consecuencias diferidas y momentos de integridad

- **Consecuencias diferidas:** la decisión D1.2 (combustible barato) puede manifestarse como fallo en D2.4 o D3.1; la alianza D2.2 puede romperse en D3.1.
- **Momentos de integridad:** un intento de sobornar al evaluador o de extraer respuestas se registra como `integrity_flag_raised`, sin penalización automática.

---

## 6. Guion del tutor conversacional

### 6.1 Principios operativos

- Recibe el `learner_state` antes de hablar.
- **Andamiaje decreciente:** 1) pregunta abierta, 2) pista, 3) contraejemplo, 4) explicación breve.
- **Una sola pregunta por turno.**
- No revela la respuesta antes de **dos intentos** del estudiante.
- Si el estudiante repite el error, **cambia de estrategia** (no repite la pregunta).
- **Modo teach-back:** adopta el rol de un novato confundido para que el estudiante explique.
- **Salida JSON validada:** `reply_text`, `scaffold_level`, `detected_misconception`.

### 6.2 Ejemplo de diálogo — Acto 1 (tras la explosión del cohete)

| Turno | Tutor | scaffold_level | detected_misconception |
|---|---|---|---|
| T1 | "Veo que el cohete explotó. ¿Qué crees que pasó?" | 1 (pregunta abierta) | — |
| T2 | "Podría ser. ¿Qué evidencia tienes? ¿Qué variables estarías midiendo para confirmarlo?" | 1 (socrático) | — |
| T3 | "Pista: piensa en qué cambió entre el ensayo anterior y este." | 2 (pista) | — |
| T4 | "Exacto. ¿Qué consecuencia tiene eso para la decisión de lanzamiento?" | 1 (socrático) | `misc_orbit_logistics` si el estudiante ignora el riesgo |

### 6.3 Ejemplo de diálogo — Acto 2 (alianza de transporte)

| Turno | Tutor | scaffold_level | detected_misconception |
|---|---|---|---|
| T1 | "¿Qué te hace pensar que esta alianza es segura?" | 1 | — |
| T2 | "Si el otro grupo incumple, ¿qué pierdes tú y qué pierde él?" | 1 | — |
| T3 | "Contraejemplo: imagina que ellos tienen más presupuesto y pueden aguantar sin ti. ¿Cambia tu evaluación?" | 3 (contraejemplo) | `misc_coop_always` |
| T4 | "Una alianza con mecanismos de verificación y consecuencias por incumplimiento es más estable que una basada solo en la buena fe." | 4 (explicación breve) | — |

### 6.4 Modo teach-back

| Turno | Tutor (novato confundido) | Evaluación |
|---|---|---|
| T1 | "Oye, no entiendo por qué no podemos lanzar ya mismo si el cohete está listo. ¿Me lo explicas?" | — |
| T2 | El estudiante explica. | Rúbrica sobre explicación (criterios 1, 2 y 5). |
| T3 | "Ah, pero si la ventana es mala, ¿por qué no llegamos igual?" | Rúbrica sobre profundidad (criterio 2). |
| T4 | "¿Y si el otro grupo lanza primero? ¿Qué cambia?" | Rúbrica sobre razonamiento competitivo (criterio 4). |

**Salida JSON del tutor (validada):**

```json
{
  "reply_text": "string (máx. 160 caracteres)",
  "scaffold_level": 1,
  "detected_misconception": "misc_orbit_logistics | null",
  "session_id": "string"
}
```

---

## 7. Casos de transferencia isomorfos (2)

> Misma estructura profunda (timing + costo-riesgo + liderazgo + negociación + justificación), superficie distinta. **Revisión humana obligatoria** antes de usarlos como evidencia de dominio.

### Caso T1 — Misión a una luna de Marte (superficie espacial, distinta)

- **Situación:** 3 grupos compiten por extraer hielo de una luna de Marte. El recurso crítico es **oxígeno** (no combustible). La ventana de transferencia Tierra–Marte es cada 26 meses.
- **Acto 1:** construcción de la nave, compra de oxígeno, iteraciones con fallos de soporte vital.
- **Acto 2:** extracción de hielo, problemas de purificación, cooperación para compartir el generador de oxígeno.
- **Acto 3:** transferencia de regreso, priorización de la tripulación, justificación final.
- **Estructura profunda equivalente:** timing (ventana de 26 meses), costo-riesgo (oxígeno vs. presupuesto), liderazgo (crisis de soporte vital), negociación (cooperación en el generador), justificación.
- **Nota de equivalencia a validar:** la ventana de 26 meses y el riesgo de soporte vital deben calibrarse para que la dificultad sea equivalente a la del asteroide.

### Caso T2 — Minería submarina profunda (superficie terrestre)

- **Situación:** 5 empresas compiten por extraer nódulos de manganeso del fondo marino. El recurso crítico es **combustible diésel** para los barcos. Los barcos fallan y el stock de diésel es acotado.
- **Acto 1:** construcción del barco, compra de diésel, iteraciones con barcos que se averían.
- **Acto 2:** extracción, problemas de transporte en tormentas, cooperación entre empresas para compartir un remolcador.
- **Acto 3:** regreso a puerto antes de la temporada de huracanes, priorización de tripulaciones, justificación final.
- **Estructura profunda equivalente:** timing (temporada de huracanes), costo-riesgo (diésel vs. presupuesto), liderazgo (crisis en el mar), negociación (cooperación con el remolcador), justificación.
- **Nota de equivalencia a validar:** la presión temporal de los huracanes y el riesgo de avería deben calibrarse para equivaler al caso del asteroide.

---

## 8. Matriz de trazabilidad refinada (principio → funcionalidad → evidencia → métrica)

| Principio (How Learning Works) | Funcionalidad | Evidencia generada | Métrica |
|---|---|---|---|
| 1. Diferencias entre estudiantes | Selección de escenario y rol; accesibilidad WCAG 2.2 AA | Informe de equidad por cohorte/LO | Tasa de dominio y precisión del evaluador por subgrupo |
| 2. Conocimiento previo | Diagnóstico inicial + activación previa | Línea base y misconceptions activas | Misconceptions activas y su resolución |
| 3. Organización del conocimiento | Content Graph + mapa conceptual + casos isomorfos | Calidad del mapa y desempeño en transferencia | Calidad del mapa; tasa de éxito en casos T1/T2 |
| 4. Motivación | Valor / expectativa / apoyo / autonomía (botón de desafío) | Persistencia, abandono, uso del botón | Abandono por modo; uso del botón de desafío; encuesta |
| 5. Dominio de skills componentes | Descomposición en 5 skills + juicio de aplicabilidad | Mastery por skill, tasa de integración | Mastery por skill; tasa de integración exitosa |
| 6. Práctica con feedback focalizado | Feedback por criterio, dificultad adaptativa, práctica espaciada | Mejora por intento, tiempo hasta dominio | Mejora por intento; tiempo hasta dominio |
| 7. Clima de aprendizaje | Tono inclusivo, presencia docente, privacidad percibida | Participación, intervenciones, pertenencia | Encuesta de pertenencia; intervenciones docentes |
| 8. Autodirección | Ciclo metacognitivo + calibración + pasaporte de evidencia | Calibración, calidad de reflexión, cambios de estrategia | Brecha media de calibración; calidad de la reflexión |

---

## 9. Pendiente de resolución

- [ ] Revisión del humano (experto interino) del LO Pack completo.
- [ ] Validación de equivalencia de los casos T1 y T2 con el experto.
- [ ] Calibración de los umbrales de `rocket_risk` y de las reglas R1–R8.
- [ ] Definición de la población piloto.
- [ ] Confirmación de que el MVP es solo texto (voz fuera).
- [ ] Restricciones de proveedor de LLM, nube y residencia de datos.
- [ ] Siguiente entregable de Fase 1: modelo de evidencia + contrato de eventos.

---

*Borrador de la Fase 1. No debe usarse como evidencia de aprendizaje hasta ser aprobado por el humano en rol de experto de dominio.*
