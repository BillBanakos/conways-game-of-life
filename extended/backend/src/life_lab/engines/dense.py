"""High-performance NumPy-vectorized dense simulation engine.

Supports:
- Arbitrary Life-like ``B/S`` rules
- Multi-state Generations rules (e.g., Brian's Brain, Star Wars)
- Wireworld (4-state ECE digital electronics automaton)
- Finite and Toroidal boundary conditions
- First-class Immortal, Dead/Wall, and Periodic Clock constraint layers
- Per-cell survival age tracking
"""

from __future__ import annotations

import numpy as np

from life_lab.engines.base import SimulationEngine
from life_lab.models import (
    ConstraintKind,
    SimulationConfig,
    StepDelta,
    Topology,
    WireworldState,
)
from life_lab.rules import RuleFamily, RuleSpec


class DenseEngine(SimulationEngine):
    """Vectorized 2D NumPy simulation engine."""

    def __init__(self, config: SimulationConfig) -> None:
        if config.topology == Topology.INFINITE:
            raise ValueError("DenseEngine supports FINITE and TOROIDAL topologies; use SparseEngine for INFINITE.")
        super().__init__(config)
        self.grid: np.ndarray = np.zeros((self.rows, self.cols), dtype=np.uint8)
        self.constraints: np.ndarray = np.zeros((self.rows, self.cols), dtype=np.uint8)
        self.ages: np.ndarray = np.zeros((self.rows, self.cols), dtype=np.uint16)
        self._birth_lut = np.zeros(9, dtype=bool)
        self._survive_lut = np.zeros(9, dtype=bool)
        self._rebuild_luts()

    def _rebuild_luts(self) -> None:
        self._birth_lut[:] = False
        self._survive_lut[:] = False
        for n in self.rule.birth:
            self._birth_lut[n] = True
        for n in self.rule.survive:
            self._survive_lut[n] = True

    def set_rule(self, rule: str | RuleSpec) -> None:
        super().set_rule(rule)
        self._rebuild_luts()
        # Clamp any out-of-range states when switching from multi-state to binary rules
        max_state = self.rule.states - 1
        np.minimum(self.grid, max_state, out=self.grid)
        self._apply_constraints(self.grid, self.generation)

    def _apply_constraints(self, target: np.ndarray, generation: int) -> None:
        """Enforce Immortal, Dead, and Clock constraints deterministically."""
        if not np.any(self.constraints):
            return

        immortal_mask = self.constraints == ConstraintKind.IMMORTAL
        dead_mask = self.constraints == ConstraintKind.DEAD
        clock_mask = self.constraints == ConstraintKind.CLOCK

        if np.any(dead_mask):
            target[dead_mask] = 0

        if np.any(immortal_mask):
            target[immortal_mask] = 1

        if np.any(clock_mask):
            phase = generation % self.clock_period
            if self.rule.family == RuleFamily.WIREWORLD:
                if phase == 0:
                    target[clock_mask] = int(WireworldState.ELECTRON_HEAD)
                elif phase == 1 and self.clock_period >= 2:
                    target[clock_mask] = int(WireworldState.ELECTRON_TAIL)
                else:
                    target[clock_mask] = int(WireworldState.CONDUCTOR)
            else:
                target[clock_mask] = 1 if phase == 0 else 0

    def _count_neighbors(self, active: np.ndarray) -> np.ndarray:
        """Vectorized 8-neighbor Moore count without extra dependencies."""
        if self.topology == Topology.TOROIDAL:
            padded = np.pad(active, pad_width=1, mode="wrap")
        else:
            padded = np.pad(active, pad_width=1, mode="constant", constant_values=0)

        return (
            padded[:-2, :-2]
            + padded[:-2, 1:-1]
            + padded[:-2, 2:]
            + padded[1:-1, :-2]
            + padded[1:-1, 2:]
            + padded[2:, :-2]
            + padded[2:, 1:-1]
            + padded[2:, 2:]
        )

    def _step_once(self) -> StepDelta:
        prev = self.grid
        active = (prev == 1).astype(np.uint8)
        neighbors = self._count_neighbors(active)

        if self.rule.family == RuleFamily.LIFE_LIKE:
            born = (prev == 0) & self._birth_lut[neighbors]
            survived = (prev == 1) & self._survive_lut[neighbors]
            next_grid = (born | survived).astype(np.uint8)
        elif self.rule.family == RuleFamily.GENERATIONS:
            next_grid = np.zeros_like(prev)
            born = (prev == 0) & self._birth_lut[neighbors]
            survived = (prev == 1) & self._survive_lut[neighbors]
            dying_from_alive = (prev == 1) & (~survived)
            decaying = (prev >= 2) & (prev < (self.rule.states - 1))

            next_grid[born | survived] = 1
            next_grid[dying_from_alive] = 2
            next_grid[decaying] = prev[decaying] + 1
        elif self.rule.family == RuleFamily.WIREWORLD:
            next_grid = np.zeros_like(prev)
            is_head = prev == WireworldState.ELECTRON_HEAD
            is_tail = prev == WireworldState.ELECTRON_TAIL
            is_cond = prev == WireworldState.CONDUCTOR
            ignite = is_cond & ((neighbors == 1) | (neighbors == 2))

            next_grid[is_head] = int(WireworldState.ELECTRON_TAIL)
            next_grid[is_tail] = int(WireworldState.CONDUCTOR)
            next_grid[is_cond & (~ignite)] = int(WireworldState.CONDUCTOR)
            next_grid[ignite] = int(WireworldState.ELECTRON_HEAD)
        else:  # pragma: no cover - defensive
            raise ValueError(f"Unsupported rule family: {self.rule.family}")

        self.generation += 1
        self._apply_constraints(next_grid, self.generation)

        # Update cell age map (tracks consecutive active ticks)
        active_next = next_grid == 1
        self.ages = np.where(active_next, np.minimum(self.ages.astype(np.uint32) + 1, 65535), 0).astype(np.uint16)

        births = int(np.count_nonzero((prev != 1) & (next_grid == 1)))
        deaths = int(np.count_nonzero((prev == 1) & (next_grid != 1)))
        changes = int(np.count_nonzero(prev != next_grid))
        self.grid = next_grid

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
        self.grid.fill(0)
        self.ages.fill(0)
        if not keep_constraints:
            self.constraints.fill(0)
        self.generation = 0
        self._apply_constraints(self.grid, self.generation)
        self.ages[self.grid == 1] = 1

    def randomize(self, density: float = 0.25, seed: int | None = None) -> None:
        if not 0.0 <= density <= 1.0:
            raise ValueError("density must be within [0.0, 1.0]")
        rng = np.random.default_rng(seed if seed is not None else self.config.seed)
        self.generation = 0
        if self.rule.family == RuleFamily.WIREWORLD:
            # Populate conductors with sparse electron heads
            samples = rng.random((self.rows, self.cols))
            self.grid.fill(0)
            self.grid[samples < density] = int(WireworldState.CONDUCTOR)
            self.grid[samples < density * 0.12] = int(WireworldState.ELECTRON_HEAD)
        else:
            self.grid = (rng.random((self.rows, self.cols)) < density).astype(np.uint8)
        self._apply_constraints(self.grid, self.generation)
        self.ages = (self.grid == 1).astype(np.uint16)

    def set_cell(self, row: int, col: int, state: int) -> None:
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            raise IndexError(f"Cell ({row}, {col}) out of bounds for {self.rows}x{self.cols} grid.")
        clamped = max(0, min(int(state), self.rule.states - 1))
        self.grid[row, col] = clamped
        self._apply_constraints(self.grid, self.generation)
        self.ages[row, col] = 1 if self.grid[row, col] == 1 else 0

    def get_cell(self, row: int, col: int) -> int:
        return int(self.grid[row, col])

    def set_constraint(self, row: int, col: int, constraint: ConstraintKind) -> None:
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            raise IndexError(f"Cell ({row}, {col}) out of bounds for {self.rows}x{self.cols} grid.")
        self.constraints[row, col] = int(constraint)
        self._apply_constraints(self.grid, self.generation)
        self.ages[row, col] = 1 if self.grid[row, col] == 1 else 0

    def get_constraint(self, row: int, col: int) -> ConstraintKind:
        return ConstraintKind(int(self.constraints[row, col]))

    def population(self) -> int:
        if self.rule.family == RuleFamily.WIREWORLD:
            return int(np.count_nonzero(self.grid == WireworldState.ELECTRON_HEAD))
        return int(np.count_nonzero(self.grid == 1))

    def to_numpy(self) -> np.ndarray:
        return self.grid

    def constraints_to_numpy(self) -> np.ndarray:
        return self.constraints

    def ages_to_numpy(self) -> np.ndarray:
        return self.ages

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
        self.grid = np.minimum(arr.copy(), self.rule.states - 1)
        if constraints is not None:
            c_arr = np.asarray(constraints, dtype=np.uint8)
            if c_arr.shape != arr.shape:
                raise ValueError("constraints array shape must match grid shape.")
            self.constraints = c_arr.copy()
        else:
            self.constraints = np.zeros((self.rows, self.cols), dtype=np.uint8)
        self.generation = int(generation)
        self._apply_constraints(self.grid, self.generation)
        self.ages = (self.grid == 1).astype(np.uint16)
