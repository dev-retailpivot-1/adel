"""Simulación de caso: máquina de estados, decisiones y transferencia."""
from .cases import SIMULATION_CASE, TRANSFER_CASES
from .runtime import SimulationRuntime, SimulationState, DecisionResult
from .transfer import TransferRuntime, TransferResult

__all__ = [
    "SIMULATION_CASE",
    "TRANSFER_CASES",
    "SimulationRuntime",
    "SimulationState",
    "DecisionResult",
    "TransferRuntime",
    "TransferResult",
]
