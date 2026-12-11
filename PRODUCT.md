# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Estudiante**: practica con andamiaje adecuado y puede ver y cuestionar la evidencia de que domina cada objetivo de aprendizaje (LO).
- **Docente**: ve progreso del cohorte, misconceptions por grupo, alertas y calibración; puede auditar y corregir decisiones del sistema.
- **Diseñador de contenido / administrador**: define LO, claims, rúbricas y misconceptions; genera contenido con revisación humana.

## Product Purpose

Motor adaptativo único con tres superficies de práctica por LO (simulación de caso, tutor conversacional y quizzes adaptativos) sobre un Learner State Model compartido. Existe para distinguir **desempeño** de **aprendizaje**: acertar quizzes, avanzar en una simulación o conversar bien con un tutor mide desempeño dentro del sistema, no aprendizaje. El sistema debe demostrar aprendizaje con evidencia de transferencia, retención y calibración.

## Positioning

Evidencia antes que desempeño. Un motor determinista valida cada decisión de dominio; el LLM propone, el motor valida. El dominio nunca se edita directamente: se calcula desde un ledger de evidencia auditable y append-only.

## Operating Context

- Uso en aula y piloto: cohortes de 10–30 estudiantes, docente que orquesta, español.
- El docente define el LO (de una biblioteca), matricula estudiantes, asigna grupos (aleatorio con reordenación), inicia la competencia y controla el avance de etapa (gate).
- Tres superficies de práctica + una capa de evidencia + paneles de estudiante y docente.
- Competencia grupal: grupos de estudiantes compitiendo, con relleno de grupos por IA visibles. Cada ronda es un paquete de 10 líneas de decisión (Data, Talento, Propulsión, Estructura, Navegación, Comunicaciones, Centro de control, Estación, Liderazgo, Insumos) que se vota por mayoría; tres etapas (Travesía, Minado, Vuelta) con rondas configurables y consecuencias deterministas.

## Capabilities and Constraints

- **Quiz adaptativo** con confianza declarada; ítems etiquetados por skill, dificultad y misconception.
- **Tutor conversacional** con andamiaje decreciente, teach-back y detección de misconceptions.
- **Simulación de caso** en tres actos con variables críticas deterministas y predicción de consecuencias.
- **Transferencia** con casos isomorfos y re-test diferido (+2/+7/+30 días).
- **Evidence Engine**: ledger append-only, estados de dominio (Expuesto → Practicado → Demostrado → Transferido → Retenido → Dominado), calibración confianza–exactitud, integridad y repaso espaciado.
- **Panel estudiante**: pasaporte de evidencia, checklist de progreso, antes/después, botón de desafío, reflexión.
- **Panel docente**: cohorte, alertas, misconceptions por grupo, detalle por estudiante, overrides con justificación.
- **Restricciones**: el LLM nunca modifica variables críticas ni el mastery; todo output del LLM pasa validación de esquema JSON; minimización de datos, consentimiento explícito, WCAG 2.2 AA; el estudiante es un usuario potencialmente adversario (anti prompt injection).
- **Pendiente**: voz (STT/TTS), LTI 1.3/xAPI, autoría de LOs con LLM, persistencia del estado de competición en caliente.

## Brand Commitments

- Referencia de formato: *Leadership Simulation: Patient Zero* (Harvard Business Publishing). Solo formato; no se copian assets, texto, mecánicas ni guiones.
- Base pedagógica: los 8 principios de *How Learning Works* (2.ª ed.) y Evidence-Centered Design.
- No hay identidad visual previa aprobada; el rediseño visual está en curso.

## Evidence on Hand

- Documentación de diseño: `fase-0-alineacion.md`, `fase-1-lo-pack.md`, `fase-1-modelo-evidencia.md`, `fase-1-bd-wireframes.md`, `fase-6-protocolo-validacion.md`, `fase-7-orquestacion.md`.
- Kit de piloto: `piloto/` (protocolo, consentimiento, onboarding, encuesta, checklist).
- Código: `backend/` (FastAPI + Evidence Engine + CompetitionRuntime), `frontend/` (Next.js), `prisma/schema.prisma`.
- No hay resultados de piloto reales todavía; no inventar métricas.

## Product Principles

1. Pedagogía primero, tecnología después: cada funcionalidad se justifica con un principio de aprendizaje y la evidencia que genera.
2. El LLM propone; el motor determinista valida. El mastery nunca se edita directamente.
3. Sin éxito declarado sin evidencia: se distingue lo probado, lo supuesto y lo no sabido.
4. El estudiante puede ver y cuestionar la evidencia de su dominio; el docente puede auditarla y corregirla.
5. Simplicidad auditable: reglas simples y versionadas antes que complejidad estadística prematura.

## Accessibility & Inclusion

- WCAG 2.2 AA (verificado con axe y Lighthouse en el estado actual).
- Modo claro y oscuro, `prefers-reduced-motion` respetado.
- Minimización de datos y consentimiento explícito (FERPA/GDPR).
