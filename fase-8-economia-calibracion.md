# Fase 8 · Economía y calibración (plan)

Estado: **8.1 – 8.5 implementadas (2026-11-15)**.
Este documento describe la mecánica y las decisiones; el código está en
`backend/app/competition/` y las vistas de competición.

Complementa `fase-8-competencia.md` (paquetes de 10 líneas, votación por mayoría,
consecuencias), que sí está implementado.

## Decisiones confirmadas

- **Presupuesto:** un solo presupuesto de $100M (sin tramos). Se muestra una
  **proyección** de costos futuros.
- **Tasas:** deuda 5 % por etapa; NPV con descuento 5 % por etapa.
- **Precio del material:** $2.00/t inicial, −$0.01/t por tonelada vendida y
  −5 % por ronda, con piso.
- **Fallecidos:** $2M por fallecido, tripulación 4, muertes en explosión y deriva.
- **Transporte:** la capacidad por cohete sube con Propulsión/Estructura.
- **Regreso:** 1 ronda por cohete, escalonados (uno por ronda).
- **Venta:** por arribo.
- **Roles:** auto-asignados por orden de miembro, reasignables por el docente.
- **Predicción:** por etapa y por miembro.
- **Rondas:** se mantiene el paquete de 10 líneas; las 3–4 líneas calientes
  llegarán en 8.5.

## 8.1 · Núcleo económico

### Variables
- Por grupo: `cash`, `debt`, `production`, `material_returned`, `revenue`,
  `deaths`, `npv`, `rockets`.
- Compartidas: `market_price` (dinámico), `round`.

### Fórmulas (tuneables en `case.py`)
- Cada opción cuesta al resolver la ronda. Si `cash < 0`: `debt += −cash; cash = 0`.
- Al cierre de etapa: `debt ×= 1.05`.
- **Primera llegada:** `debt = max(0, debt − ingreso); cash += resto`.
- **Extracción (Minado):** `production += f(talento, insumos, estructura)`.
- **Capacidad:** `capacity = g(propulsion, estructura)`; `rockets = ⌈production / capacity⌉`.
- **Vuelta:** 1 cohete por ronda; cada arribo vende `min(restante, capacity)`.
- **Precio:** `max(piso, 2.00 × 0.95^ronda − 0.01 × toneladas_vendidas)`.
- **Muertes:** 4 tripulantes; explosión y deriva los matan; `$2M` c/u.
- **NPV:** flujos por ronda descontados (≈5 % por etapa). **Ranking por NPV.**

### Proyección
Con el estado actual y el catálogo de opciones: rangos de costos futuros, carga a
transportar, capacidad por cohete, nº de cohetes, fecha de llegada pronosticada,
precio esperado y NPV proyectado.

## 8.2 · Calibración y roles

### Predecir antes de ver
- Cada miembro registra **llegada (ronda), toneladas y NPV** antes de desbloquear
  la proyección, en cada etapa.
- Comparación **predicción → proyección → realidad** = **calibración** (expone el
  sesgo de resultado). Se muestra en el debrief.

### Roles asimétricos
- **Finanzas:** caja, deuda, costos reales, rangos.
- **Ingeniería:** riesgo real, calidad, señales.
- **Operaciones:** extracción, capacidad, combustible.
- **Seguridad/Ética:** probabilidad de muerte, tripulación, licencia.
- **Comunicaciones:** pistas de rivales, mercado, negociación.
- Cada miembro ve solo su panel privado + el panel común.

### Voto con confianza y disidencia
- Cada voto lleva **justificación breve + confianza (0–1)**; la minoría registra su
  razón.
- **Desempate transparente:** gana la opción del **rol experto en esa línea**
  (p. ej. Propulsión → Ingeniería), no la primera propuesta.
- El debrief muestra **quién tenía razón**.

### Evidencia
- Se mantiene la evidencia grupal (mastery) y se añade **evidencia individual por
  rol** (predicción, disidencia, calibración).

## 8.3 · Incertidumbre y sinergias (implementado)

- **Rangos**: los efectos se muestran como rango (`capability_low`–`capability_high`);
  **Data reduce la incertidumbre** (`uncertainty_factor`), o sea inteligencia comprable.
- **Sinergias**: `cohete_integral` (Propulsión+Estructura+Insumos → menos riesgo y +10 % capacidad),
  `tripulacion_integral` y `inteligencia_operativa`. Evitan la opción dominante por línea.
