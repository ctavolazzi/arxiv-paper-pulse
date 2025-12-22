"""Shared utilities used across AG2 demos.

These helpers wrap existing project modules and provide convenient persistence
and logging utilities so the demos stay focused on orchestration logic.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

OUTPUT_DIR = Path(os.getenv("AG2_OUTPUT_DIR", Path(__file__).resolve().parent / "output"))


def ensure_output_dir() -> Path:
    """Create the demo output directory if necessary and return it."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR


def build_output_path(name: str, suffix: str = ".txt", *, timestamp: bool = True) -> Path:
    """Return a path inside the output directory.

    Parameters
    ----------
    name:
        Base file name without extension.
    suffix:
        File extension including the dot.
    timestamp:
        Whether to prepend an ISO timestamp to the file name.
    """

    ensure_output_dir()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S") if timestamp else ""
    filename = f"{stamp+'-' if stamp else ''}{name}{suffix}"
    return OUTPUT_DIR / filename


def save_text(name: str, content: str, *, suffix: str = ".txt", timestamp: bool = True) -> Path:
    """Persist ``content`` to the output directory and return the path."""

    path = build_output_path(name, suffix=suffix, timestamp=timestamp)
    path.write_text(content, encoding="utf-8")
    return path


def save_json(name: str, payload: Dict[str, Any], *, timestamp: bool = True) -> Path:
    """Serialize ``payload`` as JSON in the output directory."""

    path = build_output_path(name, suffix=".json", timestamp=timestamp)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def summarizer(**kwargs: Any):
    """Return an :class:`ArxivSummarizer` configured with kwargs."""

    from arxiv_paper_pulse.core import ArxivSummarizer  # Lazy import

    return ArxivSummarizer(**kwargs)


def article_generator():
    """Proxy for :func:`arxiv_paper_pulse.article_generator.generate_article`."""

    from arxiv_paper_pulse.article_generator import generate_article

    return generate_article


def log_sections(sections: Iterable[str]) -> str:
    """Utility for constructing markdown section summaries."""

    return "\n".join(f"- {section}" for section in sections)


__all__ = [
    "ensure_output_dir",
    "build_output_path",
    "save_text",
    "save_json",
    "summarizer",
    "article_generator",
    "log_sections",
]


