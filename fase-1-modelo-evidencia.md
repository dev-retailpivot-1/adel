# Fase 1 — Modelo de evidencia y contrato de eventos

**Estado:** Borrador v0.1 — pendiente de revisión del humano en rol de experto de dominio.
**Fecha:** 2026-11-12
**Depende de:** `fase-1-lo-pack.md` (LO, skills, claims, rúbrica, misconceptions).

> **Fase 7 (diseñada, sin implementar):** se añade **evidencia grupal uniforme** (todos los miembros de un grupo reciben la misma evidencia de una decisión grupal) y eventos de competición (`group_decision_made`, `consensus_reached`, `stage_advanced`). Ver [`fase-7-orquestacion.md`](./fase-7-orquestacion.md).

---

## 1. Resumen

Este documento define el **Evidence Engine**: el ledger append-only de evidencia, el cálculo de mastery, los estados de dominio, la calibración, el detector de integridad, el agendador de repaso espaciado y el evaluador con rúbrica. Incluye el **contrato de eventos** estándar que alimenta el ledger.

**Principio rector:** el mastery se calcula siempre a partir del ledger; nunca se edita directamente. Todo cambio de estado debe poder explicarse en lenguaje natural con la evidencia que lo causó.

---

## 2. Ledger de evidencia (append-only)

### 2.1 Esquema de cada entrada

```json
{
  "event_id": "evt_01JZQ7...",
  "event_type": "evidence_recorded",
  "learner_id": "stu_123",
  "lo_id": "lo_asteroid_01",
  "skill_id": "skill_orbital_timing",
  "source": "adaptive_quiz",
  "session_id": "sess_9f2",
  "timestamp": "2026-11-12T22:10:00-03:00",
  "evidence_type": "reconocimiento",
  "help_level": 0,
  "result": "correct",
  "confidence_declared": 0.85,
  "detection_confidence": 0.9,
  "context": {
    "mode": "adaptive_quiz",
    "item_id": "q1",
    "difficulty": "baja",
    "misconception_id": null,
    "act": null
  },
  "weight": 1.0,
  "explanation": "Respuesta correcta sin ayuda en ítem de ventana orbital."
}
```

### 2.2 Campos obligatorios del ledger

| Campo | Tipo | Descripción |
|---|---|---|
| `event_id` | string (UUID) | Identificador único e inmutable. |
| `event_type` | string | Tipo de evento (ver contrato, §9). |
| `learner_id` | string | Estudiante. |
| `lo_id` | string | Objetivo de aprendizaje. |
| `skill_id` | string | Skill componente. |
| `source` | string | Modo: `adaptive_quiz`, `simulation`, `tutor`, `transfer_case`, `retest`, `oral_defense`, `real_world`. |
| `session_id` | string | Sesión de origen. |
| `timestamp` | string (ISO 8601) | Marca de tiempo con zona horaria. |
| `evidence_type` | string | `reconocimiento`, `aplicacion_guiada`, `explicacion_propia`, `transferencia`, `retencion`, `calibracion`, `defensa_oral`, `aplicacion_real`. |
| `help_level` | integer | 0 (sin pistas), 1, 2, 3+ (tres o más). |
| `result` | string | `correct`, `incorrect`, `partial`. |
| `confidence_declared` | number (0–1) | Confianza declarada antes de la respuesta. |
| `detection_confidence` | number (0–1) | Confianza del sistema en la detección. |
| `context` | object | Detalles del ítem, acto, misconception, etc. |
| `weight` | number | Peso calculado (ver §3). |
| `explanation` | string | Explicación en lenguaje natural de la evidencia. |

**Regla:** el ledger es **append-only**. No se borra ni se modifica entradas. Las correcciones se hacen con nuevas entradas (ej. `teacher_override_applied`).

---

## 3. Tipos de evidencia y pesos

### 3.1 Tipos de evidencia

