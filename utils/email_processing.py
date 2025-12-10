"""Email processing utilities."""

import re
from typing import Optional


def clean_email_body(body: str, max_length: Optional[int] = None) -> str:
    """
    Clean HTML tags and excessive whitespace from email body.

    Args:
        body: Raw email body content
        max_length: Optional maximum length to truncate to

    Returns:
        Cleaned email body text
    """
    if not body:
        return ""

    # Remove HTML tags
    cleaned = re.sub(r"<[^>]+>", " ", body)
    # Remove excessive whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Truncate if max_length is specified
    if max_length and len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rsplit(" ", 1)[0] + "..."

    return cleaned


def truncate_text(text: str, max_length: int) -> str:
    """
    Truncate text to maximum length, preserving word boundaries.

    Args:
        text: Text to truncate
        max_length: Maximum length in characters

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length].rsplit(" ", 1)[0] + "..."


def calculate_max_tokens(max_length: int, chars_per_token: int = 4) -> int:
    """
    Calculate max tokens based on desired character length.

    Args:
        max_length: Desired maximum length in characters
        chars_per_token: Average characters per token (default: 4)

    Returns:
        Maximum tokens
    """
    return min(max_length // chars_per_token, 200)

