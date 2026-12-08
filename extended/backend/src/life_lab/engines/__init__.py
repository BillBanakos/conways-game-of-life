"""Engine factory and exports."""

from __future__ import annotations

from life_lab.engines.base import GridSnapshot, SimulationEngine
from life_lab.engines.dense import DenseEngine
from life_lab.engines.naive import NaiveEngine
from life_lab.engines.sparse import SparseEngine
from life_lab.models import EngineKind, SimulationConfig, Topology


def create_engine(config: SimulationConfig) -> SimulationEngine:
    """Instantiate the appropriate simulation engine for ``config``."""
    if config.topology == Topology.INFINITE or config.engine == EngineKind.SPARSE:
        return SparseEngine(config)
    if config.engine == EngineKind.NAIVE:
        return NaiveEngine(config)
    return DenseEngine(config)


__all__ = [
    "DenseEngine",
    "GridSnapshot",
    "NaiveEngine",
    "SimulationEngine",
    "SparseEngine",
    "create_engine",
]
