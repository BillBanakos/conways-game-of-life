"""Standard and extended file format codecs (.rle, .cells, .golx).

- ``.rle``: Golly-compatible Run-Length Encoded format for Life-like & multi-state patterns.
- ``.cells``: Plaintext ASCII cell format (``.`` = dead, ``O``/``*`` = alive).
- ``.golx``: Extended JSON format preserving rule, topology, generation, and
  Immortal / Dead / Clock constraint layers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from typing import Any

import numpy as np

from life_lab.models import ConstraintKind, Topology


@dataclass
class PatternDocument:
    """Decoded pattern payload produced by any codec."""

    grid: np.ndarray
    constraints: np.ndarray
    rule: str = "B3/S23"
    topology: Topology = Topology.TOROIDAL
    clock_period: int = 4
    generation: int = 0
    name: str = "Untitled"
    author: str = ""
    comments: list[str] = field(default_factory=list)


_RLE_HEADER_RE = re.compile(
    r"x\s*=\s*(\d+)\s*,\s*y\s*=\s*(\d+)(?:\s*,\s*rule\s*=\s*([^\s,]+))?",
    re.IGNORECASE,
)


def decode_rle(text: str) -> PatternDocument:
    """Parse a Golly-compatible RLE pattern string into a ``PatternDocument``."""
    name = "Imported RLE"
    author = ""
    comments: list[str] = []
    rule = "B3/S23"
    width: int | None = None
    height: int | None = None
    body_parts: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            tag = line[:2]
            payload = line[2:].strip()
            if tag in ("#N", "#n"):
                name = payload or name
            elif tag in ("#O", "#o"):
                author = payload
            else:
                comments.append(payload)
            continue
        if width is None:
            m = _RLE_HEADER_RE.search(line)
            if not m:
                raise ValueError(f"Invalid RLE header line: {line!r}")
            width = int(m.group(1))
            height = int(m.group(2))
            if m.group(3):
                rule = m.group(3).strip()
            continue
        body_parts.append(line)

    if width is None or height is None or width <= 0 or height <= 0:
        raise ValueError("RLE missing valid 'x = ..., y = ...' header.")

    body = "".join(body_parts)
    grid = np.zeros((height, width), dtype=np.uint8)
    row = 0
    col = 0
    count_buf: list[str] = []

    for ch in body:
        if ch.isspace():
            continue
        if ch == "!":
            break
        if ch.isdigit():
            count_buf.append(ch)
            continue
        run = int("".join(count_buf)) if count_buf else 1
        count_buf.clear()

        if ch == "$":
            row += run
            col = 0
        elif ch in ("b", "."):
            col += run
        elif ch in ("o", "A"):
            for _ in range(run):
                if 0 <= row < height and 0 <= col < width:
                    grid[row, col] = 1
                col += 1
        elif "B" <= ch <= "X":
            state = ord(ch) - ord("A") + 1
            for _ in range(run):
                if 0 <= row < height and 0 <= col < width:
                    grid[row, col] = state
                col += 1
        else:
            raise ValueError(f"Unsupported RLE token: {ch!r}")

    constraints = np.zeros_like(grid, dtype=np.uint8)
    return PatternDocument(
        grid=grid,
        constraints=constraints,
        rule=rule,
        name=name,
        author=author,
        comments=comments,
    )


def encode_rle(
    grid: np.ndarray,
    rule: str = "B3/S23",
    name: str | None = None,
    author: str | None = None,
    comments: list[str] | None = None,
    trim: bool = True,
) -> str:
    """Serialize a 2D NumPy grid into Golly-compatible RLE text."""
    arr = np.asarray(grid, dtype=np.uint8)
    if arr.ndim != 2:
        raise ValueError("grid must be 2D.")

    if trim and np.any(arr):
        rs, cs = np.nonzero(arr)
        arr = arr[rs.min() : rs.max() + 1, cs.min() : cs.max() + 1]

    height, width = arr.shape
    lines: list[str] = []
    if name:
        lines.append(f"#N {name}")
    if author:
        lines.append(f"#O {author}")
    for c in comments or []:
        lines.append(f"#C {c}")
    lines.append(f"x = {width}, y = {height}, rule = {rule}")

    is_multistate = int(arr.max()) > 1 if arr.size else False

    def _tok(val: int) -> str:
        if val == 0:
            return "." if is_multistate else "b"
        if not is_multistate:
            return "o"
        return chr(ord("A") + val - 1)

    tokens: list[str] = []
    empty_rows = 0

    for r in range(height):
        row = arr[r]
        nz = np.nonzero(row)[0]
        if nz.size == 0:
            empty_rows += 1
            continue
        if empty_rows > 0:
            tokens.append(f"{empty_rows}$" if empty_rows > 1 else "$")
            empty_rows = 0

        last_col = int(nz[-1]) + 1
        cur_val = int(row[0])
        run = 1
        for c in range(1, last_col):
            v = int(row[c])
            if v == cur_val:
                run += 1
            else:
                ch = _tok(cur_val)
                tokens.append(f"{run}{ch}" if run > 1 else ch)
                cur_val = v
                run = 1
        ch = _tok(cur_val)
        tokens.append(f"{run}{ch}" if run > 1 else ch)

        if r < height - 1:
            empty_rows = 1

    body = "".join(tokens) + "!"
    # Wrap RLE lines to 70 chars per Golly convention
    wrapped = [body[i : i + 70] for i in range(0, len(body), 70)]
    lines.extend(wrapped)
    return "\n".join(lines) + "\n"


def decode_cells(text: str, rule: str = "B3/S23") -> PatternDocument:
    """Parse a Plaintext ``.cells`` pattern string."""
    name = "Imported Plaintext"
    comments: list[str] = []
    rows_raw: list[str] = []

    for raw_line in text.splitlines():
        if raw_line.startswith("!"):
            content = raw_line[1:].strip()
            if content.lower().startswith("name:"):
                name = content.split(":", 1)[1].strip() or name
            elif content:
                comments.append(content)
            continue
        stripped = raw_line.rstrip("\r\n")
        if stripped:
            rows_raw.append(stripped)

    if not rows_raw:
        raise ValueError("Plaintext .cells input contains no pattern rows.")

    height = len(rows_raw)
    width = max(len(r) for r in rows_raw)
    grid = np.zeros((height, width), dtype=np.uint8)
    for r, line in enumerate(rows_raw):
        for c, ch in enumerate(line):
            if ch in ("O", "o", "*", "1", "#"):
                grid[r, c] = 1
            elif ch in ("2", "T"):
                grid[r, c] = 2
            elif ch in ("3", "C"):
                grid[r, c] = 3

    return PatternDocument(
        grid=grid,
        constraints=np.zeros_like(grid, dtype=np.uint8),
        rule=rule,
        name=name,
        comments=comments,
    )


def encode_cells(grid: np.ndarray, name: str | None = None, comments: list[str] | None = None) -> str:
    """Serialize a 2D NumPy grid into Plaintext ``.cells`` format."""
    arr = np.asarray(grid, dtype=np.uint8)
    lines: list[str] = []
    if name:
        lines.append(f"!Name: {name}")
    for c in comments or []:
        lines.append(f"!{c}")
    for r in range(arr.shape[0]):
        row_chars = ["." if int(v) == 0 else ("O" if int(v) == 1 else str(int(v))) for v in arr[r]]
        lines.append("".join(row_chars))
    return "\n".join(lines) + "\n"


def encode_golx(
    grid: np.ndarray,
    constraints: np.ndarray | None = None,
    *,
    rule: str = "B3/S23",
    topology: Topology = Topology.TOROIDAL,
    clock_period: int = 4,
    generation: int = 0,
    name: str = "Snapshot",
    author: str = "",
    comments: list[str] | None = None,
) -> str:
    """Serialize full simulation state including Immortal/Dead/Clock layers to ``.golx`` JSON."""
    arr = np.asarray(grid, dtype=np.uint8)
    c_arr = (
        np.asarray(constraints, dtype=np.uint8)
        if constraints is not None
        else np.zeros_like(arr, dtype=np.uint8)
    )
    rows, cols = arr.shape

    live_cells = [
        [int(r), int(c), int(arr[r, c])]
        for r, c in zip(*np.nonzero(arr))
    ]
    constraint_cells = [
        [int(r), int(c), int(c_arr[r, c])]
        for r, c in zip(*np.nonzero(c_arr))
    ]

    payload: dict[str, Any] = {
        "format": "golx",
        "version": 1,
        "name": name,
        "author": author,
        "comments": comments or [],
        "rows": rows,
        "cols": cols,
        "rule": rule,
        "topology": topology.value if isinstance(topology, Topology) else str(topology),
        "clock_period": int(clock_period),
        "generation": int(generation),
        "cells": live_cells,
        "constraints": constraint_cells,
    }
    return json.dumps(payload, indent=2)


def decode_golx(text: str) -> PatternDocument:
    """Deserialize a ``.golx`` JSON snapshot back into a ``PatternDocument``."""
    data = json.loads(text)
    if data.get("format") != "golx":
        raise ValueError("Invalid .golx payload: missing 'format': 'golx'.")

    rows = int(data["rows"])
    cols = int(data["cols"])
    if rows <= 0 or cols <= 0:
        raise ValueError("Invalid .golx grid dimensions.")

    grid = np.zeros((rows, cols), dtype=np.uint8)
    constraints = np.zeros((rows, cols), dtype=np.uint8)

    for entry in data.get("cells", []):
        r, c, state = int(entry[0]), int(entry[1]), int(entry[2])
        if 0 <= r < rows and 0 <= c < cols:
            grid[r, c] = state

    for entry in data.get("constraints", []):
        r, c, kind = int(entry[0]), int(entry[1]), int(entry[2])
        if 0 <= r < rows and 0 <= c < cols:
            constraints[r, c] = int(ConstraintKind(kind))

    return PatternDocument(
        grid=grid,
        constraints=constraints,
        rule=str(data.get("rule", "B3/S23")),
        topology=Topology(str(data.get("topology", "toroidal")).lower()),
        clock_period=int(data.get("clock_period", 4)),
        generation=int(data.get("generation", 0)),
        name=str(data.get("name", "Imported Snapshot")),
        author=str(data.get("author", "")),
        comments=list(data.get("comments", [])),
    )
