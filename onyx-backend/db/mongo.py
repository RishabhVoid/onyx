"""
MongoDB client — single source of truth for all Onyx data.

Collections:
  projects      — { project_id, user_id, created_at, file_count, tokens_used, cost_usd }
  files         — { file_id, project_id, filename, source_path, source_type,
                    sha256, chunk_ids[], ingested_at }
  chats         — { project_id, role, content, timestamp }
  chunks        — { chunk_id, project_id, content, embedding[], metadata{} }
                  (vector store — embedding stored as array for cosine similarity)
  notifications — { notification_id, project_id, user_id, type, message,
                    metadata{}, is_read, created_at }
"""

from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4

from pymongo import MongoClient, ASCENDING
from pymongo.collection import Collection

from config import MONGO_URI, MONGO_DB_NAME

_client: Optional[MongoClient] = None

def get_db():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
        print(f"INFO: Connected to MongoDB — db={MONGO_DB_NAME}")
        _ensure_indexes(_client[MONGO_DB_NAME])
    return _client[MONGO_DB_NAME]

def _ensure_indexes(db) -> None:
    """Create indexes on first connect (no-op if they already exist)."""
    db["projects"].create_index("project_id", unique=True, background=True)
    db["files"].create_index("file_id", unique=True, background=True)
    db["files"].create_index([("project_id", ASCENDING)], background=True)
    db["files"].create_index([("project_id", ASCENDING), ("sha256", ASCENDING)], background=True)
    db["chats"].create_index([("project_id", ASCENDING), ("timestamp", ASCENDING)], background=True)
    db["chunks"].create_index("chunk_id", unique=True, background=True)
    db["chunks"].create_index([("project_id", ASCENDING)], background=True)
    db["notifications"].create_index([("user_id", ASCENDING), ("created_at", ASCENDING)], background=True)
    db["notifications"].create_index([("is_read", ASCENDING)], background=True)

def _projects()     -> Collection: return get_db()["projects"]
def _files()        -> Collection: return get_db()["files"]
def _chats()        -> Collection: return get_db()["chats"]
def _chunks()       -> Collection: return get_db()["chunks"]
def _notifications() -> Collection: return get_db()["notifications"]

def upsert_project(project_id: str, user_id: str) -> dict:
    """Create project if it doesn't exist; return its doc."""
    col = _projects()
    existing = col.find_one({"project_id": project_id})
    if existing:
        return _clean(existing)
    doc = {
        "project_id": project_id,
        "user_id":    user_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "file_count": 0,
        "tokens_used": 0,
        "cost_usd":   0.0,
    }
    col.insert_one(doc)
    print(f"INFO: Created project {project_id}")
    return _clean(doc)

def list_projects() -> List[dict]:
    return [_clean(p) for p in _projects().find().sort("created_at", -1)]

def delete_project(project_id: str) -> int:
    count = _files().delete_many({"project_id": project_id}).deleted_count
    _projects().delete_one({"project_id": project_id})
    print(f"INFO: Deleted project {project_id} and {count} file records")
    return count

def increment_project_usage(project_id: str, tokens: int, cost: float):
    if tokens == 0 and cost == 0.0:
        return
    _projects().update_one(
        {"project_id": project_id},
        {"$inc": {"tokens_used": tokens, "cost_usd": cost}}
    )

def find_duplicate(project_id: str, sha256: str) -> Optional[dict]:
    if not sha256:
        return None
    doc = _files().find_one({"project_id": project_id, "sha256": sha256})
    return _clean(doc) if doc else None

def register_file(
    project_id: str,
    filename: str,
    source_path: str,
    source_type: str,
    sha256: str,
    chunk_ids: List[str],
) -> dict:
    file_id = str(uuid4())
    doc = {
        "file_id":     file_id,
        "project_id":  project_id,
        "filename":    filename,
        "source_path": source_path,
        "source_type": source_type,
        "sha256":      sha256,
        "chunk_ids":   chunk_ids,
        "ingested_at": datetime.now(timezone.utc).isoformat(),
    }
    _files().insert_one(doc)
    _projects().update_one(
        {"project_id": project_id},
        {"$inc": {"file_count": 1}}
    )
    print(f"INFO: Registered file {filename} (id={file_id}) under project {project_id}")
    return _clean(doc)

def list_project_files(project_id: str) -> List[dict]:
    return [_clean(f) for f in _files().find({"project_id": project_id}).sort("ingested_at", -1)]

def get_file(file_id: str) -> Optional[dict]:
    doc = _files().find_one({"file_id": file_id})
    return _clean(doc) if doc else None

def delete_file_record(file_id: str) -> Optional[dict]:
    doc = _files().find_one_and_delete({"file_id": file_id})
    if doc:
        _projects().update_one(
            {"project_id": doc["project_id"]},
            {"$inc": {"file_count": -1}}
        )
        print(f"INFO: Deleted file record {file_id}")
    return _clean(doc) if doc else None

def save_message(project_id: str, role: str, content: str) -> dict:
    """Append a message to a project's chat history."""
    doc = {
        "project_id": project_id,
        "role":       role,
        "content":    content,
        "timestamp":  datetime.now(timezone.utc).isoformat(),
    }
    _chats().insert_one(doc)
    return _clean(doc)

def get_chat_history(project_id: str, limit: int = 200) -> List[dict]:
    """Return messages for a project, oldest first."""
    cursor = _chats().find({"project_id": project_id}).sort("timestamp", 1).limit(limit)
    return [_clean(m) for m in cursor]

def clear_chat_history(project_id: str) -> int:
    """Delete all messages for a project. Returns count deleted."""
    result = _chats().delete_many({"project_id": project_id})
    return result.deleted_count

def create_notification(
    project_id: str,
    user_id: str,
    type: str,
    message: str,
    metadata: Optional[dict] = None,
) -> dict:
    """
    Insert a new notification.
    type examples: 'ingestion_complete', 'ingestion_failed', 'crawl_error'
    """
    doc = {
        "notification_id": str(uuid4()),
        "project_id":      project_id,
        "user_id":         user_id,
        "type":            type,
        "message":         message,
        "metadata":        metadata or {},
        "is_read":         False,
        "created_at":      datetime.now(timezone.utc).isoformat(),
    }
    _notifications().insert_one(doc)
    return _clean(doc)

def list_notifications(
    user_id: str,
    unread_only: bool = False,
    limit: int = 50,
) -> List[dict]:
    """Return notifications for a user, newest first."""
    query: dict = {"user_id": user_id}
    if unread_only:
        query["is_read"] = False
    cursor = _notifications().find(query).sort("created_at", -1).limit(limit)
    return [_clean(n) for n in cursor]

def mark_notification_read(notification_id: str) -> bool:
    """Mark a single notification as read. Returns True if found."""
    result = _notifications().update_one(
        {"notification_id": notification_id},
        {"$set": {"is_read": True}}
    )
    return result.matched_count > 0

def mark_all_notifications_read(user_id: str) -> int:
    """Mark all notifications for a user as read. Returns count updated."""
    result = _notifications().update_many(
        {"user_id": user_id, "is_read": False},
        {"$set": {"is_read": True}}
    )
    return result.modified_count

def _clean(doc: Optional[dict]) -> Optional[dict]:
    """Remove MongoDB _id before returning to callers."""
    if doc is None:
        return None
    doc = dict(doc)
    doc.pop("_id", None)
    return doc
