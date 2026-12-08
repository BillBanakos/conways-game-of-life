"""Life Lab — Extended Cellular Automata Simulation & ECE Analytics Platform."""

from life_lab.analytics import ZobristCycleDetector, analyze_simulation, run_density_sweep
from life_lab.benchmarks import run_engine_benchmark
from life_lab.codecs import (
    PatternDocument,
    decode_cells,
    decode_golx,
    decode_rle,
    encode_cells,
    encode_golx,
    encode_rle,
)
from life_lab.engines import DenseEngine, NaiveEngine, SimulationEngine, SparseEngine, create_engine
from life_lab.models import ConstraintKind, EngineKind, SimulationConfig, StepDelta, Topology, WireworldState
from life_lab.patterns import PATTERN_LIBRARY, PatternPreset, get_pattern, list_patterns
from life_lab.rules import RULE_PRESETS, RuleFamily, RuleSpec, list_rule_presets, parse_rule

__version__ = "2.0.0"

__all__ = [
    "ConstraintKind",
    "DenseEngine",
    "EngineKind",
    "NaiveEngine",
    "PATTERN_LIBRARY",
    "PatternDocument",
    "PatternPreset",
    "RULE_PRESETS",
    "RuleFamily",
    "RuleSpec",
    "SimulationConfig",
    "SimulationEngine",
    "SparseEngine",
    "StepDelta",
    "Topology",
    "WireworldState",
    "ZobristCycleDetector",
    "analyze_simulation",
    "create_engine",
    "decode_cells",
    "decode_golx",
    "decode_rle",
    "encode_cells",
    "encode_golx",
    "encode_rle",
    "get_pattern",
    "list_patterns",
    "list_rule_presets",
    "parse_rule",
    "run_density_sweep",
    "run_engine_benchmark",
]
