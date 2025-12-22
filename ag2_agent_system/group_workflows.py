"""Higher-level orchestration utilities built from the pattern demos."""

from __future__ import annotations

from typing import Dict, Optional

from .patterns import (
    prepare_nested_demo,
    prepare_pipeline_demo,
    prepare_sequential_demo,
    prepare_star_demo,
)
from .utils import save_json, save_text


def run_multistage_brief(
    topic: str,
    *,
    execute: bool = False,
    persist: bool = True,
) -> Dict[str, object]:
    """Orchestrate sequential and nested demos to compile a project brief."""

    sequential_output = prepare_sequential_demo(subject=topic, execute=execute)
    nested_output = prepare_nested_demo(topic=topic, execute=execute)

    combined = {
        "topic": topic,
        "sequential": sequential_output,
        "nested": nested_output,
    }

    if persist and execute and "chat_results" in sequential_output:
        save_text("sequential_brief_summary", sequential_output["chat_results"][-1].summary)

    if persist and execute and "chat_result" in nested_output:
        save_text("nested_brief_summary", nested_output["chat_result"].summary)

    return combined


def run_delivery_pipeline(
    *,
    order: Optional[Dict[str, object]] = None,
    execute: bool = False,
    persist: bool = True,
) -> Dict[str, object]:
    """Execute the pipeline demo and optionally record the resulting context."""

    pipeline_output = prepare_pipeline_demo(order=order, execute=execute)

    if execute and persist and "context" in pipeline_output:
        context_obj = pipeline_output["context"]
        if hasattr(context_obj, "to_dict"):
            context_dict = context_obj.to_dict()  # type: ignore[attr-defined]
        elif hasattr(context_obj, "data"):
            context_dict = dict(context_obj.data)  # type: ignore[attr-defined]
        else:
            context_dict = dict(context_obj)  # best-effort fallback
        save_json("pipeline_context", context_dict)

    return pipeline_output


def run_star_brainstorm(
    query: str,
    *,
    execute: bool = False,
    persist: bool = True,
) -> Dict[str, object]:
    """Kick off the star pattern demo for collaborative planning."""

    star_output = prepare_star_demo(query=query, execute=execute)

    if execute and persist and "chat_result" in star_output:
        save_text("star_brainstorm_summary", star_output["chat_result"].summary)

    return star_output


__all__ = [
    "run_multistage_brief",
    "run_delivery_pipeline",
    "run_star_brainstorm",
]


