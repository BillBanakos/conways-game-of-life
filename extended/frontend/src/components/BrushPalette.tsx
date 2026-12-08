import React from "react";
import { BrushTool, RuleFamily } from "../engine/types";

interface BrushPaletteProps {
  brush: BrushTool;
  onSelectBrush: (b: BrushTool) => void;
  brushSize: number;
  onChangeBrushSize: (size: number) => void;
  ruleFamily: RuleFamily;
  clockPeriod: number;
  onChangeClockPeriod: (period: number) => void;
  showGridlines: boolean;
  onToggleGridlines: () => void;
  ageHeatmap: boolean;
  onToggleAgeHeatmap: () => void;
  rows: number;
  cols: number;
  onResizeGrid: (rows: number, cols: number) => void;
  constraintCounts: { immortal: number; dead: number; clock: number };
}

interface BrushDef {
  id: BrushTool;
  name: string;
  desc: string;
  color: string;
  wwOnly?: boolean;
}

const BRUSHES: BrushDef[] = [
  { id: "alive", name: "Alive Cell", desc: "Dynamic automaton cell", color: "#10b981" },
  {
    id: "immortal",
    name: "Immortal Source",
    desc: "1st-yr twist: always alive",
    color: "#f43f5e",
  },
  {
    id: "dead",
    name: "Dead Wall",
    desc: "1st-yr twist: permanent barrier",
    color: "#334155",
  },
  {
    id: "clock",
    name: "Clock Emitter",
    desc: "Periodic pulse generator",
    color: "#f59e0b",
  },
  {
    id: "ww_conductor",
    name: "Conductor Wire",
    desc: "Wireworld copper trace",
    color: "#d97706",
    wwOnly: true,
  },
  {
    id: "ww_head",
    name: "Electron Head",
    desc: "Active digital signal",
    color: "#22d3ee",
    wwOnly: true,
  },
  {
    id: "ww_tail",
    name: "Electron Tail",
    desc: "Trailing refractory state",
    color: "#3b82f6",
    wwOnly: true,
  },
  { id: "eraser", name: "Eraser", desc: "Clears cell & constraints", color: "#0b1120" },
];

export const BrushPalette: React.FC<BrushPaletteProps> = ({
  brush,
  onSelectBrush,
  brushSize,
  onChangeBrushSize,
  ruleFamily,
  clockPeriod,
  onChangeClockPeriod,
  showGridlines,
  onToggleGridlines,
  ageHeatmap,
  onToggleAgeHeatmap,
  rows,
  cols,
  onResizeGrid,
  constraintCounts,
}) => {
  const visibleBrushes = BRUSHES.filter((b) => (!b.wwOnly || ruleFamily === "wireworld"));

  return (
    <>
      <div className="panel-section">
        <div className="panel-title">
          <span>Paint & Constraint Layers</span>
          <span className="tag">{brushSize}×{brushSize}</span>
        </div>

        <div className="brush-grid">
          {visibleBrushes.map((b) => (
            <button
              key={b.id}
              className={`brush-btn ${brush === b.id ? "selected" : ""}`}
              onClick={() => onSelectBrush(b.id)}
            >
              <span className="swatch" style={{ background: b.color }} />
              <span className="brush-meta">
                <span className="brush-name">{b.name}</span>
                <span className="brush-desc">{b.desc}</span>
              </span>
            </button>
          ))}
        </div>

        <div className="row-flex" style={{ marginTop: 10 }}>
          {[1, 3, 5].map((sz) => (
            <button
              key={sz}
              className={`btn ${brushSize === sz ? "btn-active" : ""}`}
              style={{ flex: 1, height: 26, fontSize: 11 }}
              onClick={() => onChangeBrushSize(sz)}
            >
              {sz}×{sz}
            </button>
          ))}
        </div>

        <div style={{ marginTop: 10, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>Clock Period</span>
          <input
            type="number"
            className="input"
            min={2}
            max={32}
            value={clockPeriod}
            onChange={(e) => onChangeClockPeriod(Number(e.target.value) || 4)}
            style={{ width: 62, height: 26, textAlign: "center", fontFamily: "var(--font-mono)" }}
          />
        </div>

        <div
          style={{
            marginTop: 8,
            display: "flex",
            gap: 6,
            fontSize: 10.5,
            fontFamily: "var(--font-mono)",
            color: "var(--text-muted)",
          }}
        >
          <span>IMM:{constraintCounts.immortal}</span>
          <span>WALL:{constraintCounts.dead}</span>
          <span>CLK:{constraintCounts.clock}</span>
        </div>
      </div>

      <div className="panel-section">
        <div className="panel-title">
          <span>Viewport & Grid</span>
        </div>

        <div className="row-flex" style={{ marginBottom: 8 }}>
          <button className={`toggle-chip ${showGridlines ? "on" : ""}`} onClick={onToggleGridlines}>
            Gridlines
          </button>
          <button className={`toggle-chip ${ageHeatmap ? "on" : ""}`} onClick={onToggleAgeHeatmap}>
            Age Heatmap
          </button>
        </div>

        <div className="row-flex">
          {[
            { label: "60×90", r: 60, c: 90 },
            { label: "90×140", r: 90, c: 140 },
            { label: "140×220", r: 140, c: 220 },
          ].map((preset) => (
            <button
              key={preset.label}
              className={`btn ${rows === preset.r && cols === preset.c ? "btn-active" : ""}`}
              style={{ flex: 1, height: 26, fontSize: 11, padding: "0 4px" }}
              onClick={() => onResizeGrid(preset.r, preset.c)}
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>
    </>
  );
};
