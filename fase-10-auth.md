# Fase 10 · Cuentas, roles y experiencias

Estado: **10.1 – 10.5 implementadas (2026-11-15)**.
Fecha: 2026-11-15.
Depende de: Fases 0–9.
Responsable: equipo de producto + docente/administrador del piloto.

> Hoy **no hay autenticación**: el estudiante es un seudónimo en `localStorage`
> (`adel_student_id`), el docente es un `tea_1` fijo y no existe cuenta de
> administrador. `Learner` y `Teacher` son tablas sin credenciales y la
> "experiencia" del asteroide está fijada en código (`comp_asteroid_01` +
> `SIMULATION_CASE`).

---

## 1. Decisiones confirmadas

| Tema | Decisión |
|---|---|
| Sesión | **JWT en cookie http-only** con expiración |
| Correo | **SMTP** (Mailgun sandbox); credenciales en `.env` |
| Roles | **Multi-rol** por cuenta (`roles: ["student","teacher"]`) |
| Autoría | **LLM + revisión humana** |
| Orden | **Auth primero**, autoría después |

### Seguridad del correo
- Variables en `backend/.env` (gitignored): `SMTP_HOST`, `SMTP_PORT`,
  `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`.
- `.env.example` con placeholders; **nunca** credenciales en código ni docs.
- El sandbox de Mailgun solo envía a **destinatarios autorizados**: hay que
  añadir los correos del piloto en el panel de Mailgun o verificar el dominio.

---

## 2. 10.1 · Usuarios y autenticación (primera entrega)

### Modelo
- Nueva tabla **`User`**: `id`, `email` (único), `password_hash`,
  `roles` (JSON, multi-rol), `display_name`, `created_at`, `last_login`.
- `Learner` y `Teacher` reciben `user_id` (migración ligera).
- Hash con **bcrypt** (`passlib`).

### Endpoints
| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/auth/register` | (solo admin/docente) crea usuario con correo + roles; genera password y la envía |
| POST | `/api/auth/login` | email + password → cookie JWT |
| POST | `/api/auth/logout` | invalida la cookie |
| GET | `/api/auth/me` | usuario y roles actuales |
| POST | `/api/auth/forgot-password` | envía enlace de reset |
| POST | `/api/auth/reset-password` | fija un nuevo password |

### Guards
- `get_current_user` (dependency) y `require_role("teacher")`, con soporte
  multi-rol (cualquiera de los roles requeridos).

### Contraseña
- La genera el sistema (aleatoria, 12+ chars) y se **envía por correo**.
- No hay autoregistro abierto: da de alta el admin o el docente.

---

## 3. 10.2 · Administración

- Crear **docentes** y **estudiantes** con correo y roles (un usuario puede ser
  docente y estudiante a la vez).
- Asignar estudiantes al **curso/docente** (reutilizar `Cohort` o nueva
  `Course` + `Enrollment`).
- Listar y editar usuarios y roles; activar/desactivar cuentas.
- Ver qué docentes tienen qué cursos/estudiantes.

---

## 4. 10.3 · Autorización por rol

- El backend valida la sesión y filtra por rol y pertenencia:
  - **Estudiante:** solo sus datos (pasaporte, quiz, tutor, simulación, competición).
  - **Docente:** sus cohortes, estudiantes, competiciones y panel.
  - **Admin:** gestión de usuarios y contenido.
- El frontend usa `GET /api/auth/me`; se retira `localStorage` de
  `adel_student_id`.
- Las rutas de rol equivocado devuelven 403; no solo ocultan la UI.

---

## 5. 10.4 · Verificación de esta entrega

- Tests: login/logout, hash bcrypt, guards multi-rol, email (outbox), y que un
  estudiante **no** puede acceder a rutas de docente/admin (403).
- E2E: admin crea docente → docente crea estudiante → login de estudiante →
  cada uno ve lo suyo.

---

## 6. 10.5 · Autoría de experiencias (implementada)

- El docente elige una **experiencia** de la biblioteca (`/api/experiences`).
- Si no encuentra la deseada, **crea una desde un LO** (`POST /api/teacher/experiences/generate`):
  el LLM propone el contenido narrativo (etapas, líneas, opciones) y el motor le aplica la
  **estructura tipo asteroide** (3 etapas, 10 líneas, consecuencias, mercado, subasta, roles).
- Flujo **draft → in_review → published** con **revisión humana**; al publicar se añade a la
  biblioteca de LOs. El caso se guarda como **datos** (`Experience.case_data`).
- El runtime de competición es **case-aware**: `CompetitionRuntime` usa las líneas, opciones,
  etapas y consecuencias del caso; `CompetitionService` mantiene un runtime por experiencia.
- UI: `/teacher/experiences` (generar, revisar, publicar, eliminar) y selector de experiencia
  en `/teacher/competition`.

---

## 7. Modelo de datos (resumen)

```
User (id, email único, password_hash, roles JSON, display_name, created_at)
  ├── Learner (user_id)  ──< CourseEnrollment >── Course (teacher_id)
  └── Teacher (user_id) ──< Course
