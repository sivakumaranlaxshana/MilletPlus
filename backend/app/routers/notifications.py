from datetime import datetime, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import require_roles
from app.models.user import User
from app.models.notification import Notification

router = APIRouter(prefix="/notifications", tags=["Notifications"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(require_roles("admin", "farmer"))]

@router.get("")
def notifications(db: DB, user: Actor, offset: Annotated[int, Query(ge=0)] = 0,
                  limit: Annotated[int, Query(ge=1, le=100)] = 20):
    rows = db.scalars(select(Notification).where(Notification.recipient_id == user.id)
        .order_by(Notification.id.desc()).offset(offset).limit(limit)).all()
    unread = db.scalar(select(func.count(Notification.id)).where(
        Notification.recipient_id == user.id, Notification.read_at.is_(None)))
    return {"unread_count": unread, "rows": [dict(id=n.id, harvest_id=n.harvest_id, order_id=n.order_id,
        message=n.message, read_at=n.read_at, created_at=n.created_at) for n in rows]}

@router.patch("/{notification_id}/read")
def mark_read(notification_id: int, db: DB, user: Actor):
    row = db.scalar(select(Notification).where(Notification.id == notification_id,
        Notification.recipient_id == user.id).with_for_update())
    if row is None:
        raise HTTPException(404, "Notification not found.")
    row.read_at = row.read_at or datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return {"id": row.id, "read_at": row.read_at}
