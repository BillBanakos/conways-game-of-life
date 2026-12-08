import { parseRule } from "./rules";
import {
  ConstraintKind,
  CycleStatus,
  RuleSpec,
  TelemetryPoint,
  Topology,
  WireworldState,
} from "./types";

interface HistoryFrame {
  generation: number;
  grid: Uint8Array;
  constraints: Uint8Array;
  ages: Uint16Array;
}

const MAX_HISTORY = 120;
const MAX_TELEMETRY = 240;

/**
 * Deterministic 64-bit SplitMix PRNG for reproducible Zobrist tables & random seeding.
 */
function makeMulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * High-performance TypedArray cellular automata engine with:
 * - Life-like B/S, multi-state Generations, and ECE Wireworld rules
 * - Immortal Sources, Dead Walls, and Periodic Clock constraint layers
 * - Survival age tracking (for thermal/age heatmap rendering)
 * - Bounded time-travel rewind + Undo/Redo stacks
 * - 64-bit Zobrist hash cycle / stasis / extinction detector
 */
export class LifeSimulation {
  rows: number;
  cols: number;
  rule: RuleSpec;
  topology: Topology;
  clockPeriod: number;
  generation: number;

  grid: Uint8Array;
  private nextGrid: Uint8Array;
  constraints: Uint8Array;
  ages: Uint16Array;

  private birthMask = new Uint8Array(9);
  private surviveMask = new Uint8Array(9);

  // Zobrist hash table (dual 32-bit halves -> 64-bit string key)
  private zLo!: Uint32Array;
  private zHi!: Uint32Array;
  private seenStates = new Map<string, number>();

  telemetry: TelemetryPoint[] = [];
  cycle: CycleStatus = {
    detected: false,
    status: "running",
    period: null,
    firstSeen: null,
  };

  private rewindStack: HistoryFrame[] = [];
  private undoStack: HistoryFrame[] = [];
  private redoStack: HistoryFrame[] = [];

  constructor(
    rows = 90,
    cols = 140,
    ruleNotation = "B3/S23",
    topology: Topology = "toroidal",
    clockPeriod = 4
  ) {
    this.rows = rows;
    this.cols = cols;
    this.rule = parseRule(ruleNotation);
    this.topology = topology;
    this.clockPeriod = clockPeriod;
    this.generation = 0;

    const size = rows * cols;
    this.grid = new Uint8Array(size);
    this.nextGrid = new Uint8Array(size);
    this.constraints = new Uint8Array(size);
    this.ages = new Uint16Array(size);

    this.rebuildRuleMasks();
    this.rebuildZobrist();
    this.resetAnalytics();
  }

  private rebuildRuleMasks(): void {
    this.birthMask.fill(0);
    this.surviveMask.fill(0);
    for (const n of this.rule.birth) this.birthMask[n] = 1;
    for (const n of this.rule.survive) this.surviveMask[n] = 1;
  }

  private rebuildZobrist(): void {
    const size = this.rows * this.cols * 4;
    this.zLo = new Uint32Array(size);
    this.zHi = new Uint32Array(size);
    const rng = makeMulberry32(0x5eedcafe ^ (this.rows * 73856093) ^ (this.cols * 19349663));
    for (let i = 0; i < size; i++) {
      this.zLo[i] = (rng() * 0xffffffff) >>> 0;
      this.zHi[i] = (rng() * 0xffffffff) >>> 0;
    }
  }

  resize(rows: number, cols: number): void {
    const nr = Math.max(10, Math.min(400, Math.floor(rows)));
    const nc = Math.max(10, Math.min(400, Math.floor(cols)));
    const newGrid = new Uint8Array(nr * nc);
    const newCons = new Uint8Array(nr * nc);
    const newAges = new Uint16Array(nr * nc);

    const minR = Math.min(this.rows, nr);
    const minC = Math.min(this.cols, nc);
    for (let r = 0; r < minR; r++) {
      for (let c = 0; c < minC; c++) {
        const oldIdx = r * this.cols + c;
        const newIdx = r * nc + c;
        newGrid[newIdx] = this.grid[oldIdx];
        newCons[newIdx] = this.constraints[oldIdx];
        newAges[newIdx] = this.ages[oldIdx];
      }
    }

    this.rows = nr;
    this.cols = nc;
    this.grid = newGrid;
    this.nextGrid = new Uint8Array(nr * nc);
    this.constraints = newCons;
    this.ages = newAges;
    this.rewindStack = [];
    this.undoStack = [];
    this.redoStack = [];
    this.rebuildZobrist();
    this.applyConstraints(this.grid, this.generation);
    this.resetAnalytics();
  }

