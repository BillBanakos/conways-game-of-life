import pytest

from life_lab import (
    SimulationConfig,
    Topology,
    WireworldState,
    create_engine,
    get_pattern,
)


def test_wireworld_diode_conducts_forward_and_blocks_reverse():
    diode = get_pattern("wireworld_diode")

    # Forward direction (Left -> Right): signal MUST reach right end
    eng_fwd = create_engine(SimulationConfig(rows=5, cols=20, rule="WIREWORLD", topology=Topology.FINITE))
    eng_fwd.stamp(diode.cells, 1, 1)
    reached_right = False
    for _ in range(25):
        eng_fwd.step(1)
        if eng_fwd.get_cell(2, 16) == WireworldState.ELECTRON_HEAD:
            reached_right = True
            break
    assert reached_right is True

    # Reverse direction (Right -> Left): signal MUST be blocked by 3-head collision
    eng_rev = create_engine(SimulationConfig(rows=5, cols=20, rule="WIREWORLD", topology=Topology.FINITE))
    for r, c, _ in diode.cells:
        eng_rev.set_cell(r + 1, c + 1, int(WireworldState.CONDUCTOR))
    eng_rev.set_cell(2, 15, int(WireworldState.ELECTRON_HEAD))
    eng_rev.set_cell(2, 16, int(WireworldState.ELECTRON_TAIL))

    reached_left = False
    for _ in range(25):
        eng_rev.step(1)
        if eng_rev.get_cell(2, 2) == WireworldState.ELECTRON_HEAD:
            reached_left = True
            break
    assert reached_left is False


@pytest.mark.parametrize(
    ("in_a", "in_b", "expected"),
    [
        (False, False, False),
        (True, False, True),
        (False, True, True),
        (True, True, False),
    ],
)
def test_wireworld_xor_gate_truth_table(in_a: bool, in_b: bool, expected: bool):
    xor_pattern = get_pattern("wireworld_xor_gate")
    eng = create_engine(SimulationConfig(rows=11, cols=24, rule="WIREWORLD", topology=Topology.FINITE))
    for r, c, _ in xor_pattern.cells:
        eng.set_cell(r + 2, c + 2, int(WireworldState.CONDUCTOR))

    if in_a:
        eng.set_cell(2, 3, int(WireworldState.ELECTRON_HEAD))
        eng.set_cell(2, 2, int(WireworldState.ELECTRON_TAIL))
    if in_b:
        eng.set_cell(8, 3, int(WireworldState.ELECTRON_HEAD))
        eng.set_cell(8, 2, int(WireworldState.ELECTRON_TAIL))

    output_fired = False
    for _ in range(30):
        eng.step(1)
        if eng.get_cell(5, 20) == WireworldState.ELECTRON_HEAD:
            output_fired = True
            break
    assert output_fired is expected


def test_wireworld_clock_emits_periodic_pulses():
    clk = get_pattern("wireworld_clock")
    eng = create_engine(SimulationConfig(rows=7, cols=24, rule="WIREWORLD", topology=Topology.FINITE))
    eng.stamp(clk.cells, 2, 2)

    pulse_ticks = []
    for t in range(1, 45):
        eng.step(1)
        if eng.get_cell(3, 18) == WireworldState.ELECTRON_HEAD:
            pulse_ticks.append(t)

    assert len(pulse_ticks) >= 3
    # Period of clock loop is 10 generations
    deltas = [b - a for a, b in zip(pulse_ticks, pulse_ticks[1:])]
    assert all(d == 10 for d in deltas)
