# Fase 9 · Activación del piloto

Estado: **plan** (pendiente de ejecutar).
Fecha: 2026-11-15.
Depende de: Fases 0–8 (implementadas) + kit del piloto (`piloto/`).
Responsable: equipo de producto + docente del piloto + experto de dominio.

Este documento es el **plan de activación**: cuándo, con quiénes y cómo se ejecuta
el piloto real. El diseño del protocolo está en `piloto/01-protocolo.md`; los
instrumentos en `piloto/02..05`. Aquí se ordena la ejecución.

---

## 1. Objetivo

Validar el MVP con estudiantes reales y, de paso, **calibrar el motor** con datos:
umbrales de dominio, consecuencias, precio, NPV y puntuación. Se activan **dos
superficies**:

1. **Ciclo individual** (quiz → tutor → simulación → transferencia → re-test).
2. **Competición grupal** con la capa económica y de calibración (Fase 8.1–8.5).

## 2. Hipótesis a validar

| # | Hipótesis | Evidencia |
|---|---|---|
| H1 | El motor de evidencia marca como dominantes a quienes rinden mejor en una tarea nueva (evaluación ciega). | Estado de dominio vs. evaluación ciega (Fase 6). |
| H2 | La competición grupal mejora la motivación y la negociación sin degradar el dominio individual. | Encuesta + dominio antes/después. |
| H3 | Predecir antes de ver la proyección mejora la **calibración** (predicción → realidad). | Errores de predicción por etapa. |
| H4 | Las consecuencias no monetarias (investigación, licencia, reputación) cambian el comportamiento. | Frecuencia de eventos y decisiones. |

## 3. Población y tamaño

| Parámetro | Valor |
|---|---|
| Nivel | Por definir (pendiente del humano). |
| Tamaño | **Cohorte A: 10–15** (validación interna); **Cohorte B: 20–30** (piloto). |
| Idioma | Español. |
| Grupos | 3–4 grupos de 3–5 estudiantes + relleno IA visible. |
| Criterios | Consentimiento firmado (FERPA/GDPR); acceso a la plataforma. |

## 4. Roles

| Rol | Función | Quién |
|---|---|---|
| Docente del piloto | Orquesta la competición, gate de etapa, overrides, evaluación ciega. | Por designar. |
| Experto de dominio | Revisa claims, rúbricas, umbrales y resultados. | El humano (revisor interino). |
| Operador técnico | Levanta Docker, limpia BD, supervisa la recogida de datos. | Equipo de producto. |

## 5. Calendario

| Semana | Actividad |
|---|---|
| −1 | **Ensayo general** con cohorte sintética (docente + operador). |
| 0 | Preparación (checklist de `piloto/05`), consentimientos, seudónimos. |
| 1 | Cohorte A: ciclo individual + primera competición (Travesía). |
| 2 | Cohorte A: Minado + Vuelta; encuesta post; revisión del panel docente. |
| 3 | Ajustes de calibración; limpieza de incidencias. |
| 4 | Cohorte B (si A sale bien). |
| 5–6 | Re-test +30, evaluación ciega, análisis y cierre. |

## 6. Protocolo de ejecución

### 6.1 Ensayo general (semana −1)
- Levantar Docker, limpiar BD (`docker compose down -v && docker compose up -d`).
- Crear cohorte de prueba, 3 grupos, 1 competition con rondas cortas (2/2/2).
- Recorrer: predicción → voto con confianza → disidencia → puja → acuerdo → gate.
- Verificar: ledger, pasaporte, panel docente, ranking, debrief, insignias.
- **Salida:** no se pasa a estudiantes reales si el ensayo revela bloqueos.

### 6.2 Cohorte A (semanas 1–2)
1. Bienvenida + consentimiento + seudónimos (`piloto/03`).
2. Diagnóstico inicial + encuesta pre.
3. Ciclo individual completo.
4. Competición grupal (rondas 5/5/3 por defecto), con predicción por etapa.
5. Encuesta post; registro de incidencias.
6. Re-test a +7 días.

### 6.3 Cohorte B (semana 4+)
- Repetir con 20–30 estudiantes y el LO siguiente si aplica.

## 7. Recogida de datos y artefactos

