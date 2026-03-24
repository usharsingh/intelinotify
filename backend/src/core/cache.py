"""Redis caching layer for frequently accessed data."""
import json
import logging
from typing import Any, Optional
from functools import wraps

import redis

from ..config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# TTL constants (seconds)
TTL_SHORT = 60        # 1 min  — snapshots list, changes list
TTL_MEDIUM = 300      # 5 min  — website list, notifications
TTL_LONG = 3600       # 1 hour — ML metrics, config


class CacheService:
    """Thin wrapper around Redis with JSON serialisation."""

    def __init__(self):
        try:
            self._client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            self._client.ping()
            self._available = True
            logger.info("Redis cache connected")
        except Exception as e:
            self._available = False
            logger.warning(f"Redis unavailable, caching disabled: {e}")

    # ── Low-level ────────────────────────────────────────────────────────────

    def get(self, key: str) -> Optional[Any]:
        if not self._available:
            return None
        try:
            raw = self._client.get(key)
            return json.loads(raw) if raw else None
        except Exception as e:
            logger.debug(f"Cache get error [{key}]: {e}")
            return None

    def set(self, key: str, value: Any, ttl: int = TTL_MEDIUM) -> bool:
        if not self._available:
            return False
        try:
            self._client.setex(key, ttl, json.dumps(value, default=str))
            return True
        except Exception as e:
            logger.debug(f"Cache set error [{key}]: {e}")
            return False

    def delete(self, key: str) -> bool:
        if not self._available:
            return False
        try:
            self._client.delete(key)
            return True
        except Exception as e:
            logger.debug(f"Cache delete error [{key}]: {e}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a glob pattern."""
        if not self._available:
            return 0
        try:
            keys = self._client.keys(pattern)
            if keys:
                return self._client.delete(*keys)
            return 0
        except Exception as e:
            logger.debug(f"Cache delete_pattern error [{pattern}]: {e}")
            return 0

    # ── Domain helpers ────────────────────────────────────────────────────────

    def get_websites(self) -> Optional[Any]:
        return self.get("websites:all")

    def set_websites(self, data: Any) -> bool:
        return self.set("websites:all", data, TTL_MEDIUM)

    def invalidate_websites(self):
        self.delete("websites:all")

    def get_snapshots(self, website_id: int) -> Optional[Any]:
        return self.get(f"snapshots:{website_id}")

    def set_snapshots(self, website_id: int, data: Any) -> bool:
        return self.set(f"snapshots:{website_id}", data, TTL_SHORT)

    def invalidate_snapshots(self, website_id: int):
        self.delete(f"snapshots:{website_id}")

    def get_changes(self, website_id: int) -> Optional[Any]:
        return self.get(f"changes:{website_id}")

    def set_changes(self, website_id: int, data: Any) -> bool:
        return self.set(f"changes:{website_id}", data, TTL_SHORT)

    def invalidate_changes(self, website_id: int):
        self.delete(f"changes:{website_id}")

    def get_ml_metrics(self) -> Optional[Any]:
        return self.get("ml:metrics")

    def set_ml_metrics(self, data: Any) -> bool:
        return self.set("ml:metrics", data, TTL_LONG)

    def invalidate_ml_metrics(self):
        self.delete("ml:metrics")


# Singleton
_cache: Optional[CacheService] = None


def get_cache() -> CacheService:
    global _cache
    if _cache is None:
        _cache = CacheService()
    return _cache
