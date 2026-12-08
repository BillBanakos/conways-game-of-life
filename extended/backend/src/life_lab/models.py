"""Core domain types for the Extended Cellular Automata Engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum, Enum
from typing import Any


class Topology(str, Enum):
    """Spatial boundary conditions for the cellular grid."""

    FINITE = "finite"
    TOROIDAL = "toroidal"
    INFINITE = "infinite"


class EngineKind(str, Enum):
    """Available simulation backends."""

    DENSE = "dense"
    SPARSE = "sparse"
    NAIVE = "naive"


class ConstraintKind(IntEnum):
    """Per-cell static environment constraints (evolving 1st-year Immortal & Dead cells).

    - NONE (0): Standard dynamic cell governed by the automaton rule.
    - IMMORTAL (1): Permanently alive source cell (forces active state every tick).
    - DEAD (2): Permanently dead wall/insulator (blocks life/signals every tick).
    - CLOCK (3): Periodic pulse emitter toggling active state every ``clock_period`` ticks.
    """

    NONE = 0
    IMMORTAL = 1
    DEAD = 2
    CLOCK = 3


class WireworldState(IntEnum):
    """Four-state ECE digital-logic cellular automaton states."""

    EMPTY = 0
    ELECTRON_HEAD = 1
    ELECTRON_TAIL = 2
    CONDUCTOR = 3


@dataclass(frozen=True)
class StepDelta:
    """Compact summary produced on each simulation tick."""

    generation: int
    population: int
    births: int
    deaths: int
    active_changes: int


@dataclass
class SimulationConfig:
    """Full configuration for initializing a simulation engine."""

    rows: int = 80
    cols: int = 120
    rule: str = "B3/S23"
    topology: Topology = Topology.TOROIDAL
    engine: EngineKind = EngineKind.DENSE
    clock_period: int = 4
    seed: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.rows < 1 or self.cols < 1:
            raise ValueError("Grid dimensions must be positive integers.")
        if self.clock_period < 1:
            raise ValueError("clock_period must be >= 1.")
        if isinstance(self.topology, str):
            self.topology = Topology(self.topology.lower())
        if isinstance(self.engine, str):
            self.engine = EngineKind(self.engine.lower())
