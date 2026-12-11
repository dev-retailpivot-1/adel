"""Generación de experiencias de competición con LLM + plantilla estructural.

La experiencia generada es un "reskin" con la misma mecánica del asteroide:
3 etapas (travesia/minado/vuelta), 10 líneas, consecuencias, mercado, subasta y
roles. El LLM propone el contenido narrativo; el motor valida y rellena lo que
falte con la plantilla. Todo queda como datos, sujeto a revisión humana.
"""
from __future__ import annotations

import copy
import json
import re
from typing import Any, Dict, List, Optional

from .case import COMPETITION_CASE, LINE_IDS, LINE_OPTIONS, LINES, STAGE_SPECIALS, STAGES

SYSTEM = (
    "Diseñas simulaciones educativas de decisión estratégica bajo incertidumbre. "
    "Respondes solo con JSON válido, sin texto adicional."
)

PROMPT = """Crea una experiencia de simulación grupal para el objetivo de aprendizaje "{title}".
Contexto: {description}

Debe tener la misma estructura que una simulación de minería espacial:
- 3 etapas con ids fijos: travesia, minado, vuelta (con título y descripción propios).
- 10 líneas de decisión con ids fijos: {line_ids}.
  Cada una con label, category (inteligencia|personas|cohete|infraestructura|operaciones) y question.
- 3 opciones por línea (claves A, B, C) con un texto corto cada una (A inversión fuerte, B media, C mínima).

Devuelve un JSON con este formato:
{{
  "title": "...",
  "description": "...",
  "stages": [
    {{"id": "travesia", "title": "...", "description": "..."}},
    {{"id": "minado", "title": "...", "description": "..."}},
    {{"id": "vuelta", "title": "...", "description": "..."}}
  ],
  "lines": [
    {{"id": "data", "label": "...", "category": "inteligencia", "question": "..."}}
  ],
  "options": [
    {{"line_id": "data", "texts": {{"A": "...", "B": "...", "C": "..."}}}}
  ]
}}
Asegúrate de incluir las 10 líneas y las 3 etapas con esos ids exactos."""


def _deepcopy_base(lo_id: str) -> Dict[str, Any]:
    base = copy.deepcopy(COMPETITION_CASE)
    base["lo_id"] = lo_id
    # La plantilla base trae listas de ids; las expandimos a objetos completos.
    base["lines"] = [dict(line) for line in LINES]
    base["stages"] = [dict(stage) for stage in STAGES]
    base["line_options"] = copy.deepcopy(LINE_OPTIONS)
    base["stage_specials"] = copy.deepcopy(STAGE_SPECIALS)
    return base


def _parse_json(text: str) -> Dict[str, Any]:
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    return json.loads(text)


