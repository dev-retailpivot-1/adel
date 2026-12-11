# Backend — Adaptive Learning System (Fase 2: Núcleo)

Implementación del **Evidence Engine** y del **runtime de quizzes** del MVP, con el contrato de eventos y el wrapper LLM con validación de esquema.

## Estructura

```
backend/
├── app/
│   ├── config.py                 # Configuración (env)
│   ├── main.py                   # App FastAPI
│   ├── db.py                     # Modelos SQLAlchemy (PostgreSQL + pgvector)
│   ├── db_ledger.py              # Ledger respaldado en PostgreSQL
│   ├── db_init.py                # Creación de tablas + seed del LO Pack
│   ├── evidence_engine/
│   │   ├── ledger.py             # Ledger append-only (interfaz)
│   │   ├── mastery.py            # Puntaje y estados de dominio
│   │   ├── calibration.py        # Brecha confianza–exactitud
│   │   ├── integrity.py          # Detector de integridad
│   │   └── scheduler.py          # Repaso espaciado (+2/+7/+30)
│   ├── quiz/
│   ├── llm/
│   ├── tutor/
│   ├── simulation/
│   ├── competition/             # Fase 7.2: CompetitionRuntime, agentes IA
│   ├── panels/
│   ├── validation/
│   └── api/
├── tests/
├── demo_fase2.py … demo_fase6.py # Demos E2E por fase
├── Dockerfile
├── requirements.txt
└── .env.example
```

## LLM configurable

El tutor y el evaluador usan un cliente LLM configurable por `LLM_PROVIDER`:

| Proveedor | Variable | Base URL | Modelo por defecto |
|---|---|---|---|
| `longcat` | `LLM_API_KEY` | `https://api.longcat.chat/openai/v1` | `LongCat-2.0` |
| `openai` | `LLM_API_KEY` | `https://api.openai.com/v1` | `gpt-4o-mini` |
| `anthropic` | `LLM_API_KEY` | `https://api.anthropic.com` | `claude-sonnet-4-20250514` |
| `mock` | — | — | respuestas predefinidas (tests) |

Ejemplo en `.env`:

```bash
LLM_PROVIDER=longcat
LLM_API_KEY=ak_...
LLM_MODEL=LongCat-2.0
```

**Seguridad:** el `.env` está en `.gitignore`. Nunca commitear la clave.

Todos los outputs del LLM pasan por validación de esquema JSON; si fallan, se degrada a un fallback seguro (sin revelar la respuesta).

## Persistencia

- Sin `DATABASE_URL`: ledger en memoria (demos y tests).
- Con `DATABASE_URL`: ledger en PostgreSQL (`PostgresLedger`), con las mismas garantías append-only.
- El esquema canónico está en [`prisma/schema.prisma`](../prisma/schema.prisma); la implementación usa SQLAlchemy.
- El seed carga el LO Pack (5 skills, 9 misconceptions, 12 ítems, casos de simulación y transferencia, configuración versionada).

## Puesta en marcha

```bash
# 1. Crear entorno virtual
python -m venv .venv
source .venv/Scripts/activate  # Windows
# source .venv/bin/activate    # macOS/Linux

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar entorno
cp .env.example .env

# 4. Ejecutar la demo de la Fase 2
python demo_fase2.py

# 5. Ejecutar las pruebas
pytest

# 6. Levantar la API
uvicorn app.main:app --reload
```

## Demo de la Fase 2 (puerta de salida)

`python demo_fase2.py` recorre el ciclo completo: diagnóstico → quiz con confianza declarada → simulación → teach-back → transferencia → retención → **Dominado**, mostrando cada cambio de estado con su evidencia.

## Principios de diseño

- **El LLM propone; el motor valida.** Todo output del LLM pasa por validación de esquema JSON.
- **Ledger append-only.** El mastery se calcula siempre a partir del ledger; nunca se edita directamente.
- **Estados acumulativos.** Cada estado de dominio requiere el anterior + evidencia nueva.
- **Sin penalización automática.** La integridad reduce el peso de la evidencia, no la elimina.

## Estado

- **137 pruebas automatizadas** (mastery, quiz, guardarraíles, adversariales, API, tutor, teach-back, simulación, transferencia, paneles, validación, modelos de competición, CompetitionRuntime, endpoints de competición, persistencia y reconstrucción).
- **Demo Fase 2**: `python demo_fase2.py` recorre diagnóstico → quiz → teach-back → transferencia → retención → **Dominado**.
- **Demo Fase 3**: `python demo_fase3.py` muestra al tutor retomando una misconception del quiz y resolviéndola.
- **Demo Fase 4**: `python demo_fase4.py` ejecuta el ciclo completo (quiz → tutor → simulación → transferencia → re-test) y el LO llega a **Dominado**.
- **Demo Fase 5**: `python demo_fase5.py` muestra el pasaporte de evidencia, el botón de desafío, la reflexión y el panel docente con alertas y overrides.
- **Demo Fase 6**: `python demo_fase6.py` genera un informe de validación con datos sintéticos (kappa, validez predictiva, falsos positivos).
- **Demo Fase 7**: `python demo_fase7.py` ejecuta una competencia grupal (consenso, carry-over, agente IA, gate docente).

