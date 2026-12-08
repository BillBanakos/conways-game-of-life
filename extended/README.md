# Life Lab — New Extended Edition (`v2.0`)

A full-stack, high-performance **Cellular Automata Simulation, Digital Logic & Scientific Analytics Platform** expanding on the [1st-year hardcoded project](../1st-year-hardcoded/).

## One-Command Docker Deployment

From the repository root, launch the entire platform (Web Studio + FastAPI + NumPy engine) in a single container:

```bash
docker compose up --build
```

Open **`http://localhost:8000`** in your browser. FastAPI serves both the compiled React/TypeScript SPA and all `/api/*` + `/ws/simulate` endpoints from port `8000`.

---

## Architecture

```mermaid
flowchart LR
    subgraph Frontend["Web Studio (React + TypeScript + Vite)"]
        UI["Studio UI & Brushes"]
        TS_ENG["TypedArray Engine + Zobrist Detector"]
        CANVAS["Viewport-Culled Pan/Zoom Canvas"]
        CHARTS["Live Telemetry SVG Charts"]
        UI --> TS_ENG --> CANVAS
        TS_ENG --> CHARTS
    end

    subgraph Backend["Python Platform (life_lab + FastAPI)"]
        API["FastAPI REST + WebSocket"]
        CLI["CLI (life-lab)"]
        CORE["Engines: Dense NumPy / Sparse Infinite / Naive"]
        RULES["Rules: B/S · Generations · Wireworld"]
        CODECS["Codecs: .rle · .cells · .golx"]
        STATS["Analytics: Zobrist · Shannon Entropy · Sweeps · Benchmarks"]
        API --> CORE
        API --> CODECS
        API --> STATS
        CLI --> CORE
        CLI --> STATS
        CORE --> RULES
    end

    UI -- "REST /api/* (Benchmarks, Sweeps, Patterns)" --> API
```

---

## Core Capabilities

### 1. Multi-Backend Simulation Core (`backend/src/life_lab/engines/`)
- **`DenseEngine` (NumPy)**: Vectorized 2D Moore-neighborhood evaluation with zero-dependency `np.pad` slicing, survival age tracking (`uint16`), Finite & Toroidal topologies, and ~30x+ speedup over pure-Python loops.
- **`SparseEngine` (Infinite Grid)**: Active-cell coordinate dictionary with $O(|\text{active}|)$ stepping supporting unbounded **Infinite** space alongside Finite and Toroidal modes.
- **`NaiveEngine` (Baseline)**: Pure-Python nested-loop reference mirroring the 1st-year algorithm for apples-to-apples performance benchmarks with exact output parity verification.

### 2. Generalized Rule & Constraint System
- **Life-like `B/S` notation**: `B3/S23` (Conway), `B36/S23` (HighLife), `B2/S` (Seeds), `B3678/S34678` (Day & Night), `B3/S12345` (Maze), plus arbitrary custom rules.
- **Generations (`G<states>/B.../S...`)**: Multi-state decaying refractory trails (`G3/B2/S` Brian's Brain, `G4/B2/S345` Star Wars).
- **Wireworld (`WIREWORLD`)**: 4-state ECE digital electronics automaton (`Empty`, `Electron Head`, `Electron Tail`, `Conductor`) with verified **Clock Generator**, **Forward/Reverse Diode**, **Dual-Clock OR Gate**, and **XOR Logic Gate** presets.
- **Evolved 1st-Year Constraints**: Mutually-exclusive per-cell layers for **Immortal Sources**, **Dead Walls**, and **Periodic Clock Emitters**.

### 3. Standard & Extended File I/O (`codecs.py`)
- **`.rle`**: Golly-compatible Run-Length Encoded format (binary and multi-state).
- **`.cells`**: Plaintext ASCII cell format.
- **`.golx`**: Extended JSON snapshot preserving grid, rule, topology, generation, clock period, and Immortal/Dead/Clock constraints.

### 4. CLI & Scientific Analytics (`cli.py`, `analytics.py`, `benchmarks.py`)
```bash
# List available rule presets and curated patterns
python -m life_lab list rules
python -m life_lab list patterns

# Run a headless simulation with Zobrist cycle detection and CSV export
python -m life_lab run --pattern pulsar --generations 50 --csv pulsar.csv

# Run Naive vs NumPy Dense vs Sparse benchmarks
python -m life_lab benchmark --rows 100 --cols 100 --generations 50

# Run a seeded initial-density phase-transition sweep
python -m life_lab sweep --rows 50 --cols 50 --rule B3/S23 --trials 3 --json-out sweep.json

# Convert between .rle, .cells, and .golx formats
python -m life_lab convert pattern.rle pattern.golx

# Start the FastAPI backend
python -m life_lab serve --host 127.0.0.1 --port 8000
```

### 5. REST & WebSocket API (`api/app.py`)
| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/rules` | Built-in rule presets |
| `POST` | `/api/rules/validate` | Validate custom `B/S`, `G/B/S`, or `WIREWORLD` notation |
| `GET` | `/api/patterns` | Curated pattern library (filterable by `?category=`) |
| `POST` | `/api/codecs/decode` | Parse `.rle`, `.cells`, or `.golx` into structured cells + constraints |
| `POST` | `/api/codecs/encode` | Serialize cells + constraints to `.rle`, `.cells`, or `.golx` |
| `POST` | `/api/analyze` | Run headless simulation with telemetry & Zobrist cycle detection |
| `POST` | `/api/sweep` | Run seeded density phase-transition parameter sweep |
| `POST` | `/api/benchmark` | Run Naive vs NumPy Dense vs Sparse engine benchmark |
| `WS` | `/ws/simulate` | Interactive server-side NumPy stepping session |

### 6. Interactive Web Studio Shortcuts
| Shortcut | Action |
| :--- | :--- |
| `Space` | Play / Pause |
| `N` / `B` | Step Forward / Rewind 1 Generation |
| `Ctrl+Z` / `Ctrl+Shift+Z` | Undo / Redo edit |
| `R` / `F` | Rotate / Flip active pattern stamp |
| `Esc` | Cancel pattern stamp mode |
| `G` | Toggle gridlines |
| `Right-Drag` / `Alt+Drag` | Pan viewport |
| `Scroll Wheel` | Zoom toward cursor |