  setRule(notation: string): RuleSpec {
    this.rule = parseRule(notation);
    this.rebuildRuleMasks();
    const maxState = this.rule.states - 1;
    for (let i = 0; i < this.grid.length; i++) {
      if (this.grid[i] > maxState) this.grid[i] = maxState;
    }
    this.applyConstraints(this.grid, this.generation);
    this.resetAnalytics();
    return this.rule;
  }

  setTopology(topology: Topology): void {
    this.topology = topology;
    this.resetAnalytics();
  }

  setClockPeriod(period: number): void {
    this.clockPeriod = Math.max(1, Math.min(64, Math.floor(period)));
    this.applyConstraints(this.grid, this.generation);
  }

  pushUndoCheckpoint(): void {
    this.undoStack.push(this.captureFrame());
    if (this.undoStack.length > 40) this.undoStack.shift();
    this.redoStack = [];
  }

  canUndo(): boolean {
    return this.undoStack.length > 0;
  }

  canRedo(): boolean {
    return this.redoStack.length > 0;
  }

  canRewind(): boolean {
    return this.rewindStack.length > 0;
  }

  undo(): boolean {
    const frame = this.undoStack.pop();
    if (!frame) return false;
    this.redoStack.push(this.captureFrame());
    this.restoreFrame(frame);
    this.resetAnalytics();
    return true;
  }

  redo(): boolean {
    const frame = this.redoStack.pop();
    if (!frame) return false;
    this.undoStack.push(this.captureFrame());
    this.restoreFrame(frame);
    this.resetAnalytics();
    return true;
  }

  rewindOne(): boolean {
    const frame = this.rewindStack.pop();
    if (!frame) return false;
    this.restoreFrame(frame);
    if (this.telemetry.length > 1) this.telemetry.pop();
    this.cycle = { detected: false, status: "running", period: null, firstSeen: null };
    return true;
  }

  private captureFrame(): HistoryFrame {
    return {
      generation: this.generation,
      grid: this.grid.slice(),
      constraints: this.constraints.slice(),
      ages: this.ages.slice(),
    };
  }

  private restoreFrame(frame: HistoryFrame): void {
    this.generation = frame.generation;
    this.grid.set(frame.grid);
    this.constraints.set(frame.constraints);
    this.ages.set(frame.ages);
  }

  private applyConstraints(target: Uint8Array, generation: number): void {
    const cons = this.constraints;
    const isWW = this.rule.family === "wireworld";
    const phase = generation % this.clockPeriod;

    for (let i = 0; i < cons.length; i++) {
      const k = cons[i];
      if (k === ConstraintKind.NONE) continue;
      if (k === ConstraintKind.DEAD) {
        target[i] = 0;
      } else if (k === ConstraintKind.IMMORTAL) {
        target[i] = 1;
      } else if (k === ConstraintKind.CLOCK) {
        if (isWW) {
          if (phase === 0) target[i] = WireworldState.ELECTRON_HEAD;
          else if (phase === 1 && this.clockPeriod >= 2) target[i] = WireworldState.ELECTRON_TAIL;
          else target[i] = WireworldState.CONDUCTOR;
        } else {
          target[i] = phase === 0 ? 1 : 0;
        }
      }
    }
  }

