import { BenchmarkReport, PatternPreset, SweepReport } from "../engine/types";

const API_BASE = "";

export async function checkBackendHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/api/health`, { signal: AbortSignal.timeout(2000) });
    return res.ok;
  } catch {
    return false;
  }
}

export async function fetchBackendPatterns(): Promise<PatternPreset[] | null> {
  try {
    const res = await fetch(`${API_BASE}/api/patterns`, { signal: AbortSignal.timeout(2500) });
    if (!res.ok) return null;
    const data = await res.json();
    return data.patterns ?? null;
  } catch {
    return null;
  }
}

export async function runBackendBenchmark(params: {
  rows: number;
  cols: number;
  generations: number;
  density: number;
  include_naive: boolean;
}): Promise<BenchmarkReport> {
  const res = await fetch(`${API_BASE}/api/benchmark`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Benchmark request failed.");
  }
  return res.json();
}

export async function runBackendSweep(params: {
  rows: number;
  cols: number;
  rule: string;
  topology: string;
  generations: number;
  trials: number;
}): Promise<SweepReport> {
  const res = await fetch(`${API_BASE}/api/sweep`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Sweep request failed.");
  }
  return res.json();
}
