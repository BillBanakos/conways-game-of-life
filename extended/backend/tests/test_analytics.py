import math
import numpy as np

from life_lab import (
    SimulationConfig,
    Topology,
    analyze_simulation,
    create_engine,
    get_pattern,
    run_density_sweep,
    run_engine_benchmark,
)
from life_lab.analytics import compute_shannon_entropy


def test_shannon_entropy_bounds():
    zeros = np.zeros((10, 10), dtype=np.uint8)
    assert compute_shannon_entropy(zeros) == 0.0

    half = np.zeros((10, 10), dtype=np.uint8)
    half[:5, :] = 1
    assert math.isclose(compute_shannon_entropy(half), 1.0, rel_tol=1e-6)


def test_zobrist_detects_still_life_oscillator_and_extinction():
    # Still life (2x2 Block -> period 1)
    eng = create_engine(SimulationConfig(rows=10, cols=10, topology=Topology.FINITE))
    for r, c in [(4, 4), (4, 5), (5, 4), (5, 5)]:
        eng.set_cell(r, c, 1)
    report = analyze_simulation(eng, generations=20)
    assert report["cycle"]["status"] == "static"
    assert report["cycle"]["period"] == 1

    # Oscillator (Pulsar -> period 3)
    eng2 = create_engine(SimulationConfig(rows=25, cols=25, topology=Topology.FINITE))
    p = get_pattern("pulsar")
    eng2.stamp(p.cells, 5, 5)
    report2 = analyze_simulation(eng2, generations=20)
    assert report2["cycle"]["status"] == "oscillator"
    assert report2["cycle"]["period"] == 3

    # Extinction (Single cell dies on gen 1)
    eng3 = create_engine(SimulationConfig(rows=10, cols=10, topology=Topology.FINITE))
    eng3.set_cell(5, 5, 1)
    report3 = analyze_simulation(eng3, generations=20)
    assert report3["cycle"]["status"] == "extinct"
    assert report3["cycle"]["period"] == 0


def test_benchmark_and_density_sweep():
    bench = run_engine_benchmark(rows=24, cols=24, generations=10, density=0.25, seed=7)
    assert bench["exact_parity"] is True
    assert len(bench["results"]) == 3
    assert bench["dense_speedup_vs_naive"] is not None

    sweep = run_density_sweep(rows=20, cols=20, densities=[0.1, 0.3], generations=25, trials=1, seed=9)
    assert len(sweep["points"]) == 2
