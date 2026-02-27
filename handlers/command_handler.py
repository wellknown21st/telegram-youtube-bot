"""
Bot slash-command handlers:
  /start       — welcome message
  /help        — full command list
  /summary     — show (or regenerate) summary for current video
  /deepdive    — detailed analysis
  /actionpoints — actionable takeaways
  /language    — set response language
  /reset       — clear session
"""

from __future__ import annotations
import logging

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode, ChatAction

from utils.session import get_session, reset_session, set_language, get_language
from utils.ai import generate_summary, generate_deepdive, generate_actionpoints
from config import SUPPORTED_LANGUAGES

logger = logging.getLogger(__name__)

WELCOME_TEXT = """
👋 *Welcome to YouTube AI Assistant!* 🎥🧠

I can help you:
• 📌 Summarise any YouTube video
• 💬 Answer questions from the video content
• 🌐 Reply in English or Indian languages (Hindi, Tamil, Kannada…)

*How to use:*
1️⃣ Send me a YouTube link
2️⃣ I'll summarise it for you
3️⃣ Ask me anything about the video!

Type /help to see all commands.
""".strip()

HELP_TEXT = """
📖 *Available Commands*

🎬 *Video*
Just paste any YouTube URL to get a summary!

📋 *Commands*
/summary — Show summary for current video
/deepdive — In-depth analysis and insights
/actionpoints — Actionable takeaways
/language <lang> — Change response language
/reset — Clear session and start fresh
/help — Show this message

🌐 *Languages*
Send "summarize in Hindi" or use /language hindi
Supported: English, Hindi, Tamil, Kannada, Telugu, Marathi, Bengali, Gujarati
""".strip()


# ── /start ─────────────────────────────────────────────────────────────────────
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(WELCOME_TEXT, parse_mode=ParseMode.MARKDOWN)


# ── /help ──────────────────────────────────────────────────────────────────────
async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, parse_mode=ParseMode.MARKDOWN)


# ── /summary ───────────────────────────────────────────────────────────────────
async def cmd_summary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    session = get_session(chat_id)

    if not session.get("transcript"):
        await update.message.reply_text("📹 Please send me a YouTube link first!")
        return

    # Force regeneration (respects current language)
    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    msg = await update.message.reply_text("🧠 Generating summary…")

    language = get_language(chat_id)
    try:
        summary = await generate_summary(
            session["transcript"], session["video_title"], language
        )
    except Exception as e:
        await msg.edit_text(f"❌ Error: {e}")
        return

    session["summary"] = summary
    await msg.edit_text(summary, parse_mode=ParseMode.MARKDOWN)


# ── /deepdive ──────────────────────────────────────────────────────────────────
async def cmd_deepdive(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    session = get_session(chat_id)

    if not session.get("transcript"):
        await update.message.reply_text("📹 Please send me a YouTube link first!")
        return

    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    msg = await update.message.reply_text("🔍 Performing deep dive analysis…")

    language = get_language(chat_id)
    try:
        result = await generate_deepdive(
            session["transcript"], session["video_title"], language
        )
    except Exception as e:
        await msg.edit_text(f"❌ Error: {e}")
        return

    await msg.edit_text(result, parse_mode=ParseMode.MARKDOWN)


# ── /actionpoints ──────────────────────────────────────────────────────────────
async def cmd_actionpoints(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    session = get_session(chat_id)

    if not session.get("transcript"):
        await update.message.reply_text("📹 Please send me a YouTube link first!")
        return

    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    msg = await update.message.reply_text("✅ Extracting action points…")

    language = get_language(chat_id)
    try:
        result = await generate_actionpoints(
            session["transcript"], session["video_title"], language
        )
    except Exception as e:
        await msg.edit_text(f"❌ Error: {e}")
        return

    await msg.edit_text(result, parse_mode=ParseMode.MARKDOWN)


# ── /language ──────────────────────────────────────────────────────────────────
async def cmd_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    args = context.args

    supported_list = ", ".join(lang.capitalize() for lang in SUPPORTED_LANGUAGES)

    if not args:
        current = get_language(chat_id)
        await update.message.reply_text(
            f"🌐 Current language: *{current}*\n\n"
            f"Usage: `/language <name>`\n"
            f"Supported: {supported_list}",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    lang_input = args[0].lower()
    if lang_input not in SUPPORTED_LANGUAGES:
        await update.message.reply_text(
            f"❌ *{args[0]}* is not supported yet.\n"
            f"Supported languages: {supported_list}",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    set_language(chat_id, lang_input.capitalize())
    await update.message.reply_text(
        f"✅ Language set to *{lang_input.capitalize()}*.\n"
        f"Future responses will be in {lang_input.capitalize()}!",
        parse_mode=ParseMode.MARKDOWN,
    )


# ── /reset ─────────────────────────────────────────────────────────────────────
async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    reset_session(chat_id)
    await update.message.reply_text(
        "🔄 Session cleared! Send me a new YouTube link to get started.",
    )
