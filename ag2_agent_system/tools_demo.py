"""Tool registration examples for AG2 agents."""

from __future__ import annotations

from typing import Iterable, Optional

from autogen import ConversableAgent

from .agents import build_human_proxy
from .config import get_llm_config
from .utils import article_generator, summarizer


def register_arxiv_tools(agent: ConversableAgent) -> None:
    """Attach existing project helpers as AG2 tools."""

    agent.register_for_execution()(article_generator())
    agent.register_for_execution()(summarizer())


def build_tool_selector_demo(
    *,
    model: Optional[str] = None,
    seed: Optional[int] = None,
) -> ConversableAgent:
    """Return an agent configured with selector/executor style tooling."""

    llm_config = get_llm_config(model=model, seed=seed)
    selector = ConversableAgent(
        name="tool_selector",
        system_message=(
            "Decide whether to call the summarizer or article generator tool based on the user request."
        ),
        llm_config=llm_config,
    )

    register_arxiv_tools(selector)
    return selector


def build_tool_executor_demo(
    *,
    model: Optional[str] = None,
    seed: Optional[int] = None,
) -> Iterable[ConversableAgent]:
    """Create a selector/executor pair with tool registration."""

    selector = build_tool_selector_demo(model=model, seed=seed)
    executor = build_human_proxy(name="tool_executor", code_execution=False)
    return selector, executor


__all__ = [
    "register_arxiv_tools",
    "build_tool_selector_demo",
    "build_tool_executor_demo",
]


