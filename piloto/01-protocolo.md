# Piloto — Protocolo operativo

**Sistema:** Adaptive Learning System (MVP)
**LO:** Minería de asteroide cercano — decisión estratégica bajo incertidumbre
**Versión:** 1.0 · 2026-11-13

---

## 1. Objetivo

Validar la **hipótesis principal**: los estudiantes que el motor de evidencia marca como dominantes rinden mejor en una tarea nueva, evaluada por un docente ciego al sistema, que los marcados por desempeño en la plataforma.

## 2. Diseño

| Elemento | Descripción |
|---|---|
| Diseño | Pre/post con retención a 30 días |
| Población | 10–30 estudiantes (nivel por definir) |
| Idioma | Español |
| Intervención | Ciclo completo: quiz → tutor → simulación → transferencia → re-test |
| Evaluación ciega | Tarea nueva evaluada por un docente que no conoce el estado asignado |
| Calibración | Evaluador LLM contra ≥2 jueces humanos (kappa de Cohen ≥ 0.6) |

## 3. Instrumentos

1. **Consentimiento informado** (`02-consentimiento.md`).
2. **Onboarding del estudiante** (`03-onboarding.md`).
3. **Encuesta de valor, expectativa y pertenencia** (`04-encuesta.md`).
4. **Checklist operativo** (`05-checklist-operativo.md`).

## 4. Flujo del estudiante

```
1. Consentimiento
2. Diagnóstico inicial (modelo mental + contenido)
3. Quiz adaptativo (con confianza declarada)
4. Tutor conversacional (andamiaje decreciente + teach-back)
5. Simulación de caso (3 actos, 11 decisiones)
6. Caso de transferencia isomorfo (sin ayuda)
7. Encuesta post
8. Re-test a +7 y +30 días
```

## 5. Métricas

| Métrica | Definición | Fuente |
|---|---|---|
| Ganancia pre/post | `post_score - pre_score` | Encuesta + quiz |
| Retención a 30 días | Estado Retenido/Dominado mantenido | Ledger |
| Validez predictiva | Correlación con evaluación ciega | Docente ciego |
| Falsos positivos | Dominados que fallan la evaluación ciega | Docente ciego |
| Tiempo hasta dominio | Días desde diagnóstico a Dominado | Ledger |
| Resolución de misconceptions | Misconceptions resueltas | Ledger |
| Brecha de calibración | Brecha media móvil | Ledger |
| Concordancia evaluador | Kappa con jueces | Calibración |
| Abandono por modo | Sesiones abandonadas | Logs |

## 6. Análisis

- **Validez predictiva:** correlación y exactitud del estado de dominio vs. evaluación ciega.
- **Falsos positivos:** Dominados que fallan la evaluación ciega.
- **Falsos negativos:** No dominantes que aprueban la evaluación ciega.
- **Equidad:** métricas agregadas por subgrupo (con consentimiento).

## 7. Limitaciones previstas

- Muestra pequeña (10–30): potencia limitada.
- El escenario espacial puede no generalizar.
- Equivalencia de casos de transferencia sin validar con el experto.
- Evaluador LLM sin calibrar con jueces humanos.
- Retención a 30 días es corta.

## 8. Decisión tras el piloto

Con los resultados, decidir:
- Ajustar pesos, umbrales y calendario de repaso.
- Revisar la rúbrica y el evaluador.
- Ampliar o recortar el alcance de la simulación.
- Definir el siguiente LO y el plan de escalamiento.

---

*Documento de planificación. Los resultados reales se registrarán en el informe de validación.*
