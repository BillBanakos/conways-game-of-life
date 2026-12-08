"""Scientific & ECE analytics: telemetry, Shannon entropy, Zobrist cycle detection,
and reproducible parameter sweeps.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

import numpy as np

from life_lab.engines import SimulationEngine, create_engine
from life_lab.models import EngineKind, SimulationConfig, Topology


@dataclass(frozen=True)
class TelemetryPoint:
    """Single-generation statistical measurement."""

    generation: int
    population: int
    density: float
    births: int
    deaths: int
    active_changes: int
    shannon_entropy: float
    bbox_area: int
    state_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "generation": self.generation,
            "population": self.population,
            "density": round(self.density, 6),
            "births": self.births,
            "deaths": self.deaths,
            "active_changes": self.active_changes,
            "shannon_entropy": round(self.shannon_entropy, 6),
            "bbox_area": self.bbox_area,
            "state_hash": self.state_hash,
        }


@dataclass(frozen=True)
class CycleDetectionResult:
    """Result from Zobrist hash cycle / stasis / extinction analysis."""

    detected: bool
    status: str  # "running" | "extinct" | "static" | "oscillator"
    period: int | None
    first_seen_generation: int | None
    detected_at_generation: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "detected": self.detected,
            "status": self.status,
            "period": self.period,
            "first_seen_generation": self.first_seen_generation,
            "detected_at_generation": self.detected_at_generation,
        }


def compute_shannon_entropy(grid: np.ndarray, num_states: int = 2) -> float:
    """Compute binary or multi-state Shannon entropy H(X) in bits across the grid."""
    total = int(grid.size)
    if total == 0:
        return 0.0
    counts = np.bincount(grid.ravel(), minlength=max(2, num_states))
    entropy = 0.0
    for count in counts:
        if count > 0:
            p = float(count) / total
            entropy -= p * math.log2(p)
    return entropy


def compute_bbox_area(grid: np.ndarray) -> int:
    """Compute bounding-box area enclosing all non-zero cells."""
    rs, cs = np.nonzero(grid)
    if rs.size == 0:
        return 0
    return int((rs.max() - rs.min() + 1) * (cs.max() - cs.min() + 1))


class ZobristCycleDetector:
    """Deterministic 64-bit Zobrist hash table for exact cycle, stasis, and extinction detection."""

    def __init__(self, rows: int, cols: int, states: int = 4, seed: int = 0x5EEDCAFE) -> None:
        self.rows = rows
        self.cols = cols
        self.states = max(2, states)
        rng = np.random.default_rng(seed)
        # Table shape: (states, rows, cols) of uint64
        self._table = rng.integers(
            0, np.iinfo(np.uint64).max, size=(self.states, rows, cols), dtype=np.uint64
        )
        self._seen: dict[int, int] = {}

    def hash_grid(self, grid: np.ndarray) -> int:
        """Compute 64-bit Zobrist XOR digest for the current grid state."""
        h = np.uint64(0)
        rs, cs = np.nonzero(grid)
        if rs.size == 0:
            return 0
        vals = np.minimum(grid[rs, cs], self.states - 1)
        keys = self._table[vals, rs, cs]
        h = np.bitwise_xor.reduce(keys)
        return int(h)

    def observe(self, grid: np.ndarray, generation: int) -> tuple[str, CycleDetectionResult]:
        """Record a grid state and return its hex hash plus cycle/extinction status."""
        digest = self.hash_grid(grid)
        hex_hash = f"{digest:016x}"

        if not np.any(grid):
            result = CycleDetectionResult(
                detected=True,
                status="extinct",
                period=0,
                first_seen_generation=generation,
                detected_at_generation=generation,
            )
            return hex_hash, result

        if digest in self._seen:
            first_gen = self._seen[digest]
            period = generation - first_gen
            status = "static" if period == 1 else "oscillator"
            result = CycleDetectionResult(
                detected=True,
                status=status,
                period=period,
                first_seen_generation=first_gen,
                detected_at_generation=generation,
            )
            return hex_hash, result

        self._seen[digest] = generation
        return hex_hash, CycleDetectionResult(
            detected=False,
            status="running",
            period=None,
            first_seen_generation=None,
            detected_at_generation=generation,
        )


def analyze_simulation(
    engine: SimulationEngine,
    generations: int = 200,
    stop_on_cycle: bool = True,
) -> dict[str, Any]:
    """Run an engine forward while collecting full telemetry and Zobrist cycle detection."""
    detector = ZobristCycleDetector(engine.rows, engine.cols, states=max(4, engine.rule.states))
    series: list[TelemetryPoint] = []

    grid0 = engine.to_numpy()
    h0, cycle_res = detector.observe(grid0, engine.generation)
    total_cells = max(1, engine.rows * engine.cols)
    series.append(
        TelemetryPoint(
            generation=engine.generation,
            population=engine.population(),
            density=engine.population() / total_cells,
            births=0,
            deaths=0,
            active_changes=0,
            shannon_entropy=compute_shannon_entropy(grid0, engine.rule.states),
            bbox_area=compute_bbox_area(grid0),
            state_hash=h0,
        )
    )

    for _ in range(generations):
        delta = engine.step(1)
        grid = engine.to_numpy()
        hex_hash, cycle_res = detector.observe(grid, delta.generation)
        series.append(
            TelemetryPoint(
                generation=delta.generation,
                population=delta.population,
                density=delta.population / total_cells,
                births=delta.births,
                deaths=delta.deaths,
                active_changes=delta.active_changes,
                shannon_entropy=compute_shannon_entropy(grid, engine.rule.states),
                bbox_area=compute_bbox_area(grid),
                state_hash=hex_hash,
            )
        )
        if stop_on_cycle and cycle_res.detected:
            break

    pops = [p.population for p in series]
    entropies = [p.shannon_entropy for p in series]
    return {
        "rule": engine.rule.notation,
        "topology": engine.topology.value,
        "rows": engine.rows,
        "cols": engine.cols,
        "generations_simulated": len(series) - 1,
        "summary": {
            "initial_population": pops[0],
            "final_population": pops[-1],
            "peak_population": max(pops),
            "mean_population": round(sum(pops) / len(pops), 2),
            "final_entropy": round(entropies[-1], 6),
            "peak_entropy": round(max(entropies), 6),
        },
        "cycle": cycle_res.to_dict(),
        "telemetry": [p.to_dict() for p in series],
    }


def run_density_sweep(
    *,
    rows: int = 60,
    cols: int = 60,
    rule: str = "B3/S23",
    topology: Topology = Topology.TOROIDAL,
    densities: list[float] | None = None,
    generations: int = 180,
    trials: int = 2,
    seed: int = 42,
) -> dict[str, Any]:
    """Run a seeded initial-density phase-transition sweep (ECE statistical analysis)."""
    density_points = densities or [0.05, 0.10, 0.15, 0.20, 0.25, 0.35, 0.50, 0.65, 0.80, 0.90]
    results: list[dict[str, Any]] = []

    for idx, d in enumerate(density_points):
        final_densities: list[float] = []
        final_entropies: list[float] = []
        stabilize_gens: list[int] = []
        stabilized_count = 0

        for t in range(trials):
            cfg = SimulationConfig(
                rows=rows,
                cols=cols,
                rule=rule,
                topology=topology,
                engine=EngineKind.DENSE,
                seed=seed + idx * 100 + t,
            )
            eng = create_engine(cfg)
            eng.randomize(density=d, seed=cfg.seed)
            report = analyze_simulation(eng, generations=generations, stop_on_cycle=True)
            final_densities.append(report["summary"]["final_population"] / (rows * cols))
            final_entropies.append(report["summary"]["final_entropy"])
            stabilize_gens.append(report["generations_simulated"])
            if report["cycle"]["detected"]:
                stabilized_count += 1

        results.append(
            {
                "initial_density": round(d, 4),
                "mean_final_density": round(sum(final_densities) / trials, 6),
                "mean_final_entropy": round(sum(final_entropies) / trials, 6),
                "mean_generations_to_stop": round(sum(stabilize_gens) / trials, 2),
                "stabilized_fraction": round(stabilized_count / trials, 4),
            }
        )

    return {
        "rule": rule,
        "topology": topology.value,
        "rows": rows,
        "cols": cols,
        "generations": generations,
        "trials": trials,
        "seed": seed,
        "points": results,
    }
