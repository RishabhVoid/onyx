"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from "recharts";

const API = process.env.NEXT_PUBLIC_API_URL!;

const SYSTEM_PROMPT =
  "You are a helpful assistant. Answer based on the documents provided in this project. " +
  "Write formulas using LaTeX math delimiters. Use inline math like $E = F/q$ and block math like $$F = k \\frac{|q_1 q_2|}{r^2}$$. " +
  "Do not write formulas as plain text in square brackets like [ F = ... ] or variables in parentheses like ( F ). " +
  "When the user asks to plot, chart, or graph data, respond with a JSON code block tagged `chart` containing: " +
  'type ("bar"|"line"), title (string), and data (array of objects with string keys). Example:\n' +
  '```chart\n{"type":"bar","title":"Sales","data":[{"name":"Jan","value":120}]}\n```\n' +
  "Format tables and lists using Markdown. " +
  "If the documents don't directly address the question, do NOT say you have no information. " +
  "Instead, briefly note what topics the documents DO cover and suggest a question the user could ask that you can answer.";

interface Message {
  role: "user" | "assistant";
  content: string;
  id: number;
  streaming?: boolean;
}

interface ChartData {
  type: "bar" | "line";
  title: string;
  data: Record<string, string | number>[];
}

interface ChatProps {
  projectId: string;
}

function parseChart(content: string): ChartData | null {
  const match = content.match(/```chart\s*([\s\S]+?)```/);
  if (!match) return null;

  try {
    const parsed = JSON.parse(match[1].trim());
    if (parsed.data && parsed.type) return parsed as ChartData;
  } catch {}

  return null;
}

function normalizeMathSegment(content: string) {
  return content
    .replace(
      /\\\[((?:.|\n)+?)\\\]/g,
      (_, expr) => `\n$$\n${String(expr).trim()}\n$$\n`,
    )
    .replace(
      /^\s*\[\s*([^[\]\n][\s\S]*?)\s*\]\s*$/gm,
      (_, expr) => `\n$$\n${String(expr).trim()}\n$$\n`,
    )
    .replace(/\\\((.+?)\\\)/g, (_, expr) => `$${String(expr).trim()}$`)
    .replace(
      /\(\s*(\\?[A-Za-z][A-Za-z0-9_{}^\\]*)\s*\)/g,
      (_, expr) => `$${String(expr).trim()}$`,
    );
}

function normalizeMath(content: string) {
  return content
    .split(/(```[\s\S]*?```)/g)
    .map((part) => (part.startsWith("```") ? part : normalizeMathSegment(part)))
    .join("");
}

function ChartBlock({ chart }: { chart: ChartData }) {
  const keys = Object.keys(chart.data[0] || {}).filter((k) => k !== "name");
  const COLORS = ["#d4d4d8", "#a1a1aa", "#71717a", "#52525b"];

  return (
    <div
      style={{
        marginTop: 14,
        padding: "16px 12px 8px",
        background: "var(--bg-base)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius)",
        animation: "fadeIn 0.4s ease-out",
      }}
    >
      {chart.title && (
        <div
          style={{
            fontSize: 13,
            fontWeight: 600,
            color: "var(--text-secondary)",
            marginBottom: 12,
            paddingLeft: 4,
            textAlign: "center",
          }}
        >
          {chart.title}
        </div>
      )}
      <ResponsiveContainer width="100%" height={220}>
        {chart.type === "line" ? (
          <LineChart data={chart.data}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis
              dataKey="name"
              tick={{ fill: "var(--text-muted)", fontSize: 11 }}
            />
            <YAxis tick={{ fill: "var(--text-muted)", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: 8,
                fontSize: 12,
              }}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            {keys.map((k, i) => (
              <Line
                key={k}
                type="monotone"
                dataKey={k}
                stroke={COLORS[i % COLORS.length]}
                dot={false}
                strokeWidth={2}
              />
            ))}
          </LineChart>
        ) : (
          <BarChart data={chart.data}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis
              dataKey="name"
              tick={{ fill: "var(--text-muted)", fontSize: 11 }}
            />
            <YAxis tick={{ fill: "var(--text-muted)", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: 8,
                fontSize: 12,
              }}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            {keys.map((k, i) => (
              <Bar
                key={k}
                dataKey={k}
                fill={COLORS[i % COLORS.length]}
                radius={[6, 6, 0, 0]}
              />
            ))}
          </BarChart>
        )}
      </ResponsiveContainer>
    </div>
  );
}

