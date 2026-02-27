"""
Simple keyword-based retrieval for Q&A.

For each question we score all transcript chunks and return
the most relevant one.  This keeps latency low and avoids
sending the entire transcript (which may not fit in the context window).

Design decision: keyword overlap scoring instead of embeddings
→ Zero extra cost, zero latency overhead, good-enough for grounded Q&A.
Embeddings can be swapped in here later for better semantic search.
"""

from __future__ import annotations
import re
from collections import Counter

# Common stop-words to filter out before scoring
_STOPWORDS = {
    "a","an","the","is","it","in","on","at","to","of","and","or","but",
    "for","with","this","that","was","are","be","been","being","have",
    "has","had","do","does","did","will","would","could","should","may",
    "might","shall","can","not","no","so","if","as","by","from","i","you",
    "he","she","we","they","me","him","her","us","them","my","your","his",
    "her","our","their","its","what","which","who","whom","when","where",
    "why","how","about","more","some","any","all","each","there",
}


def _tokenise(text: str) -> Counter:
    tokens = re.findall(r"[a-z]+", text.lower())
    return Counter(t for t in tokens if t not in _STOPWORDS)


def best_chunk(question: str, chunks: list[str]) -> str:
    """Return the transcript chunk most relevant to the question."""
    if not chunks:
        return ""
    if len(chunks) == 1:
        return chunks[0]

    q_tokens = _tokenise(question)
    if not q_tokens:
        return chunks[0]

    best_idx   = 0
    best_score = -1

    for idx, chunk in enumerate(chunks):
        c_tokens = _tokenise(chunk)
        # Score = number of shared unique terms (weighted by question term frequency)
        score = sum(min(q_tokens[t], c_tokens[t]) for t in q_tokens if t in c_tokens)
        if score > best_score:
            best_score = score
            best_idx   = idx

    return chunks[best_idx]
