# Fase 6 — Protocolo de piloto y validación

**Estado:** Borrador v0.1 — pendiente de ejecutar con datos reales.
**Fecha:** 2026-11-13
**Responsable:** Equipo de producto + docente del piloto + experto de dominio.

> **Aviso:** este documento define el protocolo. Los resultados del piloto real no existen todavía. La demo `backend/demo_fase6.py` usa datos **sintéticos** y no debe citarse como evidencia.

---

## 1. Objetivo del piloto

Validar la **hipótesis principal**: los estudiantes que el motor de evidencia marca como dominantes rinden mejor en una tarea nueva, evaluada por un docente ciego al sistema, que los marcados únicamente por desempeño en las actividades de la plataforma.

## 2. Población y tamaño

| Parámetro | Valor |
|---|---|
| Nivel | Por definir (pendiente del humano). |
| Tamaño | 10–30 estudiantes (piloto acotado). |
| Idioma | Español. |
| Disciplina | Por definir. |
| Criterios de inclusión | Estudiantes del nivel objetivo con consentimiento informado. |
| Exclusión | Sin consentimiento; sin acceso a la plataforma. |

## 3. Diseño

- **Pre/post** por LO, con ganancia media.
- **Retención a 30 días** (métrica principal); ampliar a 60 y 90 si el piloto lo permite.
- **Encuesta** de valor, expectativa y pertenencia (escala Likert 1–5).
- **Evaluación ciega**: un docente evalúa una tarea nueva sin conocer el estado de dominio asignado por el sistema.

## 4. Instrumentos

| Instrumento | Qué mide | Fuente |
|---|---|---|
| Diagnóstico inicial | Modelo mental previo y misconceptions | `DiagnosticResponse` |
| Quiz adaptativo | Reconocimiento y misconceptions | `adaptive_quiz` |
| Simulación | Aplicación guiada y predicción | `simulation` |
| Tutor + teach-back | Explicación propia | `tutor` |
| Caso de transferencia | Transferencia sin ayuda | `transfer_case` |
| Re-test diferido | Retención | `retest` |
| Encuesta | Valor, expectativa, pertenencia | `survey` |
| Evaluación ciega | Desempeño en tarea nueva | docente externo |

## 5. Calibración del evaluador LLM

- **Muestra:** al menos 20 explicaciones.
- **Jueces:** al menos 2 docentes humanos, ciegos al sistema.
- **Métrica:** kappa de Cohen entre el evaluador LLM y cada juez, y entre los jueces.
- **Umbral inicial:** kappa ≥ 0.6.
- **Acción si no se alcanza:** revisar la rúbrica, re-entrenar con ejemplos y repetir.
- **Producción:** muestreo humano continuo (5–10% de las evaluaciones).

## 6. Análisis de validez predictiva

- Correlación entre el estado de dominio del sistema y la evaluación ciega del docente.
- Exactitud de la clasificación (dominante / no dominante).
- Tasa de falsos positivos: marcados como Dominados que fallan la evaluación ciega.
- Tasa de falsos negativos: marcados como no dominantes que aprueban la evaluación ciega.

## 7. Métricas de éxito

| Métrica | Definición |
|---|---|
| Ganancia pre/post | `post_score - pre_score` por LO. |
| Retención a 30 días | Estado Retenido/Dominado mantenido. |
| Validez predictiva | Correlación y exactitud vs. evaluación ciega. |
| Falsos positivos de dominio | Dominados que fallan la evaluación ciega. |
| Tiempo hasta dominio | Días desde el diagnóstico hasta Dominado. |
| Resolución de misconceptions | Misconceptions activas que se resuelven. |
| Brecha de calibración | Brecha media móvil por estudiante. |
| Dependencia de pistas | Nivel de ayuda medio por sesión. |
| Concordancia evaluador | Kappa de Cohen con jueces humanos. |
| Abandono por modo | Sesiones abandonadas por modo. |
| Equidad | Métricas por subgrupo (agregadas y con consentimiento). |

## 8. Procedimiento

1. **Reclutamiento y consentimiento.**
2. **Línea base:** diagnóstico inicial + encuesta.
3. **Intervención:** ciclo completo (quiz, tutor, simulación, transferencia).
4. **Post:** quiz final + encuesta.
5. **Retención:** re-test a +30 días.
6. **Evaluación ciega:** tarea nueva evaluada por el docente ciego.
7. **Calibración del evaluador:** muestra de explicaciones evaluadas por jueces.
8. **Análisis:** ganancia, retención, validez predictiva, falsos positivos, equidad.
9. **Informe:** resultados, limitaciones y decisiones de ajuste.

## 9. Limitaciones previstas

- Muestra pequeña (10–30); potencia estadística limitada.
- El escenario espacial puede no generalizar a otras disciplinas.
- La equivalencia de los casos de transferencia no está validada con el experto.
- El evaluador LLM puede tener sesgos no detectados con muestras pequeñas.
- La retención a 30 días es corta; el aprendizaje real puede medirse mejor a 60–90 días.

## 10. Decisiones de ajuste (a tomar tras el piloto)

- Ajustar pesos y umbrales del ledger según los datos.
- Revisar la rúbrica y el evaluador según la calibración.
- Ampliar o recortar el alcance de la simulación.
- Definir el primer LO del escalamiento siguiente.
- Decidir si se avanza a la integración LMS (LTI 1.3, xAPI).

---

*Borrador de la Fase 6. El protocolo está listo; faltan los datos reales del piloto.*