Course (id, teacher_id, name, lo_id)
EmailOutbox (id, to, subject, body, status, created_at, sent_at)
```

Migración ligera en `db_init.py`: `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`
(Postgres) y equivalente para SQLite en tests.

---

## 8. Seguridad

- Cookie `HttpOnly`, `SameSite=Lax`, `Secure` en producción.
- Rate-limit en `/auth/login` y `/auth/forgot-password`.
- bcrypt para el hash; sin tokens en la URL salvo reset de un solo uso.
- Minimización: solo email, nombre y rol; el seudónimo se mantiene para el
  piloto (FERPA/GDPR).

---

## 9. Secuencia

1. **10.1** auth + roles (prerequisite del piloto).
2. **10.2** admin.
3. **10.3** autorización en vistas.
4. **10.4** verificación.
5. **10.5** autoría de experiencias.

---

## 10. Implementación (10.1–10.5)

- `backend/app/auth.py`: bcrypt, JWT (HS256), guards (`require_user`, `require_roles`),
  cookie http-only y envío SMTP con `EmailOutbox`.
- `backend/app/api/auth.py`: `/api/auth/login|logout|me|register|forgot-password|reset-password`.
- `backend/app/api/admin.py`: `/api/admin/users`, `/courses`, `/courses/{id}/enroll`, `/outbox`.
- `backend/app/api/experiences.py`: `/api/teacher/experiences/{generate,list,get,patch,publish,delete}`.
- `backend/app/competition/experience.py` + `experience_service.py`: generación con LLM,
  revisión y publicación.
- `backend/app/db.py`: `User`, `EmailOutbox`, `Course`, `CourseEnrollment`, `Experience`;
  `user_id` en `Learner`/`Teacher` con migración ligera (`ensure_user_columns`).
- `backend/app/competition/runtime.py`: **case-aware** (líneas, opciones, etapas y
  consecuencias del caso); `service.py` mantiene un runtime por experiencia.
- `backend/app/db_init.py`: `bootstrap_admin` (email por env, password aleatoria y correo).
- `backend/app/main.py`: incluye los routers de auth, admin y experiencias.
- `backend/app/llm/clients.py`: `max_tokens` configurable (generación con 4000).
- **Proxy same-origin** `frontend/app/api/[...path]/route.js`: el navegador habla solo
  con el frontend y el proxy reenvía al backend conservando la cookie (JWT). Los client
  components usan `NEXT_PUBLIC_API_URL` vacío → rutas relativas.
- Frontend: `AuthProvider`/`useAuth`, `RequireRole`, `SessionMenu`, páginas
  `/login`, `/forgot-password`, `/reset-password`, `/teacher/experiences`, panel de
  usuarios en `/admin` y selector de experiencia en `/teacher/competition`.
- **190 pruebas backend**; E2E de login/admin/docente/estudiante y de generación de
  experiencias; 0 violaciones axe y 0 overflow.

### Entorno local
- `backend/.env` (gitignored): `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`,
  `SMTP_FROM`, `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_BOOTSTRAP_PASSWORD`.
- Correo verificado con una cuenta SMTP válida (Mailgun): los correos de registro y los
  de prueba quedan `sent` en el outbox (`/api/admin/outbox`). Si se usa un dominio
  sandbox, solo entrega a **destinatarios autorizados**.
- **Admin inicial:** `admin@example.com` (o `ADMIN_EMAIL`). La clave es
  `ADMIN_BOOTSTRAP_PASSWORD` en `.env` para BD nuevas; en la BD actual se fijó a
  `6X7w2huI1vaQbClt`. Si regeneras la BD (`down -v`), se crea con la clave del `.env`.
- **Usuarios de prueba** (se crean al arrancar si no existen, desde `.env`):
  - Docente: `teacher@example.com` / `Teacher123!` → cae en `/teacher`.
  - Estudiante: `student@example.com` / `Student123!` → cae en `/student`.

## 11. Referencias

- `fase-9-piloto.md` (activación del piloto), `PRODUCT.md`, `DESIGN.md`.
- `backend/app/db.py`, `backend/app/api/routes.py`, `backend/app/db_init.py`.