| Fuente | Artefacto | Dónde |
|---|---|---|
| Ledger append-only | `group_decision_made`, `role_prediction_made`, `role_dissent_recorded`, consecuencias | PostgreSQL (`Event`). |
| Encuestas | Valor, expectativa, pertenencia | `piloto/04-encuesta.md`. |
| Competencia | `state_json`, `RoundDecision`, predicciones, pujas, acuerdos | PostgreSQL. |
| Evaluación ciega | Rúbrica por estudiante | Docente externo. |
| Incidencias | Hoja de control | `piloto/03`, `piloto/05`. |

**Minimización:** solo se guardan seudónimos; el consentimiento define el uso.

## 8. Métricas y umbrales

Reutilizar `piloto/05-checklist-operativo.md` (criterios de éxito) y `fase-6`:

| Métrica | Umbral |
|---|---|
| Ganancia pre/post | Positiva |
| Retención a 30 días | > 60 % |
| Validez predictiva | Correlación > 0.4 |
| Falsos positivos de dominio | < 20 % |
| Kappa evaluador | ≥ 0.6 |
| Abandono por modo | < 20 % |
| **Calibración (nueva)** | Error medio de predicción a la baja entre etapas |
| **Participación en votación** | > 80 % de líneas con voto mayoritario |

## 9. Calibración del motor (lo pendiente)

Con los datos del piloto, ajustar en `competition/case.py` y el modelo de evidencia:

- `PRICE_BASE`, `PRICE_DECAY`, `PRICE_DROP_PER_TON` (mercado).
- Umbrales de consecuencias y probabilidades (explosión, ensamblado, coms).
- `SCORE_WEIGHTS` (marcador multicriterio).
- `DEATH_COST`, `DEATH_REPUTATION_HIT`, `INVESTIGATION_ROUNDS`.
- λ, `P0`, `W0` y umbrales de dominio (modelo de evidencia).
- `HOT_LINES_PER_ROUND` y `RETURN_WINDOWS` (subasta).

**Regla:** ningún umbral se cambia durante el piloto; se registra el ajuste como
decisión posterior, con su justificación.

## 10. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Contenido sensible (muertes) | Aviso, opción de salir, revisión humana (Fase 0). |
| Gate docente bloquea | `carry_over` + botón de forzar avance. |
| Grupos desbalanceados | Relleno IA visible; reordenar grupos. |
| Predicciones trampa (todos adivinan) | La predicción es por miembro y se compara individualmente. |
| LLM inestable | Fallback determinista; prov. configurable. |
| Sin datos de piloto | El ensayo general y la cohorte A acotada. |

## 11. Criterios de salida (puerta)

- [ ] Ensayo general superado sin bloqueos.
- [ ] Cohorte A completa el ciclo individual y la competición.
- [ ] Encuestas y re-test recogidos.
- [ ] Análisis de validez y calibración documentados.
- [ ] Informe con limitaciones y plan de ajuste (fase 6).

## 12. Runbook técnico (operador)

### 12.1 Ensayo general (semana −1)
```bash
# stack arriba
docker compose up -d --build

# recorrido completo con cohorte sintética (crea datos de prueba)
node piloto/ensayo_general.js
#       ^ sale con "ENSAYO GENERAL OK" o código 1 si algo falla
#       ^ volcado en piloto/ensayo_general_state.json
```
Variables opcionales: `API_URL`, `LEARNERS`, `NUM_GROUPS`, `STAGE_ROUNDS`.

### 12.2 Verificaciones y respaldo
```bash
# 1. Levantar y limpiar
docker compose down -v && docker compose up -d --build

# 2. Verificar
curl http://localhost:8000/health          # 200
curl http://localhost:3000                  # 200

# 3. Comprobar seed (5 skills, 12 ítems, simulación, transferencia)
curl http://localhost:8000/api/lo

# 4. Tests (si el entorno local no tiene pytest, usar el contenedor)
docker compose exec -T backend python -m pytest tests -q

# 5. Tras el piloto: copia de seguridad del ledger
docker compose exec -T db pg_dump -U adel adel > backup_$(date +%F).sql
```

## 13. Referencias

- `piloto/01-protocolo.md` (diseño), `02-consentimiento.md`, `03-onboarding.md`,
  `04-encuesta.md`, `05-checklist-operativo.md`.
- `fase-6-protocolo-validacion.md` (validación), `fase-8-economia-calibracion.md`
  (lo que se activa de la competición).
