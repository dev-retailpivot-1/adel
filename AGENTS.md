# AGENTS.md

Instrucciones para agentes que trabajan en este repositorio. Lo esencial: es un MVP educativo con backend FastAPI, frontend Next.js y PostgreSQL, orquestado con Docker. La documentación de diseño está en español en la raíz (`fase-*.md`).

## Arranque rápido (canónico)

```bash
docker compose up --build
```

Servicios: `db` (PostgreSQL 16 + pgvector, puerto 5432), `backend` (FastAPI, puerto 8000), `frontend` (Next.js, puerto 3000).

**Requisito previo:** `backend/.env` debe existir (el `docker-compose.yml` lo carga con `env_file`). En un clon nuevo:

```bash
cp backend/.env.example backend/.env
```

El backend ejecuta `python -m app.db_init` al arrancar (crea tablas + seed del LO Pack) antes de uvicorn. El seed es idempotente.

Para limpiar todo incluido el volumen de datos:

```bash
docker compose down -v
```

## Desarrollo local sin Docker

Backend:

```bash
cd backend
python -m venv .venv && source .venv/Scripts/activate  # Windows
pip install -r requirements.txt
pytest                                                      # 190 pruebas, no requiere DB
uvicorn app.main:app --reload                               # API en :8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev        # desarrollo en :3000
npm run build      # REQUERIDO antes de npm start
npm run start      # producción en :3000
```

Los scripts `backend/demo_fase2.py` … `demo_fase6.py` son demos locales (ledger en memoria, no requieren API). `demo_llm_real.py` sí requiere la API en `localhost:8000`.

## Verificación

- **Backend:** `cd backend && pytest` (no necesita base de datos; usa ledger en memoria).
- **Frontend:** `cd frontend && npm run build` (no hay tests de frontend).
- No hay linter, formateador ni CI configurados. La verificación es `pytest` + `npm run build`.

## Arquitectura (no obvia desde los nombres)

- **Entrypoint backend:** `app.main:app` (FastAPI). El router está en `app/api/routes.py` con prefijo `/api`.
- **Ledger append-only:** es la fuente de verdad del mastery. Nunca se edita directamente. Sin `DATABASE_URL` usa `Ledger` (memoria); con `DATABASE_URL` usa `PostgresLedger` (`app/db_ledger.py`), que implementa la misma interfaz.
- **Esquema de BD:** el canónico está en `prisma/schema.prisma`, pero la implementación real usa modelos SQLAlchemy en `app/db.py`. No hay migraciones automáticas: `db_init.py` crea las tablas con `create_all`.
- **LLM:** el tutor y el evaluador usan `build_llm_client` (`app/llm/clients.py`). El runtime valida el esquema JSON y degrada a un fallback si falla; el LLM nunca modifica mastery ni variables críticas.
- **Competición:** `app/competition/` (caso, runtime, agentes, servicio). Cada ronda es un paquete de 10 líneas fijas que se vota por mayoría; el estado vivo se reconstruye desde `competition.state_json` y se audita en `RoundDecision`. Ver `fase-8-competencia.md`.
- **Frontend:** Next.js 14 con App Router. Los *server components* usan `API_URL` (red interna `http://backend:8000`); los *client components* usan `NEXT_PUBLIC_API_URL` (`http://localhost:8000`). No mezclar: si un componente tiene `"use client"`, su `fetch` sale del navegador.
- **Animaciones:** coexisten GSAP (`components/gsap-reveal.js`, scroll) y Framer Motion (`components/motion.js`, micro-interacciones). No combinar ambos en el mismo componente.

## Variables de entorno

| Variable | Ámbito | Efecto |
|---|---|---|
| `DATABASE_URL` | backend | Con valor: ledger en PostgreSQL. Sin valor: ledger en memoria. |
| `LLM_PROVIDER` | backend | `longcat` (por defecto), `openai`, `anthropic`, `mock`. |
| `LLM_API_KEY` | backend | Clave del proveedor. En `backend/.env` (gitignoreado). |
| `LLM_MODEL` | backend | Modelo. Por defecto `LongCat-2.0` (longcat), `gpt-4o-mini` (openai). |
| `API_URL` | frontend (server) | URL interna del backend en Docker (`http://backend:8000`). |
| `NEXT_PUBLIC_API_URL` | frontend (browser) | URL pública (`http://localhost:8000`). |

