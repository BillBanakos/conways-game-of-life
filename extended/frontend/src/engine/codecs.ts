import { LifeSimulation } from "./simulation";
import { Topology } from "./types";

export interface DecodedPattern {
  name: string;
  rows: number;
  cols: number;
  rule: string;
  topology?: Topology;
  clockPeriod?: number;
  generation?: number;
  cells: [number, number, number][];
  constraints: [number, number, number][];
}

export function encodeRLE(sim: LifeSimulation, name = "Life Lab Pattern"): string {
  const { cells } = sim.exportTriples();
  if (cells.length === 0) {
    return `#N ${name}\nx = 1, y = 1, rule = ${sim.rule.notation}\nb!\n`;
  }

  let minR = sim.rows;
  let maxR = 0;
  let minC = sim.cols;
  let maxC = 0;
  let maxState = 1;
  for (const [r, c, s] of cells) {
    if (r < minR) minR = r;
    if (r > maxR) maxR = r;
    if (c < minC) minC = c;
    if (c > maxC) maxC = c;
    if (s > maxState) maxState = s;
  }

  const h = maxR - minR + 1;
  const w = maxC - minC + 1;
  const isMulti = maxState > 1;
  const tok = (v: number) =>
    v === 0 ? (isMulti ? "." : "b") : isMulti ? String.fromCharCode(64 + v) : "o";

  const out: string[] = [];
  let emptyRows = 0;
  for (let r = minR; r <= maxR; r++) {
    let lastNonZero = -1;
    for (let c = minC; c <= maxC; c++) {
      if (sim.grid[r * sim.cols + c] !== 0) lastNonZero = c;
    }
    if (lastNonZero === -1) {
      emptyRows++;
      continue;
    }
    if (emptyRows > 0) {
      out.push(emptyRows > 1 ? `${emptyRows}$` : "$");
      emptyRows = 0;
    }
    let cur = sim.grid[r * sim.cols + minC];
    let run = 1;
    for (let c = minC + 1; c <= lastNonZero; c++) {
      const v = sim.grid[r * sim.cols + c];
      if (v === cur) {
        run++;
      } else {
        out.push(run > 1 ? `${run}${tok(cur)}` : tok(cur));
        cur = v;
        run = 1;
      }
    }
    out.push(run > 1 ? `${run}${tok(cur)}` : tok(cur));
    if (r < maxR) emptyRows = 1;
  }

  const body = out.join("") + "!";
  const wrapped = body.match(/.{1,70}/g)?.join("\n") ?? body;
  return `#N ${name}\nx = ${w}, y = ${h}, rule = ${sim.rule.notation}\n${wrapped}\n`;
}

export function decodeRLE(text: string): DecodedPattern {
  let name = "Imported RLE";
  let rule = "B3/S23";
  let width = 0;
  let height = 0;
  const bodyLines: string[] = [];

  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("#")) {
      if (line.startsWith("#N") || line.startsWith("#n")) {
        name = line.slice(2).trim() || name;
      }
      continue;
    }
    if (width === 0) {
      const m = line.match(/x\s*=\s*(\d+)\s*,\s*y\s*=\s*(\d+)(?:\s*,\s*rule\s*=\s*([^\s,]+))?/i);
      if (!m) throw new Error(`Invalid RLE header: ${line}`);
      width = Number(m[1]);
      height = Number(m[2]);
      if (m[3]) rule = m[3].trim();
      continue;
    }
    bodyLines.push(line);
  }

  if (width <= 0 || height <= 0) throw new Error("RLE missing valid x/y header.");

  const body = bodyLines.join("");
  const cells: [number, number, number][] = [];
  let r = 0;
  let c = 0;
  let digits = "";

  for (const ch of body) {
    if (/\s/.test(ch)) continue;
    if (ch === "!") break;
    if (ch >= "0" && ch <= "9") {
      digits += ch;
      continue;
    }
    const run = digits ? Number(digits) : 1;
    digits = "";

    if (ch === "$") {
      r += run;
      c = 0;
    } else if (ch === "b" || ch === ".") {
      c += run;
    } else if (ch === "o" || ch === "A") {
      for (let i = 0; i < run; i++) {
        cells.push([r, c, 1]);
        c++;
      }
    } else if (ch >= "B" && ch <= "X") {
      const st = ch.charCodeAt(0) - 64;
      for (let i = 0; i < run; i++) {
        cells.push([r, c, st]);
        c++;
      }
    }
  }

  return { name, rows: height, cols: width, rule, cells, constraints: [] };
}

export function encodeCells(sim: LifeSimulation, name = "Life Lab Pattern"): string {
  const lines = [`!Name: ${name}`];
  for (let r = 0; r < sim.rows; r++) {
    let rowStr = "";
    const off = r * sim.cols;
    for (let c = 0; c < sim.cols; c++) {
      const v = sim.grid[off + c];
      rowStr += v === 0 ? "." : v === 1 ? "O" : String(v);
    }
    lines.push(rowStr);
  }
  return lines.join("\n") + "\n";
}

export function decodeCells(text: string, rule = "B3/S23"): DecodedPattern {
  let name = "Imported Plaintext";
  const rows: string[] = [];
  for (const raw of text.split(/\r?\n/)) {
    if (raw.startsWith("!")) {
      if (raw.toLowerCase().startsWith("!name:")) {
        name = raw.slice(6).trim() || name;
      }
      continue;
    }
    if (raw.trim().length > 0) rows.push(raw);
  }
  if (rows.length === 0) throw new Error("No rows found in .cells input.");
  const cells: [number, number, number][] = [];
  let maxW = 0;
  rows.forEach((line, r) => {
    maxW = Math.max(maxW, line.length);
    for (let c = 0; c < line.length; c++) {
      const ch = line[c];
      if (ch === "O" || ch === "o" || ch === "*" || ch === "1" || ch === "#") cells.push([r, c, 1]);
      else if (ch === "2" || ch === "T") cells.push([r, c, 2]);
      else if (ch === "3" || ch === "C") cells.push([r, c, 3]);
    }
  });
  return { name, rows: rows.length, cols: maxW, rule, cells, constraints: [] };
}

export function encodeGolx(sim: LifeSimulation, name = "Extended Snapshot"): string {
  const { cells, constraints } = sim.exportTriples();
  return JSON.stringify(
    {
      format: "golx",
      version: 1,
      name,
      rows: sim.rows,
      cols: sim.cols,
      rule: sim.rule.notation,
      topology: sim.topology,
      clock_period: sim.clockPeriod,
      generation: sim.generation,
      cells,
      constraints,
    },
    null,
    2
  );
}

export function decodeGolx(text: string): DecodedPattern {
  const data = JSON.parse(text);
  if (data.format !== "golx") throw new Error("Invalid .golx JSON format.");
  return {
    name: data.name ?? "Imported Snapshot",
    rows: Number(data.rows),
    cols: Number(data.cols),
    rule: String(data.rule ?? "B3/S23"),
    topology: (data.topology === "finite" ? "finite" : "toroidal") as Topology,
    clockPeriod: Number(data.clock_period ?? 4),
    generation: Number(data.generation ?? 0),
    cells: Array.isArray(data.cells) ? data.cells : [],
    constraints: Array.isArray(data.constraints) ? data.constraints : [],
  };
}
