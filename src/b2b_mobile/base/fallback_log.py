"""Deferred fallback error logger; prints accumulated notes only when a test fails."""

from __future__ import annotations

import threading
from typing import List, Optional

_LOCK = threading.Lock()
_MESSAGES: List[str] = []


def record(tag: str, msg: str, exc: Optional[BaseException] = None) -> None:
    if not msg or not msg.strip():
        return
    prefix = tag.strip() if tag and tag.strip() else "[Fallback]"
    text = f"{prefix} ERROR: {msg}"
    if exc is not None:
        detail = str(exc).strip()
        text += f" -> {type(exc).__name__}" + (f": {detail}" if detail else "")
    with _LOCK:
        _MESSAGES.append(text)


def flush_if_failed(failed: bool) -> None:
    with _LOCK:
        snapshot = list(_MESSAGES)
        _MESSAGES.clear()
    if failed:
        for message in snapshot:
            print(message)
