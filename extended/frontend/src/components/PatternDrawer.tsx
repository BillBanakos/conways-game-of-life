import React, { useState } from "react";
import { PatternPreset } from "../engine/types";

interface PatternDrawerProps {
  patterns: PatternPreset[];
  activeStamp: PatternPreset | null;
  onSelectStamp: (pattern: PatternPreset | null) => void;
  onLoadCentered: (pattern: PatternPreset) => void;
}

const CATEGORIES: { id: string; label: string }[] = [
  { id: "all", label: "All" },
  { id: "constraints", label: "1st-Yr Twist" },
  { id: "wireworld", label: "ECE Logic" },
  { id: "classic", label: "Guns" },
  { id: "spaceship", label: "Ships" },
  { id: "oscillator", label: "Oscillators" },
  { id: "methuselah", label: "Methuselah" },
  { id: "generations", label: "Multi-State" },
];

export const PatternDrawer: React.FC<PatternDrawerProps> = ({
  patterns,
  activeStamp,
  onSelectStamp,
  onLoadCentered,
}) => {
  const [category, setCategory] = useState("all");

  const filtered =
    category === "all" ? patterns : patterns.filter((p) => p.category === category);

  return (
    <div className="panel-section" style={{ flex: 1, borderBottom: "none" }}>
      <div className="panel-title">
        <span>Pattern Library</span>
        <span className="tag">{filtered.length}</span>
      </div>

      <div className="cat-tabs">
        {CATEGORIES.map((c) => (
          <button
            key={c.id}
            className={`cat-tab ${category === c.id ? "active" : ""}`}
            onClick={() => setCategory(c.id)}
          >
            {c.label}
          </button>
        ))}
      </div>

      <div className="pattern-list">
        {filtered.map((p) => {
          const isSelected = activeStamp?.id === p.id;
          return (
            <div
              key={p.id}
              className={`pattern-card ${isSelected ? "active" : ""}`}
              onClick={() => onSelectStamp(isSelected ? null : p)}
            >
              <div className="pattern-card-top">
                <span className="pattern-card-name">{p.name}</span>
                <span className="tag">{p.rule}</span>
              </div>
              <div style={{ fontSize: 11, color: "var(--text-secondary)", lineHeight: 1.3 }}>
                {p.description}
              </div>
              <div className="row-flex" style={{ marginTop: 4, justifyContent: "space-between" }}>
                <span style={{ fontSize: 10, fontFamily: "var(--font-mono)", color: "var(--text-muted)" }}>
                  {p.width}×{p.height}
                  {p.expected_period ? ` · P${p.expected_period}` : ""}
                </span>
                <button
                  className="btn"
                  style={{ height: 22, fontSize: 10.5, padding: "0 7px" }}
                  onClick={(e) => {
                    e.stopPropagation();
                    onLoadCentered(p);
                  }}
                >
                  Load
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
