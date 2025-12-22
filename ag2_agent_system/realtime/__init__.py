"""RealtimeAgent scaffolds and documentation stubs."""

from .websocket import build_websocket_audio_adapter
from .webrtc import build_webrtc_adapter
from .twilio import build_twilio_adapter

__all__ = [
    "build_websocket_audio_adapter",
    "build_webrtc_adapter",
    "build_twilio_adapter",
]


