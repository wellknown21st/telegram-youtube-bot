"""URL utility helpers."""

import re
from urllib.parse import urlparse, parse_qs

# Regex that matches most YouTube URL forms
_YT_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.|m\.)?(?:youtube\.com/watch\?.*v=|youtu\.be/|"
    r"youtube\.com/shorts/|youtube\.com/embed/)([A-Za-z0-9_\-]{11})",
    re.IGNORECASE,
)


def is_youtube_url(text: str) -> bool:
    """Return True if the text contains a recognisable YouTube URL."""
    return bool(_YT_PATTERN.search(text))


def extract_video_id(url: str) -> str | None:
    """Extract the 11-character video ID from any YouTube URL form."""
    m = _YT_PATTERN.search(url)
    return m.group(1) if m else None
