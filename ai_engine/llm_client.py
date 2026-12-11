"""Gemini client with bounded retries for transient API failures."""
import logging
import os
import re
import time
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv(_PROJECT_ROOT / "backend" / ".env")

logger = logging.getLogger(__name__)
_RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


def _sanitized_error(exc: Exception) -> str:
    message = str(getattr(exc, "message", "") or exc)
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        message = message.replace(key, "[REDACTED]")
    message = re.sub(r"(?i)AIza[0-9A-Za-z_-]{20,}", "[REDACTED_API_KEY]", message)
    message = re.sub(
        r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;}'\"]+",
        r"\1[REDACTED]",
        message,
    )
    message = re.sub(
        r"(?i)(x-goog-api-key|api[_ -]?key|[?&]key)\s*[:=]\s*[^,\s}'\"]+",
        r"\1=[REDACTED]",
        message,
    )
    return " ".join(message.split())[:600]


@lru_cache(maxsize=1)
def get_client():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    placeholder_prefixes = ("your-", "your_", "replace-", "replace_", "changeme", "placeholder")
    if not key or key.lower().startswith(placeholder_prefixes):
        raise RuntimeError("GEMINI_API_KEY is missing or configured with a placeholder. Configure your local .env.")
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: python -m pip install -r requirements.txt") from exc
    return genai.Client(api_key=key)

def get_model_name():
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    if not model:
        raise RuntimeError("GEMINI_MODEL is missing. Set a model available to your account.")
    return model


def generate_text(prompt: str, *, max_attempts: int | None = None) -> str:
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    attempts = max_attempts or int(os.getenv("GEMINI_MAX_ATTEMPTS", "4"))
    attempts = max(1, min(attempts, 6))
    delays = [2, 4, 8, 16, 30]
    for attempt in range(attempts):
        try:
            response = get_client().models.generate_content(
                model=get_model_name(), contents=prompt
            )
            try:
                result = getattr(response, "text", None)
            except (AttributeError, ValueError):
                result = None
            if not result:
                candidates = getattr(response, "candidates", None) or []
                if candidates:
                    content = getattr(candidates[0], "content", None)
                    parts = getattr(content, "parts", None) or []
                    texts = [getattr(part, "text", None) for part in parts]
                    result = "\n".join(text for text in texts if text)
            if not result or not str(result).strip():
                raise RuntimeError("LLM returned an empty response.")
            return str(result).strip()
        except Exception as exc:
            code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            message = str(exc).lower()
            if code is None:
                for status in _RETRYABLE_STATUS:
                    if str(status) in message:
                        code = status
                        break
            transient = code in _RETRYABLE_STATUS or any(
                marker in message for marker in ("high demand", "temporarily unavailable", "rate limit", "resource exhausted")
            )
            if not transient or attempt >= attempts - 1:
                logger.error(
                    "Gemini request failed status=%s error=%s",
                    code if code is not None else "unknown",
                    _sanitized_error(exc),
                )
                raise
            wait = delays[min(attempt, len(delays)-1)]
            logger.warning(
                "Gemini request transient failure (%s); retrying in %s seconds.",
                code or type(exc).__name__,
                wait,
            )
            time.sleep(wait)
