"""Registry of pattern demos available in the AG2 agent system."""

from .two_agent import prepare_two_agent_demo
from .sequential import prepare_sequential_demo
from .nested import prepare_nested_demo

try:  # pragma: no cover - optional AG2 components
    from autogen.agentchat.group import patterns as _group_patterns  # noqa: F401
except Exception:  # pragma: no cover
    def _missing_pattern(*_, **__):  # type: ignore[return-type]
        raise RuntimeError(
            "AG2 group patterns are unavailable. Install ag2>=0.10.0 with group extras."
        )

    prepare_organic_demo = _missing_pattern  # type: ignore
    prepare_pipeline_demo = _missing_pattern  # type: ignore
    prepare_star_demo = _missing_pattern  # type: ignore
else:
    from .organic import prepare_organic_demo
    from .pipeline import prepare_pipeline_demo
    from .star import prepare_star_demo

__all__ = [
    "prepare_two_agent_demo",
    "prepare_sequential_demo",
    "prepare_nested_demo",
    "prepare_organic_demo",
    "prepare_pipeline_demo",
    "prepare_star_demo",
]


