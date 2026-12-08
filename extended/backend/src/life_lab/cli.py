"""Command-line interface for headless simulation, sweeps, benchmarks, and server startup."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

from life_lab.analytics import analyze_simulation, run_density_sweep
from life_lab.benchmarks import run_engine_benchmark
from life_lab.codecs import decode_cells, decode_golx, decode_rle, encode_cells, encode_golx, encode_rle
from life_lab.engines import create_engine
from life_lab.models import EngineKind, SimulationConfig, Topology
from life_lab.patterns import get_pattern, list_patterns
from life_lab.rules import list_rule_presets


def _cmd_run(args: argparse.Namespace) -> int:
    cfg = SimulationConfig(
        rows=args.rows,
        cols=args.cols,
        rule=args.rule,
        topology=Topology(args.topology),
        engine=EngineKind(args.engine),
        seed=args.seed,
    )
    eng = create_engine(cfg)

    if args.pattern:
        preset = get_pattern(args.pattern)
        eng.set_rule(preset.rule)
        r_off = max(0, (eng.rows - preset.height) // 2)
        c_off = max(0, (eng.cols - preset.width) // 2)
        eng.stamp(preset.cells, r_off, c_off, preset.constraints)
    elif args.input:
        path = Path(args.input)
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".rle":
            doc = decode_rle(text)
        elif path.suffix.lower() == ".golx":
            doc = decode_golx(text)
        else:
            doc = decode_cells(text, rule=args.rule)
        eng.set_rule(doc.rule)
        eng.load_arrays(doc.grid, doc.constraints, doc.generation)
    else:
        eng.randomize(density=args.density, seed=args.seed)

    report = analyze_simulation(eng, generations=args.generations, stop_on_cycle=not args.no_stop_on_cycle)

    if args.csv:
        out_path = Path(args.csv)
        with out_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(report["telemetry"][0].keys()))
            writer.writeheader()
            writer.writerows(report["telemetry"])
        print(f"Wrote telemetry CSV to {out_path}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Wrote full JSON report to {args.json_out}")

    summary = report["summary"]
    cycle = report["cycle"]
    print(f"Rule: {report['rule']} | Topology: {report['topology']} | Grid: {report['rows']}x{report['cols']}")
    print(f"Simulated generations: {report['generations_simulated']}")
    print(
        f"Population: initial={summary['initial_population']} "
        f"peak={summary['peak_population']} final={summary['final_population']} "
        f"mean={summary['mean_population']}"
    )
    print(f"Entropy: peak={summary['peak_entropy']:.4f} bits | final={summary['final_entropy']:.4f} bits")
    print(f"Cycle Status: {cycle['status']} (period={cycle['period']})")
    return 0


def _cmd_benchmark(args: argparse.Namespace) -> int:
    report = run_engine_benchmark(
        rows=args.rows,
        cols=args.cols,
        generations=args.generations,
        density=args.density,
        seed=args.seed,
        include_naive=not args.skip_naive,
    )
    print(f"\nBenchmark ({args.rows}x{args.cols}, {args.generations} gens, density={args.density}):")
    print(f"{'Engine':<18} {'Elapsed (ms)':>14} {'Gen/s':>12} {'MCells/s':>12} {'Final Pop':>10}")
    print("-" * 70)
    for row in report["results"]:
        print(
            f"{row['engine']:<18} {row['elapsed_ms']:>14.3f} "
            f"{row['generations_per_sec']:>12.2f} {row['million_cells_per_sec']:>12.4f} "
            f"{row['final_population']:>10}"
        )
    print("-" * 70)
    print(f"Exact parity verified: {report['exact_parity']}")
    if report["dense_speedup_vs_naive"] is not None:
        print(f"NumPy DenseEngine speedup vs 1st-year Naive loop: {report['dense_speedup_vs_naive']}x")
    return 0


def _cmd_sweep(args: argparse.Namespace) -> int:
    report = run_density_sweep(
        rows=args.rows,
        cols=args.cols,
        rule=args.rule,
        topology=Topology(args.topology),
        generations=args.generations,
        trials=args.trials,
        seed=args.seed,
    )
    print(f"\nDensity Phase-Transition Sweep ({report['rule']}, {args.rows}x{args.cols}, {args.trials} trials):")
    print(f"{'Init Density':>12} {'Final Density':>15} {'Final Entropy':>15} {'Avg Stop Gen':>14} {'Stabilized':>12}")
    print("-" * 72)
    for p in report["points"]:
        print(
            f"{p['initial_density']:>12.2f} {p['mean_final_density']:>15.4f} "
            f"{p['mean_final_entropy']:>15.4f} {p['mean_generations_to_stop']:>14.1f} "
            f"{p['stabilized_fraction']*100:>11.0f}%"
        )
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nSaved sweep JSON to {args.json_out}")
    return 0


def _cmd_convert(args: argparse.Namespace) -> int:
    in_path = Path(args.input)
    out_path = Path(args.output)
    raw = in_path.read_text(encoding="utf-8")
    ext_in = in_path.suffix.lower()
    if ext_in == ".rle":
        doc = decode_rle(raw)
    elif ext_in == ".golx":
        doc = decode_golx(raw)
    else:
        doc = decode_cells(raw)

    ext_out = out_path.suffix.lower()
    if ext_out == ".rle":
        encoded = encode_rle(doc.grid, rule=doc.rule, name=doc.name)
    elif ext_out == ".golx":
        encoded = encode_golx(
            doc.grid,
            doc.constraints,
            rule=doc.rule,
            topology=doc.topology,
            clock_period=doc.clock_period,
            generation=doc.generation,
            name=doc.name,
        )
    else:
        encoded = encode_cells(doc.grid, name=doc.name)

    out_path.write_text(encoded, encoding="utf-8")
    print(f"Converted {in_path} -> {out_path} ({doc.grid.shape[0]}x{doc.grid.shape[1]}, rule={doc.rule})")
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    if args.kind == "rules":
        for r in list_rule_presets():
            print(f"{r.notation:<16} {r.name:<26} ({r.family.value}) - {r.description}")
    else:
        for p in list_patterns():
            print(f"{p.id:<26} [{p.category:<11}] {p.rule:<10} {p.width}x{p.height} - {p.name}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("life_lab.api.app:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="life-lab",
        description="Extended Conway's Game of Life & Cellular Automata Engineering CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run a headless simulation and collect telemetry.")
    p_run.add_argument("--rows", type=int, default=60)
    p_run.add_argument("--cols", type=int, default=80)
    p_run.add_argument("--rule", type=str, default="B3/S23")
    p_run.add_argument("--topology", choices=["finite", "toroidal", "infinite"], default="toroidal")
    p_run.add_argument("--engine", choices=["dense", "sparse", "naive"], default="dense")
    p_run.add_argument("--generations", type=int, default=200)
    p_run.add_argument("--density", type=float, default=0.25)
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--pattern", type=str, default=None, help="Pattern preset ID to load.")
    p_run.add_argument("--input", type=str, default=None, help="Path to .rle, .cells, or .golx file.")
    p_run.add_argument("--no-stop-on-cycle", action="store_true")
    p_run.add_argument("--csv", type=str, default=None, help="Export telemetry to CSV.")
    p_run.add_argument("--json-out", type=str, default=None, help="Export full report to JSON.")
    p_run.set_defaults(func=_cmd_run)

    p_bench = sub.add_parser("benchmark", help="Benchmark Naive vs NumPy Dense vs Sparse engines.")
    p_bench.add_argument("--rows", type=int, default=80)
    p_bench.add_argument("--cols", type=int, default=80)
    p_bench.add_argument("--generations", type=int, default=50)
    p_bench.add_argument("--density", type=float, default=0.25)
    p_bench.add_argument("--seed", type=int, default=2026)
    p_bench.add_argument("--skip-naive", action="store_true")
    p_bench.set_defaults(func=_cmd_benchmark)

    p_sweep = sub.add_parser("sweep", help="Run a density phase-transition parameter sweep.")
    p_sweep.add_argument("--rows", type=int, default=50)
    p_sweep.add_argument("--cols", type=int, default=50)
    p_sweep.add_argument("--rule", type=str, default="B3/S23")
    p_sweep.add_argument("--topology", choices=["finite", "toroidal"], default="toroidal")
    p_sweep.add_argument("--generations", type=int, default=150)
    p_sweep.add_argument("--trials", type=int, default=3)
    p_sweep.add_argument("--seed", type=int, default=42)
    p_sweep.add_argument("--json-out", type=str, default=None)
    p_sweep.set_defaults(func=_cmd_sweep)

    p_conv = sub.add_parser("convert", help="Convert between .rle, .cells, and .golx formats.")
    p_conv.add_argument("input", type=str)
    p_conv.add_argument("output", type=str)
    p_conv.set_defaults(func=_cmd_convert)

    p_list = sub.add_parser("list", help="List built-in rules or curated patterns.")
    p_list.add_argument("kind", choices=["rules", "patterns"])
    p_list.set_defaults(func=_cmd_list)

    p_srv = sub.add_parser("serve", help="Start the FastAPI backend server.")
    p_srv.add_argument("--host", type=str, default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8000)
    p_srv.add_argument("--reload", action="store_true")
    p_srv.set_defaults(func=_cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
