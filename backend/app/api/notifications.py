import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_user_from_token_string
from app.database.session import SessionLocal, get_db
from app.models.user import User
from app.services import review_service

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
def list_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return review_service.get_notifications_payload(db, current_user.id)


@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ok = review_service.mark_notification_read(db, current_user.id, notification_id)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )
    return {"status": "ok"}


@router.post("/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updated = review_service.mark_all_notifications_read(db, current_user.id)
    return {"status": "ok", "updated": updated}


@router.get("/stream")
async def stream_notifications(
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    user = get_user_from_token_string(token, db)
    user_id = user.id

    async def event_generator():
        last_signature = None
        for _ in range(180):
            session = SessionLocal()
            try:
                payload = review_service.get_notifications_payload(session, user_id)
            finally:
                session.close()
            top_id = payload["notifications"][0]["id"] if payload["notifications"] else ""
            signature = f"{payload['unread_count']}:{len(payload['notifications'])}:{top_id}"
            if signature != last_signature:
                last_signature = signature
                yield f"data: {json.dumps(payload)}\n\n"
            else:
                yield ": keepalive\n\n"
            await asyncio.sleep(3)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
