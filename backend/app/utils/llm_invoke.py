"""
Shared LLM invocation helpers.

Goals:
- Prevent Gemini free-tier (15 req/min) bursts by enforcing a minimum interval.
- Retry transient rate-limit/server errors with bounded exponential backoff.
"""

from __future__ import annotations

import random
import threading
import time
from typing import Any, List

from app.config import settings


_gemini_lock = threading.Lock()
_gemini_last_call_ts = 0.0


def _looks_rate_limited(err: Exception) -> bool:
    msg = str(err).lower()
    return (
        "429" in msg
        or "rate limit" in msg
        or "resource_exhausted" in msg
        or "too many requests" in msg
        or "quota" in msg
    )


def _looks_quota_exhausted(err: Exception) -> bool:
    msg = str(err).lower()
    if "please retry" in msg or "retry in" in msg:
        return False
    return (
        "quota exceeded" in msg
        or "quota exhausted" in msg
        or "exceeded your current quota" in msg
    )


def _looks_transient(err: Exception) -> bool:
    msg = str(err).lower()
    # Quota exhaustion is NOT transient (it lasts for hours/days)
    if _looks_quota_exhausted(err):
        return False

    return (
        _looks_rate_limited(err)
        or "503" in msg
        or "service unavailable" in msg
        or "timeout" in msg
        or "temporarily" in msg
        or "connection" in msg
    )


def invoke_llm(llm: Any, messages: List[Any]) -> Any:
    """
    Invoke a LangChain chat model with:
    - provider-aware client-side pacing (Gemini)
    - retry/backoff for transient failures
    """
    provider = (settings.llm_provider or "").lower()

    # Gemini free tier is 15 req/min → ~4s per request. Keep some buffer.
    if provider == "gemini":
        min_interval_s = 5.0
        global _gemini_last_call_ts
        with _gemini_lock:
            now = time.time()
            wait = (_gemini_last_call_ts + min_interval_s) - now
            if wait > 0:
                time.sleep(wait)
            _gemini_last_call_ts = time.time()

    max_attempts = 3 if provider in {"gemini"} else 2
    base_delay = 1.5

    last_err: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return llm.invoke(messages)
        except Exception as e:  # noqa: BLE001 (broad: upstream client varies)
            last_err = e
            if attempt >= max_attempts or not _looks_transient(e):
                raise
            # Exponential backoff + jitter
            delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, 0.6)
            
            # Check for specific requested delays from Gemini (e.g. "retry in 59s")
            msg = str(e).lower()
            if "retry in " in msg:
                try:
                    import re
                    match = re.search(r"retry in (\d+)(?:\.\d+)?s", msg)
                    if match:
                        delay = max(delay, float(match.group(1)) + 1.0)
                except Exception:
                    pass
            
            time.sleep(delay)

    # Should never happen, but keep mypy happy
    if last_err:
        raise last_err
    raise RuntimeError("LLM invocation failed unexpectedly")

