---
name: youtube-summarizer
description: >
  YouTube Summarizer & Q&A skill for OpenClaw.
  Send a YouTube URL to get a structured summary with key points, timestamps,
  and a core takeaway. Ask follow-up questions grounded in the video transcript.
  Supports English and Indian languages (Hindi, Tamil, Kannada, Telugu, Marathi).
user-invocable: true
---

# YouTube Summarizer & Q&A Skill

## Purpose
This skill allows OpenClaw to intelligently process YouTube videos by:
1. Fetching and caching the video transcript
2. Generating a structured AI summary
3. Answering contextual questions from the transcript

## Trigger Patterns
This skill activates when:
- The user sends a YouTube URL (youtube.com or youtu.be)
- The user asks a follow-up question after a video has been processed

## How to Use
1. Send any YouTube link — the bot will fetch and summarise it
2. Ask questions like "What did he say about pricing?"
3. Request language changes: "Summarize in Hindi" or "Explain in Kannada"

## Commands Available
- `/summary` — Show the video summary
- `/deepdive` — Detailed topic-by-topic analysis
- `/actionpoints` — Practical action items from the video
- `/language <name>` — Switch language (english, hindi, tamil, kannada, etc.)
- `/reset` — Clear the current session

## Supported Languages
- English (default)
- Hindi (हिंदी)
- Tamil (தமிழ்)
- Kannada (ಕನ್ನಡ)
- Telugu (తెలుగు)
- Marathi (मराठी)
- Bengali (বাংলা)
- Gujarati (ગુજરાતી)

## Architecture Notes
- Transcripts are fetched via `youtube-transcript-api` (no YouTube API key needed)
- Video title is fetched via the free YouTube oEmbed endpoint
- Transcript is chunked (12 000 chars/chunk) to stay within LLM context limits
- Q&A uses keyword-based retrieval to pick the most relevant chunk (zero-cost)
- Per-user sessions stored in memory with a rolling 10-message history window
- All AI calls use OpenAI (gpt-4o-mini by default, configurable)

## Running the Skill
```bash
# From the project directory
python bot.py
```

## Configuration
Set these in your `.env` file:
```
TELEGRAM_BOT_TOKEN=...
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4o-mini     # optional
MAX_TRANSCRIPT_CHARS=12000   # optional
```
