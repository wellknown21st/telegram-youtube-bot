"""
Ollama (local LLM) wrapper — summary generation and Q&A.
Uses the OpenAI-compatible API that Ollama exposes at http://localhost:11434/v1
All calls are async-compatible via asyncio.to_thread.
"""

from __future__ import annotations
import asyncio
import logging
from openai import OpenAI

import config
from config import SUPPORTED_LANGUAGES

logger = logging.getLogger(__name__)

# Ollama exposes an OpenAI-compatible REST API — we just change base_url.
# The api_key value is a placeholder; Ollama ignores it.
_client = OpenAI(
    base_url=config.OLLAMA_BASE_URL,
    api_key=config.OPENAI_API_KEY,  # "ollama" — not validated by Ollama
)


# ── Language helper ────────────────────────────────────────────────────────────
def lang_instruction(language: str) -> str:
    key = language.lower()
    return SUPPORTED_LANGUAGES.get(key, f"Respond in {language}.")


# ── Summary ────────────────────────────────────────────────────────────────────
async def generate_summary(
    transcript: str,
    video_title: str,
    language: str = "English",
) -> str:
    """Return a structured summary of the video using the first CHUNK_SIZE chars."""
    lang = lang_instruction(language)
    prompt_transcript = transcript[:config.MAX_TRANSCRIPT_CHARS]

    system_msg = f"""You are an expert video summarizer and research assistant.
{lang}

Given a YouTube video transcript (with timestamps), produce a structured summary
using EXACTLY this Markdown format:

🎥 **{{Video Title}}**

📌 **Key Points**
1. …
2. …
3. …
4. …
5. …

⏱ **Important Timestamps**
- [MM:SS] – Topic or highlight
- [MM:SS] – Topic or highlight
- [MM:SS] – Topic or highlight

🧠 **Core Takeaway**
One or two sentences capturing the single most important insight.

Rules:
- Be concise and informative.
- Only include information present in the transcript — no hallucinations.
- Replace {{Video Title}} with the actual video title given by the user.
"""

    user_msg = f"Video Title: {video_title}\n\nTranscript:\n{prompt_transcript}"

    def _call() -> str:
        resp = _client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user",   "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=1200,
        )
        return resp.choices[0].message.content.strip()

    return await asyncio.to_thread(_call)


# ── Deep Dive ──────────────────────────────────────────────────────────────────
async def generate_deepdive(transcript: str, video_title: str, language: str = "English") -> str:
    lang = lang_instruction(language)
    prompt_transcript = transcript[:config.MAX_TRANSCRIPT_CHARS]

    system_msg = f"""You are a deep-dive analyst.
{lang}
Analyse the YouTube transcript and provide a detailed breakdown:

📚 **Deep Dive Analysis — {{Video Title}}**

🔍 **Detailed Topic Breakdown**
- Explain each major concept discussed

💡 **Expert Insights**
- Surface non-obvious conclusions from the content

📊 **Data Points & Evidence Mentioned**
- List any statistics, studies, or evidence cited

❓ **Unanswered Questions**
- What did the video leave open / not address fully?

Replace {{Video Title}} with the actual title. Be thorough but grounded in the transcript only.
"""
    user_msg = f"Video Title: {video_title}\n\nTranscript:\n{prompt_transcript}"

    def _call() -> str:
        resp = _client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user",   "content": user_msg},
            ],
            temperature=0.4,
            max_tokens=1600,
        )
        return resp.choices[0].message.content.strip()

    return await asyncio.to_thread(_call)


# ── Action Points ──────────────────────────────────────────────────────────────
async def generate_actionpoints(transcript: str, video_title: str, language: str = "English") -> str:
    lang = lang_instruction(language)
    prompt_transcript = transcript[:config.MAX_TRANSCRIPT_CHARS]

    system_msg = f"""You are a practical advisor.
{lang}
From the transcript, extract clear, actionable steps a viewer can implement RIGHT NOW.

✅ **Action Points — {{Video Title}}**

🚀 **Immediate Actions (do today)**
1. …

📅 **Short-term Actions (this week)**
1. …

🎯 **Long-term Strategy**
1. …

Replace {{Video Title}} with the actual title. Ground every point in the transcript.
"""
    user_msg = f"Video Title: {video_title}\n\nTranscript:\n{prompt_transcript}"

    def _call() -> str:
        resp = _client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user",   "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=1000,
        )
        return resp.choices[0].message.content.strip()

    return await asyncio.to_thread(_call)


# ── Q&A ────────────────────────────────────────────────────────────────────────
async def answer_question(
    question: str,
    relevant_chunk: str,
    history: list[dict],
    video_title: str,
    language: str = "English",
) -> str:
    lang = lang_instruction(language)

    system_msg = f"""You are a precise Q&A assistant for a YouTube video.
{lang}
You have access to a relevant excerpt of the video transcript.
Answer ONLY based on what the transcript says.
If the answer is not present in the transcript, respond with:
"⚠️ This topic is not covered in the video."

Video Title: {video_title}

Transcript excerpt:
{relevant_chunk}
"""

    messages = [{"role": "system", "content": system_msg}]
    messages += history  # rolling conversation history
    messages.append({"role": "user", "content": question})

    def _call() -> str:
        resp = _client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=800,
        )
        return resp.choices[0].message.content.strip()

    return await asyncio.to_thread(_call)
