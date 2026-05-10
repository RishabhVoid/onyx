"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import DropZone from "@/components/DropZone";
import Chat from "@/components/Chat";
import { ToastContainer, ConfirmDialog, useToast } from "@/components/Toast";
import { useRouter } from "next/navigation";

const API = process.env.NEXT_PUBLIC_API_URL!;

interface FileDoc {
  file_id: string;
  filename: string;
  source_type: string;
  source_path: string;
  ingested_at: string;
  chunk_ids: string[];
}

interface Project {
  project_id: string;
  user_id: string;
  file_count: number;
  tokens_used: number;
  cost_usd: number;
  created_at: string;
}

interface Job {
  job_id: string;
  project_id: string;
  filename: string;
  status: "queued" | "processing" | "complete" | "error";
  chunks: number;
  error?: string;
  started_at: number;
  finished_at?: number;
}

const STATUS_COLOR: Record<Job["status"], string> = {
  queued: "var(--yellow)",
  processing: "var(--accent-light)",
  complete: "var(--green)",
  error: "var(--red)",
};
const STATUS_ICON: Record<Job["status"], string> = {
  queued: "⏳",
  processing: "⚡",
  complete: "✓",
  error: "✕",
};

export default function App() {
  const { toasts, add: addToast, dismiss: dismissToast } = useToast();
  const [projects, setProjects] = useState<Project[]>([]);
  const [files, setFiles] = useState<Record<string, FileDoc[]>>({});
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [activeProject, setActive] = useState("");
  const [newProjectId, setNewProjId] = useState("");
  const [userId] = useState("default_user");
  const [urlInput, setUrlInput] = useState("");
  const [urlLoading, setUrlLoading] = useState(false);
  const [urlMsg, setUrlMsg] = useState<{ text: string; ok: boolean } | null>(
    null,
  );
  const [isModalOpen, setModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState<"project" | "document">("project");
  const [confirmState, setConfirmState] = useState<{
    open: boolean;
    title: string;
    message: string;
    danger?: boolean;
    onConfirm: () => void;
  }>({ open: false, title: "", message: "", onConfirm: () => {} });

  const showConfirm = (
    title: string,
    message: string,
    onConfirm: () => void,
    danger = true,
  ) => {
    setConfirmState({ open: true, title, message, onConfirm, danger });
  };
  const closeConfirm = () => setConfirmState((s) => ({ ...s, open: false }));

  const [activeJobs, setActiveJobs] = useState<Job[]>([]);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  useEffect(() => {
    const hasActive = activeJobs.some(
      (j) => j.status === "queued" || j.status === "processing",
    );
    const handler = (e: BeforeUnloadEvent) => {
      if (hasActive) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [activeJobs]);

  const fetchProjects = useCallback(async () => {
    try {
      const res = await fetch(`${API}/projects`);
      const data = await res.json();
      setProjects(data.projects ?? []);
    } catch {

    }
  }, []);

  const fetchFiles = useCallback(async (projectId: string) => {
    try {
      const res = await fetch(`${API}/project/${projectId}/files`);
      const data = await res.json();
      setFiles((prev) => ({ ...prev, [projectId]: data.files ?? [] }));
    } catch {

    }
  }, []);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);
  useEffect(() => {
    expanded.forEach((id) => {
      if (!files[id]) fetchFiles(id);
    });
  }, [expanded, files, fetchFiles]);

  const pollJobs = useCallback(
    async (jobIds: string[]) => {
      if (!jobIds.length) return;
      const updates = await Promise.all(
        jobIds.map((id) =>
          fetch(`${API}/job/${id}`)
            .then((r) => r.json())
            .catch(() => null),
        ),
      );
      const updated = updates.filter(Boolean) as Job[];
      setActiveJobs(updated);

      const done = updated.filter(
        (j) => j.status === "complete" || j.status === "error",
      );
      if (done.length) {
        fetchProjects();
        const projectsToRefresh = [...new Set(done.map((j) => j.project_id))];
        projectsToRefresh.forEach(fetchFiles);
      }
    },
    [fetchProjects, fetchFiles],
  );

  const startPolling = useCallback(
    (jobIds: string[]) => {
      if (pollRef.current) clearInterval(pollRef.current);
      let tracked = [...jobIds];
      pollRef.current = setInterval(async () => {
        const jobs = await Promise.all(
          tracked.map((id) =>
            fetch(`${API}/job/${id}`)
              .then((r) => r.json())
              .catch(() => null),
          ),
        );
        const valid = jobs.filter(Boolean) as Job[];
        setActiveJobs(valid);
        const done = valid.filter(
          (j) => j.status === "complete" || j.status === "error",
        );
        if (done.length) {
          fetchProjects();
          [...new Set(done.map((j) => j.project_id))].forEach(fetchFiles);

          if (done.length > 1) {
            const successCount = done.filter(
              (j) => j.status === "complete",
            ).length;
            const errCount = done.length - successCount;
            if (successCount > 0) {
              addToast(
                `${successCount} files ingested successfully!`,
                "success",
                6000,
              );
            }
            if (errCount > 0) {
              addToast(`${errCount} files failed to parse.`, "error", 8000);
            }
          } else {
            done.forEach((j) => {
              if (j.status === "complete") {
                addToast(
                  `"${j.filename}" ingested! Extracted ${j.chunks} chunks.`,
                  "success",
                  6000,
                );
              } else {
                addToast(
                  `Failed to parse "${j.filename}": ${j.error || "Unknown"}`,
                  "error",
                  8000,
                );
              }
            });
          }
        }
        tracked = valid
          .filter((j) => j.status === "queued" || j.status === "processing")
          .map((j) => j.job_id);
        if (!tracked.length && pollRef.current) {
          clearInterval(pollRef.current);
          pollRef.current = null;
          setTimeout(() => setActiveJobs([]), 5000);
        }
      }, 1500);
    },
    [fetchProjects, fetchFiles],
  );

  useEffect(
    () => () => {
      if (pollRef.current) clearInterval(pollRef.current);
    },
    [],
  );
  useEffect(() => {
    fetch(`${API}/jobs`)
      .then((r) => r.json())
      .then((data) => {
        const jobs = data.jobs || [];
        const active = jobs.filter(
          (j: Job) => j.status === "queued" || j.status === "processing",
        );
        if (active.length > 0) {
          startPolling(active.map((j: Job) => j.job_id));
        }
      })
      .catch(() => {});
  }, [startPolling]);

  const handleIngested = (jobIds: string[]) => {
    fetchProjects();
    startPolling(jobIds);
    if (jobIds.length > 1) {
      addToast(
        `${jobIds.length} files queued — processing in background`,
        "info",
      );
    } else {
      addToast("Upload queued — processing in background", "info");
    }
  };

  const handleSelectProject = (id: string) => {
    setActive(id);
    setNewProjId("");
    if (!expanded.has(id)) setExpanded((s) => new Set([...s, id]));
    if (!files[id]) fetchFiles(id);
  };

  const handleCreateProject = async (id: string) => {
    if (!id.trim()) return;
    try {
      await fetch(`${API}/project/${id.trim()}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: userId }),
      });
    } catch {

    }
    setActive(id.trim());
    setNewProjId("");
    await fetchProjects();
    addToast(`Project "${id.trim()}" created`, "success");
    setModalOpen(false);
  };

  const handleToggle = (id: string) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });

  const handleDeleteFile = (projectId: string, fileId: string) => {
    showConfirm(
      "Delete File",
      "Remove this file from ChromaDB, disk, and the registry? This cannot be undone.",
      async () => {
        closeConfirm();
        await fetch(`${API}/project/${projectId}/file/${fileId}`, {
          method: "DELETE",
        });
        fetchFiles(projectId);
        fetchProjects();
        addToast("File deleted", "success");
      },
    );
  };

  const handleDeleteProject = (projectId: string) => {
    showConfirm(
      "Delete Project",
      `Delete project "${projectId}" and ALL its data? This cannot be undone.`,
      async () => {
        closeConfirm();
        await fetch(`${API}/project/${projectId}`, { method: "DELETE" });
        setFiles((prev) => {
          const n = { ...prev };
          delete n[projectId];
          return n;
        });
        setExpanded((prev) => {
          const n = new Set(prev);
          n.delete(projectId);
          return n;
        });
        if (activeProject === projectId) setActive("");
        fetchProjects();
        addToast(`Project "${projectId}" deleted`, "success");
      },
    );
  };

  const handleAddUrl = async () => {
    const url = urlInput.trim();
    if (!url || !currentProject) return;
    setUrlLoading(true);
    setUrlMsg(null);
    try {
      const res = await fetch(`${API}/ingest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: currentProject,
          user_id: userId,
          sources: [url],
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed");
      setUrlInput("");
      const jobIds: string[] = data.job_ids ?? [];
      if (jobIds.length) startPolling(jobIds);
      addToast("URL queued for ingestion!", "success");
      setUrlMsg({ text: "Ingestion queued!", ok: true });
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Failed";
      addToast(msg, "error");
      setUrlMsg({ text: msg, ok: false });
    } finally {
      setUrlLoading(false);
    }
  };

  const currentProject = activeProject || newProjectId.trim();

  const router = useRouter();
  const goToHome = () => {
    router.push("/");
  };

  return (
    <div
      style={{
        display: "flex",
        height: "100vh",
        background: "var(--bg-base)",
        overflow: "hidden",
      }}
    >
<div
        style={{
          width: "var(--sidebar-width)",
          minWidth: 260,
          maxWidth: 360,
          display: "flex",
          flexDirection: "column",
          background: "var(--bg-panel)",
          borderRight: "1px solid var(--border)",
          overflow: "hidden",
        }}
      >
<div
          onClick={goToHome}
          style={{
            cursor: "pointer",
            padding: "14px 14px 10px",
            borderBottom: "1px solid var(--border)",
            display: "flex",
            alignItems: "center",
            gap: 10,
          }}
        >
          <div
            style={{
              width: 32,
              height: 32,
              borderRadius: 10,
              flexShrink: 0,
              background: "#1e1e1e",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 16,
              boxShadow: "0 0 12px var(--accent-glow)",
            }}
          >
            ✦
          </div>
          <div>
            <div
              style={{
                fontSize: 14,
                fontWeight: 700,
                letterSpacing: "-0.02em",
              }}
            >
              ONYX
            </div>
            <div style={{ fontSize: 10, color: "var(--text-muted)" }}>
              RAG Console v3
            </div>
          </div>
          <button
            onClick={fetchProjects}
            title="Refresh"
            style={{
              marginLeft: "auto",
              background: "none",
              border: "none",
              color: "var(--text-muted)",
              cursor: "pointer",
              fontSize: 16,
              padding: 4,
              borderRadius: 6,
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) =>
              (e.currentTarget.style.color = "var(--text-primary)")
            }
            onMouseLeave={(e) =>
              (e.currentTarget.style.color = "var(--text-muted)")
            }
          >
            ↻
          </button>
        </div>
<div
          style={{
            borderBottom: "1px solid var(--border)",
            padding: "10px 10px 8px",
          }}
        >
          <div
            style={{
              fontSize: 10,
              fontWeight: 600,
              color: "var(--text-muted)",
              textTransform: "uppercase",
              letterSpacing: "0.08em",
              marginBottom: 8,
            }}
          >
            Projects
          </div>
{projects.length > 0 && (
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: 2,
                marginBottom: 8,
                overflowY: "scroll",
                overflowX: "hidden",
                height: "72dvh",
              }}
            >
              {projects.map((p) => {
                const isActive = activeProject === p.project_id;
                const isOpen = expanded.has(p.project_id);
                const projFiles = files[p.project_id] ?? [];
                return (
                  <div key={p.project_id}>
                    <div
                      role="button"
                      tabIndex={0}
                      onClick={() => handleSelectProject(p.project_id)}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 8,
                        padding: "8px 10px",
                        borderRadius: 8,
                        cursor: "pointer",
                        background: isActive
                          ? "var(--accent-dim)"
                          : "var(--bg-card)",
                        borderLeft: isActive
                          ? "3px solid var(--accent)"
                          : "3px solid transparent",
                        transition: "all 0.15s",
                      }}
                      onMouseEnter={(e) => {
                        if (!isActive)
                          e.currentTarget.style.background = "var(--bg-hover)";
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.background = isActive
                          ? "var(--accent-dim)"
                          : "var(--bg-card)";
                      }}
                    >
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleToggle(p.project_id);
                          if (!files[p.project_id]) fetchFiles(p.project_id);
                        }}
                        style={{
                          background: "none",
                          border: "none",
                          cursor: "pointer",
                          padding: 0,
                          color: "var(--text-muted)",
                          fontSize: 11,
                          flexShrink: 0,
                          width: 14,
                        }}
                      >
                        {isOpen ? "▾" : "▸"}
                      </button>

                      <span style={{ fontSize: 15 }}>📦</span>

                      <span
                        style={{
                          flex: 1,
                          fontSize: 13,
                          fontWeight: 500,
                          color: isActive
                            ? "var(--accent-light)"
                            : "var(--text-primary)",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {p.project_id}
                      </span>

                      <div
                        style={{
                          display: "flex",
                          gap: 6,
                          alignItems: "center",
                        }}
                      >
                        {(p.cost_usd || 0) > 0 && (
                          <span
                            title={`${p.tokens_used || 0} tokens`}
                            style={{
                              fontSize: 11,
                              color: "var(--text-primary)",
                              background: "var(--accent-dim)",
                              padding: "1px 7px",
                              borderRadius: 20,
                              fontWeight: 500,
                            }}
                          >
                            ${(p.cost_usd || 0).toFixed(4)}
                          </span>
                        )}
                        <span
                          onClick={(e) => {
                            e.stopPropagation();
                            handleToggle(p.project_id);
                            if (!files[p.project_id]) fetchFiles(p.project_id);
                          }}
                          title={`${p.file_count} files — click to expand`}
                          style={{
                            fontSize: 11,
                            color: "var(--text-muted)",
                            background: "var(--bg-hover)",
                            padding: "2px 8px",
                            borderRadius: 20,
                            cursor: "pointer",
                            border: "1px solid var(--border)",
                          }}
                        >
                          {p.file_count} docs
                        </span>

                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDeleteProject(p.project_id);
                          }}
                          title="Delete project"
                          style={{
                            background: "none",
                            border: "none",
                            cursor: "pointer",
                            color: "var(--text-muted)",
                            fontSize: 13,
                            padding: "2px 4px",
                            borderRadius: 4,
                            flexShrink: 0,
                          }}
                          onMouseEnter={(e) =>
                            (e.currentTarget.style.color = "var(--red)")
                          }
                          onMouseLeave={(e) =>
                            (e.currentTarget.style.color = "var(--text-muted)")
                          }
                        >
                          🗑
                        </button>
                      </div>
                    </div>

                    {isOpen && (
                      <div
                        style={{
                          marginLeft: 18,
                          marginTop: 2,
                          display: "flex",
                          flexDirection: "column",
                          gap: 1,
                        }}
                      >
                        {projFiles.length === 0 ? (
                          <div
                            style={{
                              padding: "5px 12px",
                              fontSize: 12,
                              color: "var(--text-muted)",
                              fontStyle: "italic",
                            }}
                          >
                            No files yet
                          </div>
                        ) : (
                          projFiles.map((f) => (
                            <div
                              key={f.file_id}
                              style={{
                                display: "flex",
                                alignItems: "center",
                                gap: 8,
                                padding: "5px 10px",
                                borderRadius: 6,
                                transition: "background 0.12s",
                              }}
                              onMouseEnter={(e) =>
                                (e.currentTarget.style.background =
                                  "var(--bg-hover)")
                              }
                              onMouseLeave={(e) =>
                                (e.currentTarget.style.background =
                                  "transparent")
                              }
                            >
                              <span style={{ fontSize: 13, flexShrink: 0 }}>
                                📄
                              </span>
                              <span
                                style={{
                                  flex: 1,
                                  fontSize: 12,
                                  color: "var(--text-secondary)",
                                  overflow: "hidden",
                                  textOverflow: "ellipsis",
                                  whiteSpace: "nowrap",
                                }}
                              >
                                {f.filename}
                              </span>
                              <button
                                onClick={() =>
                                  handleDeleteFile(p.project_id, f.file_id)
                                }
                                title="Remove from project"
                                style={{
                                  background: "none",
                                  border: "none",
                                  cursor: "pointer",
                                  color: "var(--text-muted)",
                                  fontSize: 12,
                                  padding: "2px 5px",
                                  borderRadius: 4,
                                  flexShrink: 0,
                                }}
                                onMouseEnter={(e) =>
                                  (e.currentTarget.style.color = "var(--red)")
                                }
                                onMouseLeave={(e) =>
                                  (e.currentTarget.style.color =
                                    "var(--text-muted)")
                                }
                              >
                                ✕
                              </button>
                            </div>
                          ))
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
<div style={{ padding: "0 10px 10px" }}>
            <button
              className="btn btn-ghost ripple hover-lift"
              style={{
                width: "100%",
                justifyContent: "center",
                fontSize: 13,
                padding: "8px",
              }}
              onClick={() => {
                setModalTab("project");
                setModalOpen(true);
              }}
            >
              + Create Project
            </button>
          </div>

          {activeProject && (
            <div
              style={{
                marginTop: 6,
                fontSize: 11,
                color: "var(--accent-light)",
                display: "flex",
                alignItems: "center",
                gap: 4,
              }}
            >
              <span
                className="glow-pulse"
                style={{
                  width: 6,
                  height: 6,
                  borderRadius: "50%",
                  background: "var(--green)",
                  display: "inline-block",
                }}
              />
              Active: <strong>{activeProject}</strong>
            </div>
          )}
        </div>
{activeJobs.length > 0 && (
          <div
            style={{
              borderTop: "1px solid var(--border)",
              padding: "8px 10px",
              display: "flex",
              flexDirection: "column",
              gap: 4,
            }}
          >
            <div
              style={{
                fontSize: 10,
                fontWeight: 600,
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.08em",
              }}
            >
              Processing
            </div>
            {activeJobs.map((job) => (
              <div
                key={job.job_id}
                className={`slide-in-down ${
                  job.status === "processing" || job.status === "queued"
                    ? "shimmer"
                    : ""
                }`}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  padding: "5px 8px",
                  borderRadius: 6,
                  border: `1px solid ${
                    job.status === "error"
                      ? "rgba(229,72,77,0.3)"
                      : job.status === "complete"
                        ? "rgba(46,188,79,0.3)"
                        : "var(--border)"
                  }`,
                }}
              >
                <span style={{ fontSize: 12 }}>{STATUS_ICON[job.status]}</span>
                <div style={{ flex: 1, overflow: "hidden" }}>
                  <div
                    style={{
                      fontSize: 11,
                      color: "var(--text-primary)",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {job.filename}
                  </div>
                  <div
                    style={{ fontSize: 10, color: STATUS_COLOR[job.status] }}
                  >
                    {job.status === "complete"
                      ? `✓ ${job.chunks} chunks`
                      : job.status === "error"
                        ? `Error: ${job.error?.slice(0, 40)}`
                        : job.status}
                  </div>
                </div>
                {(job.status === "queued" || job.status === "processing") && (
                  <div
                    style={{
                      width: 14,
                      height: 14,
                      borderRadius: "50%",
                      border: "2px solid var(--border-light)",
                      borderTopColor: "var(--accent)",
                      animation: "spin 0.8s linear infinite",
                      flexShrink: 0,
                    }}
                  />
                )}
              </div>
            ))}
          </div>
        )}
<div
          style={{ borderTop: "1px solid var(--border)", padding: "14px 20px" }}
        >
          <button
            className="btn btn-primary"
            style={{ width: "100%", justifyContent: "center", padding: "10px" }}
            disabled={!currentProject}
            onClick={() => {
              setModalTab("document");
              setModalOpen(true);
            }}
            title={
              currentProject ? "Add files to project" : "Select a project first"
            }
          >
            + Add Documents
          </button>
          {!currentProject && (
            <div
              style={{
                fontSize: 11,
                color: "var(--red)",
                textAlign: "center",
                marginTop: 8,
              }}
            >
              Select a project first
            </div>
          )}
        </div>
      </div>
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
            padding: "12px 20px",
            borderBottom: "1px solid var(--border)",
            display: "flex",
            alignItems: "center",
            gap: 10,
            background: "var(--bg-panel)",
          }}
        >
          <span style={{ fontSize: 18 }}>💬</span>
          <div>
            <div style={{ fontSize: 13, fontWeight: 600 }}>
              {activeProject || "RAG Chat"}
            </div>
            <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
              {activeProject
                ? "Answers constrained to uploaded data"
                : "Select a project to start"}
            </div>
          </div>
          {activeProject && (
            <div style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
              <button
                className="btn btn-ghost"
                style={{ fontSize: 11 }}
                onClick={() => fetchFiles(activeProject)}
              >
                ↻ Files
              </button>
            </div>
          )}
        </div>
        <Chat projectId={activeProject} />
      </div>
{isModalOpen && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 100,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            background: "rgba(0,0,0,0.6)",
            backdropFilter: "blur(6px)",
            animation: "fadeIn 0.2s ease-out",
          }}
          onClick={(e) => {
            if (e.target === e.currentTarget) setModalOpen(false);
          }}
        >
          <div
            style={{
              width: 440,
              background: "var(--bg-panel)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius)",
              padding: 24,
              boxShadow: "0 24px 48px rgba(0,0,0,0.8)",
              animation: "slideUp 0.3s cubic-bezier(0.16, 1, 0.3, 1)",
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                marginBottom: 20,
              }}
            >
              <div style={{ display: "flex", gap: 16 }}>
                <button
                  onClick={() => setModalTab("project")}
                  style={{
                    background: "none",
                    border: "none",
                    cursor: "pointer",
                    fontSize: 16,
                    fontWeight: 600,
                    color:
                      modalTab === "project"
                        ? "var(--text-primary)"
                        : "var(--text-muted)",
                    paddingBottom: 4,
                    borderBottom:
                      modalTab === "project"
                        ? "2px solid var(--accent-light)"
                        : "2px solid transparent",
                    transition: "color 0.2s",
                  }}
                >
                  New Project
                </button>
                <button
                  onClick={() => setModalTab("document")}
                  style={{
                    background: "none",
                    border: "none",
                    cursor: "pointer",
                    fontSize: 16,
                    fontWeight: 600,
                    color:
                      modalTab === "document"
                        ? "var(--text-primary)"
                        : "var(--text-muted)",
                    paddingBottom: 4,
                    borderBottom:
                      modalTab === "document"
                        ? "2px solid var(--accent-light)"
                        : "2px solid transparent",
                    transition: "color 0.2s",
                  }}
                >
                  Upload Data
                </button>
              </div>
              <button
                onClick={() => setModalOpen(false)}
                style={{
                  background: "none",
                  border: "none",
                  color: "var(--text-muted)",
                  fontSize: 20,
                  cursor: "pointer",
                  padding: "0 4px",
                }}
              >
                ×
              </button>
            </div>

            {modalTab === "project" && (
              <div
                style={{ display: "flex", flexDirection: "column", gap: 16 }}
              >
                <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
                  Create a fresh workspace for a new collection of documents.
                </p>
                <div>
                  <label
                    style={{
                      display: "block",
                      fontSize: 12,
                      marginBottom: 6,
                      color: "var(--text-muted)",
                    }}
                  >
                    Project Name / ID
                  </label>
                  <input
                    autoFocus
                    placeholder="e.g. legal-docs-2026"
                    value={newProjectId}
                    onChange={(e) =>
                      setNewProjId(
                        e.target.value.replace(/[^a-zA-Z0-9_-]/g, ""),
                      )
                    }
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && newProjectId.trim()) {
                        handleCreateProject(newProjectId);
                      }
                    }}
                    style={{ fontSize: 14, padding: "10px 14px" }}
                  />
                </div>
                <button
                  className="btn btn-primary"
                  style={{
                    width: "100%",
                    justifyContent: "center",
                    padding: "10px",
                    marginTop: 4,
                  }}
                  disabled={!newProjectId.trim()}
                  onClick={() => handleCreateProject(newProjectId)}
                >
                  Create Project
                </button>
              </div>
            )}

            {modalTab === "document" && (
              <div
                style={{ display: "flex", flexDirection: "column", gap: 20 }}
              >
                {currentProject ? (
                  <>
                    <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
                      Adding data to active project:{" "}
                      <strong style={{ color: "var(--accent-light)" }}>
                        {currentProject}
                      </strong>
                    </p>
                    <DropZone
                      projectId={currentProject}
                      userId={userId}
                      onIngested={handleIngested}
                    />
                    <div>
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: 10,
                          margin: "16px 0",
                          color: "var(--text-muted)",
                          fontSize: 12,
                        }}
                      >
                        <div
                          style={{
                            flex: 1,
                            height: 1,
                            background: "var(--border)",
                          }}
                        />
                        OR IMPORT FROM URL
                        <div
                          style={{
                            flex: 1,
                            height: 1,
                            background: "var(--border)",
                          }}
                        />
                      </div>
                      <div style={{ display: "flex", gap: 8 }}>
                        <input
                          placeholder="https://… or github/repo"
                          value={urlInput}
                          onChange={(e) => setUrlInput(e.target.value)}
                          onKeyDown={(e) => e.key === "Enter" && handleAddUrl()}
                          style={{ flex: 1, fontSize: 13, padding: "8px 12px" }}
                          disabled={urlLoading}
                        />
                        <button
                          className="btn btn-ghost"
                          onClick={handleAddUrl}
                          disabled={
                            urlLoading || !urlInput.trim() || !currentProject
                          }
                          style={{
                            fontSize: 14,
                            padding: "8px 14px",
                            flexShrink: 0,
                          }}
                        >
                          {urlLoading ? "…" : "🔗 Import"}
                        </button>
                      </div>
                      {urlMsg && (
                        <div
                          style={{
                            marginTop: 8,
                            fontSize: 12,
                            color: urlMsg.ok ? "var(--green)" : "var(--red)",
                          }}
                        >
                          {urlMsg.text}
                        </div>
                      )}
                    </div>
                  </>
                ) : (
                  <div
                    style={{
                      padding: 20,
                      textAlign: "center",
                      color: "var(--red)",
                    }}
                  >
                    Please select or create a project first before uploading
                    documents.
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        @keyframes slideUp { from { opacity: 0; transform: translateY(20px) scale(0.98); } to { opacity: 1; transform: translateY(0) scale(1); } }
        @keyframes slideDown { from { opacity: 0; transform: translateY(-8px); } to { opacity: 1; transform: translateY(0); } }
      `}</style>
<ToastContainer toasts={toasts} onDismiss={dismissToast} />
<ConfirmDialog
        open={confirmState.open}
        title={confirmState.title}
        message={confirmState.message}
        danger={confirmState.danger}
        onConfirm={confirmState.onConfirm}
        onCancel={closeConfirm}
      />
    </div>
  );
}
