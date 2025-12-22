"""Organic AutoPattern demonstration."""

from __future__ import annotations

from typing import Any, Dict, Optional

from autogen import ConversableAgent, UserProxyAgent
from autogen.agentchat.group.patterns import AutoPattern

from ..config import get_llm_config


def prepare_organic_demo(
    *,
    model: Optional[str] = None,
    seed: Optional[int] = None,
    message: str = "We need a weekend plan for Seattle with weather, events, and food.",
    execute: bool = False,
) -> Dict[str, Any]:
    """Prepare an AutoPattern chat that routes organically based on descriptions."""

    llm_config = get_llm_config(model=model, seed=seed)

    coordinator = ConversableAgent(
        name="coordinator",
        system_message="Coordinate the specialists and compile the final answer.",
        description="Routes requests and summarises specialist findings.",
        llm_config=llm_config,
    )

    weather = ConversableAgent(
        name="weather_specialist",
        system_message="Provide weather forecasts and clothing tips.",
        description="Weather information and forecasts",
        llm_config=llm_config,
    )

    events = ConversableAgent(
        name="events_specialist",
        system_message="List cultural events and attractions.",
        description="Local events, attractions, and entertainment",
        llm_config=llm_config,
    )

    food = ConversableAgent(
        name="food_specialist",
        system_message="Recommend places to eat across budgets.",
        description="Dining and cuisine recommendations",
        llm_config=llm_config,
    )

    user = UserProxyAgent("user", human_input_mode="NEVER")

    pattern = AutoPattern(
        initial_agent=coordinator,
        agents=[coordinator, weather, events, food],
        user_agent=user,
        group_manager_args={"llm_config": llm_config},
    )

    payload: Dict[str, Any] = {
        "pattern": pattern,
        "message": message,
    }

    if not execute:
        return payload

    from autogen.agentchat import initiate_group_chat  # Imported lazily for compatibility

    chat_result, context_variables, last_agent = initiate_group_chat(
        pattern=pattern,
        messages=message,
        max_rounds=10,
    )

    payload.update(
        {
            "chat_result": chat_result,
            "context_variables": context_variables,
            "last_agent": last_agent,
        }
    )
    return payload


__all__ = ["prepare_organic_demo"]