| Tipo | Ejemplo | Fuente típica |
|---|---|---|
| `reconocimiento` | Quiz adaptativo | `adaptive_quiz` |
| `aplicacion_guiada` | Decisiones en simulación con andamiaje | `simulation` |
| `explicacion_propia` | Teach-back evaluado con rúbrica | `tutor` |
| `transferencia` | Caso isomorfo inédito sin ayuda | `transfer_case` |
| `retencion` | Re-test diferido (+2, +7, +30 días) | `retest` |
| `calibracion` | Brecha confianza–exactitud | `adaptive_quiz`, `simulation` |
| `defensa_oral` | 2–3 min justificando la decisión más difícil | `oral_defense` |
| `aplicacion_real` | Micro-tarea fuera de la plataforma con reflexión | `real_world` |

### 3.2 Pesos (parámetros iniciales a calibrar)

```
evidence_weight = help_factor × context_multiplier
```

| Factor | Valor | Condición |
|---|---|---|
| `help_factor` | 1.0 | Sin pistas (`help_level = 0`). |
| | 0.6 | Una pista (`help_level = 1`). |
| | 0.3 | Dos pistas (`help_level = 2`). |
| | 0.1 | Tres o más (`help_level ≥ 3`). |
| `context_multiplier` | 1.5 | Transferencia (caso isomorfo). |
| | 1.3 | Retención diferida. |
| | 1.2 | Decisión de alto riesgo. |
| | 1.0 | Otro contexto. |

**Todos los pesos y multiplicadores viven en configuración versionada** (no hardcodeados) para poder ajustarlos con datos sin tocar código.

---

## 4. Cálculo de mastery por skill

### 4.1 Puntaje continuo (0–1)

```
skill_score(s) = (Σ_i w_i × r_i × c_i + P0 × W0) / (Σ_i w_i × r_i + W0)
```

| Símbolo | Significado | Valor inicial |
|---|---|---|
| `w_i` | `evidence_weight` de la evidencia `i` (help_factor × context_multiplier). | según §3 |
| `r_i` | Decaimiento por recencia: `exp(-λ × días_desde_i)`. | λ = 0.01 (vida media ~69 días) |
| `c_i` | 1 si `result = correct`, 0 si `incorrect`, 0.5 si `partial`. | — |
| `P0` | Creencia previa de dominio. | 0.2 |
| `W0` | Fuerza de la previa (equivalente a 2 evidencias neutrales). | 2 |

**Uso:** el `skill_score` alimenta la adaptación (dificultad del quiz, nivel de andamiaje del tutor, decisiones de la simulación). No define el estado de dominio por sí solo.

### 4.2 Estado de dominio (discreto, por skill)

El estado se deriva de la **presencia de tipos de evidencia** en el ledger, no del puntaje. Las condiciones son **acumulativas**:

| Estado | Condición (acumulativa) |
|---|---|
| **Expuesto** | Diagnóstico inicial realizado **y** contenido visto. |
| **Practicado** | Expuesto **y** ≥1 evidencia de `reconocimiento` correcta **y** ≥1 evidencia de `aplicacion_guiada` correcta. |
| **Demostrado** | Practicado **y** ≥1 evidencia de aplicación sin ayuda (`help_level ≤ 1`) correcta **y** ≥1 `explicacion_propia` aprobada por rúbrica. |
| **Transferido** | Demostrado **y** ≥1 caso de `transferencia` isomorfo correcto **sin ayuda** (`help_level = 0`). |
| **Retenido** | Transferido **y** ≥1 `retencion` diferido (mínimo +7 días) correcto sin ayuda. |
| **Dominado** | Retenido **y** `calibration_gap ≤ 0.2` **y** sin alertas de integridad sin resolver. |

### 4.3 Estado del LO

El estado del LO se deriva de los estados de sus 5 skills:

- **LO Dominado:** las 5 skills están en **Dominado**.
- **LO Transferido:** las 5 skills están al menos en **Transferido**.
- **LO Retenido:** las 5 skills están al menos en **Retenido**.
- **LO Demostrado:** las 5 skills están al menos en **Demostrado**.
- **LO Practicado:** las 5 skills están al menos en **Practicado**.
- **LO Expuesto:** en otro caso.

**Nota:** la agregación por mínimo (conservadora) es una decisión de diseño a confirmar con el experto.

---

## 5. Reglas de transición

