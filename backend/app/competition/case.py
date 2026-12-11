"""Caso de competición grupal (Fase 8).

Tres etapas (Travesía, Minado, Vuelta). Cada ronda es un paquete de 10
líneas de decisión **fijas**; lo que cambia por etapa son los montos, las
unidades y los efectos. Cada línea se resuelve por votación mayoritaria.

Principios:
- Determinista: mismo estado -> misma resolución. Sin azar en la consequences.
- El listado de líneas no cambia; solo sus cantidades y efectos.
- Una línea puede tener varias propuestas; gana la más votada.
- Consecuencias legibles: explosión, fallo de ensamblado, tripulación no
  lista, corte de comunicaciones, escasez de insumos.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

COMPETITION_CASE_ID = "comp_asteroid_01"
LO_ID = "lo_asteroid_01"

# --- Las 10 líneas fijas. El `id` es también la capacidad que acumulan. ---

LINES: List[Dict[str, Any]] = [
    {
        "id": "data",
        "label": "Data",
        "category": "inteligencia",
        "skill_id": "skill_orbital_timing",
        "question": "¿Cuánto inviertes en datos, telemetría e inteligencia de misión?",
    },
    {
        "id": "talento",
        "label": "Talento",
        "category": "personas",
        "skill_id": "skill_leadership",
        "question": "¿Cuánto inviertes en talento, entrenamiento y rotación de la tripulación?",
    },
    {
        "id": "propulsion",
        "label": "Propulsión",
        "category": "cohete",
        "skill_id": "skill_risk_cost",
        "question": "¿Cuánto inviertes en motores y propulsión?",
    },
    {
        "id": "estructura",
        "label": "Estructura",
        "category": "cohete",
        "skill_id": "skill_risk_cost",
        "question": "¿Cuánto inviertes en el chasis y el ensamblado?",
    },
    {
        "id": "navegacion",
        "label": "Navegación",
        "category": "cohete",
        "skill_id": "skill_orbital_timing",
        "question": "¿Cuánto inviertes en navegación y corrección de trayectoria?",
    },
    {
        "id": "comunicaciones",
        "label": "Comunicaciones",
        "category": "infraestructura",
        "skill_id": "skill_risk_cost",
        "question": "¿Cuánto inviertes en comunicaciones?",
    },
    {
        "id": "centro_control",
        "label": "Centro de control",
        "category": "infraestructura",
        "skill_id": "skill_leadership",
        "question": "¿Cuánto inviertes en el centro de control?",
    },
    {
        "id": "estacion",
        "label": "Estación de despegue",
        "category": "infraestructura",
        "skill_id": "skill_risk_cost",
        "question": "¿Cuánto inviertes en la estación de despegue?",
    },
    {
        "id": "liderazgo",
        "label": "Liderazgo",
        "category": "personas",
        "skill_id": "skill_leadership",
        "question": "¿Cuánto inviertes en liderazgo y cohesión?",
    },
    {
        "id": "insumos",
        "label": "Insumos",
        "category": "operaciones",
        "skill_id": "skill_risk_cost",
        "question": "¿Cuánto inviertes en insumos?",
    },
]

LINE_IDS = [line["id"] for line in LINES]

# --- Líneas propias de una etapa (Fase b). -------------------------------
# Travesía mantiene el listado base; Minado añade Energía y Logística;
# Vuelta deja solo 5 líneas visibles y el resto queda en piloto automático.

EXTRA_LINES: Dict[str, List[Dict[str, Any]]] = {
    "minado": [
        {
            "id": "energia",
            "label": "Energía",
            "category": "operaciones",
            "skill_id": "skill_risk_cost",
            "question": "¿Cuánto inviertes en energía para la extracción continua?",
        },
        {
            "id": "logistica",
            "label": "Logística",
            "category": "operaciones",
            "skill_id": "skill_negotiation_cooperation",
            "question": "¿Cuánto inviertes en logística y capacidad de transporte?",
        },
    ],
}

STAGE_LINE_IDS: Dict[str, List[str]] = {
    "travesia": list(LINE_IDS),
    "minado": list(LINE_IDS) + ["energia", "logistica"],
    "vuelta": list(LINE_IDS),
}

VISIBLE_STAGE_LINE_IDS: Dict[str, List[str]] = {
    "travesia": list(STAGE_LINE_IDS["travesia"]),
    "minado": list(STAGE_LINE_IDS["minado"]),
    "vuelta": ["data", "navegacion", "propulsion", "insumos", "liderazgo"],
}

ALL_LINE_IDS: List[str] = list(LINE_IDS) + [
    line["id"] for extras in EXTRA_LINES.values() for line in extras
]


def stage_line_ids(stage_id: str, *, visible: bool = False) -> List[str]:
    """Líneas activas (o visibles) de una etapa."""
    source = VISIBLE_STAGE_LINE_IDS if visible else STAGE_LINE_IDS
    return list(source.get(stage_id, LINE_IDS))


# --- Etapas: el docente configura las rondas (por defecto 5/5/3). ---

STAGES: List[Dict[str, Any]] = [
    {
        "id": "travesia",
        "title": "Travesía",
        "rounds": 5,
        "unit": "$M de desarrollo",
        "cost_factor": 1.0,
        "cap_factor": 1.0,
        "progress_target": 100.0,
        "description": "Construcción, pre-compra de insumos y lanzamiento. "
        "Invertir pronto en insumos puede fijar un buen precio, pero resta presupuesto.",
    },
    {
        "id": "minado",
        "title": "Minado",
        "rounds": 5,
        "unit": "$M de operaciones",
        "cost_factor": 1.3,
        "cap_factor": 1.1,
        "progress_target": 100.0,
        "description": "Extracción en el asteroide. Repuestos, energía y logística "
        "mandan; las comunicaciones pueden fallar a mitad de la operación.",
    },
    {
        "id": "vuelta",
        "title": "Vuelta",
        "rounds": 3,
        "unit": "$M de regreso",
        "cost_factor": 0.8,
        "cap_factor": 0.9,
        "progress_target": 100.0,
        "description": "Regreso con la carga. Navegación, combustible y estado de "
        "la tripulación deciden si llegas.",
    },
]

STAGE_IDS = [stage["id"] for stage in STAGES]

# --- Opciones base por línea (coste en $M, capacidad 0-100, efectos). ---
# `risk` ordena los empates: menor = más prudente.

LINE_OPTIONS: Dict[str, List[Dict[str, Any]]] = {
    "data": [
        {"key": "A", "text": "Inteligencia completa: telemetría + modelado orbital", "cost": 9, "cap": 22, "risk": 1, "effects": {"progress": 2.0}},
        {"key": "B", "text": "Inteligencia básica: telemetría esencial", "cost": 4, "cap": 10, "risk": 0, "effects": {}},
        {"key": "C", "text": "Sin inversión: datos en bruto", "cost": 0, "cap": 1, "risk": 2, "effects": {}},
    ],
    "talento": [
        {"key": "A", "text": "Contratar y entrenar a fondo", "cost": 9, "cap": 22, "risk": 1, "effects": {"team_trust": 5.0}},
        {"key": "B", "text": "Entrenamiento puntual", "cost": 4, "cap": 10, "risk": 0, "effects": {"team_trust": 2.0}},
        {"key": "C", "text": "Plantilla actual, sin entrenamiento", "cost": 0, "cap": 1, "risk": 2, "effects": {}},
    ],
    "propulsion": [
        {"key": "A", "text": "Motores potentes y probados", "cost": 12, "cap": 26, "risk": 1, "effects": {"progress": 4.0, "rocket_risk": -0.03}},
        {"key": "B", "text": "Propulsión estándar", "cost": 6, "cap": 13, "risk": 0, "effects": {"progress": 2.0}},
        {"key": "C", "text": "Motores justos, al límite", "cost": 0, "cap": 1, "risk": 2, "effects": {"rocket_risk": 0.02}},
    ],
    "estructura": [
        {"key": "A", "text": "Chasis reforzado y ensamblado auditado", "cost": 11, "cap": 24, "risk": 1, "effects": {"rocket_risk": -0.04}},
        {"key": "B", "text": "Estructura estándar", "cost": 5, "cap": 12, "risk": 0, "effects": {"rocket_risk": -0.02}},
        {"key": "C", "text": "Ensamblado rápido, sin auditoría", "cost": 0, "cap": 1, "risk": 2, "effects": {"rocket_risk": 0.03}},
    ],
    "navegacion": [
        {"key": "A", "text": "Navegación autónoma con corrección fina", "cost": 8, "cap": 20, "risk": 1, "effects": {"progress": 3.0}},
        {"key": "B", "text": "Navegación asistida desde tierra", "cost": 4, "cap": 10, "risk": 0, "effects": {"progress": 1.0}},
        {"key": "C", "text": "Trayectoria nominal, sin corrección", "cost": 0, "cap": 1, "risk": 2, "effects": {}},
    ],
    "comunicaciones": [
        {"key": "A", "text": "Redundancia total de comunicaciones", "cost": 8, "cap": 22, "risk": 1, "effects": {}},
        {"key": "B", "text": "Comunicaciones estándar", "cost": 4, "cap": 11, "risk": 0, "effects": {}},
        {"key": "C", "text": "Un solo canal, sin respaldo", "cost": 0, "cap": 1, "risk": 2, "effects": {}},
    ],
    "centro_control": [
        {"key": "A", "text": "Centro de control con monitoreo 24/7", "cost": 8, "cap": 20, "risk": 1, "effects": {"rocket_risk": -0.02}},
        {"key": "B", "text": "Control por turnos", "cost": 4, "cap": 10, "risk": 0, "effects": {}},
        {"key": "C", "text": "Control mínimo", "cost": 0, "cap": 1, "risk": 2, "effects": {}},
    ],
    "estacion": [
        {"key": "A", "text": "Estación preparada para despegue rápido", "cost": 10, "cap": 22, "risk": 1, "effects": {"progress": 2.0}},
        {"key": "B", "text": "Estación operativa", "cost": 5, "cap": 11, "risk": 0, "effects": {}},
        {"key": "C", "text": "Despegue desde plataforma prestada", "cost": 0, "cap": 1, "risk": 2, "effects": {}},
    ],
    "liderazgo": [
        {"key": "A", "text": "Liderazgo visible y cohesión explícita", "cost": 7, "cap": 20, "risk": 1, "effects": {"team_trust": 8.0}},
        {"key": "B", "text": "Liderazgo de reunión semanal", "cost": 3, "cap": 10, "risk": 0, "effects": {"team_trust": 3.0}},
        {"key": "C", "text": "Cada uno en lo suyo", "cost": 0, "cap": 1, "risk": 2, "effects": {"team_trust": -3.0}},
    ],
    "insumos": [
        {"key": "A", "text": "Insumos completos", "cost": 10, "cap": 24, "risk": 1, "effects": {"fuel_stock": 8.0}},
        {"key": "B", "text": "Insumos ajustados", "cost": 5, "cap": 12, "risk": 0, "effects": {"fuel_stock": 4.0}},
        {"key": "C", "text": "Comprar sobre la marcha", "cost": 0, "cap": 1, "risk": 2, "effects": {}},
    ],
    # --- Líneas propias de Minado (Fase b). ---
    "energia": [
        {"key": "A", "text": "Planta de potencia redundante", "cost": 12, "cap": 26, "risk": 1, "effects": {"fuel_stock": 12.0}},
        {"key": "B", "text": "Energía suficiente para el turno", "cost": 6, "cap": 13, "risk": 0, "effects": {"fuel_stock": 5.0}},
        {"key": "C", "text": "Energía al límite, racionando", "cost": 0, "cap": 1, "risk": 2, "effects": {"fuel_stock": -5.0}},
    ],
    "logistica": [
        {"key": "A", "text": "Logística integral y transporte extra", "cost": 10, "cap": 22, "risk": 1, "effects": {"capacity_bonus": 10.0}},
        {"key": "B", "text": "Logística ajustada", "cost": 5, "cap": 11, "risk": 0, "effects": {"capacity_bonus": 5.0}},
        {"key": "C", "text": "Logística mínima, sin margen", "cost": 0, "cap": 1, "risk": 2, "effects": {"capacity_bonus": -5.0}},
    ],
}

# --- Alternativas B/C con trade-offs no monetarios (Fase b). --------------
# Se fusionan sobre `LINE_OPTIONS` cuando `alternative_tradeoffs` está activa.
# Cada línea tiene al menos una alternativa con un coste que no es solo dinero.

ALTERNATIVE_OPTIONS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "data": {
        "C": {
            "text": "Sin inversión: datos en bruto (proyección imprecisa)",
            "effects": {"projection_noise": 0.25},
        },
    },
    "navegacion": {
        "C": {
            "text": "Trayectoria nominal, sin corrección (puede atrasar la llegada)",
            "effects": {"return_slippage": 2.0},
        },
    },
    "liderazgo": {
        "B": {
            "text": "Reunión semanal con desempate constructivo",
            "effects": {"team_trust": 3.0, "consensus_bonus": 1.0},
        },
    },
    "propulsion": {
        "B": {
            "text": "Propulsión estándar (algo más arriesgada)",
            "effects": {"progress": 2.0, "rocket_risk": 0.03},
        },
        "C": {
            "text": "Motores justos, al límite (consumen más)",
            "effects": {"rocket_risk": 0.05, "fuel_stock": -5.0},
        },
    },
    "estructura": {
        "B": {
            "text": "Estructura estándar (menos capacidad de carga)",
            "effects": {"rocket_risk": -0.02, "capacity_bonus": -6.0},
        },
        "C": {
            "text": "Ensamblado rápido, sin auditoría (carga limitada)",
            "effects": {"rocket_risk": 0.06, "capacity_bonus": -10.0},
        },
    },
    "comunicaciones": {
        "C": {
            "text": "Un solo canal, sin respaldo (aislamiento)",
            "effects": {"relationships": -8.0},
        },
    },
    "centro_control": {
        "C": {
            "text": "Control mínimo (ligeramente más arriesgado)",
            "effects": {"rocket_risk": 0.03},
        },
    },
    "estacion": {
        "C": {
            "text": "Despegue desde plataforma prestada (retrasa)",
            "effects": {"progress": -3.0},
        },
    },
    "insumos": {
        "C": {
            "text": "Comprar sobre la marcha (combustible justo)",
            "effects": {"fuel_stock": -5.0},
        },
    },
    "talento": {
        "C": {
            "text": "Plantilla actual, sin entrenamiento (menos cohesión)",
            "effects": {"team_trust": -4.0},
        },
    },
    "energia": {
        "C": {
            "text": "Energía al límite, racionando (la extracción se frena)",
            "effects": {"fuel_stock": -8.0, "production": -4.0},
        },
    },
    "logistica": {
        "C": {
            "text": "Logística mínima (los cohetes van justos)",
            "effects": {"capacity_bonus": -10.0},
        },
    },
}

# --- Especiales por etapa: cambian texto y efectos, no el listado. ---

STAGE_SPECIALS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "travesia": {
        "insumos": {
            "A": {
                "text": "Pre-comprar insumos del regreso (bloquea precio)",
                "prebuy": True,
            },
        },
    },
    "minado": {
        "insumos": {
            "A": {"text": "Repuestos y energía para extracción continua"},
        },
    },
    "vuelta": {
        "insumos": {
            "A": {"text": "Carga y consumibles de regreso"},
        },
    },
}

# --- Mejoras activables (feature flags) -----------------------------------
# Toda mejora del rediseño tiene una bandera. `False` = comportamiento legacy,
# `True` = comportamiento nuevo. El docente puede sobrescribirlas por experiencia
# (`case_data["features"]`) sin tocar el motor.

FEATURES: Dict[str, bool] = {
    # Aditivas / seguras (activadas por defecto)
    "round_learning_goals": True,     # objetivo, evento y pregunta de debrief por ronda
    "health_indicators": True,        # semáforo verde/amarillo/rojo por capacidad
    "score_rebalance": True,          # pesos 0.40/0.20/0.15/0.25
    "final_reflection": True,         # "tres decisiones que cambiaría" + insignias
    "early_interaction": True,        # mercado T3, trueque M2, estimaciones M4, retención visible
    "causal_debrief": True,           # cadena decisión → capacidad → riesgo → resultado
    "llm_narrative": True,            # narrativa por ronda con LLM (fallback a plantilla)
    "economy_audit": True,            # script de verificación de economía
    "false_signals": True,            # T2 · señales débiles falsas (falso positivo)
    # Estructurales (validadas en fase b)
    "stage_specific_lines": True,     # listado de líneas propio por etapa
    "alternative_tradeoffs": True,    # B/C con trade-offs no monetarios
    "recoverable_damage": True,       # explosión recuperable en vez de fin de misión
}

# --- Indicadores de salud (Fase c) ----------------------------------------
# Verde: capability >= 55 · Amarillo: 40-54 · Rojo: < 40.
HEALTH_GREEN = 55.0
HEALTH_YELLOW = 40.0
HEALTH_YELLOW_MAX_RISK = 0.25   # probabilidad máxima en amarillo (en el borde rojo)
ROCKET_YELLOW_MIN = 0.30        # riesgo de cohete en amarillo (Fase f)
ROCKET_RED_MIN = 0.45           # riesgo de cohete en rojo

# Daño recuperable (Fase c): nadie queda fuera por una explosión.
GRAVE_DAMAGE_PRODUCTION_LOSS = 0.50  # fracción de producción perdida
GRAVE_DAMAGE_REPUTATION_HIT = 15.0
GRAVE_DAMAGE_REPAIR_COST = 8.0       # $M, se cobra al momento
GRAVE_DAMAGE_AUTO_PILOT_ROUNDS = 1   # rondas de investigación/piloto automático
GRAVE_DAMAGE_DEATHS = 1              # bajas (configurables; separadas de DEATH_RULES)


def health_status(capability: float) -> str:
    """Semáforo de una capacidad: green | yellow | red."""
    if capability >= HEALTH_GREEN:
        return "green"
    if capability >= HEALTH_YELLOW:
        return "yellow"
    return "red"


def capacity_risk(capability: float, *, threshold: float = HEALTH_YELLOW) -> float:
    """Probabilidad gradual de un evento ligado a una capacidad.

    - Rojo (< umbral): parte del máximo amarillo y sube hasta ~1 al acercarse a 0.
    - Amarillo (umbral..verde): de 0 a HEALTH_YELLOW_MAX_RISK al acercarse al rojo.
    - Verde (>= HEALTH_GREEN): 0.
    """
    if capability < threshold:
        span = threshold if threshold > 0 else 1.0
        return _clamp01(
            HEALTH_YELLOW_MAX_RISK
            + (threshold - capability) / (span * 1.5) * (1.0 - HEALTH_YELLOW_MAX_RISK)
        )
    if capability < HEALTH_GREEN:
        span = max(1e-6, HEALTH_GREEN - threshold)
        return _clamp01(HEALTH_YELLOW_MAX_RISK * ((HEALTH_GREEN - capability) / span))
    return 0.0


def rocket_risk_probability(rocket_risk: float) -> float:
    """Probabilidad gradual de explosión según el riesgo del cohete."""
    if rocket_risk >= ROCKET_RED_MIN:
        return _clamp01(
            HEALTH_YELLOW_MAX_RISK + (rocket_risk - ROCKET_RED_MIN) * 1.5
        )
    if rocket_risk >= ROCKET_YELLOW_MIN:
        span = max(1e-6, ROCKET_RED_MIN - ROCKET_YELLOW_MIN)
        return _clamp01(
            HEALTH_YELLOW_MAX_RISK * ((rocket_risk - ROCKET_YELLOW_MIN) / span)
        )
    return 0.0


# --- Configuración por ronda: objetivo de aprendizaje, evento y debrief -----
#Editable por el docente desde `case_data["round_config"]`. Índice = ronda de la
# etapa (0-based). Si una etapa tiene más rondas que entradas, se reutiliza la
# última configuración.

ROUND_CONFIG: Dict[str, List[Dict[str, str]]] = {
    "travesia": [
        {
            "learning_goal": "Decidir con información asimétrica: cada rol ve datos distintos y nadie lo ve todo.",
            "event": "Briefing de misión con información incompleta y distinta según el rol.",
            "debrief_question": "¿Qué dato te faltó para decidir mejor y cómo intentaste conseguirlo?",
        },
        {
            "learning_goal": "Distinguir señal de ruido antes de reaccionar.",
            "event": "Se reporta una señal débil que podría ser solo ruido; no tiene efecto mecánico directo.",
            "debrief_question": "¿Cómo distinguiste señal de ruido? ¿Qué coste tuvo actuar (o no) sobre ella?",
        },
        {
            "learning_goal": "Decisión intertemporal: pre-comprar ahora con oferta limitada o esperar.",
            "event": "Mercado de insumos con oferta limitada entre grupos: pre-comprar ahora o esperar.",
            "debrief_question": "¿Por qué compraste ahora o esperaste? ¿Qué información habría cambiado tu decisión?",
        },
        {
            "learning_goal": "Reconocer los errores propios a tiempo.",
            "event": "Inspección sorpresa: se revela el riesgo real de cada grupo.",
            "debrief_question": "¿Detectaste tus errores antes de la inspección? ¿Qué señal usaste?",
        },
        {
            "learning_goal": "Explicar la cadena completa de la etapa (decisión → consecuencia).",
            "event": "Lanzamiento: narrativa causal de todo lo ocurrido en Travesía.",
            "debrief_question": "¿Cuál fue la cadena causa-efecto de tu resultado en Travesía?",
        },
    ],
    "minado": [
        {
            "learning_goal": "Entender cómo el contexto cambia el coste/beneficio: aquí todo cuesta un 30 % más.",
            "event": "Operación de extracción con costes un 30 % superiores a Travesía (capacidad +10 %).",
            "debrief_question": "¿En qué cambió tu regla de 'cuánto gastar' respecto a Travesía?",
        },
        {
            "learning_goal": "Reciprocidad y confianza: cooperar o competir con un rival.",
            "event": "Un rival ofrece intercambiar información o repuestos.",
            "debrief_question": "¿Cooperaste o compartiste? ¿Qué esperabas a cambio y qué obtuviste?",
        },
        {
            "learning_goal": "Resiliencia y priorización cuando algo degrada pero no destruye.",
            "event": "Falla parcial de comunicaciones o combustible: degrada la operación, no la termina.",
            "debrief_question": "¿Qué priorizaste cuando la operación se degradó? ¿Qué sacrificaste?",
        },
        {
            "learning_goal": "Estrategia competitiva con información parcial (estimaciones rivales).",
            "event": "Se publican estimaciones de producción de los rivales; pueden ser inexactas.",
            "debrief_question": "¿Fiarte de las estimaciones rivales o de tus propios datos? ¿Por qué?",
        },
        {
            "learning_goal": "Valorar un recurso escaso: precio proyectado y preparación de la subasta.",
            "event": "Se abre la preparación de la subasta de ventanas con precio proyectado.",
            "debrief_question": "¿Cómo valoraste tu posición para la subasta? ¿Qué te llevó a esa valoración?",
        },
    ],
    "vuelta": [
        {
            "learning_goal": "Leer el mercado en vivo: subasta de ventanas con resultado revelado.",
            "event": "Subasta de ventanas de regreso; el resultado se revela en vivo.",
            "debrief_question": "¿Tu puja reflejó el valor real de la ventana? ¿Qué leerías distinto la próxima vez?",
        },
        {
            "learning_goal": "Dilema del cártel: incentivos individuales vs. beneficio colectivo.",
            "event": "Dilema de retención con cártel: la retención es visible para todos.",
            "debrief_question": "¿Retuviste o vendiste? ¿Qué esperabas que hicieran los demás?",
        },
        {
            "learning_goal": "Cierre: entender el score por criterio, no solo el NPV.",
            "event": "Cierre de la misión con desglose del score por criterio.",
            "debrief_question": "¿Qué criterio del score fue tu punto débil y cómo lo atenderías la próxima vez?",
        },
    ],
}


def round_config(stage_id: str, stage_round: int) -> Dict[str, Any]:
    """Configuración de una ronda (objetivo, evento, pregunta de debrief).

    Si la etapa no tiene entrada para esa ronda, reutiliza la última disponible;
    si no hay ninguna, devuelve textos vacíos.
    """
    rounds = ROUND_CONFIG.get(stage_id, [])
    if not rounds:
        return {
            "stage_id": stage_id,
            "stage_round": stage_round,
            "learning_goal": "",
            "event": "",
            "debrief_question": "",
        }
    idx = min(max(int(stage_round), 0), len(rounds) - 1)
    cfg = rounds[idx]
    return {
        "stage_id": stage_id,
        "stage_round": stage_round,
        "learning_goal": cfg["learning_goal"],
        "event": cfg["event"],
        "debrief_question": cfg["debrief_question"],
    }


# --- Variables iniciales ---

INITIAL_VARIABLES: Dict[str, Any] = {
    # Entorno / mercado (compartido entre grupos)
    "tons_sold": 0.0,         # toneladas vendidas en el mercado (compartido)
    "launch_window": 21,      # días hasta la ventana óptima
    "mission_day": 0,         # días
}

# Estado inicial por grupo: presupuesto (cash), capacidades (0-100) y operación
INITIAL_GROUP: Dict[str, Any] = {
    "budget": 100.0,          # cash disponible ($M)
    "debt": 0.0,              # descubierto ($M)
    "revenue": 0.0,           # ingresos por ventas ($M)
    "deaths": 0.0,            # fallecidos (tripulado)
    "death_cost": 0.0,        # costo acumulado por fallecidos ($M)
    "npv": 0.0,               # rentabilidad descontada ($M)
    "reputation": 50.0,       # 0-100; afecta el precio y el marcador
    "sold": 0.0,              # toneladas vendidas
    "material_returned": 0.0, # toneladas traídas de vuelta
    "rockets": 0.0,           # cohetes necesarios para la carga
    "fuel_stock": 100.0,      # unidades propias
    "progress": 0.0,          # 0-100, avance de la etapa
    "team_trust": 70.0,
    "rocket_risk": 0.35,
    "production": 0.0,
    "transport_capacity": 20.0,
    "relationships": 0.0,
    # Fase b · trade-offs no monetarios
    "projection_noise": 0.0,   # ensancha los rangos mostrados
    "return_slippage": 0.0,    # rondas de atraso en el arribo
    "consensus_bonus": 0.0,    # evita el coste de un empate conflictivo
    "capacity_bonus": 0.0,     # toneladas extra de carga por logística/estructura
    **{line_id: 20.0 for line_id in ALL_LINE_IDS},
}

# --- Motor de consecuencias (probabilístico con semilla fija) ---

def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


# Cada regla tiene una probabilidad que depende de las decisiones previas y una
# señal débil que se muestra antes del evento. La semilla hace reproducible el
# resultado (¿mala suerte o mala decisión?).
CONSEQUENCE_RULES: List[Dict[str, Any]] = [
    {
        "stage": "travesia",
        "id": "assembly_failed",
        "probability": lambda g, c: capacity_risk(c["estructura"]),
        "flag": "assembly_failed",
        "severity": "high",
        "signal": "Hay holguras inesperadas en el chasis.",
        "message": "La estructura no superó la auditoría: el ensamblado falla y la misión se retrasa.",
        "effects": {"progress": -25.0, "rocket_risk": 0.10},
    },
    {
        "stage": "travesia",
        "id": "crew_not_ready",
        "probability": lambda g, c: capacity_risk(c["talento"]),
        "flag": "crew_not_ready",
        "severity": "high",
        "signal": "La tripulación llega justa a la simulación.",
        "message": "El personal no está listo para el despegue; la tripulación entra en pánico controlado.",
        "effects": {"team_trust": -15.0, "progress": -10.0},
    },
    {
        "stage": "travesia",
        "id": "rocket_exploded",
        "probability": lambda g, c: rocket_risk_probability(g["rocket_risk"]),
        "flag": "rocket_destroyed",
        "severity": "critical",
        "signal": "Vibraciones anormales en el motor.",
        "message": "El cohete explota en la plataforma y sufre daño grave.",
        "effects": {"progress": -100.0},
    },
    {
        "stage": "minado",
        "id": "comms_lost",
        "probability": lambda g, c: capacity_risk(c["comunicaciones"]),
        "flag": "comms_lost",
        "severity": "critical",
        "signal": "Las comunicaciones empiezan a fallar.",
        "message": "Las comunicaciones se cortan a mitad de la operación; el cohete debe volver sin cargar.",
        "effects": {"returned_early": True, "progress": -20.0, "relationships": -10.0},
    },
    {
        "stage": "minado",
        "id": "fuel_shortage",
        "probability": lambda g, c: capacity_risk(g["fuel_stock"], threshold=30.0),
        "flag": "fuel_shortage",
        "severity": "high",
        "signal": "El combustible baja más rápido de lo previsto.",
        "message": "Queda poco combustible: la extracción se frena.",
        "effects": {"production": -15.0, "progress": -10.0},
    },
    {
        "stage": "vuelta",
        "id": "lost_on_return",
        "probability": lambda g, c: capacity_risk(max(c["navegacion"], c["propulsion"])),
        "flag": "lost_on_return",
        "severity": "critical",
        "signal": "La corrección de trayectoria se desvía.",
        "message": "La trayectoria de regreso falla; la nave deriva y la carga se pierde.",
        "effects": {"production": -50.0, "progress": -30.0},
    },
]


# --- 8.3 · Incertidumbre y sinergias ---

UNCERTAINTY_BASE = 0.30       # ±30 % en el efecto que se muestra
UNCERTAINTY_MIN = 0.05
DATA_REDUCTION = 150.0        # Data alta reduce la incertidumbre


def uncertainty_factor(data: float) -> float:
    """Factor de incertidumbre mostrado; Data lo reduce."""
    return max(UNCERTAINTY_MIN, UNCERTAINTY_BASE * (1.0 - max(0.0, data) / DATA_REDUCTION))


SYNERGIES: List[Dict[str, Any]] = [
    {
        "id": "cohete_integral",
        "lines": ["propulsion", "estructura", "insumos"],
        "threshold": 40.0,
        "effects": {"rocket_risk": -0.05},
        "capacity_bonus": 0.10,
        "label": "Cohete integral",
    },
    {
        "id": "tripulacion_integral",
        "lines": ["talento", "liderazgo", "comunicaciones"],
        "threshold": 40.0,
        "effects": {"team_trust": 8.0},
        "label": "Tripulación integral",
    },
    {
        "id": "inteligencia_operativa",
        "lines": ["data", "navegacion", "centro_control"],
        "threshold": 40.0,
        "effects": {"progress": 5.0},
        "label": "Inteligencia operativa",
    },
]


def get_stage(stage_id: str) -> Dict[str, Any]:
    for stage in STAGES:
        if stage["id"] == stage_id:
            return stage
    raise ValueError(f"Etapa inválida: {stage_id}")


def get_line(line_id: str) -> Dict[str, Any]:
    for line in LINES:
        if line["id"] == line_id:
            return line
    raise ValueError(f"Línea inválida: {line_id}")


def stage_options(stage_id: str, line_id: str, *, prebuy: bool = False) -> List[Dict[str, Any]]:
    """Opciones de una línea en una etapa, con montos y unidad ajustados.

    El listado de líneas no cambia; cambian costes, capacidades y efectos.
    `prebuy` (insumos pre-comprados en Travesía) abarata los insumos del regreso.
    """
    stage = get_stage(stage_id)
    specials = STAGE_SPECIALS.get(stage_id, {}).get(line_id, {})
    options: List[Dict[str, Any]] = []
    for base in LINE_OPTIONS[line_id]:
        cost = base["cost"] * stage["cost_factor"] * COST_SCALE
        cap = base["cap"] * stage["cap_factor"]
        if prebuy and line_id == "insumos":
            cost *= 0.8
        opt = {
            "key": base["key"],
            "text": base["text"],
            "cost": round(cost, 1),
            "capability": round(cap, 1),
            "risk": base["risk"],
            "effects": dict(base["effects"]),
        }
        if base["key"] in specials:
            opt.update(specials[base["key"]])
        options.append(opt)
    return options


def initial_group_state() -> Dict[str, Any]:
    return dict(INITIAL_GROUP)


def initial_shared_state() -> Dict[str, Any]:
    return dict(INITIAL_VARIABLES)


# ======================================================================
# 8.1 · Economía
# ======================================================================

CAPITAL_TOTAL = 100.0          # $M, presupuesto único
# Fase f · factor de coste calibrable (los costes base se diseñaron para otra
# escala de presupuesto; este factor los pone a escala del capital real).
COST_SCALE = 0.13
DEBT_RATE = 0.05               # descubierto por etapa
DISCOUNT_RATE = 0.05           # descuento NPV por etapa
PRICE_BASE = 2.20              # $M por tonelada al inicio (Fase f)
PRICE_DROP_PER_TON = 0.01      # $M/t por tonelada vendida
PRICE_DECAY = 0.05             # caída del precio por ronda
PRICE_FLOOR = 0.20             # piso del precio
DEATH_COST = 2.0               # $M por fallecido (asignación a la familia)
CREW = 4                       # tripulación (piloto + 3 mineros)
RETURN_LAG = 1                 # rondas que tarda un cohete en volver

# Muertes por evento (consecuencia -> tripulantes fallecidos)
DEATH_RULES: Dict[str, int] = {
    "rocket_exploded": CREW,
    "lost_on_return": CREW,
}


def extraction_per_round(talento: float, insumos: float, estructura: float) -> float:
    """Toneladas extraídas por ronda en Minado."""
    return 2.0 + 0.25 * (talento + insumos + estructura) / 3.0


def rocket_capacity(propulsion: float, estructura: float) -> float:
    """Toneladas de carga por cohete."""
    return 20.0 + 0.8 * (propulsion + estructura) / 2.0


def market_price_at(round_index: float, tons_sold: float) -> float:
    """Precio de mercado en una ronda, dado lo ya vendido.

    Los primeros en vender cobran más: el precio cae con el tiempo y con el
    volumen ya colocado.
    """
    price = PRICE_BASE * ((1.0 - PRICE_DECAY) ** round_index) - PRICE_DROP_PER_TON * tons_sold
    return round(max(PRICE_FLOOR, price), 3)


# ======================================================================
# 8.2 · Roles asimétricos y calibración
# ======================================================================

ROLES: List[Dict[str, Any]] = [
    {
        "id": "finanzas",
        "label": "Finanzas",
        "expert_lines": ["data", "insumos"],
        "private": "cash, deuda, costos reales y proyección de costos",
    },
    {
        "id": "ingenieria",
        "label": "Ingeniería",
        "expert_lines": ["propulsion", "estructura", "navegacion", "energia"],
        "private": "riesgo real del cohete, calidad y capacidad de carga",
    },
    {
        "id": "operaciones",
        "label": "Operaciones",
        "expert_lines": ["talento", "centro_control", "estacion", "logistica"],
        "private": "extracción, combustible y capacidad de transporte",
    },
    {
        "id": "seguridad",
        "label": "Seguridad y Ética",
        "expert_lines": ["liderazgo"],
        "private": "probabilidad de muerte, estado de la tripulación y licencia",
    },
    {
        "id": "comunicaciones",
        "label": "Comunicaciones",
        "expert_lines": ["comunicaciones"],
        "private": "pistas de rivales, mercado y ventanas de negociación",
    },
]

ROLE_IDS = [role["id"] for role in ROLES]

LINE_EXPERT_ROLE: Dict[str, str] = {}
for _role in ROLES:
    for _line in _role["expert_lines"]:
        LINE_EXPERT_ROLE[_line] = _role["id"]


def assign_roles(members: List[str]) -> Dict[str, str]:
    """Auto-asigna roles por orden de miembro (los sobrantes rotan)."""
    roles: Dict[str, str] = {}
    for i, member in enumerate(members):
        roles[member] = ROLE_IDS[i % len(ROLE_IDS)]
    return roles


def role_of(roles: Dict[str, str], learner_id: str) -> Optional[str]:
    return roles.get(learner_id)


def expert_for_line(line_id: str) -> Optional[str]:
    return LINE_EXPERT_ROLE.get(line_id)


# ======================================================================
# 8.4 · Marcador multicriterio y consecuencias no monetarias
# ======================================================================

# Fase e · pesos rebalanceados (flag `score_rebalance`).
SCORE_WEIGHTS: Dict[str, float] = {
    "npv": 0.40,
    "seguridad": 0.20,
    "reputacion": 0.15,
    "calibracion": 0.25,
}
LEGACY_SCORE_WEIGHTS: Dict[str, float] = {
    "npv": 0.50,
    "seguridad": 0.20,
    "reputacion": 0.15,
    "calibracion": 0.15,
}


def active_score_weights(rebalanced: bool = True) -> Dict[str, float]:
    """Pesos vigentes según la bandera `score_rebalance`."""
    return dict(SCORE_WEIGHTS if rebalanced else LEGACY_SCORE_WEIGHTS)

# Consecuencias no monetarias de una muerte
DEATH_REPUTATION_HIT = 20.0
INVESTIGATION_ROUNDS = 1

# Fase b · empates y consenso
TIE_TRUST_HIT = 2.0            # coste de equipo cuando una línea se decide en empate
CONSENSUS_BONUS_NEEDED = 1.0   # nivel de consensus_bonus que evita el coste


def reputation_factor(reputation: float, *, license_lost: bool = False) -> float:
    """Multiplicador de precio según reputación (y licencia)."""
    factor = 0.8 + 0.4 * (max(0.0, min(100.0, reputation)) / 100.0)
    if license_lost:
        factor *= 0.8
    return round(factor, 3)


def calibration_score(error: float) -> float:
    """0-100; 100 = predicción exacta. `error` en $M de NPV."""
    return round(max(0.0, min(100.0, 100.0 - abs(error) / 2.0)), 1)


# ======================================================================
# 8.5 · Juego y espectáculo
# ======================================================================

HOT_LINES_PER_ROUND = 4
COMEBACK_BONUS = 0.05
CARTEL_BONUS = 0.03
CREW_NAMES = [
    {"name": "A. Ibarra", "role": "piloto"},
    {"name": "L. Ferrer", "role": "minera"},
    {"name": "D. Soto", "role": "ingeniero de vuelo"},
    {"name": "M. Roca", "role": "geóloga"},
]

NEWS_TEMPLATES = {
    "travesia": [
        "La ventana de lanzamiento se acerca; los motores pasan las pruebas.",
        "El mercado observa: el precio del material sigue alto.",
        "Se reportan {signal} en varios grupos.",
    ],
    "minado": [
        "La extracción avanza en el asteroide; {tons} t acumuladas en la flota.",
        "Los rivales negocian cargueros; el precio empieza a moverse.",
        "Se reportan {signal} en varios grupos.",
    ],
    "vuelta": [
        "Los cohetes de regreso entran en la atmósfera. Cliffhanger: ¿cargarán todos?",
        "El mercado contiene la respiración: cada arribo empuja el precio.",
        "Se reportan {signal} en varios grupos.",
    ],
}


def hot_lines(round_index: int, line_ids: Optional[List[str]] = None) -> List[str]:
    """Líneas calientes de la ronda (el resto queda en piloto automático).

    Fase b: rota sobre el listado visible de la etapa, no sobre las 10 base.
    """
    ids = list(line_ids or LINE_IDS)
    if not ids:
        return []
    count = min(HOT_LINES_PER_ROUND, len(ids))
    return [ids[(round_index * HOT_LINES_PER_ROUND + i) % len(ids)] for i in range(count)]


# --- Extensión: subasta de ventanas y negociación formal ---

RETURN_WINDOWS: List[Dict[str, Any]] = [
    {"id": "temprana", "label": "Ventana temprana", "arrival_offset": -1, "price_multiplier": 1.10, "cost": 8.0},
    {"id": "media", "label": "Ventana media", "arrival_offset": 0, "price_multiplier": 1.00, "cost": 3.0},
    {"id": "tardia", "label": "Ventana tardía", "arrival_offset": 1, "price_multiplier": 0.92, "cost": 0.0},
]

AGREEMENT_BONUS = 0.03       # alianza: bono de precio para ambos
BETRAYAL_HIT = 10.0          # reputación perdida por traicionar una alianza
AGREEMENT_KINDS = ("alianza", "cartel", "intercambio")

# --- Fase d · interacción temprana ----------------------------------------

# T3 · mercado de insumos con oferta limitada (Travesía, ronda 3 · índice 2).
SUPPLY_LOTS: List[Dict[str, Any]] = [
    {"id": "lote_40", "units": 40, "price": 5.0},
    {"id": "lote_30", "units": 30, "price": 4.0},
    {"id": "lote_20", "units": 20, "price": 3.0},
]
SUPPLY_MARKET_STAGE = "travesia"
SUPPLY_MARKET_ROUND = 2               # 0-based
SUPPLY_PREBUY_DISCOUNT = 0.15         # descuento adicional en insumos de Vuelta

# M2 · ofertas entre rivales (Minado, ronda 2 · índice 1).
INTERCHANGE_STAGE = "minado"
INTERCHANGE_ROUND = 1                # 0-based
INTERCHANGE_KINDS = ("repuestos", "informacion")
INTERCHANGE_EFFECTS: Dict[str, Dict[str, float]] = {
    "repuestos": {"fuel_stock": 6.0, "relationships": 3.0},
    "informacion": {"relationships": 5.0},
}

# M4 · estimaciones de producción rival (Minado, ronda 4 · índice 3).
PRODUCTION_ESTIMATE_STAGE = "minado"
PRODUCTION_ESTIMATE_ROUND = 3        # 0-based
PRODUCTION_ESTIMATE_NOISE = 0.30     # ±30 %
PRODUCTION_ESTIMATE_DECIMALS = 1

# T2 · señales débiles falsas (falso positivo sin causa real).
# Selección determinista por semilla en el runtime. No afecta a las señales
# reales del resto de rondas.
FALSE_SIGNALS: Dict[str, List[Dict[str, Any]]] = {
    "travesia": [
        {
            "stage_round": 1,  # T2
            "probability": 0.75,
            "signals": [
                "Se escucha una alarma breve en el hangar.",
                "Una lectura anómala parpadea en un sensor auxiliar.",
                "Hay una vibración leve al encender los equipos.",
            ],
        },
    ],
}


# ======================================================================
# Caso canónico (se construye al final: Reference a constants y tablas)
# ======================================================================

COMPETITION_CASE: Dict[str, Any] = {
    "id": COMPETITION_CASE_ID,
    "lo_id": LO_ID,
    "title": "Minería de asteroide cercano — competición grupal",
    "stages": [stage["id"] for stage in STAGES],
    "lines": [line["id"] for line in LINES],
    "extra_lines": {sid: [dict(line) for line in lines] for sid, lines in EXTRA_LINES.items()},
    "stage_line_ids": {sid: list(ids) for sid, ids in STAGE_LINE_IDS.items()},
    "visible_stage_line_ids": {sid: list(ids) for sid, ids in VISIBLE_STAGE_LINE_IDS.items()},
    "alternative_options": {lid: {k: dict(v) for k, v in opts.items()} for lid, opts in ALTERNATIVE_OPTIONS.items()},
    "round_config": {sid: [dict(c) for c in cfg] for sid, cfg in ROUND_CONFIG.items()},
    "supply_lots": [dict(lot) for lot in SUPPLY_LOTS],
    "interchange_effects": {k: dict(v) for k, v in INTERCHANGE_EFFECTS.items()},
    "production_estimate_noise": PRODUCTION_ESTIMATE_NOISE,
    "false_signals": {sid: [dict(s) for s in entries] for sid, entries in FALSE_SIGNALS.items()},
    "cost_scale": COST_SCALE,
    "return_windows": [dict(w) for w in RETURN_WINDOWS],
    "features": dict(FEATURES),
}
