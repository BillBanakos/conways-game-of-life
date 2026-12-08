"""Curated pattern library spanning Conway classics, Immortal/Dead constraint
showcases (honoring the 1st-year project), Generations rules, and ECE Wireworld circuits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from life_lab.models import ConstraintKind, WireworldState


@dataclass(frozen=True)
class PatternPreset:
    """Structured pattern definition ready for stamping or API export."""

    id: str
    name: str
    category: Literal["classic", "oscillator", "spaceship", "methuselah", "constraints", "generations", "wireworld"]
    rule: str
    description: str
    width: int
    height: int
    cells: tuple[tuple[int, int, int], ...]
    constraints: tuple[tuple[int, int, int], ...] = field(default_factory=tuple)
    expected_period: int | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "rule": self.rule,
            "description": self.description,
            "width": self.width,
            "height": self.height,
            "cells": [list(c) for c in self.cells],
            "constraints": [list(c) for c in self.constraints],
            "expected_period": self.expected_period,
        }


def _from_ascii(
    lines: list[str],
    char_map: dict[str, int] | None = None,
    constraint_map: dict[str, int] | None = None,
) -> tuple[int, int, tuple[tuple[int, int, int], ...], tuple[tuple[int, int, int], ...]]:
    cmap = char_map or {"O": 1, "#": 1, "1": 1}
    kmap = constraint_map or {}
    height = len(lines)
    width = max(len(row) for row in lines)
    cells: list[tuple[int, int, int]] = []
    constraints: list[tuple[int, int, int]] = []
    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            if ch in cmap:
                cells.append((r, c, cmap[ch]))
            if ch in kmap:
                constraints.append((r, c, kmap[ch]))
    return width, height, tuple(cells), tuple(constraints)


def _build_presets() -> dict[str, PatternPreset]:
    presets: list[PatternPreset] = []

    def add_life(
        pid: str,
        name: str,
        category: Literal["classic", "oscillator", "spaceship", "methuselah", "constraints", "generations", "wireworld"],
        rule: str,
        desc: str,
        art: list[str],
        *,
        char_map: dict[str, int] | None = None,
        constraint_map: dict[str, int] | None = None,
        expected_period: int | None = None,
    ) -> None:
        w, h, cells, constraints = _from_ascii(art, char_map, constraint_map)
        presets.append(
            PatternPreset(
                id=pid,
                name=name,
                category=category,
                rule=rule,
                description=desc,
                width=w,
                height=h,
                cells=cells,
                constraints=constraints,
                expected_period=expected_period,
            )
        )

    # --- Conway Classics, Spaceships, Oscillators, Methuselahs ---
    add_life(
        "glider",
        "Glider",
        "spaceship",
        "B3/S23",
        "Iconic diagonal spaceship moving (+1, +1) every 4 generations.",
        [
            ".O.",
            "..O",
            "OOO",
        ],
        expected_period=4,
    )

    add_life(
        "lwss",
        "Lightweight Spaceship (LWSS)",
        "spaceship",
        "B3/S23",
        "Orthogonal c/2 spaceship gliding horizontally across the grid.",
        [
            ".O..O",
            "O....",
            "O...O",
            "OOOO.",
        ],
        expected_period=4,
    )

    add_life(
        "blinker",
        "Blinker",
        "oscillator",
        "B3/S23",
        "Smallest and most common period-2 oscillator.",
        [
            "OOO",
        ],
        expected_period=2,
    )

    add_life(
        "pulsar",
        "Pulsar (Period 3)",
        "oscillator",
        "B3/S23",
        "Symmetric period-3 oscillator with 48 live cells.",
        [
            "..OOO...OOO..",
            ".............",
            "O....O.O....O",
            "O....O.O....O",
            "O....O.O....O",
            "..OOO...OOO..",
            ".............",
            "..OOO...OOO..",
            "O....O.O....O",
            "O....O.O....O",
            "O....O.O....O",
            ".............",
            "..OOO...OOO..",
        ],
        expected_period=3,
    )

    add_life(
        "pentadecathlon",
        "Pentadecathlon (Period 15)",
        "oscillator",
        "B3/S23",
        "Classic period-15 oscillator formed from a 10-cell bar.",
        [
            "..O....O..",
            "OO.OOOO.OO",
            "..O....O..",
        ],
        expected_period=15,
    )

    add_life(
        "gosper_glider_gun",
        "Gosper Glider Gun",
        "classic",
        "B3/S23",
        "First known finite pattern with unbounded population growth (emits a glider every 30 ticks).",
        [
            "........................O...........",
            "......................O.O...........",
            "............OO......OO............OO",
            "...........O...O....OO............OO",
            "OO........O.....O...OO..............",
            "OO........O...O.OO....O.O...........",
            "..........O.....O.......O...........",
            "...........O...O....................",
            "............OO......................",
        ],
        expected_period=30,
    )

    add_life(
        "r_pentomino",
        "R-Pentomino",
        "methuselah",
        "B3/S23",
        "5-cell methuselah that evolves chaotically for 1,103 generations before stabilizing.",
        [
            ".OO",
            "OO.",
            ".O.",
        ],
    )

    add_life(
        "acorn",
        "Acorn",
        "methuselah",
        "B3/S23",
        "7-cell methuselah that runs for 5,206 generations and produces 633 final cells.",
        [
            ".O.....",
            "...O...",
            "OO..OOO",
        ],
    )

    # --- 1st-Year Tribute: Immortal & Dead Cell Constraint Showcases ---
    constraint_chars = {
        "I": int(ConstraintKind.IMMORTAL),
        "X": int(ConstraintKind.DEAD),
        "K": int(ConstraintKind.CLOCK),
    }
    constraint_live = {"O": 1, "I": 1, "K": 1}

    add_life(
        "immortal_resonator",
        "Immortal Wave Resonator",
        "constraints",
        "B3/S23",
        "Showcases the 1st-year Immortal Source & Dead Wall mechanics inside a resonant cavity.",
        [
            "XXXXXXXXXXXXX",
            "X...........X",
            "X..I.....I..X",
            "X..O..O..O..X",
            "X.....O.....X",
            "X..O..O..O..X",
            "X..I.....I..X",
            "X...........X",
            "XXXXXXXXXXXXX",
        ],
        char_map=constraint_live,
        constraint_map=constraint_chars,
    )

    add_life(
        "dead_wall_channel",
        "Dead-Wall Glider Channel & Clock",
        "constraints",
        "B3/S23",
        "Periodic Clock emitter injecting energy into a Dead-Wall waveguide corridor.",
        [
            "XXXXXXXXXXXXXXXXXXXX",
            "X..................X",
            "X.K.O..............X",
            "X.O.O....I.........X",
            "X.K.O..............X",
            "X..................X",
            "XXXXXXXXXXXXXXXXXXXX",
        ],
        char_map=constraint_live,
        constraint_map=constraint_chars,
    )

    # --- Generations Multi-State Showcase ---
    add_life(
        "brians_brain_spaceships",
        "Brian's Brain Glider Pair",
        "generations",
        "G3/B2/S",
        "3-state Generations oscillators launching twin diagonal gliders with decaying trails.",
        [
            ".OO.",
            "O..O",
            ".OO.",
        ],
    )

    # --- ECE Wireworld Digital Electronics Circuits ---
    ww_chars = {
        "H": int(WireworldState.ELECTRON_HEAD),
        "T": int(WireworldState.ELECTRON_TAIL),
        "C": int(WireworldState.CONDUCTOR),
    }

    add_life(
        "wireworld_clock",
        "Wireworld Clock Generator",
        "wireworld",
        "WIREWORLD",
        "Self-sustaining 10-tick digital clock loop driving an output transmission line.",
        [
            ".CCCC...............",
            "H....CCCCCCCCCCCCCCC",
            ".TCCC...............",
        ],
        char_map=ww_chars,
        expected_period=10,
    )

    add_life(
        "wireworld_diode",
        "Wireworld Forward Diode",
        "wireworld",
        "WIREWORLD",
        "Asymmetric semiconductor junction: conducts signals Left->Right and blocks Right->Left.",
        [
            ".......CC.......",
            "THCCCCCC.CCCCCCC",
            ".......CC.......",
        ],
        char_map=ww_chars,
    )

    add_life(
        "wireworld_or_gate",
        "Wireworld Dual-Clock OR Gate",
        "wireworld",
        "WIREWORLD",
        "Two asynchronous Wireworld clock generators feeding a digital OR bus.",
        [
            ".CCCC..................",
            "H....CCCCCC............",
            ".TCCC......C...........",
            "............CCCCCCCCCCC",
            ".CCCCCC....C...........",
            "H......CCCC............",
            ".TCCCCC................",
        ],
        char_map=ww_chars,
    )

    add_life(
        "wireworld_xor_gate",
        "Wireworld XOR Logic Gate",
        "wireworld",
        "WIREWORLD",
        "Verified digital XOR gate (outputs 1 on single pulse, cancels colliding simultaneous pulses).",
        [
            "THCCCCCC...........",
            "........C..........",
            ".........CC........",
            "..........CCCCCCCCC",
            ".........CC........",
            "........C..........",
            "CCCCCCCC...........",
        ],
        char_map=ww_chars,
    )

    return {p.id: p for p in presets}


PATTERN_LIBRARY: dict[str, PatternPreset] = _build_presets()


def list_patterns(category: str | None = None) -> list[PatternPreset]:
    """List all curated patterns, optionally filtered by category."""
    if not category:
        return list(PATTERN_LIBRARY.values())
    cat = category.lower()
    return [p for p in PATTERN_LIBRARY.values() if p.category == cat]


def get_pattern(pattern_id: str) -> PatternPreset:
    """Fetch a pattern preset by ID."""
    if pattern_id not in PATTERN_LIBRARY:
        raise KeyError(f"Unknown pattern ID: {pattern_id!r}")
    return PATTERN_LIBRARY[pattern_id]
