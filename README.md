# Conway's Game of Life — Evolution from 1st-Year ECE Project to Extended Engineering Platform

**Author:** Vasileios Banakos — Electrical & Computer Engineering, University of Patras

This repository intentionally preserves **two distinct eras** of the same project side by side:

| Section | Directory | Status | Description |
| :--- | :--- | :--- | :--- |
| **1. 1st-Year Hardcoded Project** | [`1st-year-hardcoded/`](1st-year-hardcoded/) | **Frozen verbatim** | Original 1st-year ECE single-file Python + Tkinter implementation featuring custom **Immortal** and **Dead** cells. Preserved untouched as a historical baseline. |
| **2. New Extended Edition** | [`extended/`](extended/) | **Active v2.0 Platform** | Full-stack, high-performance Cellular Automata Simulation & ECE Analytics Platform (NumPy/Sparse Python core + FastAPI + CLI + React/TypeScript Studio + Wireworld digital logic + automated test suite). |

---

## Repository Layout

```text
conways-game-of-life/
├── 1st-year-hardcoded/                # Section 1: Original 1st-Year Project (UNTOUCHED)
│   ├── Conway's game of life.py       #   Exact original 343-line hardcoded Tkinter script
│   └── README.md                      #   Historical notes & technical audit
│
├── extended/                          # Section 2: New Extended Platform (v2.0)
│   ├── backend/                       #   Python package (life_lab), CLI, FastAPI + WebSocket, Pytest
│   │   ├── src/life_lab/
│   │   │   ├── engines/               #     Dense (NumPy), Sparse (Infinite), Naive (1st-yr baseline)
│   │   │   ├── rules.py               #     B/S Life-like, Generations (G/B/S), Wireworld ECE logic
│   │   │   ├── codecs.py              #     Golly .rle, Plaintext .cells, Extended .golx JSON
│   │   │   ├── patterns.py            #     Classic Life, 1st-yr Constraint Cavities, Wireworld gates
│   │   │   ├── analytics.py           #     Zobrist 64-bit cycle detection, Shannon entropy, sweeps
│   │   │   ├── benchmarks.py          #     Apples-to-apples Naive vs NumPy vs Sparse benchmarks
│   │   │   ├── cli.py                 #     Headless simulation, sweeps, benchmarks, format converter
│   │   │   └── api/app.py             #     FastAPI REST + WebSocket + built SPA static server
│   │   └── tests/                     #     Automated unit, theorem, hardware-logic & API tests
│   ├── frontend/                      #   React + TypeScript + Vite Interactive Studio
│   │   └── src/
│   │       ├── engine/                #     TypedArray engine, Zobrist detector, codecs, patterns
│   │       ├── components/            #     Pan/Zoom Canvas, Brushes, Telemetry Charts, Python Lab
│   │       └── api/                   #     FastAPI client
│   └── README.md                      #   Full Extended Edition developer & architecture guide
│
├── Dockerfile                         # Single-container multi-stage build (Frontend + Python Backend)
├── docker-compose.yml                 # One-command startup on http://localhost:8000
└── .github/workflows/ci.yml           # Automated CI: 1st-year integrity + Pytest + TS/Vite + Docker
```

---

## Section 1 — 1st-Year Hardcoded Project

