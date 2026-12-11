"""Agentes IA para grupos de relleno.

Estrategias auditables y deterministas (mismo estado -> misma decisión).
`risk` es un rango 0-2: menor = más prudente.
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional


def cautious_decision(options: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Prudente: menor riesgo, pero cuida la caja si el presupuesto baja.

    Sin contexto (tests) mantiene el comportamiento histórico.
    """
    group = context.get("group") or {}
    if group and float(group.get("budget", 100.0)) < 40.0:
        # Con poco colchón, la prudencia también es no gastar (sin retrasar la llegada).
        return min(
            options,
            key=lambda o: (_slippage(o), o.get("cost", 0), o.get("risk", 0)),
        )["key"]
    return min(options, key=lambda o: (o.get("risk", 0), o.get("cost", 0)))["key"]


def _risk_delta(option: Dict[str, Any]) -> float:
    return float((option.get("effects") or {}).get("rocket_risk", 0.0))


def _slippage(option: Dict[str, Any]) -> float:
    return float((option.get("effects") or {}).get("return_slippage", 0.0))


def aggressive_decision(options: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Agresiva: invierte fuerte, pero descuida la seguridad y asume riesgo.

    Sin contexto (tests) mantiene el comportamiento histórico: mayor `risk`.
    """
    line_id = context.get("line_id")
    group = context.get("group") or {}
    if not group:
        return max(options, key=lambda o: (o.get("risk", 0), o.get("cost", 0)))["key"]
    budget = float(group.get("budget", 0.0))
    if budget < 25:
        return min(
            options,
            key=lambda o: (_slippage(o), o.get("cost", 0), -o.get("capability", 0)),
        )["key"]
    # Con colchón, apuesta fuerte en capacidad pero **descuida la seguridad**:
    # usa propulsión/estructura estándar (B), más barata y más arriesgada.
    # Eso le da un coste medible (daño) sin dejar de ser competitiva.
    if budget >= 55.0:
        if line_id in {"propulsion", "estructura", "centro_control"}:
            # Gambler determinista: a veces paga menos y asume más riesgo.
            roll = random.Random(
                f"{context.get('seed')}:{context.get('group_id')}:aggressive:"
                f"{context.get('stage_id')}:{line_id}"
            ).random()
            if roll < 0.25:
                c_options = [o for o in options if o.get("key") == "C"]
                if c_options:
                    return c_options[0]["key"]
        return max(
            options,
            key=lambda o: (
                o.get("capability", 0),
                -_risk_delta(o),
                -_slippage(o),
            ),
        )["key"]
    return min(
        options,
        key=lambda o: (_slippage(o), o.get("cost", 0), -o.get("capability", 0)),
    )["key"]


def opportunist_decision(options: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Oportunista: juega prudente y diferencia su juego en el mercado."""
    group = context.get("group") or {}
    if not group:
        return cautious_decision(options, context)
    budget = float(group.get("budget", 100.0))
    if budget < 25:
        return min(
            options,
            key=lambda o: (_slippage(o), o.get("cost", 0), -o.get("capability", 0)),
        )["key"]
    # Línea base prudente; con colchón, apuesta solo en líneas de alto efecto.
    line_id = context.get("line_id")
    high_value = line_id in {"insumos", "talento", "data"}
    if budget > 70 and high_value:
        return max(
            options,
            key=lambda o: (o.get("capability", 0), -o.get("cost", 0)),
        )["key"]
    return cautious_decision(options, context)


STRATEGIES = {
    "cautious": cautious_decision,
    "aggressive": aggressive_decision,
    "opportunist": opportunist_decision,
}


def ai_decision(strategy: Optional[str], options: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    func = STRATEGIES.get(strategy or "cautious", cautious_decision)
    return func(options, context)


# --- Fase d · interacciones entre grupos ------------------------------------
# Todas son deterministas y auditables: misma estrategia + mismo contexto ->
# misma decisión. `context` incluye solo datos reales del motor.

def ai_supply_choice(
    strategy: Optional[str],
    lots: List[Dict[str, Any]],
    context: Dict[str, Any],
) -> Optional[str]:
    """Elige un lote del mercado de insumos (T3). None = no compra."""
    if not lots:
        return None
    budget = float((context.get("group") or {}).get("budget", 0.0))
    affordable = [lot for lot in lots if float(lot.get("price", 0.0)) <= budget]
    if not affordable:
        return None
    key = strategy or "cautious"
    if key == "aggressive":
        return max(affordable, key=lambda l: l.get("units", 0))["id"]
    if key == "opportunist":
        if budget < 30.0:
            return min(affordable, key=lambda l: l.get("price", 0.0))["id"]
        return max(affordable, key=lambda l: l.get("units", 0))["id"]
    # cautious: el más barato; empate, el más grande.
    return min(affordable, key=lambda l: (l.get("price", 0.0), -l.get("units", 0)))["id"]


def ai_interchange_response(
    strategy: Optional[str],
    kind: str,
    context: Dict[str, Any],
) -> bool:
    """Decide si un grupo IA acepta un intercambio (M2)."""
    v = context.get("group") or {}
    key = strategy or "cautious"
    if kind == "repuestos":
        if key == "aggressive":
            return float(v.get("fuel_stock", 100.0)) < 40.0
        return True
    if kind == "informacion":
        if key == "aggressive":
            return False
        if key == "opportunist":
            return float(v.get("relationships", 0.0)) < 0.0
        return True
    return False


def ai_withhold(strategy: Optional[str], context: Dict[str, Any]) -> bool:
    """Decide si un grupo IA retiene la venta (V2).

    Nunca retiene indefinidamente: solo inicia o se suma a un cártel temprano,
    para no quedarse sin venta al final de la Vuelta.
    """
    key = strategy or "cautious"
    withholding = int(context.get("withholding", 0))
    stage_round = int(context.get("stage_round", 0))
    price = float(context.get("market_price", 0.0))
    if key == "aggressive":
        return False
    if key == "opportunist":
        # Solo se suma a un cártel si el precio está muy bajo y ya hay quien inicie.
        return withholding >= 1 and price < 1.0
    # cautious: nunca inicia sola; se suma a un cártel ya en marcha.
    return withholding >= 1


def ai_window_bid(
    strategy: Optional[str],
    context: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Puja del grupo IA por una ventana de regreso (subasta de Vuelta)."""
    key = strategy or "cautious"
    group = context.get("group") or {}
    budget = float(group.get("budget", 0.0))
    windows = context.get("windows") or []
    if not windows:
        return None
    by_id = {w.get("id"): w for w in windows}

    # Jitter determinista por partida/grupo: la subasta no es mecánica y las
    # estrategias se reparten ventanas a lo largo de distintas partidas.
    seed = context.get("seed")
    group_id = context.get("group_id")
    jitter = 0.0
    if seed is not None and group_id:
        jitter = random.Random(f"{seed}:{group_id}:window").uniform(-0.2, 0.2)

    bid_scale = float(context.get("bid_scale", 1.0))

    def bid(window_id: str, amount: float) -> Optional[Dict[str, Any]]:
        window = by_id.get(window_id)
        if window is None:
            return None
        # Las pujas se expresan en la escala de costes vigente.
        amount = max(0.0, min(amount * bid_scale + jitter, budget))
        if amount <= 0:
            return None
        return {"window_id": window_id, "amount": round(amount, 2)}

    # Todas compiten por la misma ventana con puja similar; la semilla decide
    # el orden y las ventanas se reparten entre partidas (calibración Fase f).
    return bid("media", 3.0)
