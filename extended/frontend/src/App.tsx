import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Play,
  Pause,
  StepForward,
  StepBack,
  Undo2,
  Redo2,
  Shuffle,
  Trash2,
  Eraser,
  FileCode2,
  FlaskConical,
  RotateCw,
  FlipHorizontal2,
  X,
} from "lucide-react";
import { checkBackendHealth, fetchBackendPatterns } from "./api/client";
import { BrushPalette } from "./components/BrushPalette";
import { GridCanvas } from "./components/GridCanvas";
import { IoModal } from "./components/IoModal";
import { LabModal } from "./components/LabModal";
import { PatternDrawer } from "./components/PatternDrawer";
import { TelemetryPanel } from "./components/TelemetryPanel";
import { DecodedPattern } from "./engine/codecs";
import { LOCAL_PATTERNS, transformPattern } from "./engine/patterns";
import { RULE_PRESETS } from "./engine/rules";
import { LifeSimulation } from "./engine/simulation";
import { BrushTool, PatternPreset, Topology } from "./engine/types";

export const App: React.FC = () => {
  const simRef = useRef<LifeSimulation | null>(null);
  if (!simRef.current) {
    const initial = new LifeSimulation(90, 140, "B3/S23", "toroidal", 4);
    // Load Gosper Glider Gun centered on startup so the studio opens alive and engaging
    const gun = LOCAL_PATTERNS.find((p) => p.id === "gosper_glider_gun");
    if (gun) {
      initial.stamp(
        gun.cells,
        gun.constraints,
        Math.floor((initial.rows - gun.height) / 2),
        Math.floor((initial.cols - gun.width) / 2)
      );
    }
    simRef.current = initial;
  }
  const sim = simRef.current;

  const [renderVersion, setRenderVersion] = useState(0);
  const [isRunning, setIsRunning] = useState(false);
  const [tps, setTps] = useState(20);
  const [brush, setBrush] = useState<BrushTool>("alive");
  const [brushSize, setBrushSize] = useState(1);
  const [showGridlines, setShowGridlines] = useState(true);
  const [ageHeatmap, setAgeHeatmap] = useState(true);
  const [ruleInput, setRuleInput] = useState(sim.rule.notation);
  const [ruleError, setRuleError] = useState<string | null>(null);
  const [topology, setTopology] = useState<Topology>(sim.topology);
  const [clockPeriod, setClockPeriod] = useState(sim.clockPeriod);

  const [patterns, setPatterns] = useState<PatternPreset[]>(LOCAL_PATTERNS);
  const [activeStamp, setActiveStamp] = useState<PatternPreset | null>(null);
  const [stampRotation, setStampRotation] = useState(0);
  const [stampFlipX, setStampFlipX] = useState(false);

  const [showIoModal, setShowIoModal] = useState(false);
  const [showLabModal, setShowLabModal] = useState(false);
  const [backendOnline, setBackendOnline] = useState(false);
  const [hoverPos, setHoverPos] = useState<{ row: number; col: number } | null>(null);

  const bump = useCallback(() => setRenderVersion((v) => v + 1), []);

  // Probe FastAPI backend on startup
  useEffect(() => {
    let active = true;
    const probe = async () => {
      const ok = await checkBackendHealth();
      if (!active) return;
      setBackendOnline(ok);
      if (ok) {
        const remotePatterns = await fetchBackendPatterns();
        if (active && remotePatterns && remotePatterns.length > 0) {
          setPatterns(remotePatterns);
        }
      }
    };
    probe();
    const timer = window.setInterval(probe, 10000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  // Deterministic single-loop simulation timer (fixes the 1st-year runaway multi-timer bug!)
  useEffect(() => {
    if (!isRunning) return;
    let rafId = 0;
    let lastTime = performance.now();
    let accumulator = 0;
    const stepMs = 1000 / Math.max(1, tps);

    const frame = (now: number) => {
      accumulator += Math.min(now - lastTime, 120);
      lastTime = now;

      let stepped = false;
      let stepsThisFrame = 0;
      while (accumulator >= stepMs && stepsThisFrame < 8) {
        sim.step();
        accumulator -= stepMs;
        stepped = true;
        stepsThisFrame++;
      }
      if (stepped) bump();
      rafId = requestAnimationFrame(frame);
    };

    rafId = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(rafId);
  }, [isRunning, tps, sim, bump]);

  const handleStep = useCallback(() => {
    setIsRunning(false);
    sim.step();
    bump();
  }, [sim, bump]);

  const handleRewind = useCallback(() => {
    setIsRunning(false);
    if (sim.rewindOne()) bump();
  }, [sim, bump]);

  const handleUndo = useCallback(() => {
    setIsRunning(false);
    if (sim.undo()) bump();
  }, [sim, bump]);

  const handleRedo = useCallback(() => {
    setIsRunning(false);
    if (sim.redo()) bump();
  }, [sim, bump]);

  const applyRule = useCallback(
    (notation: string) => {
      try {
        const spec = sim.setRule(notation);
        setRuleInput(spec.notation);
        setRuleError(null);
        if (spec.family === "wireworld" && brush === "alive") {
          setBrush("ww_conductor");
        } else if (spec.family !== "wireworld" && brush.startsWith("ww_")) {
          setBrush("alive");
        }
        bump();
      } catch (err) {
        setRuleError(err instanceof Error ? err.message : String(err));
      }
    },
    [sim, brush, bump]
  );

  const handleLoadCentered = useCallback(
    (pattern: PatternPreset) => {
      setIsRunning(false);
      applyRule(pattern.rule);
      sim.clear(false);
      const rOff = Math.max(0, Math.floor((sim.rows - pattern.height) / 2));
      const cOff = Math.max(0, Math.floor((sim.cols - pattern.width) / 2));
      sim.stamp(pattern.cells, pattern.constraints, rOff, cOff);
      setActiveStamp(null);
      bump();
    },
    [sim, applyRule, bump]
  );

  const handleStampPlaced = useCallback(
    (row: number, col: number) => {
      if (!activeStamp) return;
      if (activeStamp.rule !== sim.rule.notation) {
        applyRule(activeStamp.rule);
      }
      const transformed = transformPattern(activeStamp, stampRotation, stampFlipX);
      const rOff = row - Math.floor(transformed.height / 2);
      const cOff = col - Math.floor(transformed.width / 2);
      sim.stamp(transformed.cells, transformed.constraints, rOff, cOff);
      bump();
    },
    [activeStamp, stampRotation, stampFlipX, sim, applyRule, bump]
  );

  const handleImport = useCallback(
    (doc: DecodedPattern) => {
      setIsRunning(false);
      if (doc.rows > sim.rows || doc.cols > sim.cols) {
        sim.resize(Math.max(sim.rows, doc.rows + 16), Math.max(sim.cols, doc.cols + 16));
      }
      applyRule(doc.rule);
      if (doc.topology) {
        sim.setTopology(doc.topology);
        setTopology(doc.topology);
      }
      if (doc.clockPeriod) {
        sim.setClockPeriod(doc.clockPeriod);
        setClockPeriod(doc.clockPeriod);
      }
      sim.clear(false);
      const rOff = Math.max(0, Math.floor((sim.rows - doc.rows) / 2));
      const cOff = Math.max(0, Math.floor((sim.cols - doc.cols) / 2));
      sim.stamp(doc.cells, doc.constraints, rOff, cOff);
      bump();
    },
    [sim, applyRule, bump]
  );

  // Keyboard shortcuts
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;

      if (e.code === "Space") {
        e.preventDefault();
        setIsRunning((r) => !r);
      } else if (e.key === "n" || e.key === "N") {
        handleStep();
      } else if (e.key === "b" || e.key === "B") {
        handleRewind();
      } else if (e.key === "r" || e.key === "R") {
        if (activeStamp) setStampRotation((rot) => (rot + 1) % 4);
      } else if (e.key === "f" || e.key === "F") {
        if (activeStamp) setStampFlipX((fx) => !fx);
      } else if (e.key === "Escape") {
        setActiveStamp(null);
      } else if (e.key === "g" || e.key === "G") {
        setShowGridlines((g) => !g);
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
        e.preventDefault();
        if (e.shiftKey) handleRedo();
        else handleUndo();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handleStep, handleRewind, handleUndo, handleRedo, activeStamp]);

  return (
    <div className="app-shell">
      {/* Top Transport & Rule Bar */}
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">CA</div>
          <div>
            <div className="brand-title">Life Lab Studio</div>
            <div className="brand-sub">Extended Edition · v2.0</div>
          </div>
        </div>

        <div className="toolbar-group">
          <button
            className={`btn ${isRunning ? "" : "btn-primary"}`}
            onClick={() => setIsRunning((r) => !r)}
            title="Play / Pause (Space)"
          >
            {isRunning ? <Pause size={14} /> : <Play size={14} />}
            {isRunning ? "Pause" : "Run"}
          </button>
          <button className="btn btn-icon" onClick={handleRewind} disabled={!sim.canRewind()} title="Step Back (B)">
            <StepBack size={14} />
          </button>
          <button className="btn btn-icon" onClick={handleStep} title="Step Forward (N)">
            <StepForward size={14} />
          </button>

          <div className="slider-wrap" title="Simulation speed (Ticks Per Second)">
            <label>{tps} TPS</label>
            <input
              type="range"
              min={1}
              max={90}
              value={tps}
              onChange={(e) => setTps(Number(e.target.value))}
            />
          </div>

          <div className="divider-v" />

          <button className="btn btn-icon" onClick={handleUndo} disabled={!sim.canUndo()} title="Undo (Ctrl+Z)">
            <Undo2 size={14} />
          </button>
          <button className="btn btn-icon" onClick={handleRedo} disabled={!sim.canRedo()} title="Redo (Ctrl+Shift+Z)">
            <Redo2 size={14} />
          </button>

          <button
            className="btn"
            onClick={() => {
              setIsRunning(false);
              sim.randomize(0.24);
              bump();
            }}
            title="Randomize live cells (keeps Immortal/Dead constraints)"
          >
            <Shuffle size={13} /> Seed
          </button>
          <button
            className="btn"
            onClick={() => {
              setIsRunning(false);
              sim.clear(true);
              bump();
            }}
            title="Clear dynamic cells while keeping Immortal/Dead/Clock constraints"
          >
            <Eraser size={13} /> Clear Live
          </button>
          <button
            className="btn btn-danger"
            onClick={() => {
              setIsRunning(false);
              sim.clear(false);
              bump();
            }}
            title="Clear entire grid including constraints"
          >
            <Trash2 size={13} /> Reset All
          </button>

          <div className="divider-v" />

          <select
            className="select"
            value={RULE_PRESETS.some((r) => r.notation === ruleInput) ? ruleInput : "__custom__"}
            onChange={(e) => {
              if (e.target.value !== "__custom__") applyRule(e.target.value);
            }}
            title="Rule Preset"
          >
            {RULE_PRESETS.map((r) => (
              <option key={r.notation} value={r.notation}>
                {r.name} ({r.notation})
              </option>
            ))}
            {!RULE_PRESETS.some((r) => r.notation === ruleInput) && (
              <option value="__custom__">Custom ({ruleInput})</option>
            )}
          </select>

          <input
            className="input"
            style={{ width: 96, fontFamily: "var(--font-mono)" }}
            value={ruleInput}
            onChange={(e) => setRuleInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") applyRule(ruleInput);
            }}
            onBlur={() => applyRule(ruleInput)}
            title="Custom B/S, G/B/S, or WIREWORLD rule (press Enter)"
          />

          <select
            className="select"
            value={topology}
            onChange={(e) => {
              const t = e.target.value as Topology;
              setTopology(t);
              sim.setTopology(t);
              bump();
            }}
            title="Grid Boundary Topology"
          >
            <option value="toroidal">Toroidal (Wrap)</option>
            <option value="finite">Finite (Clipped)</option>
          </select>
        </div>

        <div className="toolbar-group">
          <button className="btn" onClick={() => setShowIoModal(true)}>
            <FileCode2 size={14} /> RLE / GOLX
          </button>
          <button className="btn btn-active" onClick={() => setShowLabModal(true)}>
            <FlaskConical size={14} /> Python Lab
          </button>
        </div>
      </header>

      {/* Main 3-Column Studio Workspace */}
      <main className="workspace">
        <aside className="sidebar-left">
          <BrushPalette
            brush={brush}
            onSelectBrush={(b) => {
              setActiveStamp(null);
              setBrush(b);
            }}
            brushSize={brushSize}
            onChangeBrushSize={setBrushSize}
            ruleFamily={sim.rule.family}
            clockPeriod={clockPeriod}
            onChangeClockPeriod={(p) => {
              setClockPeriod(p);
              sim.setClockPeriod(p);
              bump();
            }}
            showGridlines={showGridlines}
            onToggleGridlines={() => setShowGridlines((g) => !g)}
            ageHeatmap={ageHeatmap}
            onToggleAgeHeatmap={() => setAgeHeatmap((a) => !a)}
            rows={sim.rows}
            cols={sim.cols}
            onResizeGrid={(r, c) => {
              setIsRunning(false);
              sim.resize(r, c);
              bump();
            }}
            constraintCounts={sim.constraintCounts()}
          />
        </aside>

        <section className="canvas-stage">
          <GridCanvas
            sim={sim}
            renderVersion={renderVersion}
            brush={brush}
            brushSize={brushSize}
            showGridlines={showGridlines}
            ageHeatmap={ageHeatmap}
            activeStamp={activeStamp}
            stampRotation={stampRotation}
            stampFlipX={stampFlipX}
            onGridMutated={bump}
            onStampPlaced={handleStampPlaced}
            onHoverChange={setHoverPos}
          />

          {activeStamp && (
            <div className="stamp-banner">
              <span>
                Stamp: <strong>{activeStamp.name}</strong>
              </span>
              <button
                className="btn"
                style={{ height: 24, fontSize: 11 }}
                onClick={() => setStampRotation((r) => (r + 1) % 4)}
              >
                <RotateCw size={12} /> Rotate (R)
              </button>
              <button
                className="btn"
                style={{ height: 24, fontSize: 11 }}
                onClick={() => setStampFlipX((f) => !f)}
              >
                <FlipHorizontal2 size={12} /> Flip (F)
              </button>
              <button
                className="btn btn-icon"
                style={{ height: 24, width: 24 }}
                onClick={() => setActiveStamp(null)}
                title="Cancel Stamp (Esc)"
              >
                <X size={12} />
              </button>
            </div>
          )}
        </section>

        <aside className="sidebar-right">
          <TelemetryPanel
            telemetry={sim.telemetry}
            cycle={sim.cycle}
            ruleNotation={sim.rule.notation}
            topology={topology}
          />
          <PatternDrawer
            patterns={patterns}
            activeStamp={activeStamp}
            onSelectStamp={(p) => {
              setActiveStamp(p);
              setStampRotation(0);
              setStampFlipX(false);
            }}
            onLoadCentered={handleLoadCentered}
          />
        </aside>
      </main>

      {/* Bottom Status Bar */}
      <footer className="statusbar">
        <div>
          <span className={`status-dot ${backendOnline ? "online" : "offline"}`} />
          {backendOnline
            ? "Python FastAPI Backend Connected"
            : "Standalone Client Mode (Start FastAPI for Python Lab Benchmarks)"}
          {ruleError ? ` · Rule Error: ${ruleError}` : ""}
        </div>
        <div>
          Space: Play/Pause · N/B: Step/Rewind · Right-Drag: Pan · Wheel: Zoom
          {hoverPos ? ` · Cell (${hoverPos.row}, ${hoverPos.col})` : ""}
        </div>
      </footer>

      {showIoModal && (
        <IoModal sim={sim} onClose={() => setShowIoModal(false)} onImport={handleImport} />
      )}
      {showLabModal && (
        <LabModal
          backendOnline={backendOnline}
          currentRule={sim.rule.notation}
          currentTopology={topology}
          onClose={() => setShowLabModal(false)}
        />
      )}
    </div>
  );
};

export default App;
