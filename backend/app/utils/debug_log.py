from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, Optional


_LOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "debug-af31ea.log",
)


def log_event(
    *,
    hypothesisId: str,
    runId: str,
    location: str,
    message: str,
    data: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Append a single NDJSON line to debug-af31ea.log.
    DO NOT log secrets (API keys, tokens, passwords, PII).
    """
    payload: Dict[str, Any] = {
        "sessionId": "af31ea",
        "hypothesisId": hypothesisId,
        "runId": runId,
        "location": location,
        "message": message,
        "data": data or {},
        "timestamp": int(time.time() * 1000),
    }
    try:
        with open(_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        # Never crash app due to debug logging
        pass

