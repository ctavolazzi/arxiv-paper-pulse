"""Sequential chat demonstration using ``initiate_chats``."""

from __future__ import annotations

from typing import Any, Dict, Optional

from autogen import ConversableAgent

from ..config import get_llm_config


def prepare_sequential_demo(
    *,
    subject: str = "Build an onboarding checklist for new contributors.",
    model: Optional[str] = None,
    seed: Optional[int] = None,
    execute: bool = False,
) -> Dict[str, Any]:
    """Create a sequential chat pipeline of three agents."""

    llm_config = get_llm_config(model=model, seed=seed)

    coordinator = ConversableAgent(
        name="coordinator",
        system_message="You gather input from specialists and maintain context.",
        llm_config=llm_config,
    )

    planner = ConversableAgent(
        name="planner",
        system_message="Produce a concise list of high-level milestones.",
        llm_config=llm_config,
    )

    writer = ConversableAgent(
        name="writer",
        system_message="Expand milestones into actionable checklists.",
        llm_config=llm_config,
    )

    reviewer = ConversableAgent(
        name="reviewer",
        system_message="Critique the checklist and suggest improvements.",
        llm_config=llm_config,
    )

    chat_plan = [
        {
            "recipient": planner,
            "message": f"Draft milestones for this task: {subject}",
            "max_turns": 1,
            "summary_method": "last_msg",
        },
        {
            "recipient": writer,
            "message": "Convert the milestones into a checklist with owners.",
            "max_turns": 1,
            "summary_method": "last_msg",
        },
        {
            "recipient": reviewer,
            "message": "Audit the checklist and highlight missing items.",
            "max_turns": 1,
            "summary_method": "last_msg",
        },
    ]

    payload: Dict[str, Any] = {
        "coordinator": coordinator,
        "planner": planner,
        "writer": writer,
        "reviewer": reviewer,
        "chat_plan": chat_plan,
    }

    if not execute:
        return payload

    chat_results = coordinator.initiate_chats(chat_plan)
    payload["chat_results"] = chat_results
    return payload


__all__ = ["prepare_sequential_demo"]


