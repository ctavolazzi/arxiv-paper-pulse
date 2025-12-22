"""Scaffold for WebRTC integration notes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class WebRTCConfig:
    signaling_url: str
    stun_servers: list[str]
    turn_servers: list[str]


def build_webrtc_adapter(
    *,
    signaling_url: str,
    stun_servers: list[str] | None = None,
    turn_servers: list[str] | None = None,
) -> WebRTCConfig:
    """Return a configuration dataclass that can be consumed by demos."""

    return WebRTCConfig(
        signaling_url=signaling_url,
        stun_servers=stun_servers or ["stun:stun.l.google.com:19302"],
        turn_servers=turn_servers or [],
    )


__all__ = ["WebRTCConfig", "build_webrtc_adapter"]


