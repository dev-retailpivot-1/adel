# Fase 1 — Esquema de base de datos y wireframes

**Estado:** Borrador v0.1 — pendiente de revisión del humano en rol de experto de dominio.
**Fecha:** 2026-11-12
**Stack:** PostgreSQL + pgvector · Prisma (ORM) · Next.js + React (frontend) · FastAPI (backend).

> **Fase 7 (diseñada, sin implementar):** se añaden las tablas de competición (`Cohort`, `Group`, `Competition`, `Round`, `Submission`, `Ecosystem`). El esquema SQLAlchemy está en `backend/app/db.py` (no en el `.prisma`). Ver [`fase-7-orquestacion.md`](./fase-7-orquestacion.md).

---

## 1. Principios del esquema

- **Minimización de datos:** no se guardan atributos de identidad; el `learner_id` es un seudónimo.
- **Ledger append-only:** la tabla `Event` no tiene UPDATE ni DELETE; las correcciones se registran como eventos nuevos.
- **Configuración versionada:** pesos, umbrales y calendario viven en `Configuration`, no en código.
- **Trazabilidad:** cada evento tiene `event_id`, `session_id` y `timestamp`; cada estado tiene `last_event_id`.
- **Acceso por rol:** el backend aplica filtros por rol (estudiante, docente, administrador).
- **pgvector:** para embeddings de misconceptions y búsqueda semántica (opcional en el MVP, preparado para después).

---

## 2. Esquema Prisma (PostgreSQL + pgvector)

