"""Star (hub-and-spoke) pattern demonstration."""

from __future__ import annotations

from typing import Any, Dict, Optional

from autogen import ConversableAgent, UserProxyAgent
from autogen.agentchat.group import AgentTarget, ContextVariables, OnCondition, RevertToUserTarget, StringLLMCondition
from autogen.agentchat.group.patterns import DefaultPattern

from ..config import get_llm_config


def prepare_star_demo(
    *,
    query: str = "Plan a knowledge-packed AG2 workshop day.",
    model: Optional[str] = None,
    seed: Optional[int] = None,
    execute: bool = False,
) -> Dict[str, Any]:
    """Set up a coordinator agent delegating to specialists and aggregating the result."""

    llm_config = get_llm_config(model=model, seed=seed)

    coordinator = ConversableAgent(
        name="coordinator_agent",
        system_message="Gather requirements, delegate to specialists, and assemble the final plan.",
        llm_config=llm_config,
    )

    agenda_specialist = ConversableAgent(
        name="agenda_specialist",
        system_message="Design an hour-by-hour workshop agenda with objectives and outcomes.",
        llm_config=llm_config,
    )

    tooling_specialist = ConversableAgent(
        name="tooling_specialist",
        system_message="Recommend AG2 demos, tools, and prerequisites for the workshop.",
        llm_config=llm_config,
    )

    comms_specialist = ConversableAgent(
        name="communication_specialist",
        system_message="Draft communications and onboarding notes for attendees.",
        llm_config=llm_config,
    )

    user = UserProxyAgent("user", human_input_mode="NEVER")

    pattern = DefaultPattern(
        initial_agent=coordinator,
        agents=[
            coordinator,
            agenda_specialist,
            tooling_specialist,
            comms_specialist,
        ],
        user_agent=user,
        group_after_work=AgentTarget(coordinator),
        context_variables=ContextVariables({}),
    )

    coordinator.handoffs.add_llm_conditions(
        [
            OnCondition(
                target=AgentTarget(agenda_specialist),
                condition=StringLLMCondition("Delegate to the agenda specialist when schedules are needed."),
            ),
            OnCondition(
                target=AgentTarget(tooling_specialist),
                condition=StringLLMCondition("Delegate to the tooling specialist for demos, tools, or requirements."),
            ),
            OnCondition(
                target=AgentTarget(comms_specialist),
                condition=StringLLMCondition("Delegate to the communication specialist for attendee messaging."),
            ),
        ]
    )

    for specialist in (agenda_specialist, tooling_specialist, comms_specialist):
        specialist.handoffs.set_after_work(AgentTarget(coordinator))

    payload: Dict[str, Any] = {
        "pattern": pattern,
        "query": query,
    }

    if not execute:
        return payload

    from autogen.agentchat import initiate_group_chat  # Lazy import for older AG2 versions

    result, ctx, last_agent = initiate_group_chat(
        pattern=pattern,
        messages=query,
        max_rounds=12,
    )

    payload.update({"chat_result": result, "context": ctx, "last_agent": last_agent})
    return payload


__all__ = ["prepare_star_demo"]


