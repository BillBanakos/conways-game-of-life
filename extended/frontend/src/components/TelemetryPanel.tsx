import React from "react";
import { CycleStatus, TelemetryPoint } from "../engine/types";

interface TelemetryPanelProps {
  telemetry: TelemetryPoint[];
  cycle: CycleStatus;
  ruleNotation: string;
  topology: string;
}

const SparkChart: React.FC<{
  values: number[];
  color: string;
  fill: string;
  label: string;
  currentText: string;
}> = ({ values, color, fill, label, currentText }) => {
  const width = 248;
  const height = 64;
  const maxVal = Math.max(1e-6, ...values);
  const minVal = 0;

  const points = values.map((v, idx) => {
    const x = values.length <= 1 ? width : (idx / (values.length - 1)) * width;
    const norm = (v - minVal) / (maxVal - minVal);
    const y = height - 4 - norm * (height - 10);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const polyline = points.join(" ");
  const area = points.length > 0 ? `0,${height} ${polyline} ${width},${height}` : "";

  return (
    <div className="chart-box">
      <div className="chart-header">
        <span>{label}</span>
        <span style={{ fontFamily: "var(--font-mono)", color: "var(--text-primary)" }}>
          {currentText}
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: 64, display: "block" }}>
        {area && <polygon points={area} fill={fill} />}
        {polyline && (
          <polyline
            points={polyline}
            fill="none"
            stroke={color}
            strokeWidth={1.75}
            strokeLinejoin="round"
          />
        )}
      </svg>
    </div>
  );
};

export const TelemetryPanel: React.FC<TelemetryPanelProps> = ({
  telemetry,
  cycle,
  ruleNotation,
  topology,
}) => {
  const latest = telemetry[telemetry.length - 1] ?? {
    generation: 0,
    population: 0,
    density: 0,
    births: 0,
    deaths: 0,
    entropy: 0,
  };

  const popSeries = telemetry.map((t) => t.population);
  const fluxSeries = telemetry.map((t) => t.births + t.deaths);
  const entropySeries = telemetry.map((t) => t.entropy);

  return (
    <div className="panel-section">
      <div className="panel-title">
        <span>Live ECE Telemetry</span>
        <span className="tag">{ruleNotation}</span>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Population</div>
          <div className="kpi-value" style={{ color: "var(--accent-emerald)" }}>
            {latest.population.toLocaleString()}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Density</div>
          <div className="kpi-value" style={{ color: "var(--accent-cyan)" }}>
            {(latest.density * 100).toFixed(2)}%
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Births / Deaths</div>
          <div className="kpi-value" style={{ fontSize: 13 }}>
            <span style={{ color: "#34d399" }}>+{latest.births}</span>{" "}
            <span style={{ color: "#fb7185" }}>-{latest.deaths}</span>
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Shannon H(X)</div>
          <div className="kpi-value" style={{ color: "#a5b4fc" }}>
            {latest.entropy.toFixed(3)} b
          </div>
        </div>
      </div>

      <div className={`cycle-badge ${cycle.detected ? "detected" : ""}`} style={{ marginBottom: 10 }}>
        <span>ZOBRIST DETECTOR</span>
        <strong>
          {cycle.status === "oscillator"
            ? `CYCLE P=${cycle.period}`
            : cycle.status === "static"
              ? "STILL LIFE"
              : cycle.status === "extinct"
                ? "EXTINCT"
                : "RUNNING"}
        </strong>
      </div>

      <SparkChart
        values={popSeries}
        color="#10b981"
        fill="rgba(16, 185, 129, 0.14)"
        label="Population History"
        currentText={`${latest.population}`}
      />
      <SparkChart
        values={fluxSeries}
        color="#22d3ee"
        fill="rgba(34, 211, 238, 0.13)"
        label="Activity Flux (Δ Births+Deaths)"
        currentText={`${latest.births + latest.deaths}`}
      />
      <SparkChart
        values={entropySeries}
        color="#818cf8"
        fill="rgba(129, 140, 248, 0.14)"
        label="Spatial Shannon Entropy"
        currentText={`${latest.entropy.toFixed(3)} bits`}
      />

      <div
        style={{
          fontSize: 10.5,
          color: "var(--text-muted)",
          display: "flex",
          justifyContent: "space-between",
          marginTop: 4,
        }}
      >
        <span>Topology: {topology}</span>
        <span>Samples: {telemetry.length}</span>
      </div>
    </div>
  );
};