function MdContent({ content }: { content: string }) {
  const chart = parseChart(content);
  const textContent = normalizeMath(
    content.replace(/```chart[\s\S]*?```/g, "").trim(),
  );

  return (
    <div className="md-body">
      {textContent && (
        <ReactMarkdown
          remarkPlugins={[remarkGfm, remarkMath]}
          rehypePlugins={[rehypeKatex]}
          components={{
            code({ children, className }) {
              const isBlock = className?.startsWith("language-");

              if (isBlock) {
                return (
                  <pre
                    style={{
                      background: "var(--bg-base)",
                      border: "1px solid var(--border)",
                      borderRadius: 10,
                      padding: "12px 14px",
                      overflowX: "auto",
                      fontSize: 12,
                      lineHeight: 1.6,
                      marginTop: 10,
                      marginBottom: 10,
                    }}
                  >
                    <code
                      style={{
                        color: "var(--text-primary)",
                        fontFamily: "monospace",
                      }}
                    >
                      {children}
                    </code>
                  </pre>
                );
              }

              return (
                <code
                  style={{
                    background: "var(--bg-hover)",
                    border: "1px solid var(--border)",
                    borderRadius: 6,
                    padding: "1px 5px",
                    fontFamily: "monospace",
                    fontSize: "0.9em",
                  }}
                >
                  {children}
                </code>
              );
            },
            table({ children }) {
              return (
                <div
                  style={{
                    overflowX: "auto",
                    marginTop: 10,
                    marginBottom: 10,
                  }}
                >
                  <table
                    style={{
                      borderCollapse: "collapse",
                      width: "100%",
                      fontSize: 13,
                    }}
                  >
                    {children}
                  </table>
                </div>
              );
            },
            th({ children }) {
              return (
                <th
                  style={{
                    border: "1px solid var(--border)",
                    padding: "8px 12px",
                    background: "var(--bg-hover)",
                    textAlign: "left",
                    fontWeight: 600,
                    fontSize: 12,
                    color: "var(--text-secondary)",
                  }}
                >
                  {children}
                </th>
              );
            },
            td({ children }) {
              return (
                <td
                  style={{
                    border: "1px solid var(--border)",
                    padding: "8px 12px",
                    fontSize: 13,
                  }}
                >
                  {children}
                </td>
              );
            },
          }}
        >
          {textContent}
        </ReactMarkdown>
      )}
      {chart && <ChartBlock chart={chart} />}
    </div>
  );
}

function TypingDots() {
  return (
    <span
      style={{
        display: "inline-flex",
        gap: 5,
        alignItems: "center",
        justifyContent: "center",
        padding: "6px 0",
        width: "100%",
      }}
    >
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          style={{
            width: 7,
            height: 7,
            borderRadius: "50%",
            background: "var(--text-muted)",
            display: "inline-block",
            animation: `bounce 1.2s ease-in-out ${i * 0.22}s infinite`,
          }}
        />
      ))}
    </span>
  );
}

function StreamCursor() {
  return (
    <span
      style={{
        display: "inline-block",
        width: 2,
        height: "1em",
        background: "var(--text-secondary)",
        marginLeft: 2,
        verticalAlign: "text-bottom",
        animation: "blink 0.8s step-end infinite",
      }}
    />
  );
}

function MessageBubble({ msg, isNew }: { msg: Message; isNew: boolean }) {
  const isUser = msg.role === "user";

  return (
    <div
      style={{
        display: "flex",
        justifyContent: isUser ? "flex-end" : "flex-start",
        alignItems: "flex-start",
        gap: 12,
        animation: isNew
          ? "msgIn 0.28s cubic-bezier(0.16,1,0.3,1) forwards"
          : "none",
        opacity: isNew ? 0 : 1,
        width: "100%",
      }}
    >
      {!isUser && (
        <div
          style={{
            width: 34,
            height: 34,
            borderRadius: "50%",
            flexShrink: 0,
            marginTop: 2,
            background: "var(--accent-dim)",
            border: "1px solid var(--border-light)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 13,
            fontWeight: 700,
            color: "var(--text-secondary)",
          }}
        >
          AI
        </div>
      )}

      <div
        style={{
          width: isUser ? "auto" : "100%",
          maxWidth: isUser ? "72%" : "100%",
          padding: isUser ? "12px 16px" : "14px 16px",
          borderRadius: isUser ? "20px 20px 8px 20px" : "8px 20px 20px 20px",
          background: isUser ? "var(--bg-active)" : "var(--bg-card)",
          border: `1px solid ${isUser ? "var(--border-light)" : "var(--border)"}`,
          fontSize: 14,
          lineHeight: 1.7,
          color: "var(--text-primary)",
          wordBreak: "break-word",
          boxShadow: "0 8px 24px rgba(0,0,0,0.16)",
          overflowX: "auto",
        }}
      >
        {isUser ? (
          <span style={{ whiteSpace: "pre-wrap" }}>{msg.content}</span>
        ) : msg.streaming && !msg.content ? (
          <TypingDots />
        ) : (
          <>
            <MdContent content={msg.content} />
            {msg.streaming && <StreamCursor />}
          </>
        )}
      </div>

      {isUser && (
        <div
          style={{
            width: 34,
            height: 34,
            borderRadius: "50%",
            flexShrink: 0,
            marginTop: 2,
            background: "var(--bg-card)",
            border: "1px solid var(--border-light)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 13,
            fontWeight: 700,
            color: "var(--text-secondary)",
          }}
        >
          U
        </div>
      )}
    </div>
  );
}

