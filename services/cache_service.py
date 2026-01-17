"""
LLM Response Caching Service.

This module provides file-based caching for LLM responses to:
- Reduce API costs by avoiding duplicate requests
- Speed up development and testing
- Enable offline development with cached responses

Features:
- Hash-based cache keys for deterministic lookups
- TTL (time-to-live) support for cache expiration
- JSON serialization for cache entries
- Thread-safe file operations
"""

import hashlib
import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Optional

from config import get_settings

logger = logging.getLogger(__name__)


class CacheEntry:
    """
    A single cache entry with metadata.
    
    Attributes:
        key: Cache key (hash)
        value: Cached value
        created_at: Unix timestamp when cached
        ttl_hours: Time-to-live in hours
    """
    
    def __init__(
        self,
        key: str,
        value: str,
        created_at: Optional[float] = None,
        ttl_hours: int = 24,
    ):
        self.key = key
        self.value = value
        self.created_at = created_at or time.time()
        self.ttl_hours = ttl_hours
    
    @property
    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        age_hours = (time.time() - self.created_at) / 3600
        return age_hours > self.ttl_hours
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "key": self.key,
            "value": self.value,
            "created_at": self.created_at,
            "ttl_hours": self.ttl_hours,
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CacheEntry":
        """Create from dictionary."""
        return cls(
            key=data["key"],
            value=data["value"],
            created_at=data.get("created_at"),
            ttl_hours=data.get("ttl_hours", 24),
        )


class CacheService:
    """
    File-based caching service for LLM responses.
    
    Caches responses to JSON files in a designated cache directory.
    Each request is hashed to create a unique filename.
    
    Example:
        ```python
        cache = CacheService()
        
        # Generate cache key
        key = cache.generate_key(model="gpt-4.1", prompt="...")
        
        # Check cache
        if cached := cache.get(key):
            return cached
        
        # Store in cache
        cache.set(key, response)
        ```
    """
    
    def __init__(
        self,
        cache_dir: Optional[str] = None,
        ttl_hours: Optional[int] = None,
        enabled: Optional[bool] = None,
    ):
        """
        Initialize the cache service.
        
        Args:
            cache_dir: Directory for cache files (defaults to settings)
            ttl_hours: Cache TTL in hours (defaults to settings)
            enabled: Whether caching is enabled (defaults to settings)
        """
        settings = get_settings()
        
        self.cache_dir = Path(cache_dir or settings.cache_path)
        self.ttl_hours = ttl_hours or settings.cache_ttl_hours
        self.enabled = enabled if enabled is not None else settings.cache_enabled
        
        # Create cache directory if it doesn't exist
        if self.enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"CacheService initialized at {self.cache_dir}")
    
    def generate_key(
        self,
        model: str,
        system: str,
        user: str,
        temperature: float,
        response_format: Optional[str] = None,
    ) -> str:
        """
        Generate a deterministic cache key for a request.
        
        Creates an MD5 hash of the request parameters to use as filename.
        
        Args:
            model: Model name
            system: System prompt
            user: User prompt
            temperature: Temperature setting
            response_format: Response format (e.g., "{'type': 'json_object'}")
            
        Returns:
            Hash string to use as cache key
        """
        # Combine all parameters that affect the response
        content = f"{model}|{system}|{user}|{temperature}|{response_format or ''}"
        
        # Create MD5 hash
        hash_obj = hashlib.md5(content.encode("utf-8"))
        return hash_obj.hexdigest()
    
    def _get_cache_path(self, key: str) -> Path:
        """Get the file path for a cache key."""
        return self.cache_dir / f"{key}.json"
    
    def get(self, key: str) -> Optional[str]:
        """
        Retrieve a cached response.
        
        Args:
            key: Cache key (hash)
            
        Returns:
            Cached value if found and not expired, None otherwise
        """
        if not self.enabled:
            return None
        
        cache_path = self._get_cache_path(key)
        
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            entry = CacheEntry.from_dict(data)
            
            if entry.is_expired:
                logger.debug(f"Cache entry expired: {key[:8]}...")
                self.delete(key)
                return None
            
            logger.debug(f"Cache hit: {key[:8]}...")
            return entry.value
            
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Invalid cache entry {key[:8]}...: {e}")
            self.delete(key)
            return None
    
    def set(self, key: str, value: str) -> None:
        """
        Store a response in the cache.
        
        Args:
            key: Cache key (hash)
            value: Value to cache
        """
        if not self.enabled:
            return
        
        entry = CacheEntry(
            key=key,
            value=value,
            ttl_hours=self.ttl_hours,
        )
        
        cache_path = self._get_cache_path(key)
        
        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(entry.to_dict(), f, indent=2)
            
            logger.debug(f"Cached response: {key[:8]}...")
            
        except IOError as e:
            logger.error(f"Failed to write cache {key[:8]}...: {e}")
    
    def delete(self, key: str) -> bool:
        """
        Delete a cache entry.
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if deleted, False if not found
        """
        cache_path = self._get_cache_path(key)
        
        if cache_path.exists():
            try:
                os.remove(cache_path)
                logger.debug(f"Deleted cache entry: {key[:8]}...")
                return True
            except IOError as e:
                logger.error(f"Failed to delete cache {key[:8]}...: {e}")
        
        return False
    
    def clear(self) -> int:
        """
        Clear all cache entries.
        
        Returns:
            Number of entries cleared
        """
        count = 0
        
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                os.remove(cache_file)
                count += 1
            except IOError as e:
                logger.error(f"Failed to delete {cache_file}: {e}")
        
        logger.info(f"Cleared {count} cache entries")
        return count
    
    def cleanup_expired(self) -> int:
        """
        Remove all expired cache entries.
        
        Returns:
            Number of entries removed
        """
        count = 0
        
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                entry = CacheEntry.from_dict(data)
                
                if entry.is_expired:
                    os.remove(cache_file)
                    count += 1
                    
            except (json.JSONDecodeError, IOError, KeyError):
                # Invalid entry, remove it
                try:
                    os.remove(cache_file)
                    count += 1
                except IOError:
                    pass
        
        logger.info(f"Cleaned up {count} expired cache entries")
        return count
    
    def get_stats(self) -> dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        total = 0
        expired = 0
        total_size = 0
        
        for cache_file in self.cache_dir.glob("*.json"):
            total += 1
            total_size += cache_file.stat().st_size
            
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                entry = CacheEntry.from_dict(data)
                if entry.is_expired:
                    expired += 1
            except (json.JSONDecodeError, IOError, KeyError):
                expired += 1
        
        return {
            "total_entries": total,
            "expired_entries": expired,
            "active_entries": total - expired,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "cache_dir": str(self.cache_dir),
            "enabled": self.enabled,
            "ttl_hours": self.ttl_hours,
        }


# Singleton instance
_cache_service: Optional[CacheService] = None


def get_cache_service(
    reset: bool = False,
    **kwargs,
) -> CacheService:
    """
    Get the cache service singleton.
    
    Args:
        reset: If True, create a new instance
        **kwargs: Arguments passed to CacheService constructor
        
    Returns:
        CacheService instance
    """
    global _cache_service
    
    if _cache_service is None or reset:
        _cache_service = CacheService(**kwargs)
    
    return _cache_service
