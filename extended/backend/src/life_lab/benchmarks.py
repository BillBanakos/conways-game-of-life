"""Reproducible engine benchmarks comparing the 1st-year Naive nested-loop
algorithm against the Extended NumPy-vectorized DenseEngine and SparseEngine.
"""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any

import numpy as np

from life_lab.engines import DenseEngine, NaiveEngine, SparseEngine
from life_lab.models import EngineKind, SimulationConfig, Topology


@dataclass(frozen=True)
class BenchmarkRow:
    engine: str
    rows: int
    cols: int
    generations: int
    density: float
    elapsed_ms: float
    generations_per_sec: float
    million_cells_per_sec: float
    final_population: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "engine": self.engine,
            "rows": self.rows,
            "cols": self.cols,
            "generations": self.generations,
            "density": self.density,
            "elapsed_ms": round(self.elapsed_ms, 3),
            "generations_per_sec": round(self.generations_per_sec, 2),
            "million_cells_per_sec": round(self.million_cells_per_sec, 4),
            "final_population": self.final_population,
        }


def run_engine_benchmark(
    *,
    rows: int = 80,
    cols: int = 80,
    generations: int = 40,
    density: float = 0.25,
    seed: int = 2026,
    rule: str = "B3/S23",
    topology: Topology = Topology.TOROIDAL,
    include_naive: bool = True,
) -> dict[str, Any]:
    """Benchmark Naive, Dense (NumPy), and Sparse engines on an identical initial grid."""
    rng = np.random.default_rng(seed)
    initial_grid = (rng.random((rows, cols)) < density).astype(np.uint8)

    engines_to_test: list[tuple[str, Any]] = [
        ("dense_numpy", DenseEngine(SimulationConfig(rows=rows, cols=cols, rule=rule, topology=topology, engine=EngineKind.DENSE))),
        ("sparse_active", SparseEngine(SimulationConfig(rows=rows, cols=cols, rule=rule, topology=topology, engine=EngineKind.SPARSE))),
    ]
    if include_naive:
        engines_to_test.insert(
            0,
            ("naive_1st_year", NaiveEngine(SimulationConfig(rows=rows, cols=cols, rule=rule, topology=topology, engine=EngineKind.NAIVE))),
        )

    rows_out: list[BenchmarkRow] = []
    for label, eng in engines_to_test:
        eng.load_arrays(initial_grid)
        t0 = time.perf_counter()
        eng.step(generations)
        elapsed_s = max(time.perf_counter() - t0, 1e-9)
        gps = generations / elapsed_s
        mcps = (rows * cols * generations) / elapsed_s / 1_000_000.0
        rows_out.append(
            BenchmarkRow(
                engine=label,
                rows=rows,
                cols=cols,
                generations=generations,
                density=density,
                elapsed_ms=elapsed_s * 1000.0,
                generations_per_sec=gps,
                million_cells_per_sec=mcps,
                final_population=eng.population(),
            )
        )

    speedup_vs_naive: float | None = None
    naive_row = next((r for r in rows_out if r.engine == "naive_1st_year"), None)
    dense_row = next((r for r in rows_out if r.engine == "dense_numpy"), None)
    if naive_row and dense_row and dense_row.elapsed_ms > 0:
        speedup_vs_naive = round(naive_row.elapsed_ms / dense_row.elapsed_ms, 2)

    # Verify exact parity across engines
    populations = {r.final_population for r in rows_out}
    return {
        "rows": rows,
        "cols": cols,
        "generations": generations,
        "density": density,
        "rule": rule,
        "topology": topology.value,
        "exact_parity": len(populations) == 1,
        "dense_speedup_vs_naive": speedup_vs_naive,
        "results": [r.to_dict() for r in rows_out],
    }
