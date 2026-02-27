"""
Handles incoming YouTube links:
1. Validates the URL
2. Fetches transcript (with caching)
3. Generates and returns a structured summary
"""

from __future__ import annotations
import logging

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode, ChatAction

from utils.url_utils import extract_video_id
from utils.transcript import fetch_transcript, chunk_transcript
from utils.youtube_meta import fetch_title
from utils.ai import generate_summary
from utils.session import get_session, set_transcript, get_language

logger = logging.getLogger(__name__)


async def handle_youtube_link(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    url: str,
) -> None:
    chat_id = update.effective_chat.id
    session = get_session(chat_id)

    video_id = extract_video_id(url)
    if not video_id:
        await update.message.reply_text(
            "❌ Could not parse a valid YouTube video ID from your link.\n"
            "Please send a URL like `https://youtube.com/watch?v=XXXX`.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    # ── Cache hit ──────────────────────────────────────────────────────────────
    if session.get("video_id") == video_id and session.get("summary"):
        await update.message.reply_text(
            f"📦 *Using cached summary for this video:*\n\n{session['summary']}",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    # ── Typing indicator ───────────────────────────────────────────────────────
    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    processing_msg = await update.message.reply_text(
        "⏳ Fetching transcript… this may take a few seconds."
    )

    # ── Transcript fetch ───────────────────────────────────────────────────────
    try:
        transcript, lang_code = fetch_transcript(video_id)
    except RuntimeError as e:
        await processing_msg.edit_text(str(e))
        return

    title  = await fetch_title(video_id)
    chunks = chunk_transcript(transcript)
    set_transcript(chat_id, video_id, title, transcript, chunks)
    logger.info("Loaded %d chars | %d chunks | lang=%s | title=%s",
                len(transcript), len(chunks), lang_code, title)

    # ── Generate summary ───────────────────────────────────────────────────────
    await processing_msg.edit_text("🧠 Generating summary…")
    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)

    language = get_language(chat_id)
    try:
        summary = await generate_summary(transcript, title, language)
    except Exception as e:
        await processing_msg.edit_text(f"❌ AI error: {e}")
        return

    # Cache the summary
    session["summary"] = summary

    await processing_msg.delete()

    # Send summary (split if > 4096 chars — Telegram limit)
    for chunk in _split_message(summary):
        await update.message.reply_text(chunk, parse_mode=ParseMode.MARKDOWN)

    await update.message.reply_text(
        "💬 *You can now ask me anything about this video!*\n"
        "Use /help to see all commands.",
        parse_mode=ParseMode.MARKDOWN,
    )


# ── Helpers ────────────────────────────────────────────────────────────────────
def _split_message(text: str, limit: int = 4000) -> list[str]:
    if len(text) <= limit:
        return [text]
    parts = []
    while text:
        parts.append(text[:limit])
        text = text[limit:]
    return parts
