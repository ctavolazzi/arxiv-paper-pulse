"""DocAgent scaffolding with ingestion helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

from .config import get_llm_config

try:  # pragma: no cover - optional dependency
    from autogen.agentchat.contrib.docagent import DocAgent
except ImportError as exc:  # pragma: no cover - executed when extras missing
    DocAgent = None  # type: ignore
    DOCAGENT_IMPORT_ERROR = exc
else:
    DOCAGENT_IMPORT_ERROR = None


def ensure_docagent_installed() -> None:
    if DocAgent is None:  # pragma: no cover - triggered in test environments without extras
        raise RuntimeError(
            "DocAgent extras are not installed. Install with `pip install -e ag2_agent_system[rag]`."
        ) from DOCAGENT_IMPORT_ERROR


def build_docagent(
    *,
    collection: str = "ag2-docs",
    persist_directory: Optional[str] = None,
    model: Optional[str] = None,
    seed: Optional[int] = None,
) -> "DocAgent":  # type: ignore[name-defined]
    """Return a configured DocAgent instance without ingesting documents."""

    ensure_docagent_installed()
    llm_config = get_llm_config(model=model, seed=seed)
    return DocAgent(
        collection_name=collection,
        persist_directory=persist_directory,
        llm_config=llm_config,
    )


def ingest_paths(agent: "DocAgent", paths: Iterable[str]) -> None:  # type: ignore[name-defined]
    """Ingest local file paths into the given DocAgent."""

    ensure_docagent_installed()
    expanded = [str(Path(path).expanduser()) for path in paths]
    agent.ingest(expanded)


def ingest_urls(agent: "DocAgent", urls: Iterable[str]) -> None:  # type: ignore[name-defined]
    ensure_docagent_installed()
    agent.ingest(urls)


def query_docagent(agent: "DocAgent", question: str) -> str:  # type: ignore[name-defined]
    ensure_docagent_installed()
    return agent.query(question)


__all__ = [
    "build_docagent",
    "ingest_paths",
    "ingest_urls",
    "query_docagent",
]


