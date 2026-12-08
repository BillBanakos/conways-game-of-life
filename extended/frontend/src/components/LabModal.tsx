import React, { useState } from "react";
import { X, Cpu, Activity, Play } from "lucide-react";
import { runBackendBenchmark, runBackendSweep } from "../api/client";
import { BenchmarkReport, SweepReport } from "../engine/types";

interface LabModalProps {
  backendOnline: boolean;
  currentRule: string;
  currentTopology: string;
  onClose: () => void;
}

export const LabModal: React.FC<LabModalProps> = ({
  backendOnline,
  currentRule,
  currentTopology,
  onClose,
}) => {
  const [tab, setTab] = useState<"benchmark" | "sweep">("benchmark");

  // Benchmark controls & state
  const [benchRows, setBenchRows] = useState(80);
  const [benchCols, setBenchCols] = useState(80);
  const [benchGens, setBenchGens] = useState(40);
  const [benchLoading, setBenchLoading] = useState(false);
  const [benchReport, setBenchReport] = useState<BenchmarkReport | null>(null);
  const [benchError, setBenchError] = useState<string | null>(null);

  // Sweep controls & state
  const [sweepSize, setSweepSize] = useState(50);
  const [sweepGens, setSweepGens] = useState(120);
  const [sweepTrials, setSweepTrials] = useState(2);
  const [sweepLoading, setSweepLoading] = useState(false);
  const [sweepReport, setSweepReport] = useState<SweepReport | null>(null);
  const [sweepError, setSweepError] = useState<string | null>(null);

  const executeBenchmark = async () => {
    setBenchLoading(true);
    setBenchError(null);
    try {
      const report = await runBackendBenchmark({
        rows: benchRows,
        cols: benchCols,
        generations: benchGens,
        density: 0.25,
        include_naive: true,
      });
      setBenchReport(report);
    } catch (err) {
      setBenchError(err instanceof Error ? err.message : String(err));
    } finally {
      setBenchLoading(false);
    }
  };

  const executeSweep = async () => {
    setSweepLoading(true);
    setSweepError(null);
    try {
      const report = await runBackendSweep({
        rows: sweepSize,
        cols: sweepSize,
        rule: currentRule,
        topology: currentTopology,
        generations: sweepGens,
        trials: sweepTrials,
      });
      setSweepReport(report);
    } catch (err) {
      setSweepError(err instanceof Error ? err.message : String(err));
    } finally {
      setSweepLoading(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div style={{ fontWeight: 700, fontSize: 15 }}>
              Python Scientific Backend Lab (FastAPI + NumPy)
            </div>
            <div style={{ fontSize: 11.5, color: "var(--text-secondary)" }}>
              Benchmark the 1st-year Naive loop vs. Extended NumPy &amp; Sparse engines, or run
              density phase-transition sweeps.
            </div>
          </div>
          <button className="btn btn-icon" onClick={onClose} aria-label="Close">
            <X size={15} />
          </button>
        </div>

        <div className="modal-body">
          {!backendOnline && (
            <div
              style={{
                padding: "10px 12px",
                borderRadius: 8,
                background: "rgba(245, 158, 11, 0.12)",
                border: "1px solid rgba(245, 158, 11, 0.45)",
                color: "#fde68a",
                fontSize: 12,
              }}
            >
              Python FastAPI backend is currently offline. Start it via{" "}
              <code>python -m life_lab serve</code> from <code>extended/backend</code> to run
              server-side benchmarks and sweeps.
            </div>
          )}

          <div className="row-flex">
            <button
              className={`btn ${tab === "benchmark" ? "btn-active" : ""}`}
              onClick={() => setTab("benchmark")}
            >
              <Cpu size={14} /> Engine Benchmarks
            </button>
            <button
              className={`btn ${tab === "sweep" ? "btn-active" : ""}`}
              onClick={() => setTab("sweep")}
            >
              <Activity size={14} /> Density Phase-Transition Sweep
            </button>
          </div>

          {tab === "benchmark" ? (
            <>
              <div className="row-flex">
                <label style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  Rows:{" "}
                  <input
                    className="input"
                    type="number"
                    min={20}
                    max={250}
                    value={benchRows}
                    onChange={(e) => setBenchRows(Number(e.target.value) || 80)}
                    style={{ width: 68 }}
                  />
                </label>
                <label style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  Cols:{" "}
                  <input
                    className="input"
                    type="number"
                    min={20}
                    max={250}
                    value={benchCols}
                    onChange={(e) => setBenchCols(Number(e.target.value) || 80)}
                    style={{ width: 68 }}
                  />
                </label>
                <label style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  Generations:{" "}
                  <input
                    className="input"
                    type="number"
                    min={10}
                    max={200}
                    value={benchGens}
                    onChange={(e) => setBenchGens(Number(e.target.value) || 40)}
                    style={{ width: 72 }}
                  />
                </label>
                <button
                  className="btn btn-primary"
                  disabled={!backendOnline || benchLoading}
                  onClick={executeBenchmark}
                >
                  <Play size={13} /> {benchLoading ? "Running..." : "Run Benchmark"}
                </button>
              </div>

              {benchError && (
                <div style={{ color: "#fda4af", fontFamily: "var(--font-mono)", fontSize: 12 }}>
                  {benchError}
                </div>
              )}

              {benchReport && (
                <>
                  <div className="row-flex">
                    {benchReport.dense_speedup_vs_naive !== null && (
                      <span className="hud-pill" style={{ borderColor: "var(--accent-emerald)" }}>
                        NumPy Speedup vs 1st-Year Naive:{" "}
                        <strong style={{ color: "#34d399" }}>
                          {benchReport.dense_speedup_vs_naive}x
                        </strong>
                      </span>
                    )}
                    <span className="hud-pill">
                      Exact Parity:{" "}
                      <strong style={{ color: benchReport.exact_parity ? "#34d399" : "#fda4af" }}>
                        {benchReport.exact_parity ? "VERIFIED" : "MISMATCH"}
                      </strong>
                    </span>
                  </div>

                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Engine</th>
                        <th>Elapsed (ms)</th>
                        <th>Gen / sec</th>
                        <th>MCells / sec</th>
                        <th>Final Pop</th>
                      </tr>
                    </thead>
                    <tbody>
                      {benchReport.results.map((r) => (
                        <tr key={r.engine}>
                          <td>{r.engine}</td>
                          <td>{r.elapsed_ms.toFixed(2)}</td>
                          <td style={{ color: "var(--accent-emerald)" }}>
                            {r.generations_per_sec.toFixed(1)}
                          </td>
                          <td>{r.million_cells_per_sec.toFixed(3)}</td>
                          <td>{r.final_population}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
            </>
          ) : (
            <>
              <div className="row-flex">
                <label style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  Grid N×N:{" "}
                  <input
                    className="input"
                    type="number"
                    min={20}
                    max={120}
                    value={sweepSize}
                    onChange={(e) => setSweepSize(Number(e.target.value) || 50)}
                    style={{ width: 64 }}
                  />
                </label>
                <label style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  Max Gens:{" "}
                  <input
                    className="input"
                    type="number"
                    min={20}
                    max={400}
                    value={sweepGens}
                    onChange={(e) => setSweepGens(Number(e.target.value) || 120)}
                    style={{ width: 68 }}
                  />
                </label>
                <label style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  Trials:{" "}
                  <input
                    className="input"
                    type="number"
                    min={1}
                    max={5}
                    value={sweepTrials}
                    onChange={(e) => setSweepTrials(Number(e.target.value) || 2)}
                    style={{ width: 56 }}
                  />
                </label>
                <button
                  className="btn btn-primary"
                  disabled={!backendOnline || sweepLoading}
                  onClick={executeSweep}
                >
                  <Play size={13} /> {sweepLoading ? "Sweeping..." : `Sweep (${currentRule})`}
                </button>
              </div>

              {sweepError && (
                <div style={{ color: "#fda4af", fontFamily: "var(--font-mono)", fontSize: 12 }}>
                  {sweepError}
                </div>
              )}

              {sweepReport && (
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Init Density</th>
                      <th>Mean Final Density</th>
                      <th>Final Entropy (bits)</th>
                      <th>Avg Stop Gen</th>
                      <th>Stabilized</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sweepReport.points.map((p) => (
                      <tr key={p.initial_density}>
                        <td>{(p.initial_density * 100).toFixed(0)}%</td>
                        <td style={{ color: "var(--accent-cyan)" }}>
                          {(p.mean_final_density * 100).toFixed(2)}%
                        </td>
                        <td>{p.mean_final_entropy.toFixed(4)}</td>
                        <td>{p.mean_generations_to_stop.toFixed(1)}</td>
                        <td>{(p.stabilized_fraction * 100).toFixed(0)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};