> Located in [`1st-year-hardcoded/Conway's game of life.py`](1st-year-hardcoded/Conway's%20game%20of%20life.py) — **zero lines modified**.

Built in 1st-year ECE at the University of Patras using standard Python and `tkinter`, it already introduced a creative extension beyond standard Conway's Game of Life:
- **Immortal Cells** (red): cells permanently locked alive every generation.
- **Dead Cells** (black): permanent barrier cells locked dead every generation.

Run the original script directly:
```bash
python "1st-year-hardcoded/Conway's game of life.py"
```

See [`1st-year-hardcoded/README.md`](1st-year-hardcoded/README.md) for the complete technical audit of its original quirks and bugs (all fixed in the Extended Edition without altering the archive).

---

## Section 2 — New Extended Edition (`v2.0`)

> Located in [`extended/`](extended/).

### Key Engineering Upgrades Over the 1st-Year Version

| Dimension | 1st-Year Hardcoded (`v1`) | New Extended Edition (`v2.0`) |
| :--- | :--- | :--- |
| **Architecture** | Single 343-line coupled Tkinter script | Modular Python package (`life_lab`) + FastAPI REST/WebSocket API + React/TypeScript Web Studio |
| **Simulation Engine** | Pure-Python $O(R \cdot C)$ nested loops | **3 interchangeable engines**: NumPy vectorized (`DenseEngine`, **~30x+ faster**), unbounded infinite-grid (`SparseEngine`), and `NaiveEngine` benchmark baseline |
| **Rules Supported** | Conway `B3/S23` only | Arbitrary Life-like `B/S` (HighLife, Seeds, Day & Night, Maze), multi-state **Generations** (`G3/B2/S` Brian's Brain, Star Wars), and **Wireworld** (4-state ECE digital logic gates) |
| **1st-Year Constraint Twist** | Separate overlapping Immortal/Dead lists; not live at gen 0 | Unified mutually-exclusive constraint layer: **Immortal Sources**, **Dead Walls**, and **Periodic Clock Emitters**, serialized in `.golx` |
| **Topologies** | Hard-clipped finite grid only | **Toroidal** (wrap-around), **Finite**, and **Infinite** (unbounded sparse coordinates) |
| **Rendering & Editing** | Full `canvas.delete('all')` redraw + popup grid of `tk.Button`s | Viewport-culled 60 FPS Canvas with pan/zoom, drag-painting (`1×1`/`3×3`/`5×5`), age heatmap, ghost pattern stamping (rotate/flip), Undo/Redo, and generation Rewind |
| **Loop & Stability Fixes** | Multiple stacked `.after()` loops, dual `tk.Tk()`, recursive `clear()`, swapped X/Y | Deterministic single-loop `requestAnimationFrame` accumulator, clean immutable snapshots, strict separation of state & view |
| **File Formats** | None | Golly **`.rle`**, Plaintext **`.cells`**, and Extended **`.golx`** JSON snapshots |
| **ECE & Scientific Analytics** | Generation counter only | Live **Population / Flux / Spatial Shannon Entropy** charts, **64-bit Zobrist hash cycle/period/stasis detector**, seeded density phase-transition sweeps, and CLI benchmarks |
| **Testing & CI** | None | **31 automated `pytest` tests** (classic Life theorems, Wireworld Diode & XOR truth table, cross-engine parity, codec round-trips, FastAPI/WS) + GitHub Actions CI |

---

## Quickstart (Extended Edition)

### Option A — Single-Container Docker (Recommended, Zero Setup)
Everything in the Extended Edition (compiled React/TypeScript Web Studio + FastAPI + NumPy engine + CLI) is packaged into **one Docker container**:

```bash
docker compose up --build
```

Then open **`http://localhost:8000`** — the interactive Web Studio, live telemetry, and Python Lab benchmarks/sweeps all work out of the box on a single port.

You can also run the headless CLI directly inside the same image:
```bash
docker compose run --rm life-lab python -m life_lab benchmark --rows 80 --cols 80 --generations 50
```

Or with plain Docker CLI:
```bash
docker build -t life-lab .
docker run --rm -p 8000:8000 life-lab
```

### Option B — Local Development (Python + Node)

#### 1. Python Backend, CLI & Benchmarks
```bash
cd extended/backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -e ".[dev]"

# Run the full test suite
pytest -v

# Benchmark the 1st-year Naive loop vs. NumPy Dense vs. Sparse engines
python -m life_lab benchmark --rows 80 --cols 80 --generations 50

# Run a density phase-transition sweep
python -m life_lab sweep --rows 50 --cols 50 --rule B3/S23 --trials 3

# Start the FastAPI backend server (http://127.0.0.1:8000)
python -m life_lab serve
```

#### 2. Interactive Web Studio (React + TypeScript)
```bash
cd extended/frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser. The studio runs smoothly both standalone and connected to the FastAPI backend (enabling live server-side Python benchmarks & sweeps inside the **Python Lab** modal).
