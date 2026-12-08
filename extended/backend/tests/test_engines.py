import numpy as np
import pytest

from life_lab import (
    DenseEngine,
    EngineKind,
    NaiveEngine,
    SimulationConfig,
    SparseEngine,
    Topology,
    create_engine,
    get_pattern,
)


@pytest.mark.parametrize("engine_kind", [EngineKind.DENSE, EngineKind.SPARSE, EngineKind.NAIVE])
def test_classic_oscillators_return_exact_period(engine_kind: EngineKind):
    for pattern_id, period in [("blinker", 2), ("pulsar", 3), ("pentadecathlon", 15)]:
        preset = get_pattern(pattern_id)
        cfg = SimulationConfig(
            rows=25,
            cols=25,
            rule="B3/S23",
            topology=Topology.FINITE,
            engine=engine_kind,
        )
        eng = create_engine(cfg)
        eng.stamp(preset.cells, 5, 5)
        initial = eng.to_numpy().copy()

        eng.step(period)
        assert np.array_equal(eng.to_numpy(), initial), f"{pattern_id} failed on {engine_kind}"


def test_glider_translates_diagonally_in_infinite_sparse_engine():
    preset = get_pattern("glider")
    cfg = SimulationConfig(rows=10, cols=10, rule="B3/S23", topology=Topology.INFINITE, engine=EngineKind.SPARSE)
    eng = SparseEngine(cfg)
    eng.stamp(preset.cells, 0, 0)

    # After 40 generations (10 full cycles), glider should move (+10, +10) beyond 10x10 nominal bounds!
    eng.step(40)
    expected = {(r + 10, c + 10) for r, c, _ in preset.cells}
    assert set(eng.cells.keys()) == expected
    assert eng.population() == 5


@pytest.mark.parametrize("topology", [Topology.FINITE, Topology.TOROIDAL])
def test_exact_parity_across_dense_sparse_and_naive(topology: Topology):
    rng = np.random.default_rng(1234)
    initial = (rng.random((24, 30)) < 0.3).astype(np.uint8)

    dense = DenseEngine(SimulationConfig(rows=24, cols=30, topology=topology, engine=EngineKind.DENSE))
    sparse = SparseEngine(SimulationConfig(rows=24, cols=30, topology=topology, engine=EngineKind.SPARSE))
    naive = NaiveEngine(SimulationConfig(rows=24, cols=30, topology=topology, engine=EngineKind.NAIVE))

    for eng in (dense, sparse, naive):
        eng.load_arrays(initial)
        eng.step(15)

    assert np.array_equal(dense.to_numpy(), sparse.to_numpy())
    assert np.array_equal(dense.to_numpy(), naive.to_numpy())


def test_brians_brain_generations_decay_cycle():
    cfg = SimulationConfig(rows=10, cols=10, rule="G3/B2/S", topology=Topology.FINITE, engine=EngineKind.DENSE)
    eng = create_engine(cfg)
    eng.set_cell(5, 5, 1)
    eng.step(1)
    assert eng.get_cell(5, 5) == 2  # Alive -> Dying
    eng.step(1)
    assert eng.get_cell(5, 5) == 0  # Dying -> Dead
