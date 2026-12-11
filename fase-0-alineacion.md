# Fase 0 — Alineación: LO del MVP

**Estado:** Fase 0 cerrada — LO v0.2 confirmado por el humano en su rol de experto de dominio. Pendiente: documentar el perfil del experto y su firma formal.
**Fecha:** 2026-11-12
**Responsable:** Equipo de producto (agente) + humano en rol de experto de dominio (revisor interino)

---

## 1. Escenario propuesto por el humano

- Competencia de **5 grupos económicos** por lograr minar un asteroide que pasará cerca de la órbita terrestre.
- Perfil de experto de dominio: estrategia / liderazgo / negociación en misiones aeroespaciales (referencia mencionada: Elon Musk).
- **Simulación en tres actos:**
  1. **Preparación:** construcción del cohete y compra de combustible para la misión. Iteraciones con cohetes que explotan al despegue y competencia por un stock acotado de combustible.
  2. **Minería:** operaciones de extracción con problemas de transporte y posibilidades de cooperación entre los equipos.
  3. **Retorno:** el cuerpo celeste deja la órbita y regresan los astronautas que sobrevivieron.

## 2. Decisión de diseño instruccional

El escenario es inherentemente **decisional, social y competitivo**. La física orbital y la economía espacial son **restricciones de la decisión**, no el objetivo de aprendizaje.

- **LO propuesto:** toma de decisiones estratégicas bajo incertidumbre, con liderazgo, negociación y cooperación, a lo largo de las tres fases de la misión.
- **Competencias transversales:** decisión estratégica, liderazgo, negociación, cooperación.
- **Trade-off aceptado:** se sacrifica profundidad técnico-científica (no es un curso de astrofísica ni de ingeniería aeroespacial) a favor de un razonamiento decisional y social **transferible** (inversión, competencia, gestión de riesgo, trabajo en equipo).

## 3. LO del MVP (propuesto v0.2)

> Ante un escenario de competencia y cooperación por la minería de un asteroide cercano con información incompleta, el estudiante puede tomar decisiones estratégicas bajo incertidumbre —liderando equipos, negociando recursos y evaluando cuándo cooperar o competir— a lo largo de las fases de preparación de la misión, minería y retorno, justificando sus recomendaciones con criterios explícitos y reconocimiento de la incertidumbre.

## 4. Skills componentes (v0.2)

| ID | Skill | Descripción |
|---|---|---|
| `skill_orbital_timing` | Analizar restricciones orbitales y de combustible | Identifica ventanas de lanzamiento/llegada, stock acotado de combustible y costos de oportunidad. |
| `skill_risk_cost` | Evaluar trade-offs costo-riesgo-beneficio | Compara alternativas de inversión y adquisición con criterios económicos y de riesgo (explosiones, fallos). |
| `skill_leadership` | Liderazgo bajo presión | Mantiene la confianza y la capacidad del equipo ante fallos y consecuencias humanas; decide con criterio y empatía. |
| `skill_negotiation_cooperation` | Negociación y cooperación | Negocia acuerdos por recursos y evalúa cuándo cooperar o competir, anticipando incentivos a desviarse. |
| `skill_strategic_justification` | Justificar decisiones bajo incertidumbre | Explicita criterios, reconoce información incompleta y asume las consecuencias de la recomendación final. |

## 5. Claims (v0.2)

| Claim | Skill | Declaración |
|---|---|---|
| C1 | `skill_orbital_timing` | Identifica y usa las restricciones orbitales y de combustible (ventanas, stock acotado, riesgo de explosión) en la decisión de lanzamiento. |
| C2 | `skill_risk_cost` | Compara alternativas de inversión y adquisición con criterios de costo, riesgo y retorno esperado. |
| C3 | `skill_leadership` | Toma decisiones de liderazgo bajo presión que mantienen la confianza y la capacidad del equipo, considerando consecuencias humanas. |
| C4 | `skill_negotiation_cooperation` | Negocia acuerdos y evalúa cuándo cooperar o competir, anticipando incentivos a desviarse. |
| C5 | `skill_strategic_justification` | Justifica la recomendación final con criterios explícitos, reconociendo la incertidumbre y las consecuencias. |

