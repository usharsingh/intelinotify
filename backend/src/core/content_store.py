"""
Content Store for managing versioned snapshots.
Handles storage and retrieval of website content snapshots.
"""
from typing import Optional, List
from sqlalchemy.orm import Session
from datetime import datetime
import hashlib
import logging

from ..models.snapshot import Snapshot
from ..models.website import MonitoredWebsite

logger = logging.getLogger(__name__)


class ContentStore:
    """Manages versioned content snapshots in the database."""
    
    def __init__(self, db: Session):
        """
        Initialize ContentStore.
        
        Args:
            db: Database session
        """
        self.db = db
    
    def save_snapshot(
        self,
        url_or_id: any,
        content: str,
        metadata: Optional[dict] = None
    ) -> Snapshot:
        """
        Save a new content snapshot.
        
        Args:
            url_or_id: Website URL (str) or website ID (int)
            content: Content to store
            metadata: Optional metadata about the snapshot
            
        Returns:
            Created Snapshot object
        """
        try:
            # Get website_id from URL or use directly if it's an ID
            if isinstance(url_or_id, str):
                website = self.db.query(MonitoredWebsite).filter(
                    MonitoredWebsite.url == url_or_id
                ).first()
                if not website:
                    raise ValueError(f"Website not found: {url_or_id}")
                website_id = website.id
            else:
                website_id = url_or_id
            
            # Calculate content hash
            content_hash = self._calculate_hash(content)
            
            # Get previous snapshot
            previous_snapshot = self.get_latest_snapshot(website_id)
            previous_snapshot_id = previous_snapshot.id if previous_snapshot else None
            
            # Create new snapshot
            snapshot = Snapshot(
                website_id=website_id,
                content=content,
                content_hash=content_hash,
                previous_snapshot_id=previous_snapshot_id,
                snapshot_metadata=metadata or {}
            )
            
            self.db.add(snapshot)
            self.db.commit()
            self.db.refresh(snapshot)
            
            logger.info(f"Saved snapshot {snapshot.id} for website {website_id}")
            return snapshot
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error saving snapshot: {e}")
            raise
    
    def get_latest_snapshot(self, website_id: int) -> Optional[Snapshot]:
        """
        Get the most recent snapshot for a website.
        
        Args:
            website_id: ID of the monitored website
            
        Returns:
            Latest Snapshot or None if no snapshots exist
        """
        return (
            self.db.query(Snapshot)
            .filter(Snapshot.website_id == website_id)
            .order_by(Snapshot.created_at.desc())
            .first()
        )
    
    def get_snapshot_by_id(self, snapshot_id: int) -> Optional[Snapshot]:
        """
        Get a specific snapshot by ID.
        
        Args:
            snapshot_id: ID of the snapshot
            
        Returns:
            Snapshot or None if not found
        """
        return self.db.query(Snapshot).filter(Snapshot.id == snapshot_id).first()
    
    def get_snapshots_for_website(
        self,
        website_id: int,
        limit: int = 10
    ) -> List[Snapshot]:
        """
        Get recent snapshots for a website.
        
        Args:
            website_id: ID of the monitored website
            limit: Maximum number of snapshots to return
            
        Returns:
            List of Snapshot objects
        """
        return (
            self.db.query(Snapshot)
            .filter(Snapshot.website_id == website_id)
            .order_by(Snapshot.created_at.desc())
            .limit(limit)
            .all()
        )
    
    def has_content_changed(self, website_id: int, new_content: str) -> bool:
        """
        Check if content has changed since last snapshot.
        
        Args:
            website_id: ID of the monitored website
            new_content: New content to compare
            
        Returns:
            True if content has changed, False otherwise
        """
        latest_snapshot = self.get_latest_snapshot(website_id)
        
        if not latest_snapshot:
            return True  # No previous snapshot, so it's a change
        
        new_hash = self._calculate_hash(new_content)
        return new_hash != latest_snapshot.content_hash
    
    def _calculate_hash(self, content: str) -> str:
        """
        Calculate SHA-256 hash of content.
        
        Args:
            content: Content to hash
            
        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    
    def get_snapshots_by_url(self, url: str, limit: int = 10) -> List[Snapshot]:
        """
        Get recent snapshots for a website by URL.
        
        Args:
            url: Website URL
            limit: Maximum number of snapshots to return
            
        Returns:
            List of Snapshot objects
        """
        website = self.db.query(MonitoredWebsite).filter(
            MonitoredWebsite.url == url
        ).first()
        
        if not website:
            return []
        
        return self.get_snapshots_for_website(website.id, limit)
