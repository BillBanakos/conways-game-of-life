"""Abstract engine interface and snapshot containers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterable

import numpy as np

from life_lab.models import ConstraintKind, SimulationConfig, StepDelta, Topology
from life_lab.rules import RuleSpec, parse_rule


@dataclass
class GridSnapshot:
    """Immutable point-in-time state for serialization, rewind, or analytics."""

    generation: int
    rows: int
    cols: int
    rule: str
    topology: Topology
    clock_period: int
    grid: np.ndarray
    constraints: np.ndarray
    ages: np.ndarray


class SimulationEngine(ABC):
    """Common interface implemented by all cellular automata backends."""

    def __init__(self, config: SimulationConfig) -> None:
        self.config = config
        self.rule: RuleSpec = parse_rule(config.rule)
        self.rows: int = config.rows
        self.cols: int = config.cols
        self.topology: Topology = config.topology
        self.clock_period: int = config.clock_period
        self.generation: int = 0

    @abstractmethod
    def step(self, steps: int = 1) -> StepDelta:
        """Advance the simulation by ``steps`` generations and return the latest delta."""

    @abstractmethod
    def clear(self, keep_constraints: bool = False) -> None:
        """Clear dynamic cells, optionally preserving Immortal/Dead/Clock constraints."""

    @abstractmethod
    def randomize(self, density: float = 0.25, seed: int | None = None) -> None:
        """Fill dynamic cells randomly while respecting constraints."""

    @abstractmethod
    def set_cell(self, row: int, col: int, state: int) -> None:
        """Set a cell's dynamic state."""

    @abstractmethod
    def get_cell(self, row: int, col: int) -> int:
        """Return a cell's current state."""

    @abstractmethod
    def set_constraint(self, row: int, col: int, constraint: ConstraintKind) -> None:
        """Set or clear a cell's static constraint (Immortal, Dead, Clock, or None)."""

    @abstractmethod
    def get_constraint(self, row: int, col: int) -> ConstraintKind:
        """Return a cell's constraint kind."""

    @abstractmethod
    def population(self) -> int:
        """Count active cells (non-zero in Life/Generations, non-empty or heads in Wireworld)."""

    @abstractmethod
    def to_numpy(self) -> np.ndarray:
        """Export current grid state as a 2D ``uint8`` NumPy array."""

    @abstractmethod
    def constraints_to_numpy(self) -> np.ndarray:
        """Export current constraint layer as a 2D ``uint8`` NumPy array."""

    @abstractmethod
    def ages_to_numpy(self) -> np.ndarray:
        """Export cell age map as a 2D ``uint16`` NumPy array."""

    @abstractmethod
    def load_arrays(
        self,
        grid: np.ndarray,
        constraints: np.ndarray | None = None,
        generation: int = 0,
    ) -> None:
        """Load grid and optional constraint arrays into the engine."""

    def stamp(
        self,
        cells: Iterable[tuple[int, int, int]],
        row_offset: int = 0,
        col_offset: int = 0,
        constraints: Iterable[tuple[int, int, int]] | None = None,
    ) -> None:
        """Stamp relative ``(r, c, state)`` cells and optional constraints onto the grid."""
        for r, c, state in cells:
            rr = r + row_offset
            cc = c + col_offset
            if self.topology == Topology.TOROIDAL:
                rr %= self.rows
                cc %= self.cols
            elif self.topology == Topology.FINITE and not (0 <= rr < self.rows and 0 <= cc < self.cols):
                continue
            self.set_cell(rr, cc, int(state))

        if constraints:
            for r, c, kind in constraints:
                rr = r + row_offset
                cc = c + col_offset
                if self.topology == Topology.TOROIDAL:
                    rr %= self.rows
                    cc %= self.cols
                elif self.topology == Topology.FINITE and not (0 <= rr < self.rows and 0 <= cc < self.cols):
                    continue
                self.set_constraint(rr, cc, ConstraintKind(int(kind)))

    def set_rule(self, rule: str | RuleSpec) -> None:
        """Switch rule specification dynamically."""
        self.rule = parse_rule(rule)
        self.config.rule = self.rule.notation

    def snapshot(self) -> GridSnapshot:
        """Capture a deep copy snapshot of the simulation state."""
        return GridSnapshot(
            generation=self.generation,
            rows=self.rows,
            cols=self.cols,
            rule=self.rule.notation,
            topology=self.topology,
            clock_period=self.clock_period,
            grid=self.to_numpy().copy(),
            constraints=self.constraints_to_numpy().copy(),
            ages=self.ages_to_numpy().copy(),
        )
