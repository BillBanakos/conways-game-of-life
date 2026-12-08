import numpy as np

from life_lab import (
    ConstraintKind,
    Topology,
    decode_cells,
    decode_golx,
    decode_rle,
    encode_cells,
    encode_golx,
    encode_rle,
)


def test_rle_round_trip_binary_and_multistate():
    glider = np.array([[0, 1, 0], [0, 0, 1], [1, 1, 1]], dtype=np.uint8)
    rle = encode_rle(glider, rule="B3/S23", name="Glider", trim=True)
    doc = decode_rle(rle)
    assert doc.name == "Glider"
    assert doc.rule == "B3/S23"
    assert np.array_equal(doc.grid, glider)

    ww = np.array([[0, 3, 3, 0], [1, 2, 3, 3]], dtype=np.uint8)
    ww_rle = encode_rle(ww, rule="WIREWORLD", name="Wire", trim=False)
    ww_doc = decode_rle(ww_rle)
    assert ww_doc.rule == "WIREWORLD"
    assert np.array_equal(ww_doc.grid, ww)


def test_cells_plaintext_round_trip():
    grid = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.uint8)
    txt = encode_cells(grid, name="Plus")
    doc = decode_cells(txt)
    assert doc.name == "Plus"
    assert np.array_equal(doc.grid, grid)


def test_golx_round_trip_preserves_constraints_and_metadata():
    grid = np.zeros((8, 10), dtype=np.uint8)
    cons = np.zeros((8, 10), dtype=np.uint8)
    grid[2, 3] = 1
    grid[5, 6] = 1
    cons[2, 3] = int(ConstraintKind.IMMORTAL)
    cons[4, 4] = int(ConstraintKind.DEAD)
    cons[1, 1] = int(ConstraintKind.CLOCK)

    raw = encode_golx(
        grid,
        cons,
        rule="B36/S23",
        topology=Topology.FINITE,
        clock_period=6,
        generation=42,
        name="Constraint Cavity",
    )
    doc = decode_golx(raw)
    assert doc.name == "Constraint Cavity"
    assert doc.rule == "B36/S23"
    assert doc.topology == Topology.FINITE
    assert doc.clock_period == 6
    assert doc.generation == 42
    assert np.array_equal(doc.grid, grid)
    assert np.array_equal(doc.constraints, cons)