## API (resumen)

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Estado + tipo de base de datos |
| `GET` | `/api/lo` | LO con skills |
| `GET` | `/api/learner/{id}/state` | Estado por skill |
| `GET` | `/api/learner/{id}/passport` | Pasaporte de evidencia |
| `POST` | `/api/quiz/{lo}/diagnostic` | Marca diagnóstico |
| `POST` | `/api/quiz/{lo}/content-viewed` | Marca contenido visto |
| `POST` | `/api/quiz/{lo}/answer` | Respuesta + confianza |
| `POST` | `/api/tutor/session/start` | Inicia sesión de tutor |
| `POST` | `/api/tutor/{id}/message` | Mensaje al tutor (LLM real) |
| `POST` | `/api/tutor/{id}/teachback` | Teach-back evaluado |
| `POST` | `/api/evaluator/evaluate` | Evalúa una explicación |
| `POST` | `/api/simulation/{lo}/start` | Inicia simulación |
| `GET` | `/api/simulation/{id}/decision` | Decisión actual |
| `POST` | `/api/simulation/{id}/decision` | Decisión + predicción |
| `POST` | `/api/transfer/{lo}/start` | Inicia caso de transferencia |
| `POST` | `/api/transfer/{id}/submit` | Envía decisiones del caso |
| `POST` | `/api/learner/reflection` | Reflexión metacognitiva |
| `POST` | `/api/learner/challenge` | Botón de desafío |
| `GET` | `/api/teacher/cohort` | Cohorte |
| `GET` | `/api/teacher/alerts` | Alertas |
| `GET` | `/api/teacher/student/{id}` | Detalle del estudiante |
| `POST` | `/api/teacher/override` | Override con justificación |
| `POST` | `/api/teacher/cohort` | Crear cohorte (Fase 7) |
| `GET` | `/api/teacher/cohorts` | Lista de cohortes |
| `POST` | `/api/teacher/cohort/{id}/groups` | Asignar grupos aleatorios |
| `POST` | `/api/teacher/competition/start` | Iniciar competición |
| `GET` | `/api/competition/{id}` | Estado de la competición |
| `GET` | `/api/competition/{id}/decision` | Decisión actual con opciones |
| `GET` | `/api/learner/{id}/competition` | Competición del estudiante |
| `POST` | `/api/competition/{id}/propose` | Proponer opción (grupo) |
| `POST` | `/api/competition/{id}/confirm` | Confirmar propuesta |
| `POST` | `/api/competition/{id}/reject` | Rechazar propuesta |
| `POST` | `/api/teacher/competition/{id}/advance` | Gate de etapa (docente) |

## Validación (Fase 6)

- Kappa de Cohen para la calibración del evaluador LLM (umbral ≥ 0.6).
- Análisis pre/post, retención a 30 días y encuesta de valor/expectativa/pertenencia.
- Validez predictiva vs. evaluación ciega del docente.
- Tasa de falsos positivos de dominio.
- Generador de informe de validación (markdown).

El protocolo completo está en [`fase-6-protocolo-validacion.md`](../fase-6-protocolo-validacion.md).

## Tutor (Fase 3)

- Andamiaje decreciente (1 pregunta abierta, 2 pista, 3 contraejemplo, 4 explicación breve).
- Una pregunta por turno; no revela la respuesta antes de dos intentos.
- Cambio de estrategia si el estudiante repite la misconception.
- Modo teach-back con evaluación por rúbrica.
- Emisión de eventos `misconception_detected`, `teachback_completed`.

## Simulación y transferencia (Fase 4)

- Máquina de estados determinista con 3 actos y 11 decisiones.
- Variables críticas (budget, fuel_stock, rocket_risk, team_trust, production, transport_capacity, relationships, mission_day, launch_window).
- Predicción de consecuencias antes de revelar el resultado (calibración).
- Casos de transferencia isomorfos (T1 Marte, T2 minería submarina).
- Re-test diferido (+2/+7/+30) registrado como evidencia de retención.

## Paneles (Fase 5)

- **Pasaporte de evidencia**: estado por skill, evidencia, timeline, antes/después.
- **Botón de desafío**: el estudiante solicita evaluación cuando cree dominar.
- **Reflexión metacognitiva**: estrategia, funcionó, cambio.
- **Panel docente**: cohorte, alertas (brecha de calibración, retención fallida, integridad), misconceptions por cohorte y overrides con justificación.

## Competición grupal (Fase 7)

- **Modelos**: `Cohort`, `LearnerGroup`, `GroupMember`, `Competition`, `Round`, `Submission`, `Ecosystem`, `LOLibrary` (`app/db.py`).
- **Runtime**: `CompetitionRuntime` (`app/competition/runtime.py`) + agentes IA (`agents.py`).
- **Servicio**: `CompetitionService` (`app/competition/service.py`) con persistencia de rondas y submissions.
- **Persistencia del estado vivo**: la tabla `competition.state_json` guarda el estado serializado; `CompetitionService.load_competition()` lo reconstruye tras un reinicio. `_state()` lo carga perezosamente.
- **Endpoints**: cohorte, grupos, competencia, propuestas/confirmaciones y gate de etapa (ver API en este README).
- **Frontend**: `/teacher/competition` (orquestación) y `/student/competition` (propuesta y consenso).
- **Reglas**: consenso con confirmación, `carry_over` si un grupo no entrega, gate de etapa por el docente, evidencia grupal uniforme.

## Pendiente

- [ ] Cliente LLM real (hoy simulado).
- [ ] Calibrar parámetros con datos del piloto.
- [ ] Ejecutar el piloto real con el protocolo de la Fase 6.
- [ ] Ampliar el frontend (formularios de quiz, tutor, simulación).
