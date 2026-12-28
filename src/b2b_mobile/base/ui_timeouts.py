"""Timeout scaling helpers for slow VM/emulator environments."""

from __future__ import annotations

from b2b_mobile.base import config_loader


def factor() -> float:
    return config_loader.get_float("ui.timeoutFactor", 1.0)


def scale(timeout_sec: float) -> float:
    floor_sec = config_loader.get_float("ui.minProbeMs", 0.0) / 1000.0
    return max(timeout_sec * factor(), floor_sec)


def poll(fallback_sec: float) -> float:
    floor_sec = config_loader.get_float("ui.pollIntervalMs", 0.0) / 1000.0
    return max(fallback_sec, floor_sec)