## 6. Evidencia esperada por claim (v0.2)

| Claim | Evidencia | Modo |
|---|---|---|
| C1 | Ítems de quiz sobre ventana/combustible; decisión de lanzamiento en Acto 1; explicación en tutor | Quiz + Simulación + Tutor |
| C2 | Ítems de trade-off costo-riesgo; decisiones de inversión y compra de combustible en Acto 1 | Quiz + Simulación |
| C3 | Decisiones de liderazgo en los tres actos; teach-back sobre gestión de crisis | Simulación + Tutor |
| C4 | Ítems de negociación; decisiones de cooperación/competencia en Acto 2; teach-back | Quiz + Simulación + Tutor |
| C5 | Recomendación final con criterio explícito; reflexión metacognitiva; defensa oral | Simulación + Tutor |

## 7. Rúbrica (borrador v0.2, niveles 0–3)

Criterios:
1. Claridad y explicitud de los criterios de decisión.
2. Uso correcto de restricciones técnicas (timing, combustible) y económicas.
3. Calidad del liderazgo y la gestión de equipos bajo presión.
4. Calidad de la negociación y la evaluación de cooperación/competencia.
5. Manejo de la incertidumbre y coherencia de la recomendación final.

| Nivel | Descripción |
|---|---|
| 0 | Ausente: no aborda el criterio. |
| 1 | Superficial: menciona el criterio sin desarrollo o con errores. |
| 2 | Correcto pero incompleto: aplica el criterio con limitaciones. |
| 3 | Completo: aplica el criterio de forma explícita y bien justificada. |

## 8. Diseño de la simulación (v0.2, tres actos)

| Acto | Fase | Decisiones clave | Variables críticas |
|---|---|---|---|
| 1 | Preparación | Cuánto invertir, cuándo lanzar, con quién negociar combustible, cómo liderar al equipo ante explosiones | Presupuesto, stock de combustible, riesgo de explosión, confianza del equipo |
| 2 | Minería | Reparto de recursos, acuerdos de transporte, gestión de conflictos, cooperación entre equipos | Capacidad de transporte, relaciones entre grupos, producción, riesgos |
| 3 | Retorno | Priorización del regreso, manejo de consecuencias, justificación final | Recursos restantes, supervivientes, ventana de retorno, confianza |

**Nota de alcance:** el prompt original sugiere 6–10 decisiones en la simulación. Con tres actos, se propone 3–4 decisiones por acto (9–12 en total). Validar con el experto si el alcance es adecuado para el MVP.

## 9. Misconceptions esperadas (v0.2)

| ID | Misconception |
|---|---|
| `misc_first_mover` | "El primero en llegar siempre gana": absolutiza la ventaja del primero sin considerar costos ni riesgos. |
| `misc_budget_wins` | "El mayor presupuesto gana": ignora eficiencia, timing y riesgo. |
| `misc_orbit_logistics` | "La ventana orbital es un detalle logístico": ignora el costo de oportunidad y el riesgo de demora. |
| `misc_coop_always` | "Cooperar siempre es mejor": ignora los incentivos a desviarse y el riesgo de explotación. |
| `misc_fixed_value` | "El valor del asteroide es fijo y conocido": ignora la incertidumbre sobre composición y mercado. |
| `misc_info_eliminates` | "Más información elimina la incertidumbre": confunde riesgo (conocible) con ignorancia (no conocida). |
| `misc_leader_commands` | "Liderar es dar órdenes y mantener el control": ignora la confianza, la autonomía del equipo y la toma de decisiones participativa. |
| `misc_negotiation_win` | "Negociar es ganarle al otro": ignora el valor de los acuerdos duraderos y la relación. |
| `misc_survival_heroism` | "El heroísmo individual salva la misión": ignora la coordinación y la prevención de riesgos. |

