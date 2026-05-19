"""
Semantic cache for LLM API responses.
Uses SHA-256 hashing for exact match and supports TTL-based expiration.
"""

import time
import json
import logging
import threading
from typing import Optional, Dict, Any
from collections import OrderedDict

logger = logging.getLogger(__name__)


class SemanticCache:
    """
    LRU cache with TTL support for LLM API responses.

    Features:
    - LRU eviction policy when max_size is reached
    - TTL-based expiration for stale entries
    - Thread-safe operations
    - Configurable max size and TTL
    """

    def __init__(self, max_size: int = 1000, ttl: int = 300):
        """
        Initialize the semantic cache.

        Args:
            max_size: Maximum number of cached entries (default: 1000)
            ttl: Time-to-live in seconds for each cache entry (default: 300)
        """
        self.max_size = max_size
        self.ttl = ttl
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._lock = threading.Lock()
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[bytes]:
        """
        Retrieve a cached response by key.

        Args:
            key: Cache key (SHA-256 hash)

        Returns:
            Cached response body or None if not found/expired
        """
        with self._lock:
            if key not in self._cache:
                self._misses += 1
                return None

            entry = self._cache[key]

            # Check TTL expiration
            if time.time() - entry["timestamp"] > self.ttl:
                del self._cache[key]
                self._misses += 1
                logger.debug(f"Cache expired for key: {key[:16]}...")
                return None

            # Move to end (most recently used)
            self._cache.move_to_end(key)
            self._hits += 1
            logger.debug(f"Cache hit for key: {key[:16]}...")
            return entry["response"]

    def set(self, key: str, response: bytes):
        """
        Store a response in the cache.

        Args:
            key: Cache key (SHA-256 hash)
            response: Response body to cache
        """
        with self._lock:
            # Evict oldest entry if at capacity
            if len(self._cache) >= self.max_size and key not in self._cache:
                evicted_key, _ = self._cache.popitem(last=False)
                logger.debug(f"Cache eviction: {evicted_key[:16]}...")

            self._cache[key] = {
                "response": response,
                "timestamp": time.time(),
                "size": len(response),
            }
            self._cache.move_to_end(key)
            logger.debug(f"Cached response: {key[:16]}... ({len(response)} bytes)")

    def delete(self, key: str) -> bool:
        """
        Delete a specific cache entry.

        Args:
            key: Cache key to delete

        Returns:
            True if entry was found and deleted, False otherwise
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def clear(self):
        """Clear all cache entries."""
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"Cache cleared: {count} entries removed")

    def cleanup_expired(self) -> int:
        """
        Remove all expired entries from the cache.

        Returns:
            Number of entries removed
        """
        with self._lock:
            now = time.time()
            expired_keys = [
                key for key, entry in self._cache.items()
                if now - entry["timestamp"] > self.ttl
            ]
            for key in expired_keys:
                del self._cache[key]
            if expired_keys:
                logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
            return len(expired_keys)

    @property
    def size(self) -> int:
        """Current number of entries in cache."""
        with self._lock:
            return len(self._cache)

    @property
    def hit_rate(self) -> float:
        """Cache hit rate (0.0 to 1.0)."""
        total = self._hits + self._misses
        if total == 0:
            return 0.0
        return self._hits / total

    @property
    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_size = sum(entry["size"] for entry in self._cache.values())
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(self.hit_rate, 4),
                "total_bytes": total_size,
                "ttl": self.ttl,
            }