## Pitfalls

- **`backend/.env` es obligatorio para `docker compose up`:** el `env_file` falla si no existe. Copiar de `.env.example` y rellenar `LLM_API_KEY`.
- **No commitear la clave:** `.env` está en `.gitignore`. Nunca escribir la clave en código ni en documentos.
- **CORS cerrado:** el backend solo permite `localhost:3000`, `127.0.0.1:3000` y `frontend:3000`. Si se cambia el puerto del frontend, actualizar `app/main.py`.
- **`docker compose down -v` borra los datos:** el volumen `adel_db_data` contiene el ledger. Usar solo para limpiar entornos de prueba.
- **`next start` sin `next build` falla:** el Dockerfile del frontend ya ejecuta `npm run build`; en local, construir antes de arrancar en producción.
- **`db_init` es idempotente:** verifica por `key` antes de insertar la configuración. No lo corras dos veces pensando que duplica datos (no lo hace).
- **`postgres/schema.prisma` no se aplica solo:** las tablas se crean con `create_all` en `db_init.py`. Para cambiar el esquema, editar `app/db.py` (no solo el `.prisma`).
- **Los datos del seed son de demostración:** el LO Pack (5 skills, 9 misconceptions, 12 ítems) se carga desde `app/db_init.py` y los módulos `quiz/items.py` y `simulation/cases.py`.

## Documentación de referencia

- `README.md` — visión general y comandos.
- `guia-de-la-partida.md` — guía detallada de la competición: actores, 10 líneas con preguntas/alternativas, costes por etapa, variables, mercado, equipo, mecánicas por ronda y puntuación.
- `PRODUCT.md` — verdad del producto (usuarios, propósito, capacidades, principios).
- `DESIGN.md` — dirección visual (mundo, paleta, tipografía, componentes, motion).
- `.impeccable/direction-contract.md` — contract de dirección de la superficie frontend.
- `fase-0-alineacion.md`, `fase-1-*.md` — diseño instruccional, LO Pack, modelo de evidencia, BD y wireframes.
- `fase-6-protocolo-validacion.md` y `piloto/` — protocolo de validación del piloto.
- `fase-7-orquestacion.md` — competición grupal, orquestación docente, gate de etapa y persistencia del estado en `competition.state_json`. Modelos `Cohort`/`LearnerGroup`/`GroupMember`/`Competition`/`Round`/`Submission`/`Ecosystem`/`LOLibrary` en `app/db.py`; endpoints en `app/api/routes.py`; runtime en `app/competition/`.
- `fase-8-competencia.md` — **rediseño de la mecánica** (paquetes de 10 líneas, votación por mayoría, etapas 5/5/3 configurables, consecuencias). La simulación individual no cambia.
- `fase-8-economia-calibracion.md` — **plan** de la capa económica (presupuesto/deuda/NPV/mercado/ranking) y de calibración (roles asimétricos, predicción vs proyección vs realidad, voto con confianza y disidencia). 8.1–8.5 + subasta y negociación implementadas.
- `fase-9-piloto.md` — **plan de activación del piloto**: objetivos, hipótesis, población, calendario, recogida de datos, calibración del motor, riesgos, puerta de salida y runbook.
- `fase-11-rediseno.md` — rediseño de la competición: objetivo/evento por ronda, líneas por etapa, trade-offs B/C, salud y daño recuperable, interacción temprana, score, reflexión, banderas y calibración de economía (`backend/reports/balance_latest.md`).
- `fase-10-auth.md` — **plan** de cuentas y roles: JWT en cookie http-only, SMTP (Mailgun sandbox) en `.env`, multi-rol, admin (docentes/estudiantes/cursos), autorización por rol y, después, autoría de experiencias con LLM + revisión.
- `backend/openapi.yaml` — contrato de la API.
