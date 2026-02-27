"""
Helper: fetch the YouTube video title without youtube-dl.
Uses YouTube's oEmbed endpoint (no API key required).
Falls back gracefully to video ID if the request fails.
"""

from __future__ import annotations
import asyncio
import logging
import httpx

logger = logging.getLogger(__name__)

OEMBED_URL = "https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json"


async def fetch_title(video_id: str) -> str:
    """Return the YouTube video title or a fallback string."""
    url = OEMBED_URL.format(vid=video_id)
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
            return data.get("title", f"Video ({video_id})")
    except Exception as exc:
        logger.warning("Could not fetch title for %s: %s", video_id, exc)
        return f"Video ({video_id})"