## 10. Matriz de trazabilidad (principio → funcionalidad → evidencia)

| Principio (How Learning Works) | Funcionalidad | Evidencia generada |
|---|---|---|
| 1. Diferencias entre estudiantes | Selección de escenario y rol; accesibilidad WCAG 2.2 AA | Informe de equidad por cohorte/LO |
| 2. Conocimiento previo | Diagnóstico inicial + activación previa | Línea base y misconceptions activas |
| 3. Organización del conocimiento | Content Graph + tarea de mapa conceptual + casos isomorfos | Calidad del mapa y desempeño en transferencia |
| 4. Motivación | Valor / expectativa / apoyo / autonomía (botón de desafío) | Persistencia, abandono por modo, encuesta |
| 5. Dominio de skills componentes | Descomposición en 5 skills + juicio de aplicabilidad | Mastery por skill, tasa de integración |
| 6. Práctica con feedback focalizado | Feedback por criterio, dificultad adaptativa, práctica espaciada | Mejora por intento, tiempo hasta dominio |
| 7. Clima de aprendizaje | Tono inclusivo, presencia docente, privacidad percibida | Participación, intervenciones, encuesta de pertenencia |
| 8. Autodirección | Ciclo metacognitivo + calibración + pasaporte de evidencia | Calibración, calidad de reflexión, cambios de estrategia |

## 11. Supuestos y riesgos del piloto

**Supuestos (a validar):**
- La población piloto encuentra relevante y motivante el escenario espacial.
- El LO es aprendible en un ciclo corto (3–5 horas de interacción).
- El experto de dominio puede revisar claims y rúbricas en un tiempo razonable.

**Riesgos:**
- **Contenido sensible:** la muerte de astronautas y las consecuencias humanas requieren advertencia de contenido, opción de salir y revisión humana.
- **Experto:** se necesita una persona real (astrofísico, economista espacial, estratega aeroespacial), no una figura pública. El "personaje como Elon Musk" es un perfil, no un revisor.
- **Escenario especulativo:** la minería de asteroides es incipiente; debe anclarse en física y economía reales para que la transferencia sea válida.
- **Nicho:** verificar que el tema no excluya a la población piloto.
- **Complejidad de 5 actores y 3 actos:** para el MVP, considerar simplificar a 2–3 grupos y 3–4 decisiones por acto.
- **Terminología:** unificar "asteroide" / "cometa" / "cuerpo celeste".
- **Equivalencia de casos isomorfos:** la hipótesis más frágil; exigir revisión humana antes de usar casos de transferencia como evidencia de dominio.

## 12. Pendiente de resolución

- [x] Confirmación del LO v0.2 y del diseño de la simulación en tres actos.
- [x] Asignación del experto de dominio (el humano, en rol de revisor interino).
- [ ] Documentar el perfil del experto (formación, experiencia, relación con el dominio).
- [ ] Definición de la población piloto (nivel, tamaño, idioma, disciplina).
- [ ] Confirmación de que el MVP es solo texto (voz fuera).
- [ ] Restricciones de proveedor de LLM, nube y residencia de datos.
- [ ] Validación del alcance: 3–4 decisiones por acto (9–12 en total) para el MVP.

---

## 13. Perfil del experto de dominio (revisor interino)

**Revisor:** el propio humano, en su rol de experto de dominio.
**Perfil:** por documentar (formación, experiencia, relación con el dominio aeroespacial/estratégico).
**Función:** revisar y aprobar claims, rúbricas y misconceptions; revisar casos de transferencia; firmar la puerta de la Fase 0.
**Mitigación de sesgo:** se recomienda una segunda opinión externa ligera (un colega del dominio) y muestreo humano continuo en producción, según el prompt maestro.

---

*Documento generado como borrador de la Fase 0. La Fase 0 queda cerrada con la confirmación del humano en rol de experto; pendiente la documentación formal del perfil y la firma.*