  step(): TelemetryPoint {
    this.rewindStack.push(this.captureFrame());
    if (this.rewindStack.length > MAX_HISTORY) this.rewindStack.shift();

    const rows = this.rows;
    const cols = this.cols;
    const prev = this.grid;
    const next = this.nextGrid;
    const wrap = this.topology === "toroidal";
    const family = this.rule.family;
    const birth = this.birthMask;
    const survive = this.surviveMask;
    const maxState = this.rule.states - 1;

    for (let r = 0; r < rows; r++) {
      const rUp = r === 0 ? (wrap ? rows - 1 : -1) : r - 1;
      const rDn = r === rows - 1 ? (wrap ? 0 : -1) : r + 1;
      const rowOff = r * cols;
      const upOff = rUp >= 0 ? rUp * cols : -1;
      const dnOff = rDn >= 0 ? rDn * cols : -1;

      for (let c = 0; c < cols; c++) {
        const cLt = c === 0 ? (wrap ? cols - 1 : -1) : c - 1;
        const cRt = c === cols - 1 ? (wrap ? 0 : -1) : c + 1;

        let n = 0;
        if (upOff >= 0) {
          if (cLt >= 0 && prev[upOff + cLt] === 1) n++;
          if (prev[upOff + c] === 1) n++;
          if (cRt >= 0 && prev[upOff + cRt] === 1) n++;
        }
        if (cLt >= 0 && prev[rowOff + cLt] === 1) n++;
        if (cRt >= 0 && prev[rowOff + cRt] === 1) n++;
        if (dnOff >= 0) {
          if (cLt >= 0 && prev[dnOff + cLt] === 1) n++;
          if (prev[dnOff + c] === 1) n++;
          if (cRt >= 0 && prev[dnOff + cRt] === 1) n++;
        }

        const idx = rowOff + c;
        const cur = prev[idx];

        if (family === "life_like") {
          next[idx] = cur === 1 ? survive[n] : birth[n];
        } else if (family === "generations") {
          if (cur === 0) {
            next[idx] = birth[n];
          } else if (cur === 1) {
            next[idx] = survive[n] ? 1 : 2;
          } else {
            next[idx] = cur < maxState ? cur + 1 : 0;
          }
        } else {
          // Wireworld
          if (cur === WireworldState.EMPTY) {
            next[idx] = WireworldState.EMPTY;
          } else if (cur === WireworldState.ELECTRON_HEAD) {
            next[idx] = WireworldState.ELECTRON_TAIL;
          } else if (cur === WireworldState.ELECTRON_TAIL) {
            next[idx] = WireworldState.CONDUCTOR;
          } else {
            next[idx] = n === 1 || n === 2 ? WireworldState.ELECTRON_HEAD : WireworldState.CONDUCTOR;
          }
        }
      }
    }

    this.generation += 1;
    this.applyConstraints(next, this.generation);

    let births = 0;
    let deaths = 0;
    const ages = this.ages;
    for (let i = 0; i < prev.length; i++) {
      const a = prev[i];
      const b = next[i];
      if (a !== 1 && b === 1) births++;
      else if (a === 1 && b !== 1) deaths++;

      if (b === 1) {
        ages[i] = ages[i] < 65535 ? ages[i] + 1 : 65535;
      } else {
        ages[i] = 0;
      }
    }

    // Swap buffers cleanly without GC churn
    this.grid = next;
    this.nextGrid = prev;

    return this.recordTelemetry(births, deaths);
  }

  private computeHash(): string {
    let lo = 0;
    let hi = 0;
    const grid = this.grid;
    const size = grid.length;
    for (let i = 0; i < size; i++) {
      const v = grid[i];
      if (v !== 0) {
        const slot = (Math.min(v, 3) * size) + i;
        lo = (lo ^ this.zLo[slot]) >>> 0;
        hi = (hi ^ this.zHi[slot]) >>> 0;
      }
    }
    return `${hi.toString(16).padStart(8, "0")}${lo.toString(16).padStart(8, "0")}`;
  }

  private recordTelemetry(births: number, deaths: number): TelemetryPoint {
    const grid = this.grid;
    const total = grid.length;
    const counts = new Uint32Array(Math.max(4, this.rule.states));
    let pop = 0;
    let anyNonZero = false;

    for (let i = 0; i < total; i++) {
      const v = grid[i];
      if (v > 0) anyNonZero = true;
      if (v === 1) pop++;
      if (v < counts.length) counts[v]++;
    }

    let entropy = 0;
    for (let s = 0; s < counts.length; s++) {
      if (counts[s] > 0) {
        const p = counts[s] / total;
        entropy -= p * Math.log2(p);
      }
    }

    // Update cycle detector
    if (!anyNonZero) {
      this.cycle = {
        detected: true,
        status: "extinct",
        period: 0,
        firstSeen: this.generation,
      };
    } else {
      const digest = this.computeHash();
      const first = this.seenStates.get(digest);
      if (first !== undefined) {
        const period = this.generation - first;
        this.cycle = {
          detected: true,
          status: period === 1 ? "static" : "oscillator",
          period,
          firstSeen: first,
        };
      } else {
        this.seenStates.set(digest, this.generation);
        if (this.seenStates.size > 4000) {
          const oldestKey = this.seenStates.keys().next().value;
          if (oldestKey !== undefined) this.seenStates.delete(oldestKey);
        }
        this.cycle = { detected: false, status: "running", period: null, firstSeen: null };
      }
    }

    const pt: TelemetryPoint = {
      generation: this.generation,
      population: pop,
      density: pop / total,
      births,
      deaths,
      entropy,
    };
    this.telemetry.push(pt);
    if (this.telemetry.length > MAX_TELEMETRY) this.telemetry.shift();
    return pt;
  }

