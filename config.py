"""
Central configuration — reads from .env via python-dotenv.
Copy .env.example to .env and fill in your keys before running.
Now uses a local Ollama LLM instead of OpenAI — no API key required!
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Required ───────────────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN: str = os.environ["TELEGRAM_BOT_TOKEN"]

# ── Ollama (local LLM) settings ────────────────────────────────────────────────
# Ollama runs locally — no API key needed.
# Make sure Ollama is running: `ollama serve`
# And the model is pulled:    `ollama pull llama3.2`
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL:    str = os.getenv("OLLAMA_MODEL", "llama3.2")

# Aliases so the rest of the codebase stays unchanged
OPENAI_API_KEY: str = "ollama"   # Ollama does not require a real key
OPENAI_MODEL:   str = OLLAMA_MODEL

# Maximum transcript characters sent to the model in one shot.
# Long videos are chunked; only the most-relevant chunk is used for Q&A.
MAX_TRANSCRIPT_CHARS: int = int(os.getenv("MAX_TRANSCRIPT_CHARS", "12000"))

# How many QA messages to keep in per-user session memory
SESSION_HISTORY_LIMIT: int = int(os.getenv("SESSION_HISTORY_LIMIT", "10"))

# Default language for responses
DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "English")

# Supported languages (display name → prompt instruction)
SUPPORTED_LANGUAGES: dict[str, str] = {
    "english":  "Respond in English.",
    "hindi":    "Respond entirely in Hindi (Devanagari script).",
    "tamil":    "Respond entirely in Tamil script.",
    "kannada":  "Respond entirely in Kannada script.",
    "telugu":   "Respond entirely in Telugu script.",
    "marathi":  "Respond entirely in Marathi (Devanagari script).",
    "bengali":  "Respond entirely in Bengali script.",
    "gujarati": "Respond entirely in Gujarati script.",
}
