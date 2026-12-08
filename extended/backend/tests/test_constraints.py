import pytest

from life_lab import (
    ConstraintKind,
    EngineKind,
    SimulationConfig,
    Topology,
    create_engine,
)


@pytest.mark.parametrize("engine_kind", [EngineKind.DENSE, EngineKind.SPARSE, EngineKind.NAIVE])
def test_immortal_and_dead_invariants(engine_kind: EngineKind):
    cfg = SimulationConfig(rows=9, cols=9, rule="B3/S23", topology=Topology.FINITE, engine=engine_kind)
    eng = create_engine(cfg)

    # Immortal cell is immediately alive at generation 0 (fixes 1st-year bug)
    eng.set_constraint(4, 4, ConstraintKind.IMMORTAL)
    assert eng.get_cell(4, 4) == 1

    # Even isolated with 0 neighbors, immortal stays alive across ticks
    eng.step(5)
    assert eng.get_cell(4, 4) == 1

    # Dead cell blocks birth even when surrounded by 3 live neighbors
    eng.clear(keep_constraints=False)
    eng.set_constraint(2, 2, ConstraintKind.DEAD)
    eng.set_cell(1, 2, 1)
    eng.set_cell(2, 1, 1)
    eng.set_cell(3, 2, 1)
    eng.step(1)
    assert eng.get_cell(2, 2) == 0

    # Mutual exclusivity: switching a cell from IMMORTAL to DEAD overwrites cleanly
    eng.set_constraint(4, 4, ConstraintKind.IMMORTAL)
    assert eng.get_cell(4, 4) == 1
    eng.set_constraint(4, 4, ConstraintKind.DEAD)
    assert eng.get_constraint(4, 4) == ConstraintKind.DEAD
    assert eng.get_cell(4, 4) == 0


@pytest.mark.parametrize("engine_kind", [EngineKind.DENSE, EngineKind.SPARSE])
def test_clock_emitter_periodicity_and_clear_keep_constraints(engine_kind: EngineKind):
    cfg = SimulationConfig(
        rows=7, cols=7, rule="B3/S23", topology=Topology.FINITE, engine=engine_kind, clock_period=3
    )
    eng = create_engine(cfg)
    eng.set_constraint(3, 3, ConstraintKind.CLOCK)
    # Gen 0 -> 0 % 3 == 0 -> active
    assert eng.get_cell(3, 3) == 1
    states = [eng.get_cell(3, 3)]
    for _ in range(6):
        eng.step(1)
        states.append(eng.get_cell(3, 3))
    assert states == [1, 0, 0, 1, 0, 0, 1]

    eng.set_cell(0, 0, 1)
    eng.clear(keep_constraints=True)
    assert eng.get_cell(0, 0) == 0
    assert eng.get_constraint(3, 3) == ConstraintKind.CLOCK
    assert eng.get_cell(3, 3) == 1
