"""Twilio Voice adapter scaffolding."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class TwilioConfig:
    account_sid: str
    auth_token: str
    twiml_app_sid: str
    phone_number: Optional[str] = None


def build_twilio_adapter(
    account_sid: str,
    auth_token: str,
    twiml_app_sid: str,
    *,
    phone_number: Optional[str] = None,
) -> TwilioConfig:
    """Return a configuration object suitable for Twilio voice demos."""

    return TwilioConfig(
        account_sid=account_sid,
        auth_token=auth_token,
        twiml_app_sid=twiml_app_sid,
        phone_number=phone_number,
    )


__all__ = ["TwilioConfig", "build_twilio_adapter"]


