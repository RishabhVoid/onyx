"""Chat history routes — persist and load per-project conversations from MongoDB."""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
from db.mongo import save_message, get_chat_history, clear_chat_history

router = APIRouter()

class ChatMessage(BaseModel):
    role: str    # "user" or "assistant"
    content: str

@router.get("/project/{project_id}/chat")
async def load_chat(project_id: str, limit: int = 200):
    """Return stored chat history for a project, oldest-first."""
    messages = get_chat_history(project_id, limit=limit)
    return {"project_id": project_id, "messages": messages}

@router.post("/project/{project_id}/chat")
async def append_messages(project_id: str, messages: List[ChatMessage]):
    """Persist one or more messages to a project's chat history."""
    saved = []
    for msg in messages:
        saved.append(save_message(project_id, msg.role, msg.content))
    return {"project_id": project_id, "saved": len(saved)}

@router.delete("/project/{project_id}/chat")
async def clear_chat(project_id: str):
    """Clear all chat history for a project."""
    count = clear_chat_history(project_id)
    return {"project_id": project_id, "deleted": count}