| Regla | Descripción |
|---|---|
| T1 | Al añadir evidencia, se recalcula el estado de la skill y del LO. |
| T2 | Si el estado sube, se emite `mastery_state_changed` con la explicación y la evidencia que lo causó. |
| T3 | Si el estado baja (p. ej., fallo en re-test), se degrada **un nivel** y se reprograma el repaso. |
| T4 | Un fallo en re-test diferido degrada el estado un nivel y reprograma el repaso. |
| T5 | Las alertas de integridad sin resolver impiden el estado **Dominado**. |
| T6 | El docente puede hacer `teacher_override_applied` con justificación registrada; el estudiante puede solicitar revisión. |
| T7 | Todo cambio de estado genera una explicación en lenguaje natural con los `event_id` de la evidencia. |

### 5.1 Explicaciones en lenguaje natural (ejemplos)

- **Subida:** "Subiste a **Demostrado** en `skill_orbital_timing` porque resolviste la aplicación sin ayuda (evt_01J...) y tu explicación fue aprobada con la rúbrica (evt_01K...)."
- **Bajada:** "Bajaste a **Practicado** en `skill_risk_cost` porque fallaste el re-test diferido (evt_01L...). Se reprogramó tu repaso para el 2026-11-19."

---

## 6. Módulo de calibración

| Concepto | Definición |
|---|---|
| `confidence_declared` | Confianza del estudiante antes de responder (0–1). |
| `accuracy` | 1 si la respuesta es correcta, 0 si es incorrecta. |
| `calibration_gap` | `|confidence_declared − accuracy|` en una ventana móvil de las últimas 10 respuestas clave. |
| `high_confidence_error` | `confidence_declared ≥ 0.8` **y** `accuracy = 0`. **Señal de misconception más prioritaria.** |
| Umbral aceptable | `calibration_gap ≤ 0.2` (parámetro a calibrar). |

**Acción adaptativa:** si se detecta `high_confidence_error` sobre una misconception, el sistema la prioriza en el quiz, la conversación del tutor y la simulación.

---

## 7. Detector de integridad

| Señal | Descripción | Acción |
|---|---|---|
| Tiempos anómalos | Respuestas demasiado rápidas o lentas para el ítem. | Marcar `integrity_flag_raised`; reducir peso de la evidencia. |
| Similitud con ayuda externa | Respuestas idénticas a las de herramientas de IA externas. | Marcar `integrity_flag_raised`; exigir defensa oral o caso inédito. |
| Prompt injection | Intentos de manipular al tutor o al evaluador. | Registrar `integrity_flag_raised`; **sin penalización automática**. |
| Extracción de respuestas | Intentos de extraer la respuesta del sistema. | Registrar `integrity_flag_raised`; el tutor no entrega la respuesta. |

**Principio:** la evidencia obtenida con mucha ayuda o con patrones anómalos **pesa menos**, pero no se elimina. La defensa oral, los casos inéditos y la explicación propia son el contrapeso.

---

## 8. Agendador de repaso espaciado

| Concepto | Definición |
|---|---|
| Calendario | Re-test a **+2**, **+7** y **+30** días desde la última evidencia correcta. |
| Interleaving | Los ítems de repaso se entrelazan con los de otros LO. |
| Contenido del re-test | Ítems paralelos (misma skill, misma dificultad, distinta superficie). |
| Fallo en re-test | Degrada el estado un nivel y reprograma el repaso. |
| Estado Retenido | Requiere re-test a **+7 días** como mínimo. |

**Regla:** el agendador solo usa el ledger; nunca decide por fuera de él.

---

## 9. Evaluador con rúbrica (LLM)

| Elemento | Definición |
|---|---|
| Función | Evaluar explicaciones propias (teach-back), defensa oral y recomendaciones finales con la rúbrica de 5 criterios. |
| Salida | JSON con `score` (0–3 por criterio), `justification` y `detected_misconception`. |
| Validación | Calibración contra **≥2 jueces humanos** en una muestra; concordancia medida con **kappa de Cohen ≥ 0.6** como umbral inicial. |
| Producción | Muestreo humano continuo para monitorear la concordancia. |
| Guardarraíl | El evaluador **nunca** modifica variables críticas ni el mastery; solo propone evidencia que el motor valida. |

### 9.1 Esquema de salida del evaluador

