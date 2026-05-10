"use client";

import { useState, useEffect, useRef } from "react";

const API = process.env.NEXT_PUBLIC_API_URL!;

type ProjectStatus = {
  status: "processing" | "complete" | "error";
  total: number;
  completed: number;
  total_chunks: number;
  failed_sources: { source: string; error: string }[];
};

export default function StatusPage() {
  const [projectId, setProjectId] = useState("");
  const [inputId, setInputId] = useState("");
  const [status, setStatus] = useState<ProjectStatus | null>(null);
  const [error, setError] = useState("");
  const [polling, setPolling] = useState(false);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    setPolling(false);
  };

  const fetchStatus = async (id: string) => {
    try {
      const res = await fetch(
        `${API}/project/${encodeURIComponent(id)}/status`,
      );
      if (res.status === 404) {
        setError("Project not found");
        stopPolling();
        return;
      }
      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const data: ProjectStatus = await res.json();
      setStatus(data);
      setError("");

      if (data.status === "complete" || data.status === "error") {
        stopPolling();
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
      stopPolling();
    }
  };

  const handleCheck = (e: React.FormEvent) => {
    e.preventDefault();
    const id = inputId.trim();
    if (!id) return;

    stopPolling();
    setProjectId(id);
    setStatus(null);
    setError("");

    fetchStatus(id);
    setPolling(true);
    intervalRef.current = setInterval(() => fetchStatus(id), 3000);
  };
  useEffect(() => () => stopPolling(), []);

  const pct =
    status && status.total > 0
      ? Math.round((status.completed / status.total) * 100)
      : 0;

  const statusColor = {
    processing: "text-yellow-400",
    complete: "text-green-400",
    error: "text-red-400",
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-zinc-50">Ingestion Status</h1>
        <p className="text-zinc-400 text-sm mt-1">
          Live-polls{" "}
          <code className="text-violet-400 text-xs">
            /project/&#123;id&#125;/status
          </code>{" "}
          every 3 s until complete.
        </p>
      </div>

      <form onSubmit={handleCheck} className="flex gap-3">
        <input
          value={inputId}
          onChange={(e) => setInputId(e.target.value)}
          placeholder="proj_abc123"
          className="flex-1 bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-600 hover:border-zinc-700 transition-colors"
        />
        <button
          type="submit"
          className="bg-violet-600 hover:bg-violet-500 text-white font-medium px-5 py-2 rounded-lg transition-colors text-sm shrink-0"
        >
          {polling ? "Polling…" : "Check"}
        </button>
        {polling && (
          <button
            type="button"
            onClick={stopPolling}
            className="border border-zinc-700 hover:border-zinc-500 text-zinc-400 hover:text-zinc-100 font-medium px-4 py-2 rounded-lg transition-colors text-sm shrink-0"
          >
            Stop
          </button>
        )}
      </form>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {status && (
        <div className="space-y-4">
<div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wider font-medium mb-1">
                  Project
                </p>
                <p className="text-zinc-100 font-mono text-sm">{projectId}</p>
              </div>
              <span
                className={`text-sm font-semibold ${statusColor[status.status] ?? "text-zinc-400"}`}
              >
                {status.status === "processing" && (
                  <span className="inline-block animate-spin mr-1">⟳</span>
                )}
                {status.status.toUpperCase()}
              </span>
            </div>
<div className="space-y-1">
              <div className="flex justify-between text-xs text-zinc-500">
                <span>
                  {status.completed} / {status.total} sources
                </span>
                <span>{pct}%</span>
              </div>
              <div className="h-2 bg-zinc-800 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    status.status === "complete"
                      ? "bg-green-500"
                      : "bg-violet-500"
                  }`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
<div className="grid grid-cols-3 gap-3">
              <Stat label="Sources" value={status.total} />
              <Stat label="Completed" value={status.completed} />
              <Stat label="Chunks Indexed" value={status.total_chunks} accent />
            </div>
          </div>
{status.failed_sources.length > 0 && (
            <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-5 space-y-3">
              <p className="text-sm font-medium text-red-400">
                {status.failed_sources.length} Failed Source
                {status.failed_sources.length !== 1 ? "s" : ""}
              </p>
              <div className="space-y-2">
                {status.failed_sources.map((f, i) => (
                  <div key={i} className="text-xs space-y-0.5">
                    <p className="text-zinc-300 font-mono">{f.source}</p>
                    <p className="text-red-400">{f.error}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {status.status === "complete" && (
            <div className="text-center py-4">
              <p className="text-green-400 font-medium text-sm">
                ✓ Ingestion complete —{" "}
                <a href="/onyx/query" className="text-violet-400 hover:underline">
                  start querying →
                </a>
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function Stat({
  label,
  value,
  accent,
}: {
  label: string;
  value: number;
  accent?: boolean;
}) {
  return (
    <div className="bg-zinc-950 rounded-lg p-3 text-center">
      <p
        className={`text-xl font-bold ${accent ? "text-violet-400" : "text-zinc-100"}`}
      >
        {value.toLocaleString()}
      </p>
      <p className="text-xs text-zinc-500 mt-0.5">{label}</p>
    </div>
  );
}
