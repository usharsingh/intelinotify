"""Snapshot and change history API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional
import logging

from ..database import get_db
from ..models.snapshot import Snapshot
from ..models.change import Change
from ..models.feature import FeatureVector
from ..models.classification import Classification
from ..models.website import MonitoredWebsite
from ..schemas.snapshot import SnapshotResponse, SnapshotDetail, SnapshotList
from ..schemas.change import ChangeResponse, ChangeDetail, ChangeList
from ..core.cache import get_cache
from .auth import require_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["snapshots", "changes"])


@router.get("/websites/{website_id}/snapshots", response_model=SnapshotList)
def get_website_snapshots(
    website_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    """Get snapshot history for a website."""
    website = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.id == website_id,
        MonitoredWebsite.user_id == current_user.id,
    ).first()
    if not website:
        raise HTTPException(status_code=404, detail=f"Website {website_id} not found")

    query = db.query(Snapshot).filter(Snapshot.website_id == website_id).order_by(Snapshot.created_at.desc())
    total = query.count()
    snapshots = query.offset(skip).limit(limit).all()
    result = SnapshotList(snapshots=snapshots, total=total)
    cache = get_cache()
    cache.set(f"snapshots:{website_id}:{skip}:{limit}", result.model_dump(), ttl=60)
    return result


@router.get("/snapshots/{snapshot_id}", response_model=SnapshotDetail)
def get_snapshot(
    snapshot_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    """Get a specific snapshot with full content."""
    snapshot = db.query(Snapshot).filter(Snapshot.id == snapshot_id).first()
    if not snapshot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Snapshot {snapshot_id} not found")

    # Verify ownership
    website = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.id == snapshot.website_id,
        MonitoredWebsite.user_id == current_user.id,
    ).first()
    if not website:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return snapshot


@router.get("/websites/{website_id}/changes", response_model=ChangeList)
def get_website_changes(
    website_id: int,
    skip: int = 0,
    limit: int = 50,
    priority: Optional[str] = Query(None, regex="^(HIGH|MEDIUM|LOW)$"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    website = db.query(MonitoredWebsite).filter(
        MonitoredWebsite.id == website_id,
        MonitoredWebsite.user_id == current_user.id,
    ).first()
    if not website:
        raise HTTPException(status_code=404, detail=f"Website {website_id} not found")
    
    # Build query
    query = db.query(
        Change,
        Classification.priority_level,
        Classification.confidence
    ).join(
        Snapshot, Change.current_snapshot_id == Snapshot.id
    ).outerjoin(
        FeatureVector, Change.id == FeatureVector.change_id
    ).outerjoin(
        Classification, FeatureVector.id == Classification.feature_vector_id
    ).filter(
        Snapshot.website_id == website_id
    )
    
    # Apply filters
    if priority:
        query = query.filter(Classification.priority_level == priority)
    
    if start_date:
        query = query.filter(Change.created_at >= start_date)
    
    if end_date:
        query = query.filter(Change.created_at <= end_date)
    
    query = query.order_by(Change.created_at.desc())
    
    # Only cache when no filters applied
    cache = get_cache()
    use_cache = not priority and not start_date and not end_date
    cache_key = f"changes:{website_id}:{skip}:{limit}"
    if use_cache:
        cached = cache.get(cache_key)
        if cached:
            return cached

    total = query.count()
    results = query.offset(skip).limit(limit).all()
    
    # Format response
    changes = []
    for change, priority_level, confidence in results:
        change_dict = {
            "id": change.id,
            "current_snapshot_id": change.current_snapshot_id,
            "previous_snapshot_id": change.previous_snapshot_id,
            "change_type": change.change_type,
            "old_sentence": change.old_sentence,
            "new_sentence": change.new_sentence,
            "position": change.position,
            "created_at": change.created_at,
            "priority_level": priority_level,
            "confidence": confidence
        }
        changes.append(ChangeResponse(**change_dict))
    
    result = ChangeList(changes=changes, total=total)
    if use_cache:
        cache.set(cache_key, result.model_dump(), ttl=60)
    return result


@router.get("/snapshots/diff")
def get_snapshot_diff(
    snapshot1: int,
    snapshot2: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    """Return sentence-level diff between two snapshots."""
    import difflib

    s1 = db.query(Snapshot).filter(Snapshot.id == snapshot1).first()
    s2 = db.query(Snapshot).filter(Snapshot.id == snapshot2).first()

    if not s1 or not s2:
        raise HTTPException(status_code=404, detail="One or both snapshots not found")

    # Verify ownership via website
    for snap in (s1, s2):
        website = db.query(MonitoredWebsite).filter(
            MonitoredWebsite.id == snap.website_id,
            MonitoredWebsite.user_id == current_user.id,
        ).first()
        if not website:
            raise HTTPException(status_code=403, detail="Access denied")

    lines1 = (s1.extracted_text or "").splitlines()
    lines2 = (s2.extracted_text or "").splitlines()

    diff = list(difflib.unified_diff(lines1, lines2, lineterm="", n=3))

    # Build structured diff for frontend
    hunks = []
    for line in diff:
        if line.startswith("+++") or line.startswith("---") or line.startswith("@@"):
            continue
        if line.startswith("+"):
            hunks.append({"type": "added", "text": line[1:]})
        elif line.startswith("-"):
            hunks.append({"type": "removed", "text": line[1:]})
        else:
            hunks.append({"type": "context", "text": line[1:] if line.startswith(" ") else line})

    return {
        "snapshot1_id": snapshot1,
        "snapshot2_id": snapshot2,
        "snapshot1_date": s1.captured_at,
        "snapshot2_date": s2.captured_at,
        "diff": hunks,
        "total_added": sum(1 for h in hunks if h["type"] == "added"),
        "total_removed": sum(1 for h in hunks if h["type"] == "removed"),
    }


@router.get("/changes/{change_id}", response_model=ChangeDetail)
def get_change_detail(
    change_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_user),
):
    """Get detailed information about a specific change."""
    result = db.query(
        Change,
        FeatureVector,
        Classification
    ).outerjoin(
        FeatureVector, Change.id == FeatureVector.change_id
    ).outerjoin(
        Classification, FeatureVector.id == Classification.feature_vector_id
    ).filter(
        Change.id == change_id
    ).first()

    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Change {change_id} not found")

    change, feature_vector, classification = result

    # Verify ownership via snapshot → website
    snapshot = db.query(Snapshot).filter(Snapshot.id == change.current_snapshot_id).first()
    if snapshot:
        website = db.query(MonitoredWebsite).filter(
            MonitoredWebsite.id == snapshot.website_id,
            MonitoredWebsite.user_id == current_user.id,
        ).first()
        if not website:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    # Build detailed response
    detail = {
        "id": change.id,
        "current_snapshot_id": change.current_snapshot_id,
        "previous_snapshot_id": change.previous_snapshot_id,
        "change_type": change.change_type,
        "old_sentence": change.old_sentence,
        "new_sentence": change.new_sentence,
        "position": change.position,
        "created_at": change.created_at,
        "similarity_score": feature_vector.similarity_score if feature_vector else None,
        "keyword_matches": feature_vector.keyword_matches if feature_vector else None,
        "change_length": feature_vector.change_length if feature_vector else None,
        "position_ratio": feature_vector.position_ratio if feature_vector else None,
        "priority_level": classification.priority_level if classification else None,
        "confidence": classification.confidence if classification else None,
        "is_important": classification.is_important if classification else None
    }
    
    return ChangeDetail(**detail)
