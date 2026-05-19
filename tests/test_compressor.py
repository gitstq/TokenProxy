"""Tests for the prompt compressor module."""
import pytest
from tokenproxy.compressor import PromptCompressor


class TestPromptCompressor:
    """Test suite for PromptCompressor."""

    def _make_chat_data(self, messages):
        return {"model": "gpt-4", "messages": messages}

    def test_no_compression_when_disabled(self):
        """Test that compression is skipped when disabled."""
        compressor = PromptCompressor(enabled=False)
        data = self._make_chat_data([
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Hello"},
        ])
        result, ratio = compressor.compress(data)
        assert ratio == 0.0
        assert result == data

    def test_deduplicate_system_messages(self):
        """Test removal of duplicate system messages."""
        compressor = PromptCompressor(enabled=True)
        data = self._make_chat_data([
            {"role": "system", "content": "You are helpful."},
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Hello"},
        ])
        result, ratio = compressor.compress(data)
        system_msgs = [m for m in result["messages"] if m["role"] == "system"]
        assert len(system_msgs) == 1

    def test_truncate_history(self):
        """Test history truncation."""
        compressor = PromptCompressor(enabled=True, max_history_messages=3)
        messages = [{"role": "system", "content": "System"}]
        for i in range(10):
            messages.append({"role": "user", "content": f"Message {i}"})
            messages.append({"role": "assistant", "content": f"Reply {i}"})

        data = self._make_chat_data(messages)
        result, ratio = compressor.compress(data)
        assert len(result["messages"]) <= 3  # system + 2 most recent

    def test_normalize_whitespace(self):
        """Test whitespace normalization."""
        compressor = PromptCompressor(enabled=True, max_history_messages=100)
        data = self._make_chat_data([
            {"role": "user", "content": "Hello\n\n\n\n\nWorld"},
        ])
        result, ratio = compressor.compress(data)
        assert "\n\n\n" not in result["messages"][0]["content"]

    def test_remove_duplicate_adjacent(self):
        """Test removal of duplicate adjacent messages."""
        compressor = PromptCompressor(enabled=True, max_history_messages=100)
        data = self._make_chat_data([
            {"role": "user", "content": "Hello"},
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi"},
        ])
        result, ratio = compressor.compress(data)
        user_msgs = [m for m in result["messages"] if m["role"] == "user"]
        assert len(user_msgs) == 1

    def test_empty_messages(self):
        """Test handling of empty messages list."""
        compressor = PromptCompressor(enabled=True)
        data = self._make_chat_data([])
        result, ratio = compressor.compress(data)
        assert result["messages"] == []

    def test_stats_tracking(self):
        """Test that compression stats are tracked."""
        compressor = PromptCompressor(enabled=True)
        data = self._make_chat_data([
            {"role": "system", "content": "You are helpful."},
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Hello"},
        ])
        compressor.compress(data)
        stats = compressor.stats
        assert stats["total_compressed"] >= 0
        assert stats["enabled"] is True

    def test_reset_stats(self):
        """Test stats reset."""
        compressor = PromptCompressor(enabled=True)
        data = self._make_chat_data([
            {"role": "system", "content": "You are helpful."},
            {"role": "system", "content": "You are helpful."},
        ])
        compressor.compress(data)
        compressor.reset_stats()
        assert compressor.stats["total_compressed"] == 0

    def test_code_block_deduplication(self):
        """Test removal of duplicate code blocks."""
        compressor = PromptCompressor(enabled=True, max_history_messages=100)
        code = "```python\nprint('hello')\n```"
        data = self._make_chat_data([
            {"role": "assistant", "content": f"Here is the code:\n{code}\nAnd again:\n{code}"},
        ])
        result, ratio = compressor.compress(data)
        content = result["messages"][0]["content"]
        assert content.count("print('hello')") <= 1

    def test_preserves_non_string_content(self):
        """Test that non-string content is preserved."""
        compressor = PromptCompressor(enabled=True, max_history_messages=100)
        data = self._make_chat_data([
            {"role": "user", "content": [{"type": "text", "text": "Hello"}]},
        ])
        result, ratio = compressor.compress(data)
        assert isinstance(result["messages"][0]["content"], list)
