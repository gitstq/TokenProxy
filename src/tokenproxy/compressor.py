"""
Prompt compressor that reduces token count by optimizing message history.
"""

import json
import logging
import re
from typing import Dict, Any, List, Tuple, Optional

logger = logging.getLogger(__name__)


class PromptCompressor:
    """
    Intelligent prompt compression engine for LLM API requests.

    Optimization strategies:
    1. System message deduplication - remove duplicate system instructions
    2. History truncation - keep only recent N messages
    3. Whitespace normalization - remove excessive whitespace
    4. Redundant context removal - detect and remove repeated content
    5. Code block deduplication - collapse identical code blocks
    """

    # Patterns for detecting redundant content
    _WHITESPACE_PATTERN = re.compile(r'\n{3,}', re.MULTILINE)
    _SPACE_PATTERN = re.compile(r' {2,}')
    _CODE_BLOCK_PATTERN = re.compile(r'```[\s\S]*?```', re.MULTILINE)

    def __init__(self, enabled: bool = True, max_history_messages: int = 20):
        """
        Initialize the prompt compressor.

        Args:
            enabled: Whether compression is enabled (default: True)
            max_history_messages: Maximum number of history messages to keep (default: 20)
        """
        self.enabled = enabled
        self.max_history_messages = max_history_messages
        self._compression_stats = {
            "total_compressed": 0,
            "total_saved_chars": 0,
        }

    def compress(self, chat_data: Dict[str, Any]) -> Tuple[Dict[str, Any], float]:
        """
        Compress a chat completion request.

        Args:
            chat_data: Parsed chat completion request data

        Returns:
            Tuple of (compressed_data, compression_ratio)
            compression_ratio is 0.0 if no compression was applied
        """
        if not self.enabled:
            return chat_data, 0.0

        original_size = len(json.dumps(chat_data))
        compressed = chat_data.copy()
        messages = compressed.get("messages", [])

        if not messages:
            return chat_data, 0.0

        original_messages = messages.copy()

        # Step 1: Deduplicate system messages
        messages = self._deduplicate_system_messages(messages)

        # Step 2: Truncate history if needed
        messages = self._truncate_history(messages)

        # Step 3: Normalize whitespace in messages
        messages = self._normalize_whitespace(messages)

        # Step 4: Remove redundant context
        messages = self._remove_redundant_context(messages)

        # Step 5: Deduplicate code blocks
        messages = self._deduplicate_code_blocks(messages)

        compressed["messages"] = messages

        # Calculate compression ratio
        compressed_size = len(json.dumps(compressed))
        if original_size > 0:
            ratio = (original_size - compressed_size) / original_size
        else:
            ratio = 0.0

        # Update stats
        if ratio > 0:
            self._compression_stats["total_compressed"] += 1
            self._compression_stats["total_saved_chars"] += (original_size - compressed_size)
            logger.debug(f"Prompt compressed: {original_size} -> {compressed_size} chars ({ratio:.1%})")

        return compressed, ratio

    def _deduplicate_system_messages(self, messages: List[Dict]) -> List[Dict]:
        """Remove duplicate system messages, keeping only the last occurrence."""
        if not messages:
            return messages

        seen_system = set()
        result = []
        # First pass: collect unique system messages
        for msg in messages:
            if msg.get("role") == "system":
                content = msg.get("content", "")
                content_hash = hash(content)
                if content_hash in seen_system:
                    continue
                seen_system.add(content_hash)
                result.append(msg)
            else:
                result.append(msg)

        return result

    def _truncate_history(self, messages: List[Dict]) -> List[Dict]:
        """Truncate message history, keeping system messages and recent messages."""
        if len(messages) <= self.max_history_messages:
            return messages

        # Always keep system messages
        system_msgs = [m for m in messages if m.get("role") == "system"]
        non_system_msgs = [m for m in messages if m.get("role") != "system"]

        # Keep the most recent non-system messages
        max_non_system = self.max_history_messages - len(system_msgs)
        if max_non_system < 1:
            max_non_system = 1

        kept_non_system = non_system_msgs[-max_non_system:]
        removed_count = len(non_system_msgs) - len(kept_non_system)

        if removed_count > 0:
            logger.debug(f"Truncated {removed_count} history messages")

        return system_msgs + kept_non_system

    def _normalize_whitespace(self, messages: List[Dict]) -> List[Dict]:
        """Normalize excessive whitespace in message content."""
        result = []
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, str):
                # Collapse multiple newlines
                content = self._WHITESPACE_PATTERN.sub('\n\n', content)
                # Collapse multiple spaces
                content = self._SPACE_PATTERN.sub(' ', content)
                # Strip leading/trailing whitespace
                content = content.strip()
                msg = {**msg, "content": content}
            result.append(msg)
        return result

    def _remove_redundant_context(self, messages: List[Dict]) -> List[Dict]:
        """Remove messages that are exact duplicates of adjacent messages."""
        if len(messages) <= 1:
            return messages

        result = [messages[0]]
        for i in range(1, len(messages)):
            prev_content = result[-1].get("content", "")
            curr_content = messages[i].get("content", "")
            # Skip if this message is identical to the previous one
            if prev_content == curr_content and messages[i].get("role") == result[-1].get("role"):
                logger.debug("Removed duplicate adjacent message")
                continue
            result.append(messages[i])
        return result

    def _deduplicate_code_blocks(self, messages: List[Dict]) -> List[Dict]:
        """Remove duplicate code blocks within the same message."""
        result = []
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, str):
                code_blocks = self._CODE_BLOCK_PATTERN.findall(content)
                if len(code_blocks) > 1:
                    seen = set()
                    duplicate_count = 0
                    new_content = content
                    for block in code_blocks:
                        if block in seen:
                            new_content = new_content.replace(block, '', 1)
                            duplicate_count += 1
                        else:
                            seen.add(block)
                    if duplicate_count > 0:
                        msg = {**msg, "content": new_content.strip()}
                        logger.debug(f"Removed {duplicate_count} duplicate code blocks")
            result.append(msg)
        return result

    @property
    def stats(self) -> Dict[str, Any]:
        """Get compression statistics."""
        return {
            "enabled": self.enabled,
            "max_history_messages": self.max_history_messages,
            "total_compressed": self._compression_stats["total_compressed"],
            "total_saved_chars": self._compression_stats["total_saved_chars"],
        }

    def reset_stats(self):
        """Reset compression statistics."""
        self._compression_stats = {
            "total_compressed": 0,
            "total_saved_chars": 0,
        }
