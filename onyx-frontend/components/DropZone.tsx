"use client";

import { useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL!;

interface DropZoneProps {
  projectId: string;
  userId: string;
  onIngested: (jobIds: string[]) => void;
}

export default function DropZone({
  projectId,
  userId,
  onIngested,
}: DropZoneProps) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<{
    text: string;
    type: "success" | "error" | "info";
  } | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const uploadMultiple = async (files: File[]) => {
    if (!projectId.trim()) {
      setMessage({ text: "Select or create a project first", type: "error" });
      return;
    }
    setUploading(true);
    setMessage(null);

    let dupes = 0;
    const uploadedIds: string[] = [];
    await Promise.all(
      files.map(async (file) => {
        const form = new FormData();
        form.append("project_id", projectId.trim());
        form.append("user_id", userId || "default_user");
        form.append("file", file);

        try {
          const res = await fetch(`${API}/upload`, {
            method: "POST",
            body: form,
          });
          const data = await res.json();
          if (!res.ok) throw new Error(data.detail || "Upload failed");

          if (data.status === "duplicate") {
            dupes++;
          } else {
            uploadedIds.push(data.job_id);
          }
        } catch (e: unknown) {
          console.error("Upload Error on file", file.name, e);
        }
      }),
    );

    setUploading(false);

    if (uploadedIds.length > 0) {
      setMessage({
        text: `Ingesting ${uploadedIds.length} files...`,
        type: "success",
      });
      onIngested(uploadedIds);
    } else if (dupes > 0) {
      setMessage({ text: `Skipped ${dupes} duplicate file(s)`, type: "info" });
    } else {
      setMessage({ text: "Upload failed", type: "error" });
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const files = Array.from(e.dataTransfer.files);
    if (files.length > 0) uploadMultiple(files);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files?.length) uploadMultiple(Array.from(e.target.files));
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        style={{
          border: `2px dashed ${dragging ? "var(--accent)" : "var(--border-light)"}`,
          borderRadius: "var(--radius)",
          padding: "20px 12px",
          textAlign: "center",
          cursor: uploading ? "not-allowed" : "pointer",
          background: dragging ? "var(--accent-dim)" : "var(--bg-card)",
          transition: "all 0.2s ease",
          userSelect: "none",
        }}
      >
        <div style={{ fontSize: 24, marginBottom: 6 }}>
          {uploading ? "⏳" : dragging ? "📂" : "📁"}
        </div>
        <div
          style={{
            fontSize: 12,
            color: "var(--text-secondary)",
            fontWeight: 500,
          }}
        >
          {uploading ? "Uploading…" : "Drop files here or click to browse"}
        </div>
        <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>
          PDF, DOCX, TXT, MD supported
        </div>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt,.md"
          multiple
          onChange={handleChange}
          style={{ display: "none" }}
          disabled={uploading}
        />
      </div>

      {message && (
        <div
          style={{
            padding: "6px 12px",
            borderRadius: "var(--radius-sm)",
            fontSize: 12,
            background:
              message.type === "error"
                ? "rgba(248,113,113,0.12)"
                : message.type === "info"
                  ? "rgba(251,191,36,0.12)"
                  : "rgba(52,211,153,0.12)",
            color:
              message.type === "error"
                ? "var(--red)"
                : message.type === "info"
                  ? "var(--yellow)"
                  : "var(--green)",
            border: `1px solid ${
              message.type === "error"
                ? "rgba(248,113,113,0.2)"
                : message.type === "info"
                  ? "rgba(251,191,36,0.2)"
                  : "rgba(52,211,153,0.2)"
            }`,
          }}
        >
          {message.text}
        </div>
      )}
    </div>
  );
}
