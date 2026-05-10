"""Notifications API — poll for ingestion events from mobile or any client."""

from fastapi import APIRouter, Query
from db.mongo import (
    list_notifications,
    mark_notification_read,
    mark_all_notifications_read,
)

router = APIRouter()

@router.get("/notifications")
async def get_notifications(
    user_id: str = Query(...),
    unread_only: bool = Query(False),
    limit: int = Query(50, le=200),
):
    """
    Return notifications for a user, newest first.
    Poll this endpoint from your mobile app.
    """
    notifications = list_notifications(user_id, unread_only=unread_only, limit=limit)
    unread_count = sum(1 for n in notifications if not n.get("is_read"))
    return {
        "notifications": notifications,
        "unread_count": unread_count,
    }

@router.patch("/notifications/{notification_id}/read")
async def read_notification(notification_id: str):
    """Mark a single notification as read."""
    found = mark_notification_read(notification_id)
    if not found:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"notification_id": notification_id, "is_read": True}

@router.patch("/notifications/read-all")
async def read_all_notifications(user_id: str = Query(...)):
    """Mark all notifications for a user as read."""
    count = mark_all_notifications_read(user_id)
    return {"user_id": user_id, "marked_read": count}
