"""Nested chat demonstration with on-demand workflows."""

from __future__ import annotations

from typing import Any, Dict, Optional

from autogen import ConversableAgent

from ..config import get_llm_config


def prepare_nested_demo(
    *,
    topic: str = "Create a mini design brief for the AG2 demo suite.",
    model: Optional[str] = None,
    seed: Optional[int] = None,
    execute: bool = False,
) -> Dict[str, Any]:
    """Set up an agent with nested chats triggered during a conversation."""

    llm_config = get_llm_config(model=model, seed=seed)

    lead = ConversableAgent(
        name="lead_teacher",
        system_message="You orchestrate nested workflows to refine deliverables.",
        llm_config=llm_config,
    )

    researcher = ConversableAgent(
        name="researcher",
        system_message="Gather background context and key requirements.",
        llm_config=llm_config,
    )

    writer = ConversableAgent(
        name="writer",
        system_message="Draft the brief in markdown with bullets and sections.",
        llm_config=llm_config,
    )

    reviewer = ConversableAgent(
        name="nested_reviewer",
        system_message="Perform a quick quality check and suggest tweaks.",
        llm_config=llm_config,
    )

    nested_workflow = [
        {
            "recipient": researcher,
            "message": "Collect background and constraints for the brief.",
            "max_turns": 1,
            "summary_method": "last_msg",
        },
        {
            "recipient": writer,
            "message": "Draft the design brief using the collected context.",
            "max_turns": 1,
            "summary_method": "last_msg",
        },
        {
            "recipient": reviewer,
            "message": "Review the draft and list improvements.",
            "max_turns": 1,
            "summary_method": "last_msg",
        },
    ]

    lead.register_nested_chats(
        chat_queue=nested_workflow,
        trigger=lambda sender: sender is lead,
    )

    payload: Dict[str, Any] = {
        "lead": lead,
        "researcher": researcher,
        "writer": writer,
        "reviewer": reviewer,
        "topic": topic,
    }

    if not execute:
        return payload

    chat_result = lead.initiate_chat(lead, message=f"We need: {topic}", max_turns=3)
    payload["chat_result"] = chat_result
    return payload


__all__ = ["prepare_nested_demo"]


