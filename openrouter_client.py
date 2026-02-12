"""Simple OpenRouter client helper.

Reads API key from OPENROUTER_API_KEY environment variable and sends a small
chat completion request to the OpenRouter endpoint using the Deepseek model.

This module provides a single function `fetch_deepseek_explanation` which
returns a short text explanation or raises an exception on error.
"""
import os
import requests
from typing import Optional

OPENROUTER_URL = "https://api.openrouter.ai/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("OPENROUTER_MODEL", "deepseek")


def fetch_deepseek_explanation(original: dict, alternative: dict, model: Optional[str] = None, timeout: int = 10) -> str:
    """Call OpenRouter Deepseek model to produce an explanation for an alternative.

    Returns the model's text output. Raises RuntimeError on failure.
    """
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set")

    model_to_use = model or DEFAULT_MODEL

    # Build a concise prompt describing the original request and the candidate
    prompt = (
        "You are an assistant that explains scheduling alternatives concisely.\n\n"
        "Original event:\n"
        f"  Title: {original.get('title')}\n"
        f"  Club: {original.get('club')}\n"
        f"  Date/Time: {original.get('start')} - {original.get('end')}\n"
        f"  Venue: {original.get('venue')}\n"
        f"  Attendance: {original.get('expected_attendance')}\n\n"
        "Alternative suggestion:\n"
        f"  Date/Time: {alternative.get('start')} - {alternative.get('end')}\n"
        f"  Venue: {alternative.get('venue')}\n\n"
        "Provide a short explanation (1-3 sentences) describing why this alternative is a good option,"
        "mention time/venue tradeoffs, and any soft constraint notes. Use plain text."
    )

    payload = {
        "model": model_to_use,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2,
        "max_tokens": 256
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    resp = requests.post(OPENROUTER_URL, json=payload, headers=headers, timeout=timeout)
    if resp.status_code != 200:
        raise RuntimeError(f"OpenRouter API error {resp.status_code}: {resp.text}")

    data = resp.json()

    # OpenRouter returns choices similar to chat/completions
    try:
        text = data['choices'][0]['message']['content']
    except Exception:
        # Fallback: try older shape
        text = data.get('choices', [{}])[0].get('text', '')

    return text.strip()