```prisma
generator client {
  provider = "prisma-client-js"
}

datasource db {
  provider  = "postgresql"
  url       = env("DATABASE_URL")
  extensions = [vector]
}

// ---------- Identidades y perfil ----------

model Learner {
  id           String   @id @default(cuid()) // seudónimo; sin PII
  display_name String?
  locale       String   @default("es")
  created_at   DateTime @default(now())
  updated_at   DateTime @updatedAt

  states              LearnerState[]
  events              Event[]
  tutor_sessions      TutorSession[]
  diagnostic_responses DiagnosticResponse[]
  review_schedules    ReviewSchedule[]
  integrity_flags     IntegrityFlag[]
  overrides_received  TeacherOverride[]
}

model Teacher {
  id           String   @id @default(cuid())
  display_name String
  created_at   DateTime @default(now())

  alerts_received TeacherAlert[]
  overrides       TeacherOverride[]
}

// ---------- Contenido: LO Pack ----------

model LearningObjective {
  id          String   @id @default(cuid())
  title       String
  description String
  version     String   @default("v1")
  created_at  DateTime @default(now())

  skills           Skill[]
  rubrics          RubricCriterion[]
  quiz_items       QuizItem[]
  simulation_cases SimulationCase[]
  transfer_cases   TransferCase[]
  edges_from       ContentGraphEdge[] @relation("FromSkill")
  edges_to         ContentGraphEdge[] @relation("ToSkill")
}

model Skill {
  id          String   @id @default(cuid())
  lo_id       String
  lo          LearningObjective @relation(fields: [lo_id], references: [id])
  name        String
  description String

  misconceptions  Misconception[]
  quiz_items      QuizItem[]
  states          LearnerState[]
  events          Event[]
  review_schedules ReviewSchedule[]
}

model Misconception {
  id                String   @id @default(cuid())
  skill_id          String
  skill             Skill    @relation(fields: [skill_id], references: [id])
  name              String
  description       String
  detection_pattern String?  // regla o patrón de detección

  quiz_items          QuizItem[]
  diagnostic_responses DiagnosticResponse[]
}

model RubricCriterion {
  id          String   @id @default(cuid())
  lo_id       String
  lo          LearningObjective @relation(fields: [lo_id], references: [id])
  name        String
  description String
  levels      Json // [{ "level": 0, "description": "..." }, ...]
  version     String   @default("rubric_v1")
}

model QuizItem {
  id               String   @id @default(cuid())
  skill_id         String
  skill            Skill    @relation(fields: [skill_id], references: [id])
  difficulty       String   // "baja" | "media" | "alta"
  misconception_id String?
  misconception    Misconception? @relation(fields: [misconception_id], references: [id])
  question         String
  options          Json // [{ "key": "A", "text": "...", "maps_to": "misc_..." }, ...]
  correct_answer   String
  explanation      String
  parallel_group   String? // para ítems paralelos de re-test
}

model SimulationCase {
  id          String   @id @default(cuid())
  lo_id       String
  lo          LearningObjective @relation(fields: [lo_id], references: [id])
  act         Int      // 1, 2, 3
  title       String
  description String
  variables   Json // { "budget": 100, "fuel_stock": 100, ... }
  decisions   Json // [{ "id": "D1.1", "text": "...", "options": [...], "effects": {...} }]
  rules       Json // [R1..R8]
}

model TransferCase {
  id                   String   @id @default(cuid())
  lo_id                String
  lo                   LearningObjective @relation(fields: [lo_id], references: [id])
  title                String
  description          String
  structure            Json // estructura profunda isomorfa
  equivalence_validated Boolean  @default(false)
  reviewed_by          String?
}

model ContentGraphEdge {
  id            String @id @default(cuid())
  from_skill_id String
  from_skill    Skill  @relation("FromSkill", fields: [from_skill_id], references: [id])
  to_skill_id   String
  to_skill      Skill  @relation("ToSkill", fields: [to_skill_id], references: [id])
  relation      String // "prerrequisito" | "refuerza" | "contrasta"

  @@unique([from_skill_id, to_skill_id])
}

// ---------- Ejecución y evidencia ----------

model Session {
  id         String   @id @default(cuid())
  learner_id String
  started_at DateTime @default(now())
  ended_at   DateTime?
  mode       String   // "quiz" | "simulation" | "tutor"

  events        Event[]
  tutor_session TutorSession?
}

model Event {
  id                  String   @id @default(uuid()) // UUID inmutable
  event_type          String
  learner_id          String
  learner             Learner  @relation(fields: [learner_id], references: [id])
  lo_id               String?
  skill_id            String?
  skill               Skill?   @relation(fields: [skill_id], references: [id])
  source              String
  session_id          String?
  session             Session? @relation(fields: [session_id], references: [id])
  timestamp           DateTime @default(now())
  evidence_type       String?
  help_level          Int?
  result              String?
  confidence_declared Float?
  detection_confidence Float?
  context             Json?
  weight              Float?
  explanation         String?

  @@index([learner_id, skill_id, timestamp])
  @@index([event_type])
  @@index([learner_id, event_type])
}

model LearnerState {
  id            String   @id @default(cuid())
  learner_id    String
  learner       Learner  @relation(fields: [learner_id], references: [id])
  lo_id         String
  skill_id      String
  skill         Skill    @relation(fields: [skill_id], references: [id])
  state         String   // Expuesto | Practicado | Demostrado | Transferido | Retenido | Dominado
  score         Float    @default(0)
  updated_at    DateTime @updatedAt
  last_event_id String?

  @@unique([learner_id, skill_id])
  @@index([learner_id, lo_id])
}

model CalibrationWindow {
  id                   String   @id @default(cuid())
  learner_id           String
  skill_id             String
  window_start         DateTime
  window_end           DateTime
  gap                  Float
  high_confidence_errors Int      @default(0)

  @@index([learner_id, skill_id])
}

model IntegrityFlag {
  id          String   @id @default(cuid())
  learner_id  String
  learner     Learner  @relation(fields: [learner_id], references: [id])
  event_id    String?
  flag_type   String   // "anomalous_time" | "external_help" | "prompt_injection" | "answer_extraction"
  description String
  status      String   @default("open") // open | reviewed | dismissed
  created_at  DateTime @default(now())

  @@index([learner_id, status])
}

model ReviewSchedule {
  id           String   @id @default(cuid())
  learner_id   String
  learner      Learner  @relation(fields: [learner_id], references: [id])
  skill_id     String
  skill        Skill    @relation(fields: [skill_id], references: [id])
  scheduled_at DateTime
  status       String   @default("pending") // pending | completed | failed
  item_id      String?
  created_at   DateTime @default(now())

  @@index([learner_id, scheduled_at])
}

model TeacherAlert {
  id          String   @id @default(cuid())
  teacher_id  String
  teacher     Teacher  @relation(fields: [teacher_id], references: [id])
  learner_id  String?
  lo_id       String?
  alert_type  String
  description String
  status      String   @default("open")
  created_at  DateTime @default(now())

  @@index([teacher_id, status])
}

model TeacherOverride {
  id             String   @id @default(cuid())
  teacher_id     String
  teacher        Teacher  @relation(fields: [teacher_id], references: [id])
  learner_id     String
  learner        Learner  @relation(fields: [learner_id], references: [id])
  lo_id          String
  skill_id       String?
  previous_state String
  new_state      String
  justification  String
  created_at     DateTime @default(now())
}

model DiagnosticResponse {
  id                 String   @id @default(cuid())
  learner_id         String
  learner            Learner  @relation(fields: [learner_id], references: [id])
  lo_id              String
  skill_id           String?
  response_text      String
  misconception_id   String?
  misconception      Misconception? @relation(fields: [misconception_id], references: [id])
  confidence_declared Float?
  created_at         DateTime @default(now())
}

model TutorSession {
  id                   String   @id @default(cuid())
  session_id           String   @unique
  session              Session  @relation(fields: [session_id], references: [id])
  learner_id           String
  learner              Learner  @relation(fields: [learner_id], references: [id])
  lo_id                String
  started_at           DateTime @default(now())
  ended_at             DateTime?
  learner_state_snapshot Json
  messages             Json[] // [{ "role": "...", "content": "...", "scaffold_level": 1, "detected_misconception": "..." }]
}

// ---------- Configuración versionada ----------

model Configuration {
  id         String   @id @default(cuid())
  key        String   @unique // "weights", "thresholds", "review_calendar", ...
  value      Json
  version    String
  updated_at DateTime @updatedAt
  updated_by String?
}
```

