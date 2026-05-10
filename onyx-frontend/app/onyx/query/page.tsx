"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL!;

type Result = {
    id: string;
    content: string;
    score: number;
    source: string;
    type: string;
    metadata: Record<string, unknown>;
};

export default function QueryPage() {
    const [projectId, setProjectId] = useState("");
    const [query, setQuery] = useState("");
    const [topK, setTopK] = useState(5);
    const [loading, setLoading] = useState(false);
    const [results, setResults] = useState<Result[]>([]);
    const [error, setError] = useState("");
    const [rawResponse, setRawResponse] = useState<Record<
        string,
        unknown
    > | null>(null);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setResults([]);
        setRawResponse(null);
        setLoading(true);

        try {
            const res = await fetch(`${API}/query`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    project_id: projectId.trim(),
                    query: query.trim(),
                    top_k: topK,
                }),
            });

            if (!res.ok) {
                const body = await res.json().catch(() => ({}));
                throw new Error(body.detail || `Server error: ${res.status}`);
            }

            const data = await res.json();
            setRawResponse(data);
            setResults(data.results ?? []);
        } catch (e: unknown) {
            setError(e instanceof Error ? e.message : String(e));
        } finally {
            setLoading(false);
        }
    };

    const typeColor: Record<string, string> = {
        pdf: "bg-blue-500/15 text-blue-300",
        docx: "bg-cyan-500/15 text-cyan-300",
        web_link: "bg-green-500/15 text-green-300",
        github_code: "bg-orange-500/15 text-orange-300",
        github_doc: "bg-yellow-500/15 text-yellow-300",
        github_notebook: "bg-pink-500/15 text-pink-300",
    };

    return (
        <div className="space-y-8">
            <div>
                <h1 className="text-2xl font-bold text-zinc-50">Query</h1>
                <p className="text-zinc-400 text-sm mt-1">
                    Run hybrid retrieval against any ingested project namespace.
                </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
                <div className="grid grid-cols-3 gap-4">
                    <div className="space-y-1.5 col-span-2">
                        <label className="text-xs font-medium text-zinc-400 uppercase tracking-wider">
                            Project ID
                        </label>
                        <input
                            required
                            value={projectId}
                            onChange={(e) => setProjectId(e.target.value)}
                            placeholder="proj_abc123"
                            className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-600 hover:border-zinc-700 transition-colors"
                        />
                    </div>
                    <div className="space-y-1.5">
                        <label className="text-xs font-medium text-zinc-400 uppercase tracking-wider">
                            Top-K
                        </label>
                        <input
                            type="number"
                            min={1}
                            max={20}
                            value={topK}
                            onChange={(e) => setTopK(Number(e.target.value))}
                            className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-2 text-sm text-zinc-100 hover:border-zinc-700 transition-colors"
                        />
                    </div>
                </div>

                <div className="space-y-1.5">
                    <label className="text-xs font-medium text-zinc-400 uppercase tracking-wider">
                        Query
                    </label>
                    <textarea
                        required
                        rows={3}
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder="How does the authentication flow work?"
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-600 hover:border-zinc-700 transition-colors resize-none"
                    />
                </div>

                <button
                    type="submit"
                    disabled={loading}
                    className="w-full bg-violet-600 hover:bg-violet-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium py-2.5 rounded-lg transition-colors text-sm"
                >
                    {loading ? "Searching…" : "Search"}
                </button>
            </form>

            {error && (
                <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-sm text-red-400">
                    {error}
                </div>
            )}

            {results.length > 0 && (
                <div className="space-y-3">
                    <p className="text-xs text-zinc-500 uppercase tracking-wider font-medium">
                        {results.length} result{results.length !== 1 ? "s" : ""}
                    </p>
                    {results.map((r, i) => (
                        <div
                            key={r.id || i}
                            className="bg-zinc-900 border border-zinc-800 rounded-xl p-4 space-y-3 hover:border-zinc-700 transition-colors"
                        >
                            <div className="flex items-start justify-between gap-4">
                                <div className="flex items-center gap-2 flex-wrap">
                                    <span className="text-xs font-mono text-zinc-500">
                                        #{i + 1}
                                    </span>
                                    <span
                                        className={`text-xs px-2 py-0.5 rounded-full font-medium ${typeColor[r.type] ?? "bg-zinc-700 text-zinc-300"
                                            }`}
                                    >
                                        {r.type || "unknown"}
                                    </span>
                                    <span className="text-xs text-zinc-500 font-mono truncate max-w-xs">
                                        {r.source || "—"}
                                    </span>
                                </div>
                                <span className="text-xs font-mono text-violet-400 shrink-0">
                                    {(r.score * 100).toFixed(1)}%
                                </span>
                            </div>

                            <p className="text-sm text-zinc-300 leading-relaxed line-clamp-6 whitespace-pre-wrap">
                                {r.content}
                            </p>

                            <details className="group">
                                <summary className="text-xs text-zinc-600 cursor-pointer hover:text-zinc-400 transition-colors list-none">
                                    ▸ metadata
                                </summary>
                                <pre className="mt-2 text-xs font-mono text-zinc-500 bg-zinc-950 rounded p-3 overflow-x-auto">
                                    {JSON.stringify(r.metadata, null, 2)}
                                </pre>
                            </details>
                        </div>
                    ))}
                </div>
            )}
{rawResponse && results.length === 0 && (
                <div className="space-y-2">
                    <p className="text-xs text-zinc-500 uppercase tracking-wider font-medium">
                        Raw Response
                    </p>
                    <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
                        <pre className="text-xs text-zinc-300 font-mono whitespace-pre-wrap">
                            {JSON.stringify(rawResponse, null, 2)}
                        </pre>
                    </div>
                </div>
            )}
        </div>
    );
}
