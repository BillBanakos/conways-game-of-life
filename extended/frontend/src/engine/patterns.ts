import { ConstraintKind, PatternPreset, WireworldState } from "./types";

function parseArt(
  art: string[],
  charMap: Record<string, number> = { O: 1 },
  constraintMap: Record<string, number> = {}
) {
  const height = art.length;
  const width = Math.max(...art.map((l) => l.length));
  const cells: [number, number, number][] = [];
  const constraints: [number, number, number][] = [];
  art.forEach((line, r) => {
    for (let c = 0; c < line.length; c++) {
      const ch = line[c];
      if (ch in charMap) cells.push([r, c, charMap[ch]]);
      if (ch in constraintMap) constraints.push([r, c, constraintMap[ch]]);
    }
  });
  return { width, height, cells, constraints };
}

const CONSTRAINT_LIVE = { O: 1, I: 1, K: 1 };
const CONSTRAINT_MAP = {
  I: ConstraintKind.IMMORTAL,
  X: ConstraintKind.DEAD,
  K: ConstraintKind.CLOCK,
};
const WW_MAP = {
  H: WireworldState.ELECTRON_HEAD,
  T: WireworldState.ELECTRON_TAIL,
  C: WireworldState.CONDUCTOR,
};

export const LOCAL_PATTERNS: PatternPreset[] = [
  {
    id: "gosper_glider_gun",
    name: "Gosper Glider Gun",
    category: "classic",
    rule: "B3/S23",
    description: "Emits a diagonal glider every 30 generations.",
    expected_period: 30,
    ...parseArt([
      "........................O...........",
      "......................O.O...........",
      "............OO......OO............OO",
      "...........O...O....OO............OO",
      "OO........O.....O...OO..............",
      "OO........O...O.OO....O.O...........",
      "..........O.....O.......O...........",
      "...........O...O....................",
      "............OO......................",
    ]),
  },
  {
    id: "glider",
    name: "Glider",
    category: "spaceship",
    rule: "B3/S23",
    description: "Classic diagonal spaceship (period 4).",
    expected_period: 4,
    ...parseArt([".O.", "..O", "OOO"]),
  },
  {
    id: "lwss",
    name: "Lightweight Spaceship",
    category: "spaceship",
    rule: "B3/S23",
    description: "Orthogonal c/2 spaceship.",
    expected_period: 4,
    ...parseArt([".O..O", "O....", "O...O", "OOOO."]),
  },
  {
    id: "pulsar",
    name: "Pulsar (P3)",
    category: "oscillator",
    rule: "B3/S23",
    description: "Symmetric period-3 oscillator.",
    expected_period: 3,
    ...parseArt([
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
    ]),
  },
  {
    id: "pentadecathlon",
    name: "Pentadecathlon (P15)",
    category: "oscillator",
    rule: "B3/S23",
    description: "Period-15 oscillator bar.",
    expected_period: 15,
    ...parseArt(["..O....O..", "OO.OOOO.OO", "..O....O.."]),
  },
  {
    id: "r_pentomino",
    name: "R-Pentomino",
    category: "methuselah",
    rule: "B3/S23",
    description: "5-cell methuselah stabilizing at gen 1,103.",
    ...parseArt([".OO", "OO.", ".O."]),
  },
  {
    id: "acorn",
    name: "Acorn",
    category: "methuselah",
    rule: "B3/S23",
    description: "7-cell methuselah running 5,206 generations.",
    ...parseArt([".O.....", "...O...", "OO..OOO"]),
  },
  {
    id: "immortal_resonator",
    name: "Immortal Wave Resonator",
    category: "constraints",
    rule: "B3/S23",
    description: "1st-year Immortal Sources & Dead Walls forming a resonant cavity.",
    ...parseArt(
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
      CONSTRAINT_LIVE,
      CONSTRAINT_MAP
    ),
  },
  {
    id: "dead_wall_channel",
    name: "Dead-Wall Waveguide & Clock",
    category: "constraints",
    rule: "B3/S23",
    description: "Clock pulse emitter feeding a Dead-Wall waveguide.",
    ...parseArt(
      [
        "XXXXXXXXXXXXXXXXXXXX",
        "X..................X",
        "X.K.O..............X",
        "X.O.O....I.........X",
        "X.K.O..............X",
        "X..................X",
        "XXXXXXXXXXXXXXXXXXXX",
      ],
      CONSTRAINT_LIVE,
      CONSTRAINT_MAP
    ),
  },
  {
    id: "brians_brain_spaceships",
    name: "Brian's Brain Glider Pair",
    category: "generations",
    rule: "G3/B2/S",
    description: "3-state Generations oscillator firing twin gliders.",
    ...parseArt([".OO.", "O..O", ".OO."]),
  },
  {
    id: "wireworld_clock",
    name: "Wireworld Clock Loop",
    category: "wireworld",
    rule: "WIREWORLD",
    description: "Self-sustaining 10-tick digital clock generator.",
    expected_period: 10,
    ...parseArt(
      [
        ".CCCC...............",
        "H....CCCCCCCCCCCCCCC",
        ".TCCC...............",
      ],
      WW_MAP
    ),
  },
  {
    id: "wireworld_diode",
    name: "Wireworld Forward Diode",
    category: "wireworld",
    rule: "WIREWORLD",
    description: "Conducts Left->Right pulses; blocks reverse pulses.",
    ...parseArt(
      [
        ".......CC.......",
        "THCCCCCC.CCCCCCC",
        ".......CC.......",
      ],
      WW_MAP
    ),
  },
  {
    id: "wireworld_xor_gate",
    name: "Wireworld XOR Logic Gate",
    category: "wireworld",
    rule: "WIREWORLD",
    description: "Verified digital XOR gate (cancels colliding pulses).",
    ...parseArt(
      [
        "THCCCCCC...........",
        "........C..........",
        ".........CC........",
        "..........CCCCCCCCC",
        ".........CC........",
        "........C..........",
        "CCCCCCCC...........",
      ],
      WW_MAP
    ),
  },
];

export function transformPattern(
  pattern: PatternPreset,
  rotation: number,
  flipX: boolean
): {
  width: number;
  height: number;
  cells: [number, number, number][];
  constraints: [number, number, number][];
} {
  let w = pattern.width;
  let h = pattern.height;
  let cells = pattern.cells.map(([r, c, s]) => [r, c, s] as [number, number, number]);
  let constraints = pattern.constraints.map(([r, c, k]) => [r, c, k] as [number, number, number]);

  if (flipX) {
    cells = cells.map(([r, c, s]) => [r, w - 1 - c, s]);
    constraints = constraints.map(([r, c, k]) => [r, w - 1 - c, k]);
  }

  const turns = ((rotation % 4) + 4) % 4;
  for (let t = 0; t < turns; t++) {
    cells = cells.map(([r, c, s]) => [c, h - 1 - r, s]);
    constraints = constraints.map(([r, c, k]) => [c, h - 1 - r, k]);
    const oldW = w;
    w = h;
    h = oldW;
  }

  return { width: w, height: h, cells, constraints };
}
