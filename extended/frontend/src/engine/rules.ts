import { RuleSpec } from "./types";

export const RULE_PRESETS: RuleSpec[] = [
  {
    name: "Conway's Game of Life",
    notation: "B3/S23",
    family: "life_like",
    birth: [3],
    survive: [2, 3],
    states: 2,
    description: "Classic Turing-complete cellular automaton (1970).",
  },
  {
    name: "HighLife",
    notation: "B36/S23",
    family: "life_like",
    birth: [3, 6],
    survive: [2, 3],
    states: 2,
    description: "Life-like rule featuring a tiny self-replicating Replicator.",
  },
  {
    name: "Seeds",
    notation: "B2/S",
    family: "life_like",
    birth: [2],
    survive: [],
    states: 2,
    description: "Explosive chaotic rule where every live cell dies in one tick.",
  },
  {
    name: "Day & Night",
    notation: "B3678/S34678",
    family: "life_like",
    birth: [3, 6, 7, 8],
    survive: [3, 4, 6, 7, 8],
    states: 2,
    description: "Symmetric rule where dead and alive universes obey identical physics.",
  },
  {
    name: "Maze",
    notation: "B3/S12345",
    family: "life_like",
    birth: [3],
    survive: [1, 2, 3, 4, 5],
    states: 2,
    description: "Crystallizes noise into intricate labyrinth corridors.",
  },
  {
    name: "Brian's Brain",
    notation: "G3/B2/S",
    family: "generations",
    birth: [2],
    survive: [],
    states: 3,
    description: "3-state Generations automaton (Alive -> Dying -> Dead).",
  },
  {
    name: "Star Wars",
    notation: "G4/B2/S345",
    family: "generations",
    birth: [2],
    survive: [3, 4, 5],
    states: 4,
    description: "4-state Generations automaton with glowing trails.",
  },
  {
    name: "Wireworld (ECE Logic)",
    notation: "WIREWORLD",
    family: "wireworld",
    birth: [],
    survive: [],
    states: 4,
    description: "4-state digital electronics automaton for logic gates, diodes & clocks.",
  },
];

const BS_RE = /^B([0-8]*)\/S([0-8]*)$/i;
const GEN_RE = /^G(\d+)\/B([0-8]*)\/S([0-8]*)$/i;

function parseDigits(s: string): number[] {
  return Array.from(new Set(s.split("").map(Number))).sort((a, b) => a - b);
}

export function parseRule(input: string): RuleSpec {
  const raw = input.trim();
  const upper = raw.toUpperCase();
  const preset = RULE_PRESETS.find(
    (r) => r.notation.toUpperCase() === upper || r.name.toLowerCase() === raw.toLowerCase()
  );
  if (preset) return preset;

  if (upper === "WIREWORLD" || upper === "WW") {
    return RULE_PRESETS.find((r) => r.notation === "WIREWORLD")!;
  }

  const gm = raw.match(GEN_RE);
  if (gm) {
    const states = Number(gm[1]);
    if (states < 3 || states > 32) {
      throw new Error("Generations states must be between 3 and 32.");
    }
    const birth = parseDigits(gm[2]);
    const survive = parseDigits(gm[3]);
    const notation = `G${states}/B${birth.join("")}/S${survive.join("")}`;
    return {
      name: `Custom Generations (${notation})`,
      notation,
      family: "generations",
      birth,
      survive,
      states,
      description: "Custom multi-state Generations rule.",
    };
  }

  const bm = raw.match(BS_RE);
  if (bm) {
    const birth = parseDigits(bm[1]);
    const survive = parseDigits(bm[2]);
    const notation = `B${birth.join("")}/S${survive.join("")}`;
    return {
      name: `Custom Life-like (${notation})`,
      notation,
      family: "life_like",
      birth,
      survive,
      states: 2,
      description: "Custom Life-like B/S rule.",
    };
  }

  throw new Error(`Invalid rule '${input}'. Try 'B3/S23', 'G3/B2/S', or 'WIREWORLD'.`);
}
