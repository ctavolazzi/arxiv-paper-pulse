"""Scaffold for WebSocket audio adapters used with RealtimeAgent."""

from __future__ import annotations

from typing import Dict, Optional


def build_websocket_audio_adapter(
    *,
    url: Optional[str] = None,
    sample_rate: int = 16000,
) -> Dict[str, object]:
    """Return configuration details for a WebSocket audio adapter."""

    return {
        "type": "websocket_audio",
        "url": url or "wss://example.com/audio",
        "sample_rate": sample_rate,
    }


__all__ = ["build_websocket_audio_adapter"]


