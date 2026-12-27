"""The only place that talks to the AI provider (Groq free tier, no paid fallback)."""
import logging
import time

import httpx2

from app.config import get_settings

log = logging.getLogger("uvicorn.error")
URL = "https://api.groq.com/openai/v1/chat/completions"
_blocked_until: dict[str, float] = {}  # per model, set when the free quota says "slow down"


def ask_ai(system: str, user: str, *, max_tokens: int = 300, timeout: float = 3.0,
           model: str | None = None) -> str | None:
    """Return the model's reply, or None if AI is unavailable. Never raises."""
    settings = get_settings()
    model = model or settings.groq_model
    if not settings.groq_api_key or time.monotonic() < _blocked_until.get(model, 0):
        return None
    try:
        response = httpx2.post(
            URL, timeout=timeout,
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json={"model": model, "temperature": 0.2,
                  "reasoning_effort": "none" if model.startswith("qwen/") else "low",
                  "max_completion_tokens": max_tokens,
                  "messages": [{"role": "system", "content": system},
                               {"role": "user", "content": user}]},
        )
        if response.status_code == 429:
            _blocked_until[model] = time.monotonic() + float(response.headers.get("retry-after", 30))
        if response.status_code != 200:
            log.warning("AI request failed with status %s", response.status_code)
            return None
        return (response.json()["choices"][0]["message"]["content"] or "").strip() or None
    except Exception as exc:  # timeouts, network, odd responses
        log.warning("AI request failed: %s", type(exc).__name__)
        return None
