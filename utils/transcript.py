"""
Transcript fetching with error handling and chunking.
Compatible with youtube-transcript-api >= 1.0.0

Strategy
--------
1. Try fetching manually-created English captions (most accurate).
2. Fall back to any manually-created caption in any language.
3. Fall back to auto-generated English captions.
4. Fall back to any auto-generated caption available.
5. As a last resort, use api.fetch() which auto-picks the best available.

In v1.x the API changed:
- Call as an instance:  api = YouTubeTranscriptApi()
- Entries are objects:  entry.text, entry.start, entry.duration  (NOT dicts)
- Direct fetch:         api.fetch(video_id, languages=['en'])
"""

from __future__ import annotations
import logging
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    NoTranscriptFound,
)
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    VideoUnavailable,
    CouldNotRetrieveTranscript,
)
from config import MAX_TRANSCRIPT_CHARS

logger = logging.getLogger(__name__)

CHUNK_SIZE = MAX_TRANSCRIPT_CHARS  # characters per chunk

# Shared API instance (lightweight, stateless)
_api = YouTubeTranscriptApi()


def fetch_transcript(video_id: str) -> tuple[str, str]:
    """
    Returns (full_text, language_code).
    full_text has lines like:  [MM:SS] snippet text
    Raises RuntimeError with a user-friendly message on failure.
    """
    # ── Step 1: list all available transcripts ─────────────────────────────────
    try:
        transcript_list = _api.list(video_id)
    except VideoUnavailable:
        raise RuntimeError("❌ This video is unavailable or private.")
    except TranscriptsDisabled:
        raise RuntimeError(
            "❌ Captions are disabled for this video by the owner."
        )
    except Exception as e:
        raise RuntimeError(
            f"❌ Could not reach YouTube. Check your internet connection.\n`{e}`"
        )

    # ── Step 2: pick the best transcript by priority ───────────────────────────
    chosen   = None
    lang_used = "unknown"

    # Priority 1: manual English
    try:
        chosen    = transcript_list.find_manually_created_transcript(["en"])
        lang_used = chosen.language_code
        logger.info("Using manual EN transcript")
    except NoTranscriptFound:
        pass

    # Priority 2: any manual transcript
    if chosen is None:
        manual = transcript_list._manually_created_transcripts
        if manual:
            chosen    = next(iter(manual.values()))
            lang_used = chosen.language_code
            logger.info("Using manual transcript: %s", lang_used)

    # Priority 3: auto-generated English
    if chosen is None:
        try:
            chosen    = transcript_list.find_generated_transcript(["en"])
            lang_used = chosen.language_code
            logger.info("Using auto-generated EN transcript")
        except NoTranscriptFound:
            pass

    # Priority 4: any auto-generated transcript
    if chosen is None:
        generated = transcript_list._generated_transcripts
        if generated:
            chosen    = next(iter(generated.values()))
            lang_used = chosen.language_code
            logger.info("Using auto-generated transcript: %s", lang_used)

    # Priority 5: api.fetch() with no language filter (last resort)
    if chosen is None:
        logger.info("Falling back to api.fetch() with no language filter")
        try:
            fetched   = _api.fetch(video_id)
            lang_used = fetched.language_code
            return _snippets_to_text(fetched), lang_used
        except Exception as e:
            raise RuntimeError(
                f"❌ No captions found for this video.\n`{e}`"
            )

    # ── Step 3: download the chosen transcript ─────────────────────────────────
    try:
        fetched = chosen.fetch()
        logger.info(
            "Fetched %d snippets in language '%s'", len(fetched), lang_used
        )
    except CouldNotRetrieveTranscript as e:
        raise RuntimeError(f"❌ Could not download transcript: {e}")
    except Exception as e:
        raise RuntimeError(
            f"❌ Unexpected error downloading transcript: {e}"
        )

    return _snippets_to_text(fetched), lang_used


# ── Chunking ───────────────────────────────────────────────────────────────────

def chunk_transcript(full_text: str) -> list[str]:
    """
    Split the transcript into overlapping chunks of ~CHUNK_SIZE characters.
    Overlap ensures context isn't lost at chunk boundaries.
    """
    if len(full_text) <= CHUNK_SIZE:
        return [full_text]

    overlap = CHUNK_SIZE // 6
    chunks: list[str] = []
    start = 0
    while start < len(full_text):
        end = start + CHUNK_SIZE
        chunks.append(full_text[start:end])
        start = end - overlap
    return chunks


# ── Helpers ────────────────────────────────────────────────────────────────────

def _snippets_to_text(fetched) -> str:
    """
    Convert a FetchedTranscript (v1.x) or list of dicts (legacy) to plain text.
    Handles both .text attribute (v1.x) and ['text'] dict key (v0.x).
    """
    lines = []
    for entry in fetched:
        # v1.x: FetchedTranscriptSnippet objects with .text / .start
        if hasattr(entry, "text"):
            text  = (entry.text or "").replace("\n", " ").strip()
            start = entry.start
        else:
            # Fallback for dict-style entries (v0.x)
            text  = (entry.get("text", "") or "").replace("\n", " ").strip()
            start = entry.get("start", 0)

        if text:
            lines.append(f"[{_fmt_time(start)}] {text}")

    return "\n".join(lines)


def _fmt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
