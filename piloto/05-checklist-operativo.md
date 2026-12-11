# Piloto — Checklist operativo

## Semana 0: Preparación

- [ ] Definir la población piloto (nivel, tamaño, idioma, disciplina).
- [ ] Designar al docente del piloto y al experto de dominio.
- [ ] Levantar el sistema en Docker (`docker compose up --build`).
- [ ] Limpiar la base de datos (`docker compose down -v && docker compose up -d`).
- [ ] Verificar el alta del LO Pack (5 skills, 12 ítems, simulación, transferencia).
- [ ] Probar el flujo completo con un estudiante de prueba.
- [ ] Preparar los consentimientos y las encuestas.
- [ ] Configurar la recogida de datos (ledger + encuestas).

## Semana 1: Ejecución

- [ ] Sesión de bienvenida y consentimiento.
- [ ] Diagnóstico inicial + encuesta pre.
- [ ] Ciclo completo: quiz, tutor, simulación, transferencia.
- [ ] Encuesta post.
- [ ] Registro de incidencias.

## Semana 2: Seguimiento

- [ ] Resolver incidencias.
- [ ] Revisar el panel docente (alertas, misconceptions).
- [ ] Aplicar overrides si son necesarios.
- [ ] Preparar el re-test a +7 días.

## Semana 4–5: Retención y cierre

- [ ] Re-test diferido a +30 días.
- [ ] Encuesta de retención (opcional).
- [ ] Evaluación ciega por el docente (tarea nueva).
- [ ] Calibración del evaluador LLM con jueces humanos.
- [ ] Análisis de validez predictiva y falsos positivos.

## Entregables del piloto

- [ ] Informe de validación con resultados, limitaciones y decisiones de ajuste.
- [ ] Dataset anonimizado (si se autoriza).
- [ ] Lecciones aprendidas y plan de ajuste.

## Criterios de éxito

| Métrica | Umbral orientativo |
|---|---|
| Ganancia pre/post | Positiva y significativa |
| Retención a 30 días | > 60% |
| Validez predictiva | Correlación > 0.4 con evaluación ciega |
| Falsos positivos de dominio | < 20% |
| Concordancia del evaluador | Kappa ≥ 0.6 |
| Abandono por modo | < 20% |
