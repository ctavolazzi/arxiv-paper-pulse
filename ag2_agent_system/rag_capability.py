"""GraphRAG-style capability helpers for dynamic context injection."""

from __future__ import annotations

from typing import Optional

from autogen import ConversableAgent, UpdateSystemMessage
from autogen.agentchat.group import ContextVariables


def attach_context_summary_capability(
    agent: ConversableAgent,
    *,
    template: str = (
        "You are referencing contextual knowledge: {context_summary}. "
        "Answer using that information before falling back to general knowledge."
    ),
) -> None:
    """Configure an agent to refresh its system message from context variables."""

    agent.update_agent_state_before_reply.append(UpdateSystemMessage(template))


def update_context_summary(
    context_variables: ContextVariables,
    summary: str,
    key: str = "context_summary",
) -> None:
    """Store the latest context summary for downstream agents."""

    context_variables[key] = summary


def get_context_summary(
    context_variables: ContextVariables,
    key: str = "context_summary",
    default: Optional[str] = None,
) -> Optional[str]:
    """Fetch the current summary if available."""

    return context_variables.get(key, default)


__all__ = [
    "attach_context_summary_capability",
    "update_context_summary",
    "get_context_summary",
]


