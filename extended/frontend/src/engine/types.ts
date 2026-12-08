export type Topology = "toroidal" | "finite";

export type RuleFamily = "life_like" | "generations" | "wireworld";

export const enum ConstraintKind {
  NONE = 0,
  IMMORTAL = 1,
  DEAD = 2,
  CLOCK = 3,
}

export const enum WireworldState {
  EMPTY = 0,
  ELECTRON_HEAD = 1,
  ELECTRON_TAIL = 2,
  CONDUCTOR = 3,
}

export type BrushTool =
  | "alive"
  | "immortal"
  | "dead"
  | "clock"
  | "eraser"
  | "ww_conductor"
  | "ww_head"
  | "ww_tail";

export interface RuleSpec {
  name: string;
  notation: string;
  family: RuleFamily;
  birth: number[];
  survive: number[];
  states: number;
  description: string;
}

export interface PatternPreset {
  id: string;
  name: string;
  category:
    | "classic"
    | "oscillator"
    | "spaceship"
    | "methuselah"
    | "constraints"
    | "generations"
    | "wireworld";
  rule: string;
  description: string;
  width: number;
  height: number;
  cells: [number, number, number][];
  constraints: [number, number, number][];
  expected_period?: number | null;
}

export interface TelemetryPoint {
  generation: number;
  population: number;
  density: number;
  births: number;
  deaths: number;
  entropy: number;
}

export interface CycleStatus {
  detected: boolean;
  status: "running" | "extinct" | "static" | "oscillator";
  period: number | null;
  firstSeen: number | null;
}

export interface BenchmarkRow {
  engine: string;
  rows: number;
  cols: number;
  generations: number;
  density: number;
  elapsed_ms: number;
  generations_per_sec: number;
  million_cells_per_sec: number;
  final_population: number;
}

export interface BenchmarkReport {
  rows: number;
  cols: number;
  generations: number;
  density: number;
  rule: string;
  topology: string;
  exact_parity: boolean;
  dense_speedup_vs_naive: number | null;
  results: BenchmarkRow[];
}

export interface SweepPoint {
  initial_density: number;
  mean_final_density: number;
  mean_final_entropy: number;
  mean_generations_to_stop: number;
  stabilized_fraction: number;
}

export interface SweepReport {
  rule: string;
  topology: string;
  rows: number;
  cols: number;
  generations: number;
  trials: number;
  seed: number;
  points: SweepPoint[];
}
