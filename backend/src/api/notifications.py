"""Notification API endpoints — per-user scoped."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional
import logging

from ..database import get_db
from ..models.notification import Notification
from ..schemas.notification import NotificationResponse, NotificationList, NotificationUpdate
from .auth import require_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


def _user_notifications_query(db: Session, user_id: int):
    """Base query: notifications scoped directly to this user."""
    return db.query(Notification).filter(Notification.user_id == user_id)


@router.get("", response_model=NotificationList)
def list_notifications(
    skip: int = 0,
    limit: int = 50,
    priority: Optional[str] = Query(None, regex="^(HIGH|MEDIUM|LOW)$"),
    is_read: Optional[bool] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    query = _user_notifications_query(db, current_user.id)

    if priority:
        query = query.filter(Notification.priority_level == priority)
    if is_read is not None:
        query = query.filter(Notification.is_read == is_read)
    if start_date:
        query = query.filter(Notification.created_at >= start_date)
    if end_date:
        query = query.filter(Notification.created_at <= end_date)

    query = query.order_by(Notification.created_at.desc())
    total = query.count()
    notifications = query.offset(skip).limit(limit).all()
    return NotificationList(notifications=notifications, total=total)


@router.get("/{notification_id}", response_model=NotificationResponse)
def get_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    notification = _user_notifications_query(db, current_user.id).filter(
        Notification.id == notification_id
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail=f"Notification {notification_id} not found")
    return notification


@router.put("/{notification_id}", response_model=NotificationResponse)
def update_notification(
    notification_id: int,
    update: NotificationUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    notification = _user_notifications_query(db, current_user.id).filter(
        Notification.id == notification_id
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail=f"Notification {notification_id} not found")
    if update.is_read is not None:
        notification.is_read = update.is_read
    db.commit()
    db.refresh(notification)
    return notification


@router.put("/{notification_id}/read", response_model=NotificationResponse)
def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    notification = _user_notifications_query(db, current_user.id).filter(
        Notification.id == notification_id
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail=f"Notification {notification_id} not found")
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification


@router.post("/read-all", status_code=200)
def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    ids = [n.id for n in _user_notifications_query(db, current_user.id).filter(
        Notification.is_read == False
    ).all()]
    if ids:
        db.query(Notification).filter(Notification.id.in_(ids)).update(
            {"is_read": True}, synchronize_session=False
        )
        db.commit()
    return {"message": f"Marked {len(ids)} notifications as read", "count": len(ids)}


@router.delete("/{notification_id}", status_code=204)
def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    notification = _user_notifications_query(db, current_user.id).filter(
        Notification.id == notification_id
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail=f"Notification {notification_id} not found")
    db.delete(notification)
    db.commit()
    return None