---

## 3. Notas de implementación

| Tema | Decisión |
|---|---|
| Ledger | `Event` es append-only; no hay UPDATE/DELETE. Las correcciones se registran como eventos nuevos (ej. `teacher_override_applied`). |
| UUID | `event_id` es UUID v4 para garantizar unicidad y orden temporal aproximado. |
| Índices | Optimizados para consultas por estudiante + skill + tiempo, y por tipo de evento. |
| Configuración | `Configuration` guarda pesos, umbrales y calendario en JSON versionado. |
| pgvector | Preparado para embeddings de misconceptions y búsqueda semántica; no es imprescindible para el MVP. |
| PII | No se guardan nombres reales, correos ni atributos de identidad. `display_name` es opcional y elegible. |
| Acceso por rol | El backend filtra por rol; los docentes solo ven su cohorte; los estudiantes solo su propio estado. |

---

## 4. Wireframes de los tres paneles

### 4.1 Panel del estudiante

```
┌──────────────────────────────────────────────────────────────┐
│  [Logo]  Mi pasaporte de evidencia        [Idioma] [Salir]   │
├──────────────────────────────────────────────────────────────┤
│  Progreso general:  ▓▓▓▓▓▓░░░░  62%    [ Botón de desafío ]  │
├──────────────────────────────────────────────────────────────┤
│  LO: Minería de asteroide cercano — Estado: Demostrado       │
│  ┌─────────────┬─────────────┬─────────────┬──────────────┐  │
│  │ Orbital     │ Costo-      │ Liderazgo   │ Negociación │  │
│  │ timing      │ riesgo      │             │ y cooperación│  │
│  │ Demostrado  │ Practicado  │ Practicado  │ Expuesto    │  │
│  └─────────────┴─────────────┴─────────────┴──────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ Justificación y evidencia: [ver cambios]               │  │
│  │ "Subiste a Demostrado en orbital_timing porque..."     │  │
│  └────────────────────────────────────────────────────────┘  │
├──────────────────────────────────────────────────────────────┤
│  Modos de práctica                                            │
│  ┌───────────────┬───────────────┬───────────────────────┐  │
│  │ Simulación    │ Tutor         │ Quiz adaptativo       │  │
│  │ Acto 2 de 3   │ 3 mensajes    │ 5/12 ítems            │  │
│  │ [Continuar]   │ [Conversar]   │ [Continuar]           │  │
│  └───────────────┴───────────────┴───────────────────────┘  │
├──────────────────────────────────────────────────────────────┤
│  Antes / Después                                              │
│  Modelo mental inicial: [texto]  →  Modelo mental final: [ ]  │
├──────────────────────────────────────────────────────────────┤
│  Reflexión metacognitiva                                      │
│  ¿Qué estrategia usaste? ¿Funcionó? ¿Qué cambiarías?          │
├──────────────────────────────────────────────────────────────┤
│  Próximos repasos: +2 días (orbital_timing), +7 días (risk)   │
└──────────────────────────────────────────────────────────────┘
```

### 4.2 Panel del docente