- **Eventos probabilísticos con semilla fija**: cada regla tiene `probability` según las
  decisiones previas, **señal débil** visible y semilla registrada. El debrief muestra
  probabilidad y tirada: ¿mala suerte o mala decisión?

## 8.4 · Marcador multicriterio (implementado)

- `score = 0.5·NPV(norm) + 0.2·seguridad + 0.15·reputación + 0.15·calibración`.
- Muertes con consecuencias **no monetarias**: −20 reputación, **investigación** que frena
  la siguiente ronda y **pérdida de licencia** si muere toda la tripulación. La reputación
  y la licencia **afectan el precio** (`reputation_factor`).

## 8.5 · Juego y espectáculo (implementado)

- **3–4 líneas calientes** por ronda (rotan) + resto en **piloto automático** + **temporizador**.
- **Retención de venta** (`withhold`): si ≥2 grupos retienen, se forma **cártel** y el precio
  se sostiene; retener solo pierde la venta. Interdependencia vía mercado compartido.
- **Información parcial del rival** (pistas: endeudado, con bajas, alta producción, sin licencia).
- **Tripulación con nombre y perfil**; las muertes nombran a la tripulación.
- **Narrativa en vivo**: noticias por etapa, señales, cuenta regresiva y cliffhanger.
- **Remontada**: el último del marcador recibe un bono de precio en la Vuelta.
- **Insignias de aprendizaje**: mejor calibrado, mejor disidencia, decisión más valiente.
- **Debrief**: predicción vs realidad y línea de tiempo de decisiones y eventos.

### Extensión: subasta de ventanas y negociación formal (implementada)

- **Subasta de ventanas de lanzamiento**: tres ventanas (`temprana`, `media`, `tardia`)
  con `arrival_offset` y `price_multiplier`. Los grupos pujan (`/bid`) y se asignan al
  entrar a la Vuelta (`resolve_auction`); el más alto se lleva la ventana que pidió y paga su puja.
- **Negociación formal**: acuerdos `alianza` (bono de precio para ambos) y `cartel`
  (retención coordinada) entre grupos (`/agreements` y `/agreements/respond`).
  **Traicionar** una alianza (retener estando aliado) cuesta reputación.

## Verificación

- **177 pruebas backend** (economía, roles, calibración, sinergias, semilla, multicriterio,
  líneas calientes, cártel, insignias, subasta de ventanas y negociación).
- E2E de API y navegador; **0 violaciones axe** y **0 overflow** (dark/light, 1440 y 390).

## Implementación

- `competition/case.py`: constantes, `extraction_per_round`, `rocket_capacity`,
  `market_price_at`, `DEATH_RULES`, roles, `LINE_EXPERT_ROLE`, `uncertainty_factor`,
  `SYNERGIES`, `SCORE_WEIGHTS`, `reputation_factor`, `calibration_score`,
  `hot_lines`, `NEWS_TEMPLATES`, `CREW_NAMES`.
- `competition/runtime.py`: cash/deuda/intereses, extracción, venta por arribos,
  fallecidos (con nombre), NPV, **score**, ranking, predicción, disidencia, desempate
  por rol, información privada, proyección, **sinergias**, **eventos con semilla**,
  **consecuencias no monetarias**, **withhold/cártel**, **remontada**, **insignias**,
  narrativa y debrief.
- `competition/service.py` + `api/routes.py`: `/round?learner_id=`, `/choose`,
  `/dissent`, `/predict`, `/projection`, `/ranking`, `/debrief`, `/badges`,
  `/withhold`, `/bid`, `/agreements`, `/agreements/respond` y
  `/teacher/competition/{id}/roles`.
- Frontend: panel privado por rol, predicción/proyección, voto con confianza y
  justificación, disidencia, ranking con score, señales, noticias, rivales, tripulación,
  retención, **subasta de ventanas**, **negociación formal**, insignias y debrief.

## Secuencia de implementación
1. `competition/case.py` (tasas, curva de precio, mortalidad, capacidad, predicciones).
2. `competition/runtime.py` (caja/deuda, extracción, venta, NPV, ranking, predicción,
   desempate por rol).
3. `db.py` + `service.py` + `routes.py` (roles, predicciones, proyección, ranking).
4. Frontend (paquete de 10, panel de caja/proyección, predicción, panel por rol,
   debrief).
5. Tests + E2E + axe/overflow.
