"""FastAPI REST & WebSocket backend for the Extended Cellular Automata Platform."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import numpy as np
from pydantic import BaseModel, Field

from life_lab.analytics import analyze_simulation, run_density_sweep
from life_lab.benchmarks import run_engine_benchmark
from life_lab.codecs import (
    decode_cells,
    decode_golx,
    decode_rle,
    encode_cells,
    encode_golx,
    encode_rle,
)
from life_lab.engines import create_engine
from life_lab.models import ConstraintKind, EngineKind, SimulationConfig, Topology
from life_lab.patterns import get_pattern, list_patterns
from life_lab.rules import list_rule_presets, parse_rule

app = FastAPI(
    title="Conway's Game of Life — Extended Engineering Platform",
    version="2.0.0",
    description=(
        "High-performance multi-engine cellular automata simulation, "
        "Immortal/Dead/Clock constraint layers, Wireworld ECE logic, and analytics API."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RuleValidateRequest(BaseModel):
    rule: str = Field(..., min_length=1, max_length=64)


class DecodeRequest(BaseModel):
    format: Literal["rle", "cells", "golx"]
    content: str = Field(..., min_length=1)
    rule: str = "B3/S23"


class EncodeRequest(BaseModel):
    format: Literal["rle", "cells", "golx"]
    rows: int = Field(..., ge=1, le=2000)
    cols: int = Field(..., ge=1, le=2000)
    cells: list[list[int]] = Field(default_factory=list, description="List of [row, col, state] triples.")
    constraints: list[list[int]] = Field(default_factory=list, description="List of [row, col, constraint] triples.")
    rule: str = "B3/S23"
    topology: Topology = Topology.TOROIDAL
    clock_period: int = Field(default=4, ge=1, le=256)
    generation: int = Field(default=0, ge=0)
    name: str = "Exported Pattern"


class AnalyzeRequest(BaseModel):
    rows: int = Field(default=60, ge=4, le=512)
    cols: int = Field(default=80, ge=4, le=512)
    rule: str = "B3/S23"
    topology: Topology = Topology.TOROIDAL
    engine: EngineKind = EngineKind.DENSE
    clock_period: int = Field(default=4, ge=1, le=256)
    generations: int = Field(default=200, ge=1, le=5000)
    stop_on_cycle: bool = True
    cells: list[list[int]] | None = None
    constraints: list[list[int]] | None = None
    density: float = Field(default=0.25, ge=0.0, le=1.0)
    seed: int = 42


class SweepRequest(BaseModel):
    rows: int = Field(default=50, ge=10, le=200)
    cols: int = Field(default=50, ge=10, le=200)
    rule: str = "B3/S23"
    topology: Topology = Topology.TOROIDAL
    generations: int = Field(default=140, ge=10, le=1000)
    trials: int = Field(default=2, ge=1, le=10)
    seed: int = 42
    densities: list[float] | None = None


class BenchmarkRequest(BaseModel):
    rows: int = Field(default=80, ge=10, le=512)
    cols: int = Field(default=80, ge=10, le=512)
    generations: int = Field(default=40, ge=5, le=500)
    density: float = Field(default=0.25, ge=0.0, le=1.0)
    seed: int = 2026
    rule: str = "B3/S23"
    topology: Topology = Topology.TOROIDAL
    include_naive: bool = True


def _triples_to_arrays(
    rows: int,
    cols: int,
    cells: list[list[int]] | None,
    constraints: list[list[int]] | None,
) -> tuple[np.ndarray, np.ndarray]:
    grid = np.zeros((rows, cols), dtype=np.uint8)
    cons = np.zeros((rows, cols), dtype=np.uint8)
    for entry in cells or []:
        if len(entry) >= 3:
            r, c, s = int(entry[0]), int(entry[1]), int(entry[2])
            if 0 <= r < rows and 0 <= c < cols:
                grid[r, c] = s
    for entry in constraints or []:
        if len(entry) >= 3:
            r, c, k = int(entry[0]), int(entry[1]), int(entry[2])
            if 0 <= r < rows and 0 <= c < cols:
                cons[r, c] = int(ConstraintKind(k))
    return grid, cons


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "life-lab", "version": "2.0.0"}


@app.get("/api/rules")
def get_rules() -> dict:
    return {"rules": [r.to_dict() for r in list_rule_presets()]}


@app.post("/api/rules/validate")
def validate_rule(req: RuleValidateRequest) -> dict:
    try:
        spec = parse_rule(req.rule)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"valid": True, "rule": spec.to_dict()}


@app.get("/api/patterns")
def get_patterns(category: str | None = None) -> dict:
    return {"patterns": [p.to_dict() for p in list_patterns(category)]}


@app.get("/api/patterns/{pattern_id}")
def get_pattern_by_id(pattern_id: str) -> dict:
    try:
        return get_pattern(pattern_id).to_dict()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/codecs/decode")
def api_decode(req: DecodeRequest) -> dict:
    try:
        if req.format == "rle":
            doc = decode_rle(req.content)
        elif req.format == "golx":
            doc = decode_golx(req.content)
        else:
            doc = decode_cells(req.content, rule=req.rule)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    rows, cols = doc.grid.shape
    cells = [[int(r), int(c), int(doc.grid[r, c])] for r, c in zip(*np.nonzero(doc.grid))]
    constraints = [
        [int(r), int(c), int(doc.constraints[r, c])]
        for r, c in zip(*np.nonzero(doc.constraints))
    ]
    return {
        "name": doc.name,
        "author": doc.author,
        "comments": doc.comments,
        "rows": rows,
        "cols": cols,
        "rule": doc.rule,
        "topology": doc.topology.value,
        "clock_period": doc.clock_period,
        "generation": doc.generation,
        "cells": cells,
        "constraints": constraints,
    }


@app.post("/api/codecs/encode")
def api_encode(req: EncodeRequest) -> dict:
    grid, cons = _triples_to_arrays(req.rows, req.cols, req.cells, req.constraints)
    try:
        if req.format == "rle":
            content = encode_rle(grid, rule=req.rule, name=req.name)
        elif req.format == "golx":
            content = encode_golx(
                grid,
                cons,
                rule=req.rule,
                topology=req.topology,
                clock_period=req.clock_period,
                generation=req.generation,
                name=req.name,
            )
        else:
            content = encode_cells(grid, name=req.name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"format": req.format, "content": content}


@app.post("/api/analyze")
def api_analyze(req: AnalyzeRequest) -> dict:
    try:
        parse_rule(req.rule)
        cfg = SimulationConfig(
            rows=req.rows,
            cols=req.cols,
            rule=req.rule,
            topology=req.topology,
            engine=req.engine,
            clock_period=req.clock_period,
            seed=req.seed,
        )
        eng = create_engine(cfg)
        if req.cells is not None or req.constraints is not None:
            grid, cons = _triples_to_arrays(req.rows, req.cols, req.cells, req.constraints)
            eng.load_arrays(grid, cons)
        else:
            eng.randomize(density=req.density, seed=req.seed)
        return analyze_simulation(eng, generations=req.generations, stop_on_cycle=req.stop_on_cycle)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/sweep")
def api_sweep(req: SweepRequest) -> dict:
    try:
        parse_rule(req.rule)
        return run_density_sweep(
            rows=req.rows,
            cols=req.cols,
            rule=req.rule,
            topology=req.topology,
            densities=req.densities,
            generations=req.generations,
            trials=req.trials,
            seed=req.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/benchmark")
def api_benchmark(req: BenchmarkRequest) -> dict:
    try:
        parse_rule(req.rule)
        return run_engine_benchmark(
            rows=req.rows,
            cols=req.cols,
            generations=req.generations,
            density=req.density,
            seed=req.seed,
            rule=req.rule,
            topology=req.topology,
            include_naive=req.include_naive,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.websocket("/ws/simulate")
async def ws_simulate(websocket: WebSocket) -> None:
    """Interactive WebSocket session for server-side NumPy stepping on large grids."""
    await websocket.accept()
    engine = create_engine(SimulationConfig(rows=80, cols=120, rule="B3/S23"))

    try:
        while True:
            msg = await websocket.receive_json()
            action = msg.get("action")

            if action == "init":
                cfg = SimulationConfig(
                    rows=int(msg.get("rows", 80)),
                    cols=int(msg.get("cols", 120)),
                    rule=str(msg.get("rule", "B3/S23")),
                    topology=Topology(str(msg.get("topology", "toroidal"))),
                    engine=EngineKind(str(msg.get("engine", "dense"))),
                    clock_period=int(msg.get("clock_period", 4)),
                )
                engine = create_engine(cfg)
                grid, cons = _triples_to_arrays(
                    cfg.rows, cfg.cols, msg.get("cells"), msg.get("constraints")
                )
                engine.load_arrays(grid, cons)
            elif action == "step":
                steps = max(1, min(int(msg.get("steps", 1)), 50))
                delta = engine.step(steps)
                arr = engine.to_numpy()
                active_cells = [
                    [int(r), int(c), int(arr[r, c])] for r, c in zip(*np.nonzero(arr))
                ]
                await websocket.send_json(
                    {
                        "type": "state",
                        "generation": delta.generation,
                        "population": delta.population,
                        "births": delta.births,
                        "deaths": delta.deaths,
                        "cells": active_cells,
                    }
                )
                continue
            elif action == "randomize":
                engine.randomize(density=float(msg.get("density", 0.25)), seed=msg.get("seed"))
            elif action == "clear":
                engine.clear(keep_constraints=bool(msg.get("keep_constraints", True)))
            else:
                await websocket.send_json({"type": "error", "detail": f"Unknown action: {action}"})
                continue

            arr = engine.to_numpy()
            active_cells = [[int(r), int(c), int(arr[r, c])] for r, c in zip(*np.nonzero(arr))]
            await websocket.send_json(
                {
                    "type": "state",
                    "generation": engine.generation,
                    "population": engine.population(),
                    "births": 0,
                    "deaths": 0,
                    "cells": active_cells,
                }
            )
    except WebSocketDisconnect:
        return


def _resolve_static_dir() -> Path | None:
    """Locate the built frontend bundle (Docker `/app/static`, env override, or local `dist/`)."""
    candidates: list[Path] = []
    env_dir = os.environ.get("LIFE_LAB_STATIC_DIR")
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.append(Path("/app/static"))
    # Local repo layout: extended/backend/src/life_lab/api/app.py -> extended/frontend/dist
    repo_dist = Path(__file__).resolve().parents[4] / "frontend" / "dist"
    candidates.append(repo_dist)

    for path in candidates:
        if (path / "index.html").is_file():
            return path
    return None


def configure_static_frontend(target_app: FastAPI, static_dir: Path | None = None) -> Path | None:
    """Mount built Vite assets and SPA fallback so a single container serves both UI & API."""
    resolved = static_dir if static_dir is not None else _resolve_static_dir()
    if resolved is None or not (resolved / "index.html").is_file():
        return None

    assets_dir = resolved / "assets"
    if assets_dir.is_dir():
        target_app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    index_file = resolved / "index.html"

    @target_app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(index_file)

    @target_app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        # Never swallow API/WebSocket paths
        if full_path.startswith(("api/", "ws/")) or full_path in ("api", "ws"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (resolved / full_path).resolve()
        if resolved.resolve() in candidate.parents and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index_file)

    return resolved


configure_static_frontend(app)
