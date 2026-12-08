"""Sparse active-cell simulation engine supporting unbounded infinite grids.

Unlike dense arrays, memory and step time scale with the number of active cells
(O(|active|)) rather than grid area (O(R * C)), enabling gliders and spaceships
to travel across unbounded coordinates without hitting walls.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from life_lab.engines.base import SimulationEngine
from life_lab.models import (
    ConstraintKind,
    SimulationConfig,
    StepDelta,
    Topology,
    WireworldState,
)
from life_lab.rules import RuleFamily

_NEIGHBOR_OFFSETS = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)


class SparseEngine(SimulationEngine):
    """Coordinate-map sparse engine supporting Infinite, Toroidal, and Finite topologies."""

    def __init__(self, config: SimulationConfig) -> None:
        super().__init__(config)
        self.cells: dict[tuple[int, int], int] = {}
        self.constraint_map: dict[tuple[int, int], ConstraintKind] = {}
        self.age_map: dict[tuple[int, int], int] = {}

    def _normalize(self, row: int, col: int) -> tuple[int, int] | None:
        if self.topology == Topology.INFINITE:
            return (row, col)
        if self.topology == Topology.TOROIDAL:
            return (row % self.rows, col % self.cols)
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return (row, col)
        return None

    def _apply_constraints(self, target: dict[tuple[int, int], int], generation: int) -> None:
        for coord, kind in self.constraint_map.items():
            if kind == ConstraintKind.DEAD:
                target.pop(coord, None)
            elif kind == ConstraintKind.IMMORTAL:
                target[coord] = 1
            elif kind == ConstraintKind.CLOCK:
                phase = generation % self.clock_period
                if self.rule.family == RuleFamily.WIREWORLD:
                    if phase == 0:
                        target[coord] = int(WireworldState.ELECTRON_HEAD)
                    elif phase == 1 and self.clock_period >= 2:
                        target[coord] = int(WireworldState.ELECTRON_TAIL)
                    else:
                        target[coord] = int(WireworldState.CONDUCTOR)
                else:
                    if phase == 0:
                        target[coord] = 1
                    else:
                        target.pop(coord, None)

    def _step_once(self) -> StepDelta:
        neighbor_counts: Counter[tuple[int, int]] = Counter()
        for (r, c), state in self.cells.items():
            if state == 1:
                for dr, dc in _NEIGHBOR_OFFSETS:
                    pos = self._normalize(r + dr, c + dc)
                    if pos is not None:
                        neighbor_counts[pos] += 1

        candidates = set(neighbor_counts.keys()) | set(self.cells.keys())
        next_cells: dict[tuple[int, int], int] = {}

        if self.rule.family == RuleFamily.LIFE_LIKE:
            birth = self.rule.birth
            survive = self.rule.survive
            for pos in candidates:
                state = self.cells.get(pos, 0)
                n = neighbor_counts.get(pos, 0)
                if state == 1:
                    if n in survive:
                        next_cells[pos] = 1
                elif n in birth:
                    next_cells[pos] = 1
        elif self.rule.family == RuleFamily.GENERATIONS:
            birth = self.rule.birth
            survive = self.rule.survive
            max_state = self.rule.states - 1
            for pos in candidates:
                state = self.cells.get(pos, 0)
                n = neighbor_counts.get(pos, 0)
                if state == 0:
                    if n in birth:
                        next_cells[pos] = 1
                elif state == 1:
                    next_cells[pos] = 1 if n in survive else 2
                elif state < max_state:
                    next_cells[pos] = state + 1
        elif self.rule.family == RuleFamily.WIREWORLD:
            for pos in candidates:
                state = self.cells.get(pos, 0)
                if state == WireworldState.ELECTRON_HEAD:
                    next_cells[pos] = int(WireworldState.ELECTRON_TAIL)
                elif state == WireworldState.ELECTRON_TAIL:
                    next_cells[pos] = int(WireworldState.CONDUCTOR)
                elif state == WireworldState.CONDUCTOR:
                    n = neighbor_counts.get(pos, 0)
                    if n in (1, 2):
                        next_cells[pos] = int(WireworldState.ELECTRON_HEAD)
                    else:
                        next_cells[pos] = int(WireworldState.CONDUCTOR)

        self.generation += 1
        self._apply_constraints(next_cells, self.generation)

        # Compute delta metrics
        all_keys = set(self.cells.keys()) | set(next_cells.keys())
        births = 0
        deaths = 0
        changes = 0
        next_ages: dict[tuple[int, int], int] = {}
        for pos in all_keys:
            old_s = self.cells.get(pos, 0)
            new_s = next_cells.get(pos, 0)
            if old_s != new_s:
                changes += 1
            if old_s != 1 and new_s == 1:
                births += 1
            elif old_s == 1 and new_s != 1:
                deaths += 1
            if new_s == 1:
                next_ages[pos] = min(self.age_map.get(pos, 0) + 1, 65535)

        self.cells = next_cells
        self.age_map = next_ages

        return StepDelta(
            generation=self.generation,
            population=self.population(),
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
        self.cells.clear()
        self.age_map.clear()
        if not keep_constraints:
            self.constraint_map.clear()
        self.generation = 0
        self._apply_constraints(self.cells, self.generation)
        for pos, s in self.cells.items():
            if s == 1:
                self.age_map[pos] = 1

    def randomize(self, density: float = 0.25, seed: int | None = None) -> None:
        if not 0.0 <= density <= 1.0:
            raise ValueError("density must be within [0.0, 1.0]")
        rng = np.random.default_rng(seed if seed is not None else self.config.seed)
        self.cells.clear()
        self.age_map.clear()
        self.generation = 0
        mask = rng.random((self.rows, self.cols)) < density
        rs, cs = np.nonzero(mask)
        for r, c in zip(rs.tolist(), cs.tolist()):
            self.cells[(r, c)] = 1
            self.age_map[(r, c)] = 1
        self._apply_constraints(self.cells, self.generation)

    def set_cell(self, row: int, col: int, state: int) -> None:
        pos = self._normalize(row, col)
        if pos is None:
            raise IndexError(f"Cell ({row}, {col}) out of bounds.")
        clamped = max(0, min(int(state), self.rule.states - 1))
        if clamped == 0:
            self.cells.pop(pos, None)
            self.age_map.pop(pos, None)
        else:
            self.cells[pos] = clamped
            if clamped == 1:
                self.age_map[pos] = 1
        self._apply_constraints(self.cells, self.generation)

    def get_cell(self, row: int, col: int) -> int:
        pos = self._normalize(row, col)
        if pos is None:
            return 0
        return self.cells.get(pos, 0)

    def set_constraint(self, row: int, col: int, constraint: ConstraintKind) -> None:
        pos = self._normalize(row, col)
        if pos is None:
            raise IndexError(f"Cell ({row}, {col}) out of bounds.")
        if constraint == ConstraintKind.NONE:
            self.constraint_map.pop(pos, None)
        else:
            self.constraint_map[pos] = constraint
        self._apply_constraints(self.cells, self.generation)

    def get_constraint(self, row: int, col: int) -> ConstraintKind:
        pos = self._normalize(row, col)
        if pos is None:
            return ConstraintKind.NONE
        return self.constraint_map.get(pos, ConstraintKind.NONE)

    def population(self) -> int:
        return sum(1 for s in self.cells.values() if s == 1)

    def bounding_box(self) -> tuple[int, int, int, int] | None:
        """Return (min_r, min_c, max_r, max_c) across all non-zero cells, or None if empty."""
        if not self.cells:
            return None
        rows = [r for r, _ in self.cells]
        cols = [c for _, c in self.cells]
        return (min(rows), min(cols), max(rows), max(cols))

    def to_numpy(self) -> np.ndarray:
        arr = np.zeros((self.rows, self.cols), dtype=np.uint8)
        for (r, c), state in self.cells.items():
            if 0 <= r < self.rows and 0 <= c < self.cols:
                arr[r, c] = state
        return arr

    def constraints_to_numpy(self) -> np.ndarray:
        arr = np.zeros((self.rows, self.cols), dtype=np.uint8)
        for (r, c), kind in self.constraint_map.items():
            if 0 <= r < self.rows and 0 <= c < self.cols:
                arr[r, c] = int(kind)
        return arr

    def ages_to_numpy(self) -> np.ndarray:
        arr = np.zeros((self.rows, self.cols), dtype=np.uint16)
        for (r, c), age in self.age_map.items():
            if 0 <= r < self.rows and 0 <= c < self.cols:
                arr[r, c] = age
        return arr

    def load_arrays(
        self,
        grid: np.ndarray,
        constraints: np.ndarray | None = None,
        generation: int = 0,
    ) -> None:
        arr = np.asarray(grid, dtype=np.uint8)
        if arr.ndim != 2:
            raise ValueError("grid must be a 2D array.")
        self.rows, self.cols = arr.shape
        self.config.rows, self.config.cols = self.rows, self.cols
        self.cells.clear()
        self.constraint_map.clear()
        self.age_map.clear()
        rs, cs = np.nonzero(arr)
        for r, c in zip(rs.tolist(), cs.tolist()):
            val = min(int(arr[r, c]), self.rule.states - 1)
            if val > 0:
                self.cells[(r, c)] = val
                if val == 1:
                    self.age_map[(r, c)] = 1
        if constraints is not None:
            c_arr = np.asarray(constraints, dtype=np.uint8)
            crs, ccs = np.nonzero(c_arr)
            for r, c in zip(crs.tolist(), ccs.tolist()):
                self.constraint_map[(r, c)] = ConstraintKind(int(c_arr[r, c]))
        self.generation = int(generation)
        self._apply_constraints(self.cells, self.generation)
