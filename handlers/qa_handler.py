"""
Handles follow-up Q&A questions after a video has been loaded.
"""

from __future__ import annotations
import logging

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode, ChatAction

from utils.session import get_session, add_history, get_language
from utils.retrieval import best_chunk
from utils.ai import answer_question

logger = logging.getLogger(__name__)

# Language change triggers
_LANG_TRIGGERS = {
    "hindi": ["hindi", "हिंदी", "in hindi", "summarize in hindi"],
    "tamil": ["tamil", "தமிழ்", "in tamil"],
    "kannada": ["kannada", "ಕನ್ನಡ", "in kannada"],
    "telugu": ["telugu", "తెలుగు", "in telugu"],
    "marathi": ["marathi", "मराठी", "in marathi"],
    "bengali": ["bengali", "বাংলা", "in bengali"],
    "gujarati": ["gujarati", "ગુજરાતી", "in gujarati"],
    "english": ["english", "in english", "switch to english"],
}


async def handle_question(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    question: str,
) -> None:
    chat_id = update.effective_chat.id
    session = get_session(chat_id)

    if not session.get("transcript"):
        await update.message.reply_text(
            "📹 Please send me a YouTube link first so I can load the video for you!",
        )
        return

    # ── Detect language switch requests ───────────────────────────────────────
    q_lower = question.lower()
    for lang_key, triggers in _LANG_TRIGGERS.items():
        if any(t in q_lower for t in triggers):
            from utils.session import set_language
            set_language(chat_id, lang_key.capitalize())
            await update.message.reply_text(
                f"🌐 Language switched to *{lang_key.capitalize()}*. "
                f"Ask your question and I'll answer in {lang_key.capitalize()}!",
                parse_mode=ParseMode.MARKDOWN,
            )
            return

    # ── Retrieve best chunk ───────────────────────────────────────────────────
    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)

    chunks  = session.get("chunks", [session.get("transcript", "")])
    chunk   = best_chunk(question, chunks)
    history = session.get("history", [])
    lang    = get_language(chat_id)
    title   = session.get("video_title", "the video")

    # ── Call AI ───────────────────────────────────────────────────────────────
    try:
        answer = await answer_question(question, chunk, history, title, lang)
    except Exception as e:
        logger.error("AI error: %s", e)
        await update.message.reply_text(f"❌ Something went wrong: {e}")
        return

    # ── Update history ────────────────────────────────────────────────────────
    add_history(chat_id, "user",      question)
    add_history(chat_id, "assistant", answer)

    await update.message.reply_text(answer, parse_mode=ParseMode.MARKDOWN)
