"""Tests for the semantic cache module."""
import time
import pytest
from tokenproxy.cache import SemanticCache


class TestSemanticCache:
    """Test suite for SemanticCache."""

    def test_basic_get_set(self):
        """Test basic get and set operations."""
        cache = SemanticCache(max_size=10, ttl=60)
        assert cache.get("key1") is None

        cache.set("key1", b"response1")
        assert cache.get("key1") == b"response1"

    def test_cache_miss(self):
        """Test cache miss returns None."""
        cache = SemanticCache(max_size=10, ttl=60)
        result = cache.get("nonexistent")
        assert result is None

    def test_lru_eviction(self):
        """Test LRU eviction when max_size is reached."""
        cache = SemanticCache(max_size=3, ttl=60)
        cache.set("key1", b"response1")
        cache.set("key2", b"response2")
        cache.set("key3", b"response3")

        # Adding a 4th entry should evict the oldest (key1)
        cache.set("key4", b"response4")
        assert cache.get("key1") is None
        assert cache.get("key2") == b"response2"
        assert cache.get("key3") == b"response3"
        assert cache.get("key4") == b"response4"

    def test_ttl_expiration(self):
        """Test TTL-based expiration."""
        cache = SemanticCache(max_size=10, ttl=1)
        cache.set("key1", b"response1")
        assert cache.get("key1") == b"response1"

        time.sleep(1.1)
        assert cache.get("key1") is None

    def test_delete(self):
        """Test deleting a cache entry."""
        cache = SemanticCache(max_size=10, ttl=60)
        cache.set("key1", b"response1")
        assert cache.delete("key1") is True
        assert cache.get("key1") is None
        assert cache.delete("key1") is False

    def test_clear(self):
        """Test clearing all cache entries."""
        cache = SemanticCache(max_size=10, ttl=60)
        cache.set("key1", b"response1")
        cache.set("key2", b"response2")
        cache.clear()
        assert cache.size == 0

    def test_cleanup_expired(self):
        """Test cleaning up expired entries."""
        cache = SemanticCache(max_size=10, ttl=1)
        cache.set("key1", b"response1")
        cache.set("key2", b"response2")

        time.sleep(1.1)
        removed = cache.cleanup_expired()
        assert removed == 2
        assert cache.size == 0

    def test_hit_rate(self):
        """Test cache hit rate calculation."""
        cache = SemanticCache(max_size=10, ttl=60)
        assert cache.hit_rate == 0.0

        cache.set("key1", b"response1")
        cache.get("key1")  # hit
        cache.get("key2")  # miss
        cache.get("key1")  # hit

        assert cache.hit_rate == pytest.approx(2 / 3)

    def test_stats(self):
        """Test cache statistics."""
        cache = SemanticCache(max_size=100, ttl=300)
        cache.set("key1", b"response1")
        cache.get("key1")
        cache.get("key2")

        stats = cache.stats
        assert stats["size"] == 1
        assert stats["max_size"] == 100
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["ttl"] == 300

    def test_large_response(self):
        """Test caching large responses."""
        cache = SemanticCache(max_size=10, ttl=60)
        large_response = b"x" * 10_000_000  # 10MB
        cache.set("key1", large_response)
        assert cache.get("key1") == large_response

    def test_concurrent_access(self):
        """Test thread-safe concurrent access."""
        import threading

        cache = SemanticCache(max_size=100, ttl=60)
        errors = []

        def writer(thread_id):
            try:
                for i in range(100):
                    cache.set(f"key_{thread_id}_{i}", f"response_{i}".encode())
            except Exception as e:
                errors.append(e)

        def reader(thread_id):
            try:
                for i in range(100):
                    cache.get(f"key_{thread_id}_{i}")
            except Exception as e:
                errors.append(e)

        threads = []
        for t_id in range(5):
            threads.append(threading.Thread(target=writer, args=(t_id,)))
            threads.append(threading.Thread(target=reader, args=(t_id,)))

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
