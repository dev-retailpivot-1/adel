# Adaptive Learning System (MVP)

Motor adaptativo único con tres superficies de práctica por objetivo de aprendizaje (LO): **simulación de caso**, **tutor conversacional** y **quizzes adaptativos**, sobre un **Learner State Model** compartido y un **Evidence Engine** que distingue desempeño de aprendizaje.

## Documentación de las fases

| Fase | Documento | Estado |
|---|---|---|
| 0 — Alineación | [`fase-0-alineacion.md`](./fase-0-alineacion.md) | Cerrada |
| 1 — LO Pack | [`fase-1-lo-pack.md`](./fase-1-lo-pack.md) | Aprobado |
| 1 — Modelo de evidencia | [`fase-1-modelo-evidencia.md`](./fase-1-modelo-evidencia.md) | Aprobado |
| 1 — BD y wireframes | [`fase-1-bd-wireframes.md`](./fase-1-bd-wireframes.md) | Aprobado |
| 2 — Núcleo (código) | [`backend/`](./backend) | Completado (190 pruebas, demo E2E) |
| 3 — Tutor (código) | [`backend/`](./backend) | Completado (andamiaje, teach-back, eventos) |
| 4 — Simulación y transferencia (código) | [`backend/`](./backend) | Completado (máquina de estados, casos isomorfos, re-test) |
| 5 — Paneles y cierre del ciclo (código) | [`backend/`](./backend) | Completado (pasaporte, desafío, reflexión, panel docente) |
| 6 — Piloto y validación | [`fase-6-protocolo-validacion.md`](./fase-6-protocolo-validacion.md) · [`piloto/`](./piloto) | Completado (protocolo + kit operativo + estadística) |
| 7 — Orquestación y competición grupal | [`fase-7-orquestacion.md`](./fase-7-orquestacion.md) | Completada (7.1–7.6) |
| 8 — Competición por paquetes | [`fase-8-competencia.md`](./fase-8-competencia.md) | Completada (10 líneas, votación por mayoría, consecuencias) |
| 8 — Economía, calibración y juego | [`fase-8-economia-calibracion.md`](./fase-8-economia-calibracion.md) | Implementadas 8.1–8.5 + subasta de ventanas y negociación formal |
| 9 — Activación del piloto | [`fase-9-piloto.md`](./fase-9-piloto.md) | Plan (pendiente de ejecutar) |
| 10 — Cuentas, roles y experiencias | [`fase-10-auth.md`](./fase-10-auth.md) | Implementadas 10.1–10.5 (auth, admin, roles, autoría de experiencias) |

## LO del MVP

**Decisión estratégica bajo incertidumbre** con liderazgo, negociación y cooperación, en un escenario de competencia de 5 grupos económicos por minar un asteroide cercano (3 actos: preparación, minería, retorno).

Ver `fase-0-alineacion.md` y `fase-1-lo-pack.md`.

## Dirección visual

La interfaz es un **centro de control de evidencia** (modo Operate): pizarra oscura cálida, tinta marfil, acento ámbar, tipografía **Archivo + Chivo Mono**, numerales tabulares, hilos finos en lugar de tarjetas. Ver [`DESIGN.md`](./DESIGN.md).

## Estructura del repositorio

```
adel/
├── fase-0-alineacion.md
├── fase-1-lo-pack.md
├── fase-1-modelo-evidencia.md
├── fase-1-bd-wireframes.md
├── backend/                  # FastAPI + Evidence Engine (Fase 2)
├── frontend/                 # Next.js (paneles y vistas)
├── prisma/
│   └── schema.prisma         # Esquema de base de datos (referencia)
├── piloto/                   # Kit operativo del piloto
├── fase-*.md                 # Documentación de las fases
└── README.md
```

## Levantar todo con Docker (recomendado)

El proyecto completo (PostgreSQL + pgvector, backend FastAPI y frontend Next.js) se levanta con un solo comando:

```bash
docker compose up --build
```

Servicios resultantes:

| Servicio | URL | Descripción |
|---|---|---|
| db | `localhost:5432` | PostgreSQL 16 + pgvector (volumen persistente `adel_db_data`). |
| backend | `http://localhost:8000` | API FastAPI. Inicializa y siembra la base al arrancar. |
| frontend | `http://localhost:3000` | Next.js con los paneles de estudiante, docente y administración. |

Para detener y borrar todo (incluido el volumen):

```bash
docker compose down -v
```

## Ejecución local sin Docker (desarrollo)

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate  # Windows
pip install -r requirements.txt
python demo_fase2.py            # Demo de la puerta de salida
pytest                          # Pruebas automatizadas
uvicorn app.main:app --reload   # API
```

Sin `DATABASE_URL`, el ledger es en memoria (ideal para demos y tests). Con `DATABASE_URL`, usa PostgreSQL.

## Kit del piloto

Los documentos operativos están en [`piloto/`](./piloto):

| Documento | Contenido |
|---|---|
| [`01-protocolo.md`](./piloto/01-protocolo.md) | Diseño del piloto, métricas y análisis |
| [`02-consentimiento.md`](./piloto/02-consentimiento.md) | Consentimiento informado (FERPA/GDPR) |
| [`03-onboarding.md`](./piloto/03-onboarding.md) | Pasos para incorporar estudiantes |
| [`04-encuesta.md`](./piloto/04-encuesta.md) | Encuesta de valor, expectativa y pertenencia |
| [`05-checklist-operativo.md`](./piloto/05-checklist-operativo.md) | Checklist semanal y criterios de éxito |

## LLM

El tutor y el evaluador usan un cliente configurable: `longcat` (por defecto), `openai` o `anthropic`. La clave se guarda en `backend/.env` (gitignoreado). Todos los outputs del LLM pasan validación de esquema JSON y degradan a un fallback seguro.

## Principios rectoros

1. **Pedagogía primero, tecnología después.** Cada funcionalidad se justifica con un principio de aprendizaje y la evidencia que genera.
2. **El LLM propone; el motor determinista valida.** El LLM nunca modifica variables críticas ni el mastery.
3. **El mastery se calcula siempre a partir del ledger.** Nunca se edita directamente.
4. **Sin éxito declarado sin evidencia.** Se distingue lo probado, lo supuesto y lo no sabido.
5. **El estudiante es un usuario potencialmente adversario.** Defensa contra prompt injection y extracción de respuestas.

## Referencias

- Los 8 principios de *How Learning Works* (2.ª ed.) y Evidence-Centered Design.
- Formato de referencia: *Leadership Simulation: Patient Zero* (Harvard Business Publishing). Solo formato; no se copian assets, texto, mecánicas ni guiones.
