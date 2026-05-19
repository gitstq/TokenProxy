"""
Statistics tracker for monitoring token savings and proxy performance.
"""

import time
import threading
import logging
from typing import Dict, Any, List, Optional
from collections import deque

logger = logging.getLogger(__name__)


class StatsTracker:
    """
    Real-time statistics tracker for TokenProxy.

    Tracks:
    - Request counts (total, cached, compressed)
    - Token savings (estimated)
    - Response times
    - Error rates
    - Per-endpoint statistics
    """

    def __init__(self, max_history: int = 1000):
        """
        Initialize the stats tracker.

        Args:
            max_history: Maximum number of recent requests to keep in history
        """
        self.start_time = time.time()
        self._lock = threading.Lock()

        # Counters
        self._total_requests = 0
        self._cache_hits = 0
        self._cache_misses = 0
        self._compressed_requests = 0
        self._errors = 0

        # Token tracking
        self._total_input_tokens = 0
        self._total_output_tokens = 0
        self._saved_input_tokens = 0
        self._saved_output_tokens = 0

        # Timing
        self._response_times: deque = deque(maxlen=max_history)
        self._request_timestamps: deque = deque(maxlen=max_history)

        # Per-model stats
        self._model_stats: Dict[str, Dict[str, Any]] = {}

    def record_request(self, model: str = "unknown", response_time: float = 0,
                       input_tokens: int = 0, output_tokens: int = 0):
        """Record a completed request."""
        with self._lock:
            self._total_requests += 1
            self._total_input_tokens += input_tokens
            self._total_output_tokens += output_tokens
            self._response_times.append(response_time)
            self._request_timestamps.append(time.time())

            if model not in self._model_stats:
                self._model_stats[model] = {
                    "requests": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                }
            self._model_stats[model]["requests"] += 1
            self._model_stats[model]["input_tokens"] += input_tokens
            self._model_stats[model]["output_tokens"] += output_tokens

    def record_cache_hit(self, saved_tokens: int = 0):
        """Record a cache hit."""
        with self._lock:
            self._cache_hits += 1
            self._saved_input_tokens += saved_tokens

    def record_cache_miss(self):
        """Record a cache miss."""
        with self._lock:
            self._cache_misses += 1

    def record_compression(self, original_tokens: int, compressed_tokens: int):
        """Record a compression event."""
        with self._lock:
            self._compressed_requests += 1
            saved = original_tokens - compressed_tokens
            if saved > 0:
                self._saved_input_tokens += saved

    def record_error(self):
        """Record an error."""
        with self._lock:
            self._errors += 1

    def get_summary(self) -> Dict[str, Any]:
        """Get a comprehensive statistics summary."""
        with self._lock:
            uptime = time.time() - self.start_time
            total_saved = self._saved_input_tokens + self._saved_output_tokens
            total_used = self._total_input_tokens + self._total_output_tokens

            # Calculate rates
            requests_per_minute = 0
            if uptime > 0:
                recent = [t for t in self._request_timestamps if time.time() - t < 60]
                requests_per_minute = len(recent)

            avg_response_time = 0
            if self._response_times:
                avg_response_time = sum(self._response_times) / len(self._response_times)

            cache_hit_rate = 0
            total_cache_ops = self._cache_hits + self._cache_misses
            if total_cache_ops > 0:
                cache_hit_rate = self._cache_hits / total_cache_ops

            savings_percentage = 0
            if total_used + total_saved > 0:
                savings_percentage = total_saved / (total_used + total_saved)

            return {
                "uptime_seconds": round(uptime, 1),
                "requests": {
                    "total": self._total_requests,
                    "per_minute": requests_per_minute,
                    "errors": self._errors,
                    "error_rate": round(self._errors / max(self._total_requests, 1), 4),
                },
                "cache": {
                    "hits": self._cache_hits,
                    "misses": self._cache_misses,
                    "hit_rate": round(cache_hit_rate, 4),
                },
                "compression": {
                    "compressed_requests": self._compressed_requests,
                    "compression_rate": round(
                        self._compressed_requests / max(self._total_requests, 1), 4
                    ),
                },
                "tokens": {
                    "total_input": self._total_input_tokens,
                    "total_output": self._total_output_tokens,
                    "saved_input": self._saved_input_tokens,
                    "saved_output": self._saved_output_tokens,
                    "total_saved": total_saved,
                    "savings_percentage": round(savings_percentage, 4),
                },
                "performance": {
                    "avg_response_time_ms": round(avg_response_time * 1000, 2),
                },
                "models": dict(self._model_stats),
            }

    def reset(self):
        """Reset all statistics."""
        with self._lock:
            self.start_time = time.time()
            self._total_requests = 0
            self._cache_hits = 0
            self._cache_misses = 0
            self._compressed_requests = 0
            self._errors = 0
            self._total_input_tokens = 0
            self._total_output_tokens = 0
            self._saved_input_tokens = 0
            self._saved_output_tokens = 0
            self._response_times.clear()
            self._request_timestamps.clear()
            self._model_stats.clear()
