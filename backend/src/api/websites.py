"""Website management API endpoints — per-user scoped."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import timedelta
import logging

from ..database import get_db, get_db_context
from ..models.website import MonitoredWebsite
from ..schemas.website import WebsiteCreate, WebsiteUpdate, WebsiteResponse, WebsiteList
from ..core.monitoring_pipeline import MonitoringPipeline
from ..core.scheduler import Scheduler
from ..core.cache import get_cache
from .auth import require_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/websites", tags=["websites"])

_scheduler: Scheduler = None


def set_scheduler(scheduler: Scheduler):
    global _scheduler
    _scheduler = scheduler


def _cache_key(user_id: int, skip: int, limit: int, active_only: bool) -> str:
    return f"websites:list:{user_id}:{skip}:{limit}:{active_only}"


@router.post("", response_model=WebsiteResponse, status_code=status.HTTP_201_CREATED)
def create_website(
    website: WebsiteCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    user_id = current_user.id
    existing = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.url == str(website.url),
        MonitoredWebsite.user_id == user_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"You are already monitoring {website.url}")

    db_website = MonitoredWebsite(
        url=str(website.url),
        user_id=user_id,
        monitoring_interval=website.monitoring_interval,
        is_active=True,
    )
    db.add(db_website)
    db.commit()
    db.refresh(db_website)

    get_cache().delete_pattern(f"websites:list:{user_id}:*")

    if _scheduler:
        def monitoring_callback(url: str):
            with get_db_context() as session:
                pipeline = MonitoringPipeline(session)
                pipeline.execute_monitoring(url)

        _scheduler.add_monitoring_task(
            url=str(website.url),
            interval=timedelta(seconds=website.monitoring_interval),
            callback=monitoring_callback,
            task_id=f"website_{db_website.id}",
        )

    logger.info(f"User {user_id} added website {website.url}")
    return db_website


@router.get("", response_model=WebsiteList)
def list_websites(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    user_id = current_user.id
    cache = get_cache()
    cache_key = _cache_key(user_id, skip, limit, active_only)
    cached = cache.get(cache_key)
    if cached:
        return cached

    query = db.query(MonitoredWebsite).filter(MonitoredWebsite.user_id == user_id)
    if active_only:
        query = query.filter(MonitoredWebsite.is_active == True)
    total = query.count()
    websites = query.offset(skip).limit(limit).all()
    result = WebsiteList(websites=websites, total=total)
    cache.set(cache_key, result.model_dump(), ttl=60)
    return result


@router.get("/{website_id}", response_model=WebsiteResponse)
def get_website(
    website_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    website = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.id == website_id,
        MonitoredWebsite.user_id == current_user.id,
    ).first()
    if not website:
        raise HTTPException(status_code=404, detail=f"Website {website_id} not found")
    return website


@router.put("/{website_id}", response_model=WebsiteResponse)
def update_website(
    website_id: int,
    website_update: WebsiteUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    user_id = current_user.id
    website = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.id == website_id,
        MonitoredWebsite.user_id == user_id,
    ).first()
    if not website:
        raise HTTPException(status_code=404, detail=f"Website {website_id} not found")

    if website_update.monitoring_interval is not None:
        website.monitoring_interval = website_update.monitoring_interval
        if _scheduler:
            _scheduler.update_interval(
                task_id=f"website_{website_id}",
                new_interval=timedelta(seconds=website_update.monitoring_interval),
            )
    if website_update.is_active is not None:
        website.is_active = website_update.is_active

    db.commit()
    db.refresh(website)
    get_cache().delete_pattern(f"websites:list:{user_id}:*")
    return website


@router.delete("/{website_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_website(
    website_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    user_id = current_user.id
    website = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.id == website_id,
        MonitoredWebsite.user_id == user_id,
    ).first()
    if not website:
        raise HTTPException(status_code=404, detail=f"Website {website_id} not found")

    if _scheduler:
        _scheduler.remove_monitoring_task(f"website_{website_id}")

    db.delete(website)
    db.commit()
    get_cache().delete_pattern(f"websites:list:{user_id}:*")
    return None


@router.post("/{website_id}/check", status_code=status.HTTP_202_ACCEPTED)
def trigger_immediate_check(
    website_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    website = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.id == website_id,
        MonitoredWebsite.user_id == current_user.id,
    ).first()
    if not website:
        raise HTTPException(status_code=404, detail=f"Website {website_id} not found")

    if _scheduler:
        success = _scheduler.trigger_immediate_check(website.url)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to trigger check")
    else:
        MonitoringPipeline(db).execute_monitoring(website.url)

    return {"message": "Check triggered successfully"}
