"""
Telegram YouTube Summarizer & Q&A Bot
Built with python-telegram-bot + OpenAI + youtube-transcript-api
"""

import logging
import asyncio
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from telegram import Update

from config import TELEGRAM_BOT_TOKEN
from handlers.youtube_handler import handle_youtube_link
from handlers.qa_handler import handle_question
from handlers.command_handler import (
    cmd_start,
    cmd_help,
    cmd_summary,
    cmd_deepdive,
    cmd_actionpoints,
    cmd_language,
    cmd_reset,
)
from utils.url_utils import is_youtube_url

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ── Router ─────────────────────────────────────────────────────────────────────
async def route_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Route every plain text message: YouTube URL → summarize, else → Q&A."""
    text = (update.message.text or "").strip()

    if is_youtube_url(text):
        await handle_youtube_link(update, context, text)
    else:
        await handle_question(update, context, text)


# ── Main ───────────────────────────────────────────────────────────────────────
def main() -> None:
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start",        cmd_start))
    app.add_handler(CommandHandler("help",         cmd_help))
    app.add_handler(CommandHandler("summary",      cmd_summary))
    app.add_handler(CommandHandler("deepdive",     cmd_deepdive))
    app.add_handler(CommandHandler("actionpoints", cmd_actionpoints))
    app.add_handler(CommandHandler("language",     cmd_language))
    app.add_handler(CommandHandler("reset",        cmd_reset))

    # Generic text
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, route_message))

    logger.info("🦞 Bot is running…")
    app.run_polling()


if __name__ == "__main__":
    main()