  resetAnalytics(): void {
    this.seenStates.clear();
    this.telemetry = [];
    this.cycle = { detected: false, status: "running", period: null, firstSeen: null };
    this.recordTelemetry(0, 0);
  }

  clear(keepConstraints = false): void {
    this.pushUndoCheckpoint();
    this.grid.fill(0);
    this.ages.fill(0);
    if (!keepConstraints) this.constraints.fill(0);
    this.generation = 0;
    this.rewindStack = [];
    this.applyConstraints(this.grid, 0);
    for (let i = 0; i < this.grid.length; i++) {
      if (this.grid[i] === 1) this.ages[i] = 1;
    }
    this.resetAnalytics();
  }

  randomize(density = 0.24, seed?: number): void {
    this.pushUndoCheckpoint();
    const rng = makeMulberry32(seed ?? Math.floor(Math.random() * 1e9));
    this.generation = 0;
    this.rewindStack = [];
    this.grid.fill(0);
    this.ages.fill(0);

    if (this.rule.family === "wireworld") {
      for (let i = 0; i < this.grid.length; i++) {
        const x = rng();
        if (x < density * 0.1) this.grid[i] = WireworldState.ELECTRON_HEAD;
        else if (x < density) this.grid[i] = WireworldState.CONDUCTOR;
      }
    } else {
      for (let i = 0; i < this.grid.length; i++) {
        this.grid[i] = rng() < density ? 1 : 0;
      }
    }
    this.applyConstraints(this.grid, 0);
    for (let i = 0; i < this.grid.length; i++) {
      if (this.grid[i] === 1) this.ages[i] = 1;
    }
    this.resetAnalytics();
  }

  paintCell(row: number, col: number, state: number, constraint?: ConstraintKind): void {
    if (row < 0 || row >= this.rows || col < 0 || col >= this.cols) return;
    const idx = row * this.cols + col;
    if (constraint !== undefined) {
      this.constraints[idx] = constraint;
    }
    this.grid[idx] = Math.max(0, Math.min(state, this.rule.states - 1));
    this.applyConstraints(this.grid, this.generation);
    this.ages[idx] = this.grid[idx] === 1 ? 1 : 0;
  }

  stamp(
    cells: [number, number, number][],
    constraints: [number, number, number][],
    rowOffset: number,
    colOffset: number
  ): void {
    this.pushUndoCheckpoint();
    const wrap = this.topology === "toroidal";
    for (const [r, c, s] of cells) {
      let rr = r + rowOffset;
      let cc = c + colOffset;
      if (wrap) {
        rr = ((rr % this.rows) + this.rows) % this.rows;
        cc = ((cc % this.cols) + this.cols) % this.cols;
      } else if (rr < 0 || rr >= this.rows || cc < 0 || cc >= this.cols) {
        continue;
      }
      const idx = rr * this.cols + cc;
      this.grid[idx] = Math.max(0, Math.min(s, this.rule.states - 1));
      if (this.grid[idx] === 1) this.ages[idx] = 1;
    }
    for (const [r, c, k] of constraints) {
      let rr = r + rowOffset;
      let cc = c + colOffset;
      if (wrap) {
        rr = ((rr % this.rows) + this.rows) % this.rows;
        cc = ((cc % this.cols) + this.cols) % this.cols;
      } else if (rr < 0 || rr >= this.rows || cc < 0 || cc >= this.cols) {
        continue;
      }
      this.constraints[rr * this.cols + cc] = k;
    }
    this.applyConstraints(this.grid, this.generation);
    this.resetAnalytics();
  }

  exportTriples(): { cells: [number, number, number][]; constraints: [number, number, number][] } {
    const cells: [number, number, number][] = [];
    const constraints: [number, number, number][] = [];
    for (let r = 0; r < this.rows; r++) {
      const off = r * this.cols;
      for (let c = 0; c < this.cols; c++) {
        const s = this.grid[off + c];
        const k = this.constraints[off + c];
        if (s !== 0) cells.push([r, c, s]);
        if (k !== 0) constraints.push([r, c, k]);
      }
    }
    return { cells, constraints };
  }

  constraintCounts(): { immortal: number; dead: number; clock: number } {
    let immortal = 0;
    let dead = 0;
    let clock = 0;
    for (let i = 0; i < this.constraints.length; i++) {
      const k = this.constraints[i];
      if (k === ConstraintKind.IMMORTAL) immortal++;
      else if (k === ConstraintKind.DEAD) dead++;
      else if (k === ConstraintKind.CLOCK) clock++;
    }
    return { immortal, dead, clock };
  }
}
