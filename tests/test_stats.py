"""Tests for the statistics tracker module."""
import time
import pytest
from tokenproxy.stats import StatsTracker


class TestStatsTracker:
    """Test suite for StatsTracker."""

    def test_initial_state(self):
        """Test initial state of stats tracker."""
        tracker = StatsTracker()
        summary = tracker.get_summary()
        assert summary["requests"]["total"] == 0
        assert summary["cache"]["hits"] == 0
        assert summary["tokens"]["total_saved"] == 0

    def test_record_request(self):
        """Test recording a request."""
        tracker = StatsTracker()
        tracker.record_request(model="gpt-4", response_time=0.5,
                               input_tokens=100, output_tokens=50)
        summary = tracker.get_summary()
        assert summary["requests"]["total"] == 1
        assert summary["tokens"]["total_input"] == 100
        assert summary["tokens"]["total_output"] == 50
        assert "gpt-4" in summary["models"]

    def test_cache_hit_miss(self):
        """Test cache hit and miss recording."""
        tracker = StatsTracker()
        tracker.record_cache_hit(saved_tokens=100)
        tracker.record_cache_miss()
        tracker.record_cache_hit(saved_tokens=200)

        summary = tracker.get_summary()
        assert summary["cache"]["hits"] == 2
        assert summary["cache"]["misses"] == 1
        assert summary["cache"]["hit_rate"] > 0.6
        assert summary["tokens"]["saved_input"] == 300

    def test_compression_recording(self):
        """Test compression event recording."""
        tracker = StatsTracker()
        tracker.record_compression(original_tokens=1000, compressed_tokens=600)
        summary = tracker.get_summary()
        assert summary["compression"]["compressed_requests"] == 1
        assert summary["tokens"]["saved_input"] == 400

    def test_error_recording(self):
        """Test error recording."""
        tracker = StatsTracker()
        tracker.record_request()
        tracker.record_error()
        summary = tracker.get_summary()
        assert summary["requests"]["errors"] == 1
        assert summary["requests"]["error_rate"] > 0

    def test_reset(self):
        """Test resetting statistics."""
        tracker = StatsTracker()
        tracker.record_request(model="gpt-4", input_tokens=100)
        tracker.record_cache_hit(saved_tokens=50)
        tracker.reset()
        summary = tracker.get_summary()
        assert summary["requests"]["total"] == 0
        assert summary["cache"]["hits"] == 0
        assert summary["tokens"]["total_input"] == 0

    def test_response_time_tracking(self):
        """Test response time tracking."""
        tracker = StatsTracker()
        for i in range(5):
            tracker.record_request(response_time=float(i) * 0.1)
        summary = tracker.get_summary()
        assert summary["performance"]["avg_response_time_ms"] == pytest.approx(200.0)

    def test_uptime(self):
        """Test uptime tracking."""
        tracker = StatsTracker()
        time.sleep(0.1)
        summary = tracker.get_summary()
        assert summary["uptime_seconds"] >= 0.1

    def test_savings_percentage(self):
        """Test savings percentage calculation."""
        tracker = StatsTracker()
        tracker.record_request(input_tokens=100, output_tokens=50)
        tracker.record_cache_hit(saved_tokens=50)
        summary = tracker.get_summary()
        # saved=50, used=150, total=200, savings=25%
        assert summary["tokens"]["savings_percentage"] == pytest.approx(0.25)

    def test_concurrent_recording(self):
        """Test thread-safe concurrent recording."""
        import threading

        tracker = StatsTracker()
        errors = []

        def recorder():
            try:
                for _ in range(100):
                    tracker.record_request(model="gpt-4", input_tokens=10)
                    tracker.record_cache_hit(saved_tokens=5)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=recorder) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        summary = tracker.get_summary()
        assert summary["requests"]["total"] == 500
        assert summary["cache"]["hits"] == 500