def _merge(base: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
    case = copy.deepcopy(base)
    case["title"] = data.get("title") or case.get("title")
    case["description"] = data.get("description") or case.get("description")

    stage_by_id = {s["id"]: s for s in data.get("stages", []) if s.get("id")}
    for stage in case.get("stages", []):
        incoming = stage_by_id.get(stage["id"])
        if incoming:
            stage["title"] = incoming.get("title") or stage["title"]
            stage["description"] = incoming.get("description") or stage["description"]

    line_by_id = {l["id"]: l for l in data.get("lines", []) if l.get("id")}
    for line in case.get("lines", []):
        incoming = line_by_id.get(line["id"])
        if incoming:
            line["label"] = incoming.get("label") or line["label"]
            line["category"] = incoming.get("category") or line["category"]
            line["question"] = incoming.get("question") or line["question"]

    options_by_line = {o.get("line_id"): o.get("texts", {}) for o in data.get("options", [])}
    for line in case.get("lines", []):
        texts = options_by_line.get(line["id"])
        if not texts:
            continue
        for opt in case.get("line_options", {}).get(line["id"], []):
            if opt["key"] in texts:
                opt["text"] = texts[opt["key"]]
    return case


# ======================================================================
# Narrativa por ronda (punto 10)
# ======================================================================
# Regla estricta: la narrativa solo puede usar cifras y eventos que el motor
# haya producido. El LLM, si se usa, recibe únicamente datos reales y su salida
# se valida; ante cualquier duda degrada a la plantilla determinista.

NARRATIVE_SYSTEM = (
    "Eres un narrador de simulaciones educativas. Explicas decisiones y consecuencias "
    "sin inventar cifras ni eventos. Respondes solo con JSON válido."
)

NARRATIVE_PROMPT = """Cuenta qué pasó en esta ronda de una simulación de minería espacial.

Objetivo de aprendizaje: {learning_goal}
Evento de la ronda: {event}

Estado real del grupo tras la ronda:
- Presupuesto: {budget} $M · Deuda: {debt} $M
- Progreso: {progress} % · Producción acumulada: {production} t
- Vendido: {sold} t · Ingresos: {revenue} $M · NPV: {npv} $M
- Reputación: {reputation} · Bajas: {deaths}
- Gasto de la ronda: {spend} $M

Decisiones ganadoras (línea: opción):
{decisions}

Eventos del motor que ocurrieron (solo estos):
{events}

Capacidades finales:
{capabilities}

Devuelve JSON con exactamente estas claves:
{{"what_happened": "qué pasó", "why": "por qué pasó", "key_decision": "qué decisión cambió el resultado", "reflection_question": "pregunta para reflexionar"}}
Está prohibido inventar números o eventos que no aparezcan arriba. Si algo no está en los datos, dilo en palabras sin cifras."""


def _collect_numbers(value: Any, out: set) -> None:
    """Recoge los números reales disponibles para validar la narrativa."""
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        out.add(float(value))
    elif isinstance(value, dict):
        for v in value.values():
            _collect_numbers(v, out)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _collect_numbers(v, out)


def _format_number(x: float) -> str:
    """Formatea un número como puede aparecer en el texto (hasta 3 decimales)."""
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return f"{x:.3f}".rstrip("0").rstrip(".")


def _number_variants(x: float) -> set:
    """Variantes de formato aceptables para un mismo número real."""
    variants = {_format_number(x)}
    for digits in (1, 2, 3):
        variants.add(f"{x:.{digits}f}")
    return variants


def validate_narrative_numbers(
    narrative: Dict[str, str],
    round_data: Dict[str, Any],
    *,
    extra_allowed: Optional[List[float]] = None,
) -> bool:
    """True si todas las cifras de la narrativa provienen del estado real.

    `extra_allowed` cubre números estructurales derivados (p. ej. el número de
    ronda = `stage_round + 1`) que no existen literalmente en los datos.
    """
    allowed: set = set()
    _collect_numbers(round_data, allowed)
    for value in extra_allowed or []:
        allowed.add(float(value))
    allowed_text = set()
    for x in allowed:
        allowed_text |= _number_variants(x)
        allowed_text |= _number_variants(round(x * 100.0, 3))
    for text in narrative.values():
        for token in re.findall(r"-?\d+(?:[.,]\d+)?", str(text)):
            token = token.replace(",", ".")
            if token not in allowed_text:
                return False
    return True


def build_round_narrative(round_data: Dict[str, Any]) -> Dict[str, str]:
    """Narrativa determinista: solo interpola datos reales del motor."""
    stage = str(round_data.get("stage_id", ""))
    rnd = int(round_data.get("stage_round", 0)) + 1
    goal = str(round_data.get("learning_goal", ""))
    event = str(round_data.get("event", ""))
    question = str(round_data.get("debrief_question", ""))
    v = round_data.get("variables") or {}
    decisions = round_data.get("decisions") or {}
    events = round_data.get("events") or []
    spend = float(round_data.get("spend", 0.0))

    metrics = (
        f"presupuesto {v.get('budget', 0.0)} $M, deuda {v.get('debt', 0.0)} $M, "
        f"progreso {v.get('progress', 0.0)} %, producción {v.get('production', 0.0)} t, "
        f"vendido {v.get('sold', 0.0)} t, ingresos {v.get('revenue', 0.0)} $M, "
        f"NPV {v.get('npv', 0.0)} $M, bajas {v.get('deaths', 0.0)}"
    )
    what = f"Ronda {rnd} de {stage}. Evento: {event}. Gasto {spend} $M; {metrics}."
    for ev in events:
        msg = ev.get("message") if isinstance(ev, dict) else None
        if msg:
            what += f" {msg}"

    why_parts: List[str] = []
    caps = [
        f"{k} {round(float(val), 1)}"
        for k, val in (round_data.get("capabilities") or {}).items()
    ]
    if caps:
        why_parts.append("Capacidades finales: " + ", ".join(caps) + ".")
    for ev in events:
        if not isinstance(ev, dict):
            continue
        prob = ev.get("probability")
        roll = ev.get("roll")
        if prob is not None and roll is not None:
            why_parts.append(
                f"El evento {ev.get('type')} tenía probabilidad {prob} y el roll fue {roll}."
            )
        elif prob is not None:
            why_parts.append(f"El evento {ev.get('type')} tenía probabilidad {prob}.")
    why = " ".join(why_parts) or "Sin eventos que explicaran un cambio de estado."

    key_decision = "No hubo decisiones registradas."
    best_label = None
    best_cap = float("-inf")
    for line_id, info in decisions.items():
        if not isinstance(info, dict):
            continue
        cap = float(info.get("capability", 0.0))
        if cap > best_cap:
            best_cap = cap
            best_label = f"{line_id} ({info.get('winner', '?')})"
    if best_label:
        key_decision = (
            f"La decisión de mayor impacto fue {best_label}, con {best_cap} de capacidad."
        )

    goal_txt = f" Objetivo de la ronda: {goal}" if goal else ""
    return {
        "what_happened": what,
        "why": why + goal_txt,
        "key_decision": key_decision,
        "reflection_question": question,
    }


def generate_round_narrative(
    round_data: Dict[str, Any],
    *,
    llm_client: Optional[Any] = None,
) -> Dict[str, str]:
    """Narrativa por ronda. Con LLM enriquece; sin LLM (o si falla) usa plantilla.

    Si el LLM inventa cifras o eventos, se descarta y se usa la plantilla.
    """
    template = build_round_narrative(round_data)
    if llm_client is None:
        return template
    v = round_data.get("variables") or {}
    decisions = round_data.get("decisions") or {}
    events = round_data.get("events") or []
    caps = round_data.get("capabilities") or {}
    try:
        prompt = NARRATIVE_PROMPT.format(
            learning_goal=round_data.get("learning_goal", ""),
            event=round_data.get("event", ""),
            budget=v.get("budget", 0.0),
            debt=v.get("debt", 0.0),
            progress=v.get("progress", 0.0),
            production=v.get("production", 0.0),
            sold=v.get("sold", 0.0),
            revenue=v.get("revenue", 0.0),
            npv=v.get("npv", 0.0),
            reputation=v.get("reputation", 50.0),
            deaths=v.get("deaths", 0.0),
            spend=round_data.get("spend", 0.0),
            decisions="\n".join(
                f"- {lid}: {info.get('winner', '?')}" if isinstance(info, dict) else f"- {lid}"
                for lid, info in decisions.items()
            )
            or "-",
            events="\n".join(
                f"- {ev.get('type')}: {ev.get('message')}" for ev in events if isinstance(ev, dict)
            )
            or "-",
            capabilities="\n".join(f"- {k}: {val}" for k, val in caps.items()) or "-",
        )
        raw = llm_client.chat([
            {"role": "system", "content": NARRATIVE_SYSTEM},
            {"role": "user", "content": prompt},
        ])
        data = _parse_json(raw)
        narrative = {k: str(data[k]) for k in (
            "what_happened", "why", "key_decision", "reflection_question"
        ) if k in data}
        if len(narrative) != 4:
            return template
        if not validate_narrative_numbers(
            narrative,
            round_data,
            extra_allowed=[int(round_data.get("stage_round", 0)) + 1],
        ):
            return template
        return narrative
    except Exception:
        return template


def generate_case(
    lo_id: str,
    title: str,
    description: str = "",
    *,
    llm_client: Optional[Any] = None,
) -> Dict[str, Any]:
    """Genera el caso. Si no hay LLM o falla, devuelve la plantilla re-titulada."""
    base = _deepcopy_base(lo_id)
    base["title"] = title or base.get("title")
    base["description"] = description
    if llm_client is None:
        return base
    prompt = PROMPT.format(
        title=title,
        description=description or "decisión estratégica bajo incertidumbre",
        line_ids=", ".join(LINE_IDS),
    )
    try:
        raw = llm_client.chat([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ])
        data = _parse_json(raw)
        return _merge(base, data)
    except Exception:
        return base
