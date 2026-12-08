import React, { useState } from "react";
import { X, Download, Upload, Copy, Check } from "lucide-react";
import {
  decodeCells,
  decodeGolx,
  decodeRLE,
  DecodedPattern,
  encodeCells,
  encodeGolx,
  encodeRLE,
} from "../engine/codecs";
import { LifeSimulation } from "../engine/simulation";

interface IoModalProps {
  sim: LifeSimulation;
  onClose: () => void;
  onImport: (pattern: DecodedPattern) => void;
}

type FormatKind = "golx" | "rle" | "cells";

export const IoModal: React.FC<IoModalProps> = ({ sim, onClose, onImport }) => {
  const [format, setFormat] = useState<FormatKind>("golx");
  const [mode, setMode] = useState<"export" | "import">("export");
  const [inputText, setInputText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const exportedText =
    format === "rle"
      ? encodeRLE(sim)
      : format === "cells"
        ? encodeCells(sim)
        : encodeGolx(sim);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(exportedText);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const handleDownload = () => {
    const blob = new Blob([exportedText], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `life-lab-gen${sim.generation}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.name.endsWith(".rle")) setFormat("rle");
    else if (file.name.endsWith(".cells")) setFormat("cells");
    else if (file.name.endsWith(".golx") || file.name.endsWith(".json")) setFormat("golx");
    file.text().then((txt) => {
      setInputText(txt);
      setError(null);
    });
  };

  const handleParseImport = () => {
    setError(null);
    try {
      const trimmed = inputText.trim();
      if (!trimmed) throw new Error("Paste pattern text or choose a file first.");
      let decoded: DecodedPattern;
      if (format === "golx" || trimmed.startsWith("{")) {
        decoded = decodeGolx(trimmed);
      } else if (format === "rle" || /x\s*=\s*\d+/i.test(trimmed)) {
        decoded = decodeRLE(trimmed);
      } else {
        decoded = decodeCells(trimmed, sim.rule.notation);
      }
      onImport(decoded);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div style={{ fontWeight: 700, fontSize: 15 }}>Pattern & Snapshot I/O</div>
            <div style={{ fontSize: 11.5, color: "var(--text-secondary)" }}>
              Supports Golly <code>.rle</code>, Plaintext <code>.cells</code>, and Extended{" "}
              <code>.golx</code> (preserves Immortal/Dead/Clock constraints).
            </div>
          </div>
          <button className="btn btn-icon" onClick={onClose} aria-label="Close">
            <X size={15} />
          </button>
        </div>

        <div className="modal-body">
          <div className="row-flex" style={{ justifyContent: "space-between" }}>
            <div className="row-flex">
              <button
                className={`btn ${mode === "export" ? "btn-active" : ""}`}
                onClick={() => setMode("export")}
              >
                <Download size={14} /> Export
              </button>
              <button
                className={`btn ${mode === "import" ? "btn-active" : ""}`}
                onClick={() => setMode("import")}
              >
                <Upload size={14} /> Import
              </button>
            </div>

            <div className="row-flex">
              {(["golx", "rle", "cells"] as FormatKind[]).map((f) => (
                <button
                  key={f}
                  className={`btn ${format === f ? "btn-active" : ""}`}
                  onClick={() => setFormat(f)}
                >
                  .{f}
                </button>
              ))}
            </div>
          </div>

          {mode === "export" ? (
            <>
              <textarea className="code-area" readOnly value={exportedText} />
              <div className="row-flex" style={{ justifyContent: "flex-end" }}>
                <button className="btn" onClick={handleCopy}>
                  {copied ? <Check size={14} /> : <Copy size={14} />}
                  {copied ? "Copied" : "Copy"}
                </button>
                <button className="btn btn-primary" onClick={handleDownload}>
                  <Download size={14} /> Download .{format}
                </button>
              </div>
            </>
          ) : (
            <>
              <div className="row-flex">
                <input type="file" accept=".rle,.cells,.golx,.json,.txt" onChange={handleFileUpload} />
              </div>
              <textarea
                className="code-area"
                placeholder="Paste .rle, .cells, or .golx content here..."
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
              />
              {error && (
                <div style={{ color: "#fda4af", fontSize: 12, fontFamily: "var(--font-mono)" }}>
                  {error}
                </div>
              )}
              <div className="row-flex" style={{ justifyContent: "flex-end" }}>
                <button className="btn btn-primary" onClick={handleParseImport}>
                  <Upload size={14} /> Load onto Grid
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
