import React, { useEffect, useRef, useState } from "react";
import { transformPattern } from "../engine/patterns";
import { LifeSimulation } from "../engine/simulation";
import { BrushTool, ConstraintKind, PatternPreset, WireworldState } from "../engine/types";

interface GridCanvasProps {
  sim: LifeSimulation;
  renderVersion: number;
  brush: BrushTool;
  brushSize: number;
  showGridlines: boolean;
  ageHeatmap: boolean;
  activeStamp: PatternPreset | null;
  stampRotation: number;
  stampFlipX: boolean;
  onGridMutated: () => void;
  onStampPlaced: (row: number, col: number) => void;
  onHoverChange: (pos: { row: number; col: number } | null) => void;
}

function ageToColor(age: number): string {
  // Smooth thermal/cyan-emerald-gold palette based on survival age
  if (age <= 2) return "#34d399";
  if (age <= 6) return "#10b981";
  if (age <= 14) return "#06b6d4";
  if (age <= 30) return "#3b82f6";
  if (age <= 60) return "#8b5cf6";
  return "#f59e0b";
}

export const GridCanvas: React.FC<GridCanvasProps> = ({
  sim,
  renderVersion,
  brush,
  brushSize,
  showGridlines,
  ageHeatmap,
  activeStamp,
  stampRotation,
  stampFlipX,
  onGridMutated,
  onStampPlaced,
  onHoverChange,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const [zoom, setZoom] = useState(11);
  const [offset, setOffset] = useState({ x: 32, y: 28 });
  const [hoverCell, setHoverCell] = useState<{ row: number; col: number } | null>(null);

  const isPaintingRef = useRef(false);
  const isPanningRef = useRef(false);
  const panStartRef = useRef({ x: 0, y: 0, ox: 0, oy: 0 });
  const lastPaintedRef = useRef<string | null>(null);

  // Fit viewport nicely on first mount or grid resize
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;
    const fitZoom = Math.max(
      4,
      Math.min(22, Math.floor(Math.min((rect.width - 48) / sim.cols, (rect.height - 48) / sim.rows)))
    );
    setZoom(fitZoom);
    setOffset({
      x: Math.floor((rect.width - sim.cols * fitZoom) / 2),
      y: Math.floor((rect.height - sim.rows * fitZoom) / 2),
    });
  }, [sim.rows, sim.cols]);

  // Draw canvas whenever state, viewport, or hover changes
  useEffect(() => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;

    const dpr = window.devicePixelRatio || 1;
    const width = container.clientWidth;
    const height = container.clientHeight;
    if (canvas.width !== Math.floor(width * dpr) || canvas.height !== Math.floor(height * dpr)) {
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
    }

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.save();
    ctx.scale(dpr, dpr);

    // Stage background
    ctx.fillStyle = "#05080f";
    ctx.fillRect(0, 0, width, height);

    const gridW = sim.cols * zoom;
    const gridH = sim.rows * zoom;

    // Board plate
    ctx.fillStyle = "#0a101c";
    ctx.fillRect(offset.x, offset.y, gridW, gridH);
    ctx.strokeStyle = "#263651";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(offset.x - 0.5, offset.y - 0.5, gridW + 1, gridH + 1);

    // Compute visible cell window for high-FPS viewport culling
    const minCol = Math.max(0, Math.floor(-offset.x / zoom));
    const maxCol = Math.min(sim.cols - 1, Math.ceil((width - offset.x) / zoom));
    const minRow = Math.max(0, Math.floor(-offset.y / zoom));
    const maxRow = Math.min(sim.rows - 1, Math.ceil((height - offset.y) / zoom));

    const pad = zoom >= 7 ? 0.6 : 0;
    const cellDrawSize = Math.max(1, zoom - pad * 2);
    const family = sim.rule.family;
    const states = sim.rule.states;

    for (let r = minRow; r <= maxRow; r++) {
      const y = offset.y + r * zoom + pad;
      const rowOff = r * sim.cols;
      for (let c = minCol; c <= maxCol; c++) {
        const idx = rowOff + c;
        const val = sim.grid[idx];
        const cons = sim.constraints[idx];
        if (val === 0 && cons === ConstraintKind.NONE) continue;

        const x = offset.x + c * zoom + pad;

        if (cons === ConstraintKind.DEAD) {
          ctx.fillStyle = "#1e293b";
          ctx.fillRect(x, y, cellDrawSize, cellDrawSize);
          if (zoom >= 6) {
            ctx.strokeStyle = "#475569";
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(x + 1, y + 1);
            ctx.lineTo(x + cellDrawSize - 1, y + cellDrawSize - 1);
            ctx.moveTo(x + cellDrawSize - 1, y + 1);
            ctx.lineTo(x + 1, y + cellDrawSize - 1);
            ctx.stroke();
          }
          continue;
        }

        if (cons === ConstraintKind.IMMORTAL) {
          ctx.fillStyle = "#f43f5e";
          ctx.fillRect(x, y, cellDrawSize, cellDrawSize);
          if (zoom >= 6) {
            ctx.strokeStyle = "#fecdd3";
            ctx.lineWidth = 1;
            ctx.strokeRect(x + 0.5, y + 0.5, cellDrawSize - 1, cellDrawSize - 1);
          }
          continue;
        }

        if (cons === ConstraintKind.CLOCK) {
          ctx.fillStyle = val === 1 ? "#fbbf24" : "#78350f";
          ctx.fillRect(x, y, cellDrawSize, cellDrawSize);
          if (zoom >= 6) {
            ctx.strokeStyle = "#fde68a";
            ctx.lineWidth = 1;
            ctx.strokeRect(x + 0.5, y + 0.5, cellDrawSize - 1, cellDrawSize - 1);
          }
          continue;
        }

        // Dynamic cells by rule family
        if (family === "wireworld") {
          if (val === WireworldState.ELECTRON_HEAD) ctx.fillStyle = "#22d3ee";
          else if (val === WireworldState.ELECTRON_TAIL) ctx.fillStyle = "#3b82f6";
          else if (val === WireworldState.CONDUCTOR) ctx.fillStyle = "#d97706";
          else continue;
          ctx.fillRect(x, y, cellDrawSize, cellDrawSize);
        } else if (family === "generations") {
          if (val === 1) {
            ctx.fillStyle = "#34d399";
          } else {
            const ratio = 1 - (val - 1) / Math.max(1, states - 1);
            ctx.fillStyle = `rgba(99, 102, 241, ${Math.max(0.22, ratio * 0.85)})`;
          }
          ctx.fillRect(x, y, cellDrawSize, cellDrawSize);
        } else {
          ctx.fillStyle = ageHeatmap ? ageToColor(sim.ages[idx]) : "#10b981";
          ctx.fillRect(x, y, cellDrawSize, cellDrawSize);
        }
      }
    }

    // Crisp optional gridlines when zoomed in enough
    if (showGridlines && zoom >= 6) {
      ctx.strokeStyle = "rgba(148, 163, 184, 0.085)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let c = minCol; c <= maxCol + 1; c++) {
        const gx = offset.x + c * zoom + 0.5;
        ctx.moveTo(gx, offset.y + minRow * zoom);
        ctx.lineTo(gx, offset.y + (maxRow + 1) * zoom);
      }
      for (let r = minRow; r <= maxRow + 1; r++) {
        const gy = offset.y + r * zoom + 0.5;
        ctx.moveTo(offset.x + minCol * zoom, gy);
        ctx.lineTo(offset.x + (maxCol + 1) * zoom, gy);
      }
      ctx.stroke();
    }

    // Ghost stamp preview OR brush cursor
    if (hoverCell) {
      if (activeStamp) {
        const transformed = transformPattern(activeStamp, stampRotation, stampFlipX);
        const startR = hoverCell.row - Math.floor(transformed.height / 2);
        const startC = hoverCell.col - Math.floor(transformed.width / 2);

        ctx.fillStyle = "rgba(34, 211, 238, 0.45)";
        for (const [r, c] of transformed.cells) {
          const rr = startR + r;
          const cc = startC + c;
          if (rr >= 0 && rr < sim.rows && cc >= 0 && cc < sim.cols) {
            ctx.fillRect(offset.x + cc * zoom, offset.y + rr * zoom, zoom, zoom);
          }
        }
        ctx.fillStyle = "rgba(244, 63, 94, 0.45)";
        for (const [r, c, k] of transformed.constraints) {
          const rr = startR + r;
          const cc = startC + c;
          if (rr >= 0 && rr < sim.rows && cc >= 0 && cc < sim.cols) {
            ctx.fillStyle =
              k === ConstraintKind.IMMORTAL
                ? "rgba(244, 63, 94, 0.55)"
                : k === ConstraintKind.DEAD
                  ? "rgba(148, 163, 184, 0.5)"
                  : "rgba(251, 191, 36, 0.55)";
            ctx.fillRect(offset.x + cc * zoom, offset.y + rr * zoom, zoom, zoom);
          }
        }
        ctx.strokeStyle = "#22d3ee";
        ctx.lineWidth = 1.25;
        ctx.strokeRect(
          offset.x + startC * zoom,
          offset.y + startR * zoom,
          transformed.width * zoom,
          transformed.height * zoom
        );
      } else {
        const half = Math.floor(brushSize / 2);
        ctx.strokeStyle = "rgba(34, 211, 238, 0.8)";
        ctx.lineWidth = 1.25;
        ctx.strokeRect(
          offset.x + (hoverCell.col - half) * zoom,
          offset.y + (hoverCell.row - half) * zoom,
          brushSize * zoom,
          brushSize * zoom
        );
      }
    }

    ctx.restore();
  }, [
    sim,
    renderVersion,
    zoom,
    offset,
    showGridlines,
    ageHeatmap,
    hoverCell,
    activeStamp,
    stampRotation,
    stampFlipX,
    brushSize,
  ]);

  const screenToCell = (clientX: number, clientY: number): { row: number; col: number } | null => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    const x = clientX - rect.left - offset.x;
    const y = clientY - rect.top - offset.y;
    const col = Math.floor(x / zoom);
    const row = Math.floor(y / zoom);
    if (row < 0 || row >= sim.rows || col < 0 || col >= sim.cols) return null;
    return { row, col };
  };

  const applyBrushAt = (row: number, col: number) => {
    const half = Math.floor(brushSize / 2);
    for (let dr = -half; dr < brushSize - half; dr++) {
      for (let dc = -half; dc < brushSize - half; dc++) {
        const rr = row + dr;
        const cc = col + dc;
        if (rr < 0 || rr >= sim.rows || cc < 0 || cc >= sim.cols) continue;

        switch (brush) {
          case "alive":
            sim.paintCell(rr, cc, 1, ConstraintKind.NONE);
            break;
          case "immortal":
            sim.paintCell(rr, cc, 1, ConstraintKind.IMMORTAL);
            break;
          case "dead":
            sim.paintCell(rr, cc, 0, ConstraintKind.DEAD);
            break;
          case "clock":
            sim.paintCell(rr, cc, 1, ConstraintKind.CLOCK);
            break;
          case "eraser":
            sim.paintCell(rr, cc, 0, ConstraintKind.NONE);
            break;
          case "ww_conductor":
            sim.paintCell(rr, cc, WireworldState.CONDUCTOR, ConstraintKind.NONE);
            break;
          case "ww_head":
            sim.paintCell(rr, cc, WireworldState.ELECTRON_HEAD, ConstraintKind.NONE);
            break;
          case "ww_tail":
            sim.paintCell(rr, cc, WireworldState.ELECTRON_TAIL, ConstraintKind.NONE);
            break;
        }
      }
    }
    sim.resetAnalytics();
    onGridMutated();
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    // Middle mouse, right mouse, or Alt+Left -> pan
    if (e.button === 1 || e.button === 2 || e.altKey) {
      isPanningRef.current = true;
      panStartRef.current = { x: e.clientX, y: e.clientY, ox: offset.x, oy: offset.y };
      return;
    }

    const cell = screenToCell(e.clientX, e.clientY);
    if (!cell) return;

    if (activeStamp) {
      onStampPlaced(cell.row, cell.col);
      return;
    }

    sim.pushUndoCheckpoint();
    isPaintingRef.current = true;
    lastPaintedRef.current = `${cell.row},${cell.col}`;
    applyBrushAt(cell.row, cell.col);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (isPanningRef.current) {
      const dx = e.clientX - panStartRef.current.x;
      const dy = e.clientY - panStartRef.current.y;
      setOffset({ x: panStartRef.current.ox + dx, y: panStartRef.current.oy + dy });
      return;
    }

    const cell = screenToCell(e.clientX, e.clientY);
    setHoverCell(cell);
    onHoverChange(cell);

    if (isPaintingRef.current && cell) {
      const key = `${cell.row},${cell.col}`;
      if (key !== lastPaintedRef.current) {
        lastPaintedRef.current = key;
        applyBrushAt(cell.row, cell.col);
      }
    }
  };

  const handlePointerUp = () => {
    isPaintingRef.current = false;
    isPanningRef.current = false;
    lastPaintedRef.current = null;
  };

  const handleWheel = (e: React.WheelEvent<HTMLCanvasElement>) => {
    e.preventDefault();
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;

    const factor = e.deltaY < 0 ? 1.15 : 0.87;
    const nextZoom = Math.max(2, Math.min(36, zoom * factor));
    const ratio = nextZoom / zoom;
    setOffset({
      x: mx - (mx - offset.x) * ratio,
      y: my - (my - offset.y) * ratio,
    });
    setZoom(nextZoom);
  };

  return (
    <div ref={containerRef} className="canvas-stage" onContextMenu={(e) => e.preventDefault()}>
      <canvas
        ref={canvasRef}
        style={{ width: "100%", height: "100%", display: "block", cursor: activeStamp ? "copy" : "crosshair" }}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerLeave={() => {
          setHoverCell(null);
          onHoverChange(null);
          handlePointerUp();
        }}
        onWheel={handleWheel}
      />

      <div className="canvas-hud">
        <span className="hud-pill">
          GEN <strong>{sim.generation}</strong>
        </span>
        <span className="hud-pill">
          GRID <strong>{sim.rows}×{sim.cols}</strong>
        </span>
        <span className="hud-pill">
          ZOOM <strong>{Math.round(zoom * 10) / 10}px</strong>
        </span>
        {hoverCell && (
          <span className="hud-pill">
            POS <strong>({hoverCell.row}, {hoverCell.col})</strong>
          </span>
        )}
      </div>
    </div>
  );
};