const SUGGESTIONS = [
  "Give me an overview of everything here",
  "What can you help me with in this project?",
  "Summarize the most important information",
  "What are the key topics covered?",
];

export default function Chat({ projectId }: ChatProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [newIds, setNewIds] = useState<Set<number>>(new Set());
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [chatLoading, setChatLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const msgIdRef = useRef(0);
  const lastUserMsg = useRef("");

  useEffect(() => {
    if (!projectId) {
      setMessages([]);
      setInput("");
      return;
    }
    setChatLoading(true);
    setMessages([]);
    setInput("");
    fetch(`${API}/project/${projectId}/chat`)
      .then((r) => (r.ok ? r.json() : { messages: [] }))
      .then((data) => {
        const history: Message[] = (data.messages || []).map(
          (m: { role: string; content: string }) => ({
            role: m.role as "user" | "assistant",
            content: m.content,
            id: ++msgIdRef.current,
          }),
        );
        setMessages(history);
      })
      .catch(() => {})
      .finally(() => setChatLoading(false));
  }, [projectId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const addMessage = (msg: Omit<Message, "id">) => {
    const id = ++msgIdRef.current;
    setMessages((prev) => [...prev, { ...msg, id }]);
    setNewIds((s) => new Set([...s, id]));

    setTimeout(() => {
      setNewIds((s) => {
        const n = new Set(s);
        n.delete(id);
        return n;
      });
    }, 500);

    return id;
  };

  const send = async (override?: string) => {
    const q = (override ?? input).trim();
    if (!q || loading || !projectId) return;

    lastUserMsg.current = q;
    addMessage({ role: "user", content: q });
    setInput("");
    setLoading(true);

    if (textareaRef.current) {
      textareaRef.current.style.height = "24px";
    }

    const streamId = ++msgIdRef.current;
    setMessages((prev) => [
      ...prev,
      { role: "assistant", content: "", id: streamId, streaming: true },
    ]);
    setNewIds((s) => new Set([...s, streamId]));

    try {
      const res = await fetch(`${API}/answer/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          query: q,
          top_k: 5,
          system_prompt: SYSTEM_PROMPT,
          history: messages.slice(-30).map((m) => ({
            role: m.role,
            content: m.content,
          })),
        }),
      });

      if (!res.ok || !res.body) {
        throw new Error("Stream failed");
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let accumulated = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const text = decoder.decode(value, { stream: true });
        const lines = text.split("\n");

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;

          try {
            const payload = JSON.parse(line.slice(6));

            if (payload.error) {
              accumulated = `Warning: ${payload.error}`;
            } else if (payload.token) {
              accumulated += payload.token;
            }

            setMessages((prev) =>
              prev.map((m) =>
                m.id === streamId
                  ? { ...m, content: accumulated, streaming: !payload.done }
                  : m,
              ),
            );
          } catch {}
        }
      }
    } catch (e: unknown) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === streamId
            ? {
                ...m,
                content: `Warning: ${e instanceof Error ? e.message : "Something went wrong"}`,
                streaming: false,
              }
            : m,
        ),
      );
    } finally {
      let finalContent = "";
      setMessages((prev) => {
        const updated = prev.map((m) => {
          if (m.id === streamId) {
            finalContent = m.content;
            return { ...m, streaming: false };
          }
          return m;
        });
        return updated;
      });
      setLoading(false);
      if (projectId && lastUserMsg.current) {
        const userQuery = lastUserMsg.current;
        lastUserMsg.current = ""; // Clear it immediately for the next message

        fetch(`${API}/project/${projectId}/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify([
            { role: "user", content: userQuery },
            { role: "assistant", content: finalContent },
          ]),
        }).catch(() => {});
      }
    }
  };

  const clearChat = async () => {
    if (!projectId) return;
    await fetch(`${API}/project/${projectId}/chat`, { method: "DELETE" });
    setMessages([]);
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    e.target.style.height = "auto";
    e.target.style.height = Math.min(e.target.scrollHeight, 140) + "px";
  };

  if (!projectId) {
    return (
      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          color: "var(--text-muted)",
          gap: 16,
          textAlign: "center",
        }}
      >
        <div
          style={{
            width: 64,
            height: 64,
            borderRadius: "50%",
            background: "var(--bg-card)",
            border: "1px solid var(--border)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 16,
            fontWeight: 700,
            animation: "pulse 2.5s ease-in-out infinite",
            color: "var(--text-secondary)",
          }}
        >
          AI
        </div>
        <span style={{ fontSize: 15 }}>Select a project to start chatting</span>
      </div>
    );
  }

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          flex: 1,
          overflowY: "auto",
          padding: "28px 20px",
        }}
      >
        <div
          style={{
            width: "100%",
            maxWidth: 980,
            margin: "0 auto",
            display: "flex",
            flexDirection: "column",
            gap: 18,
            minHeight: "100%",
          }}
        >
{chatLoading && (
            <div
              style={{
                textAlign: "center",
                color: "var(--text-muted)",
                fontSize: 13,
                padding: "20px 0",
              }}
            >
              Loading conversation history...
            </div>
          )}

          {messages.length === 0 && !loading && !chatLoading && (
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                flex: 1,
                gap: 20,
                animation: "fadeIn 0.5s ease-out",
                textAlign: "center",
                minHeight: "100%",
              }}
            >
              <div
                style={{
                  width: 64,
                  height: 64,
                  borderRadius: "50%",
                  background: "var(--bg-card)",
                  border: "1px solid var(--border)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 16,
                  fontWeight: 700,
                  animation: "pulse 2.5s ease-in-out infinite",
                  color: "var(--text-secondary)",
                }}
              >
                AI
              </div>

              <div
                style={{
                  color: "var(--text-muted)",
                  fontSize: 14,
                  maxWidth: 420,
                  lineHeight: 1.7,
                }}
              >
                Ask anything about your documents
              </div>

              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 10,
                  justifyContent: "center",
                  alignItems: "center",
                  maxWidth: 720,
                }}
              >
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    style={{
                      padding: "10px 16px",
                      borderRadius: 999,
                      border: "1px solid var(--border)",
                      background: "var(--bg-card)",
                      color: "var(--text-secondary)",
                      fontSize: 13,
                      cursor: "pointer",
                      transition: "all 0.2s ease",
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = "var(--border-light)";
                      e.currentTarget.style.color = "var(--text-primary)";
                      e.currentTarget.style.background = "var(--bg-hover)";
                      e.currentTarget.style.transform = "translateY(-1px)";
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = "var(--border)";
                      e.currentTarget.style.color = "var(--text-secondary)";
                      e.currentTarget.style.background = "var(--bg-card)";
                      e.currentTarget.style.transform = "translateY(0)";
                    }}
                    disabled={loading}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.length > 0 && !chatLoading && (
            <div
              style={{
                display: "flex",
                justifyContent: "flex-end",
                marginBottom: 4,
              }}
            >
              <button
                onClick={clearChat}
                disabled={loading}
                style={{
                  padding: "5px 12px",
                  fontSize: 12,
                  borderRadius: 20,
                  border: "1px solid var(--border)",
                  background: "transparent",
                  color: "var(--text-muted)",
                  cursor: "pointer",
                  transition: "all 0.2s",
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.color = "var(--text-primary)";
                  e.currentTarget.style.borderColor = "var(--border-light)";
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.color = "var(--text-muted)";
                  e.currentTarget.style.borderColor = "var(--border)";
                }}
              >
                Clear Chat
              </button>
            </div>
          )}

          {messages.map((msg) => (
            <MessageBubble key={msg.id} msg={msg} isNew={newIds.has(msg.id)} />
          ))}

          <div ref={bottomRef} />
        </div>
      </div>

      <div
        style={{
          padding: "18px 20px 22px",
          borderTop: "1px solid var(--border)",
          background:
            "linear-gradient(to top, var(--bg-panel), color-mix(in srgb, var(--bg-panel) 80%, transparent))",
        }}
      >
        <div
          style={{
            width: "100%",
            maxWidth: 980,
            margin: "0 auto",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "center",
            }}
          >
            <div
              style={{
                width: "100%",
                maxWidth: 820,
                display: "flex",
                gap: 12,
                alignItems: "flex-end",
                padding: "12px 14px 12px 16px",
                border: "1px solid var(--border-light)",
                borderRadius: 22,
                background: "var(--bg-card)",
                boxShadow: "0 14px 40px rgba(0,0,0,0.18)",
                transition:
                  "border-color 0.2s, box-shadow 0.2s, transform 0.2s",
              }}
              onFocusCapture={(e) => {
                e.currentTarget.style.borderColor = "var(--border-light)";
                e.currentTarget.style.boxShadow =
                  "0 0 0 4px var(--accent-dim), 0 14px 40px rgba(0,0,0,0.18)";
                e.currentTarget.style.transform = "translateY(-1px)";
              }}
              onBlurCapture={(e) => {
                e.currentTarget.style.borderColor = "var(--border-light)";
                e.currentTarget.style.boxShadow =
                  "0 14px 40px rgba(0,0,0,0.18)";
                e.currentTarget.style.transform = "translateY(0)";
              }}
            >
              <textarea
                ref={textareaRef}
                value={input}
                onChange={handleInput}
                onKeyDown={handleKey}
                placeholder={
                  loading
                    ? "Generating response..."
                    : "Ask something about your documents..."
                }
                rows={1}
                disabled={loading}
                style={{
                  flex: 1,
                  background: "transparent",
                  border: "none",
                  outline: "none",
                  resize: "none",
                  color: "var(--text-primary)",
                  fontSize: 15,
                  lineHeight: 1.6,
                  fontFamily: "inherit",
                  padding: "2px 0",
                  maxHeight: 140,
                  width: "100%",
                  boxShadow: "none",
                  textAlign: "left",
                }}
              />

              <button
                onClick={() => send()}
                disabled={loading || !input.trim()}
                style={{
                  width: 42,
                  height: 42,
                  borderRadius: "50%",
                  border: "1px solid transparent",
                  background:
                    loading || !input.trim()
                      ? "var(--bg-hover)"
                      : "var(--text-primary)",
                  color:
                    loading || !input.trim()
                      ? "var(--text-muted)"
                      : "var(--bg-base)",
                  cursor: loading || !input.trim() ? "not-allowed" : "pointer",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 16,
                  fontWeight: 700,
                  flexShrink: 0,
                  transition: "all 0.2s cubic-bezier(0.4,0,0.2,1)",
                  transform:
                    loading || !input.trim() ? "scale(0.96)" : "scale(1)",
                  boxShadow:
                    loading || !input.trim()
                      ? "none"
                      : "0 8px 20px rgba(0,0,0,0.18)",
                }}
              >
                {loading ? (
                  <span
                    style={{
                      animation: "spin 0.7s linear infinite",
                      display: "inline-block",
                    }}
                  >
                    O
                  </span>
                ) : (
                  "↑"
                )}
              </button>
            </div>
          </div>
        </div>
      </div>

      <style>{`
        @keyframes msgIn {
          from { opacity: 0; transform: translateY(12px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes bounce {
          0%, 80%, 100% { transform: scale(0.75); opacity: 0.6; }
          40% { transform: scale(1.1); opacity: 1; }
        }
        @keyframes pulse {
          0%, 100% { box-shadow: 0 0 0 0 rgba(255,255,255,0.05); }
          50% { box-shadow: 0 0 0 10px rgba(255,255,255,0); }
        }
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
        @keyframes blink {
          0%, 100% { opacity: 1; }
          50% { opacity: 0; }
        }

        .md-body p { margin: 0 0 8px 0; }
        .md-body p:last-child { margin-bottom: 0; }
        .md-body ul, .md-body ol { padding-left: 22px; margin: 6px 0; }
        .md-body li { margin: 3px 0; }
        .md-body h1, .md-body h2, .md-body h3 {
          font-weight: 600;
          margin: 14px 0 6px 0;
          line-height: 1.3;
        }
        .md-body h1 { font-size: 18px; }
        .md-body h2 { font-size: 16px; }
        .md-body h3 { font-size: 15px; color: var(--text-secondary); }
        .md-body blockquote {
          border-left: 3px solid var(--border-light);
          padding-left: 12px;
          color: var(--text-secondary);
          margin: 8px 0;
        }
        .md-body hr { border-top: 1px solid var(--border); margin: 12px 0; }
        .md-body strong { color: var(--text-primary); font-weight: 600; }
        .md-body a {
          color: var(--accent-light);
          text-decoration: underline;
          text-underline-offset: 2px;
        }
        .md-body .katex-display {
          overflow-x: auto;
          overflow-y: hidden;
          padding: 6px 2px;
          margin: 10px 0;
        }
        .md-body .katex {
          font-size: 1.02em;
        }
      `}</style>
    </div>
  );
}
