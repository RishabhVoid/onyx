"""
Mock notification sender.

When n8n is ready:
1. Set NOTIFICATIONS_ENABLED=true in .env
2. Set N8N_WEBHOOK_URL to your n8n webhook endpoint
3. This file needs no other changes — it will POST automatically.

N8n should expect this payload shape:
{
    "event": "ingestion_started" | "ingestion_complete" | "ingestion_failed" | "query_complete",
    "project_id": str,
    "user_id": str,
    "message": str,
    "data": dict   # event-specific payload
}
"""

import httpx

from config import N8N_WEBHOOK_URL, NOTIFICATIONS_ENABLED

def send_notification(event: str, project_id: str, user_id: str, message: str, data: dict = {}):
    """
    Send notification. Currently mocked — logs payload instead of POSTing.
    Swap NOTIFICATIONS_ENABLED=true to go live with n8n.
    """
    payload = {
        "event":      event,
        "project_id": project_id,
        "user_id":    user_id,
        "message":    message,
        "data":       data
    }

    if not NOTIFICATIONS_ENABLED:
        print("INFO: " + f"[MOCK NOTIFICATION] {event} | project={project_id} | {message}")
        print("DEBUG: " + f"[MOCK NOTIFICATION PAYLOAD] {payload}")
        return
    try:
        response = httpx.post(N8N_WEBHOOK_URL, json=payload, timeout=5.0)
        response.raise_for_status()
        print("INFO: " + f"[NOTIFICATION SENT] {event} | project={project_id}")
    except Exception as e:
        print("WARNING: " + f"[NOTIFICATION FAILED] {event} | {e}")

def notify_ingestion_started(project_id: str, user_id: str, source: str, total_files: int):
    send_notification(
        event="ingestion_started",
        project_id=project_id,
        user_id=user_id,
        message=f"Processing started for {total_files} source(s)",
        data={"source": source, "total_files": total_files}
    )

def notify_ingestion_complete(project_id: str, user_id: str, total_chunks: int):
    send_notification(
        event="ingestion_complete",
        project_id=project_id,
        user_id=user_id,
        message=f"Project ready — {total_chunks} chunks indexed",
        data={"total_chunks": total_chunks}
    )

def notify_ingestion_failed(project_id: str, user_id: str, error: str):
    send_notification(
        event="ingestion_failed",
        project_id=project_id,
        user_id=user_id,
        message=f"Ingestion failed: {error}",
        data={"error": error}
    )

def notify_file_processed(project_id: str, user_id: str, filename: str, chunks: int):
    send_notification(
        event="file_processed",
        project_id=project_id,
        user_id=user_id,
        message=f"Processed {filename} → {chunks} chunks",
        data={"filename": filename, "chunks": chunks}
    )
