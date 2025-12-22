"""Factory helpers for constructing reusable AG2 agents.

The original project relied on a bespoke Bot class with internal display
callbacks.  These helpers provide a thin compatibility layer so new demos can
instantiate consistent agent roles while still plugging into the existing
workflows when needed.
"""

from __future__ import annotations

from typing import Optional

from autogen import ConversableAgent, UserProxyAgent

from .config import get_llm_config


def build_triage_agent(
    *,
    model: Optional[str] = None,
    seed: Optional[int] = None,
    system_message: Optional[str] = None,
    name: str = "triage_agent",
) -> ConversableAgent:
    """Create an agent that routes tasks to specialists."""

    llm_config = get_llm_config(model=model, seed=seed)
    message = system_message or (
        "You are the triage lead. Read user requests, determine which demo or "
        "agent should handle them, and provide a concise summary of the "
        "decision."
    )
    return ConversableAgent(name=name, system_message=message, llm_config=llm_config)


def build_planner_agent(
    *,
    model: Optional[str] = None,
    seed: Optional[int] = None,
    system_message: Optional[str] = None,
    name: str = "planner_agent",
) -> ConversableAgent:
    """Create a planning agent that expands briefs into concrete steps."""

    llm_config = get_llm_config(model=model, seed=seed)
    message = system_message or (
        "You are a project planner. Break down objectives into actionable steps, "
        "call out dependencies, and suggest useful AG2 demos when appropriate."
    )
    return ConversableAgent(name=name, system_message=message, llm_config=llm_config)


def build_writer_agent(
    *,
    model: Optional[str] = None,
    seed: Optional[int] = None,
    system_message: Optional[str] = None,
    name: str = "writer_agent",
) -> ConversableAgent:
    """Create a writing-focused agent for summaries and documentation."""

    llm_config = get_llm_config(model=model, seed=seed)
    message = system_message or (
        "You produce well-structured markdown content with clear headings, "
        "action items, and rationale. Avoid repeating raw transcripts.""
    )
    return ConversableAgent(name=name, system_message=message, llm_config=llm_config)


def build_reviewer_agent(
    *,
    model: Optional[str] = None,
    seed: Optional[int] = None,
    system_message: Optional[str] = None,
    name: str = "reviewer_agent",
) -> ConversableAgent:
    """Create a reviewer agent that critiques outputs and suggests fixes."""

    llm_config = get_llm_config(model=model, seed=seed)
    message = system_message or (
        "You review artefacts for accuracy, completeness, and alignment with "
        "project goals. Highlight omissions and recommend remediation steps."
    )
    return ConversableAgent(name=name, system_message=message, llm_config=llm_config)


def build_human_proxy(
    *,
    name: str = "human_proxy",
    max_consecutive_auto_reply: int = 0,
    code_execution: bool = False,
) -> UserProxyAgent:
    """Return a ``UserProxyAgent`` tailored for non-interactive demos."""

    code_config = None
    if code_execution:
        code_config = {"work_dir": "ag2_agent_system/.scratch", "use_docker": False}

    return UserProxyAgent(
        name,
        human_input_mode="NEVER",
        code_execution_config=code_config,
        max_consecutive_auto_reply=max_consecutive_auto_reply,
    )


__all__ = [
    "build_triage_agent",
    "build_planner_agent",
    "build_writer_agent",
    "build_reviewer_agent",
    "build_human_proxy",
]