```json
{
  "event_id": "evt_01M...",
  "evaluator_version": "rubric_v1",
  "scores": {
    "criteria_1": 2,
    "criteria_2": 3,
    "criteria_3": 1,
    "criteria_4": 2,
    "criteria_5": 2
  },
  "overall": "approved",
  "justification": "El estudiante explicita criterios y usa restricciones técnicas, pero el razonamiento competitivo es superficial.",
  "detected_misconception": "misc_first_mover",
  "confidence": 0.78
}
```

---

## 10. Contrato de eventos

### 10.1 Eventos estándar

| # | `event_type` | Descripción |
|---|---|---|
| 1 | `quiz_answer_submitted` | Respuesta a un ítem del quiz. |
| 2 | `confidence_declared` | Confianza declarada antes de responder. |
| 3 | `simulation_decision_made` | Decisión en la simulación. |
| 4 | `simulation_prediction_made` | Predicción de consecuencias antes de revelar el resultado. |
| 5 | `simulation_branch_entered` | Entrada a una rama de la simulación. |
| 6 | `tutor_hint_requested` | Solicitud de pista al tutor. |
| 7 | `tutor_scaffold_level_changed` | Cambio en el nivel de andamiaje. |
| 8 | `teachback_completed` | Teach-back completado. |
| 9 | `misconception_detected` | Detección de una misconception. |
| 10 | `transfer_case_completed` | Caso de transferencia completado. |
| 11 | `retest_completed` | Re-test diferido completado. |
| 12 | `evidence_recorded` | Entrada en el ledger de evidencia. |
| 13 | `mastery_state_changed` | Cambio de estado de dominio. |
| 14 | `lo_mastered` | LO alcanzó el estado Dominado. |
| 15 | `integrity_flag_raised` | Alerta de integridad. |
| 16 | `teacher_alert_created` | Alerta para el docente. |
| 17 | `teacher_override_applied` | Override docente con justificación. |

### 10.2 Campos obligatorios de todo evento

`event_type`, `learner_id`, `lo_id`, `skill_id`, `source`, `session_id`, `timestamp`.

### 10.3 Ejemplo de evento

```json
{
  "event_type": "misconception_detected",
  "learner_id": "stu_123",
  "lo_id": "lo_asteroid_01",
  "skill_id": "skill_orbital_timing",
  "misconception_id": "misc_orbit_logistics",
  "source": "adaptive_quiz",
  "confidence_declared": 0.9,
  "detection_confidence": 0.82,
  "session_id": "sess_9f2",
  "timestamp": "2026-11-12T22:10:00-03:00"
}
```

### 10.4 Regla adaptativa de ejemplo

> Si `misconception_detected(M)`: el tutor la aborda de forma socrática en la próxima conversación; la simulación inserta una variante que la pone a prueba; el quiz prioriza ítems sobre M; la skill asociada baja de estado hasta nueva evidencia.

---

## 11. Relación con los 8 principios

| Principio | Mecanismo en el Evidence Engine |
|---|---|
| 1. Diferencias | Los pesos y umbrales se ajustan por subgrupo con consentimiento; informe de equidad. |
| 2. Conocimiento previo | El diagnóstico inicial alimenta el estado Expuesto y las misconceptions activas. |
| 3. Organización del conocimiento | El Content Graph ordena las skills y los casos isomorfos. |
| 4. Motivación | El botón de desafío y el progreso visible por skill. |
| 5. Dominio de skills | Estados por skill y condiciones de integración. |
| 6. Práctica con feedback | El ledger registra la respuesta al feedback y la mejora por intento. |
| 7. Clima de aprendizaje | El tono del tutor y las alertas docentes se derivan del estado. |
| 8. Autodirección | El módulo de calibración y el pasaporte de evidencia. |

---

## 12. Pendiente de resolución

- [ ] Revisión del humano (experto interino) del modelo de evidencia.
- [ ] Confirmar la agregación del estado del LO (mínimo vs. ponderado).
- [ ] Calibrar λ (recencia), `P0`, `W0` y los umbrales con datos del piloto.
- [ ] Definir los ítems paralelos para los re-tests (+2, +7, +30).
- [ ] Diseñar la explicación en lenguaje natural de cada cambio de estado.
- [ ] Siguiente entregable de Fase 1: esquema de base de datos + wireframes de los tres paneles.

---

*Borrador de la Fase 1. No debe usarse como evidencia de aprendizaje hasta ser aprobado por el humano en rol de experto de dominio.*
