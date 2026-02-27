"""
Session store — keeps per-user / per-chat state in memory.

Stored per chat_id:
  - transcript: str          — full raw transcript text (cached)
  - video_title: str         — title of the current video
  - video_id: str            — YouTube video ID
  - summary: str             — cached summary (English)
  - language: str            — user's preferred response language
  - history: list[dict]      — last N OpenAI message dicts for QA context
  - chunks: list[str]        — transcript split into model-friendly chunks
"""

from __future__ import annotations
from typing import Any
from config import SESSION_HISTORY_LIMIT, DEFAULT_LANGUAGE

# {chat_id: {...}}
_store: dict[int, dict[str, Any]] = {}


def get_session(chat_id: int) -> dict[str, Any]:
    if chat_id not in _store:
        _store[chat_id] = _empty_session()
    return _store[chat_id]


def reset_session(chat_id: int) -> None:
    _store[chat_id] = _empty_session()


def set_transcript(chat_id: int, video_id: str, title: str,
                   transcript: str, chunks: list[str]) -> None:
    s = get_session(chat_id)
    s["video_id"]    = video_id
    s["video_title"] = title
    s["transcript"]  = transcript
    s["chunks"]      = chunks
    s["summary"]     = ""        # reset so it's re-generated on demand
    s["history"]     = []        # fresh convo when video changes


def add_history(chat_id: int, role: str, content: str) -> None:
    s = get_session(chat_id)
    s["history"].append({"role": role, "content": content})
    # Rolling window — keep only the last N pairs
    max_msgs = SESSION_HISTORY_LIMIT * 2
    if len(s["history"]) > max_msgs:
        s["history"] = s["history"][-max_msgs:]


def set_language(chat_id: int, lang: str) -> None:
    get_session(chat_id)["language"] = lang


def get_language(chat_id: int) -> str:
    return get_session(chat_id).get("language", DEFAULT_LANGUAGE)


# ── Internal ───────────────────────────────────────────────────────────────────
def _empty_session() -> dict[str, Any]:
    return {
        "video_id":    None,
        "video_title": None,
        "transcript":  None,
        "chunks":      [],
        "summary":     "",
        "language":    DEFAULT_LANGUAGE,
        "history":     [],
    }
