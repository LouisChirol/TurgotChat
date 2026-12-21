"""Extract user-visible text from Mistral chat responses.

Mistral 5 reasoning models return ``content`` as a list of typed chunks
(``thinking`` then ``text``). Older chat models still return a plain string.
Callers must use these helpers so internal reasoning never leaks into answers,
session history, or classifier parsing.
"""

from __future__ import annotations

from typing import Any

_THINKING_BLOCK_TYPES = frozenset({"thinking", "reasoning", "think"})
_VISIBLE_TEXT_BLOCK_TYPES = frozenset({"text", "output_text", "reference"})


def extract_visible_text(content: Any) -> str:
    """Return only the visible answer text from a model content payload."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(extract_visible_text(part) for part in content)
    if isinstance(content, dict):
        return _extract_from_block(content)
    if hasattr(content, "content") and not isinstance(content, (bytes, bytearray)):
        return extract_visible_text(content.content)

    block_type = str(getattr(content, "type", "") or "").lower()
    if block_type in _THINKING_BLOCK_TYPES:
        return ""
    text_attr = getattr(content, "text", None)
    if isinstance(text_attr, str):
        return text_attr
    return ""


def message_visible_text(message: Any) -> str:
    """Extract visible text from an LLM result, message, or raw content."""
    if message is None:
        return ""
    if hasattr(message, "content"):
        return extract_visible_text(message.content)
    return extract_visible_text(message)


def _extract_from_block(block: dict[str, Any]) -> str:
    block_type = str(block.get("type") or "").lower()
    if block_type in _THINKING_BLOCK_TYPES:
        return ""

    if block_type in _VISIBLE_TEXT_BLOCK_TYPES or (
        not block_type and isinstance(block.get("text"), str)
    ):
        text = block.get("text")
        return text if isinstance(text, str) else extract_visible_text(text)

    nested = block.get("content")
    if nested is not None:
        return extract_visible_text(nested)

    return ""
