"""Two-agent chat demonstration."""

from __future__ import annotations

from typing import Any, Dict, Optional

from autogen import ConversableAgent

from ..config import get_llm_config


def prepare_two_agent_demo(
    *,
    prompt: str = "Summarise the key benefits of AG2 in three bullet points.",
    model: Optional[str] = None,
    seed: Optional[int] = None,
    execute: bool = False,
    max_turns: int = 4,
) -> Dict[str, Any]:
    """Create a two-agent chat and optionally execute it.

    Returns a dictionary containing the constructed agents and, when ``execute``
    is True, the resulting chat history.
    """

    llm_config = get_llm_config(model=model, seed=seed)

    explainer = ConversableAgent(
        name="explainer_agent",
        system_message=(
            "You explain AG2 concepts to curious developers using concise "
            "language and examples."
        ),
        llm_config=llm_config,
    )

    critic = ConversableAgent(
        name="critic_agent",
        system_message=(
            "You review the explainer's answers, asking clarifying questions and "
            "pointing out missing aspects."
        ),
        llm_config=llm_config,
        max_consecutive_auto_reply=1,
    )

    payload: Dict[str, Any] = {
        "explainer": explainer,
        "critic": critic,
        "prompt": prompt,
        "max_turns": max_turns,
    }

    if not execute:
        return payload

    chat_result = explainer.initiate_chat(
        recipient=critic,
        message=prompt,
        max_turns=max_turns,
    )

    payload["chat_result"] = chat_result
    return payload


__all__ = ["prepare_two_agent_demo"]