```
┌──────────────────────────────────────────────────────────────┐
│  [Logo]  Panel docente — Cohorte Piloto 2026      [Alertas 3]│
├──────────────────────────────────────────────────────────────┤
│  Progreso del cohorte                                         │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ Distribución por estado:                                │  │
│  │ Expuesto 5% │ Practicado 25% │ Demostrado 40% │ ...     │  │
│  └────────────────────────────────────────────────────────┘  │
├──────────────────────────────────────────────────────────────┤
│  Alertas activas                                              │
│  ⚠ 3 estudiantes con brecha de calibración > 0.4             │
│  ⚠ 1 estudiante Dominado que falló la retención               │
│  ⚠ 2 casos de integridad sin resolver                         │
├──────────────────────────────────────────────────────────────┤
│  Misconceptions por cohorte (ranking)                         │
│  1. misc_first_mover — 18 estudiantes                         │
│  2. misc_coop_always — 12 estudiantes                         │
│  3. misc_orbit_logistics — 9 estudiantes                      │
├──────────────────────────────────────────────────────────────┤
│  Detalle por estudiante                                       │
│  [Buscar estudiante] → estado por skill, evidencia, historial │
│  [Aplicar override] → formulario con justificación            │
├──────────────────────────────────────────────────────────────┤
│  Intervenciones docentes                                      │
│  Mensajes enviados, casos de riesgo marcados                  │
└──────────────────────────────────────────────────────────────┘
```

### 4.3 Panel del administrador / diseñador

```
┌──────────────────────────────────────────────────────────────┐
│  [Logo]  Administración — Adaptive Learning System           │
├──────────────────────────────────────────────────────────────┤
│  LOs: [Minería de asteroide cercano v1] [Nuevo LO]           │
│  Skills, claims, rúbricas, misconceptions (Content Graph)     │
├──────────────────────────────────────────────────────────────┤
│  Contenido                                                    │
│  ┌───────────────┬───────────────┬───────────────────────┐  │
│  │ Quiz items    │ Simulación    │ Casos de transferencia│  │
│  │ 12 ítems      │ 3 actos       │ 2 casos               │  │
│  │ [Revisar]     │ [Revisar]     │ [Revisar]             │  │
│  └───────────────┴───────────────┴───────────────────────┘  │
├──────────────────────────────────────────────────────────────┤
│  Revisión humana pendiente                                    │
│  • 4 ítems generados por LLM esperando revisión                │
│  • 1 caso de transferencia para validar equivalencia          │
├──────────────────────────────────────────────────────────────┤
│  Configuración (versionada)                                   │
│  Pesos │ Umbrales │ Calendario de repasos │ Rubric version   │
└──────────────────────────────────────────────────────────────┘
```

---

## 5. Esquema de API (resumen OpenAPI)

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/lo` | Lista de LO con estado del estudiante. |
| `GET` | `/api/lo/{loId}` | Detalle del LO (skills, claims, rúbrica). |
| `GET` | `/api/learner/state` | Estado del estudiante por skill. |
| `POST` | `/api/quiz/{loId}/answer` | Envía respuesta + confianza; devuelve feedback y nuevo estado. |
| `POST` | `/api/simulation/{caseId}/decision` | Envía decisión; devuelve consecuencia y estado. |
| `POST` | `/api/tutor/{sessionId}/message` | Envía mensaje; devuelve `reply_text`, `scaffold_level`, `detected_misconception`. |
| `GET` | `/api/teacher/cohort` | Progreso del cohorte. |
| `GET` | `/api/teacher/alerts` | Alertas activas. |
| `POST` | `/api/teacher/override` | Aplica override con justificación. |
| `GET` | `/api/admin/content-queue` | Cola de revisión humana. |
| `POST` | `/api/admin/config` | Actualiza configuración versionada. |

**Contrato:** todas las respuestas JSON con esquema versionado; todos los `POST` validan esquema en servidor.

---

## 6. Pendiente de resolución

- [ ] Revisión del humano (experto interino) del esquema y los wireframes.
- [ ] Confirmar el nivel de detalle de los wireframes (boceto vs. prototipo navegable).
- [ ] Definir la API OpenAPI completa (rutas, esquemas, errores).
- [ ] Diseñar el generador de datos semilla (seed) para el LO Pack.
- [ ] Decidir si pgvector se usa en el MVP o se deja para después.
- [ ] Cierre de la Fase 1: matriz de trazabilidad final + puerta de salida.

---

*Borrador de la Fase 1. No debe usarse como evidencia de aprendizaje hasta ser aprobado por el humano en rol de experto de dominio.*
