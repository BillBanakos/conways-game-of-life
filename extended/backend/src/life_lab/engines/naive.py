"""Pure-Python nested-loop reference engine.

Faithfully mirrors the O(R * C) nested-loop algorithm from the 1st-year
hardcoded project (without Tkinter UI coupling) so we can run exact,
reproducible speedup benchmarks against DenseEngine (NumPy) and SparseEngine.
"""

from __future__ import annotations

import random

import numpy as np

from life_lab.engines.base import SimulationEngine
from life_lab.models import ConstraintKind, SimulationConfig, StepDelta, Topology
from life_lab.rules import RuleFamily


class NaiveEngine(SimulationEngine):
    """Pure-Python list-of-lists reference implementation (1st-year algorithm baseline)."""

    def __init__(self, config: SimulationConfig) -> None:
        if config.topology == Topology.INFINITE:
            raise ValueError("NaiveEngine only supports FINITE and TOROIDAL topologies.")
        super().__init__(config)
        self._grid: list[list[int]] = [[0] * self.cols for _ in range(self.rows)]
        self._constraints: list[list[int]] = [[0] * self.cols for _ in range(self.rows)]

    def _apply_constraints(self) -> None:
        for r in range(self.rows):
            for c in range(self.cols):
                k = self._constraints[r][c]
                if k == ConstraintKind.DEAD:
                    self._grid[r][c] = 0
                elif k == ConstraintKind.IMMORTAL:
                    self._grid[r][c] = 1
                elif k == ConstraintKind.CLOCK:
                    self._grid[r][c] = 1 if (self.generation % self.clock_period == 0) else 0

    def _count_neighbors(self, row: int, col: int) -> int:
        count = 0
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr = row + dr
                nc = col + dc
                if self.topology == Topology.TOROIDAL:
                    nr %= self.rows
                    nc %= self.cols
                elif nr < 0 or nr >= self.rows or nc < 0 or nc >= self.cols:
                    continue
                if self._grid[nr][nc] == 1:
                    count += 1
        return count

    def _step_once(self) -> StepDelta:
        if self.rule.family != RuleFamily.LIFE_LIKE:
            raise NotImplementedError("NaiveEngine is the Life-like B/S benchmark baseline.")

        birth = self.rule.birth
        survive = self.rule.survive
        new_grid: list[list[int]] = [[0] * self.cols for _ in range(self.rows)]
        next_gen = self.generation + 1

        births = 0
        deaths = 0
        changes = 0
        pop = 0

        for r in range(self.rows):
            for c in range(self.cols):
                k = self._constraints[r][c]
                if k == ConstraintKind.IMMORTAL:
                    nxt = 1
                elif k == ConstraintKind.DEAD:
                    nxt = 0
                elif k == ConstraintKind.CLOCK:
                    nxt = 1 if (next_gen % self.clock_period == 0) else 0
                else:
                    n = self._count_neighbors(r, c)
                    cur = self._grid[r][c]
                    if cur == 1:
                        nxt = 1 if n in survive else 0
                    else:
                        nxt = 1 if n in birth else 0
                new_grid[r][c] = nxt
                old = self._grid[r][c]
                if nxt == 1:
                    pop += 1
                if nxt != old:
                    changes += 1
                    if nxt == 1:
                        births += 1
                    else:
                        deaths += 1

        self._grid = new_grid
        self.generation = next_gen
        return StepDelta(
            generation=self.generation,
            population=pop,
            births=births,
            deaths=deaths,
            active_changes=changes,
        )

    def step(self, steps: int = 1) -> StepDelta:
        if steps < 1:
            raise ValueError("steps must be >= 1")
        delta: StepDelta | None = None
        for _ in range(steps):
            delta = self._step_once()
        assert delta is not None
        return delta

    def clear(self, keep_constraints: bool = False) -> None:
        self._grid = [[0] * self.cols for _ in range(self.rows)]
        if not keep_constraints:
            self._constraints = [[0] * self.cols for _ in range(self.rows)]
        self.generation = 0
        self._apply_constraints()

    def randomize(self, density: float = 0.25, seed: int | None = None) -> None:
        rng = random.Random(seed if seed is not None else self.config.seed)
        self._grid = [
            [1 if rng.random() < density else 0 for _ in range(self.cols)]
            for _ in range(self.rows)
        ]
        self.generation = 0
        self._apply_constraints()

    def set_cell(self, row: int, col: int, state: int) -> None:
        self._grid[row][col] = 1 if state else 0
        self._apply_constraints()

    def get_cell(self, row: int, col: int) -> int:
        return self._grid[row][col]

    def set_constraint(self, row: int, col: int, constraint: ConstraintKind) -> None:
        self._constraints[row][col] = int(constraint)
        self._apply_constraints()

    def get_constraint(self, row: int, col: int) -> ConstraintKind:
        return ConstraintKind(self._constraints[row][col])

    def population(self) -> int:
        return sum(sum(row) for row in self._grid)

    def to_numpy(self) -> np.ndarray:
        return np.asarray(self._grid, dtype=np.uint8)

    def constraints_to_numpy(self) -> np.ndarray:
        return np.asarray(self._constraints, dtype=np.uint8)

    def ages_to_numpy(self) -> np.ndarray:
        return self.to_numpy().astype(np.uint16)

    def load_arrays(
        self,
        grid: np.ndarray,
        constraints: np.ndarray | None = None,
        generation: int = 0,
    ) -> None:
        arr = np.asarray(grid, dtype=np.uint8)
        self.rows, self.cols = arr.shape
        self.config.rows, self.config.cols = self.rows, self.cols
        self._grid = arr.tolist()
        if constraints is not None:
            self._constraints = np.asarray(constraints, dtype=np.uint8).tolist()
        else:
            self._constraints = [[0] * self.cols for _ in range(self.rows)]
        self.generation = int(generation)
        self._apply_constraints()
