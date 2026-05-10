"use client";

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

interface FileTreeProps {
  projects: Project[];
  files: Record<string, FileDoc[]>; // projectId → files
  expanded: Set<string>;
  activeProject: string;
  onSelectProject: (id: string) => void;
  onToggle: (id: string) => void;
  onDeleteFile: (projectId: string, fileId: string) => void;
  onDeleteProject: (projectId: string) => void;
  onRefresh: () => void;
}

const TYPE_ICONS: Record<string, string> = {
  pdf: "📄",
  docx: "📝",
  text: "📃",
  markdown: "📋",
  github: "🐙",
  url: "🔗",
  file: "📁",
};

function formatDate(iso: string) {
  try {
    return new Date(iso).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    });
  } catch {
    return "";
  }
}

export default function FileTree({
  projects,
  files,
  expanded,
  activeProject,
  onSelectProject,
  onToggle,
  onDeleteFile,
  onDeleteProject,
  onRefresh,
}: FileTreeProps) {
  if (!projects.length) {
    return (
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          height: 120,
          gap: 6,
          color: "var(--text-muted)",
          fontSize: 12,
        }}
      >
        <span style={{ fontSize: 28 }}>🗂️</span>
        No projects yet — upload a file to start
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
      {projects.map((project) => {
        const isOpen = expanded.has(project.project_id);
        const isActive = activeProject === project.project_id;
        const projFiles = files[project.project_id] || [];

        return (
          <div key={project.project_id}>
<div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 6,
                padding: "6px 10px",
                borderRadius: "var(--radius-sm)",
                background: isActive ? "var(--accent-dim)" : "transparent",
                border: isActive
                  ? "1px solid var(--accent-glow)"
                  : "1px solid transparent",
                cursor: "pointer",
                transition: "all 0.15s",
              }}
              onClick={() => {
                onSelectProject(project.project_id);
                onToggle(project.project_id);
              }}
            >
              <span
                style={{
                  fontSize: 11,
                  color: "var(--text-muted)",
                  lineHeight: 1,
                }}
              >
                {isOpen ? "▾" : "▸"}
              </span>
              <span style={{ fontSize: 14 }}>📦</span>
              <span
                style={{
                  flex: 1,
                  fontSize: 12,
                  fontWeight: 600,
                  color: isActive
                    ? "var(--accent-light)"
                    : "var(--text-primary)",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                {project.project_id}
              </span>
              <span
                style={{
                  fontSize: 10,
                  color: "var(--text-muted)",
                  background: "var(--bg-hover)",
                  padding: "1px 6px",
                  borderRadius: 20,
                }}
              >
                {project.file_count}
              </span>
              <button
                className="btn-danger"
                title="Delete project"
                onClick={(e) => {
                  e.stopPropagation();
                  onDeleteProject(project.project_id);
                }}
              >
                🗑
              </button>
            </div>
{isOpen && (
              <div
                style={{
                  marginLeft: 20,
                  marginTop: 2,
                  display: "flex",
                  flexDirection: "column",
                  gap: 1,
                }}
              >
                {projFiles.length === 0 ? (
                  <div
                    style={{
                      padding: "4px 10px",
                      fontSize: 11,
                      color: "var(--text-muted)",
                      fontStyle: "italic",
                    }}
                  >
                    No files ingested yet
                  </div>
                ) : (
                  projFiles.map((file) => (
                    <div
                      key={file.file_id}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 6,
                        padding: "5px 10px",
                        borderRadius: "var(--radius-sm)",
                        transition: "background 0.12s",
                      }}
                      onMouseEnter={(e) =>
                        (e.currentTarget.style.background = "var(--bg-hover)")
                      }
                      onMouseLeave={(e) =>
                        (e.currentTarget.style.background = "transparent")
                      }
                    >
                      <span style={{ fontSize: 14 }}>
                        {TYPE_ICONS[file.source_type] ?? "📄"}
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
                        {file.filename}
                      </span>
                      <span
                        style={{
                          fontSize: 10,
                          color: "var(--text-muted)",
                          flexShrink: 0,
                        }}
                      >
                        {formatDate(file.ingested_at)}
                      </span>
                      <button
                        className="btn-danger"
                        title="Delete file"
                        onClick={() =>
                          onDeleteFile(project.project_id, file.file_id)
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
  );
}

export type { FileDoc, Project };
