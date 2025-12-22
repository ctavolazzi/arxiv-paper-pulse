"""Configuration helpers for AG2 demos.

This module centralises logic for discovering LLM credentials, building
``LLMConfig`` objects, and locating optional configuration files.  It allows the
rest of the package to request a model by name without repeating
environment-variable plumbing.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

try:  # pragma: no cover - dependency shim for environments without full AG2
    from autogen import LLMConfig  # type: ignore
except (ImportError, AttributeError):  # pragma: no cover
    try:
        from autogen.agentchat import LLMConfig  # type: ignore
    except (ImportError, AttributeError):  # pragma: no cover
        class LLMConfig:  # type: ignore
            """Minimal stub allowing unit tests to import without AG2 installed."""

            def __init__(self, *, config_list=None, seed=None):
                self.config_list = config_list or []
                self.seed = seed

            @classmethod
            def from_json(cls, *, path: str, seed=None):
                return cls(config_list=[], seed=seed)

            def where(self, *_, **__):  # noqa: D401 - behaviour mirrors true class with no filtering
                return self

CONFIG_FILE_ENV = "OAI_CONFIG_LIST"
DEFAULT_MODEL_ENV = "DEFAULT_LLM_MODEL"

# Fallback defaults if no environment configuration is provided.
DEFAULT_MODEL = os.getenv(DEFAULT_MODEL_ENV, "gpt-4o-mini")
DEFAULT_GEMINI_MODEL = os.getenv("DEFAULT_GEMINI_MODEL", "gemini-2.0-flash-lite")


def get_llm_config(
    model: Optional[str] = None,
    *,
    provider: Optional[str] = None,
    seed: Optional[int] = None,
    use_config_file: bool = True,
) -> LLMConfig:
    """Return an :class:`LLMConfig` for the requested model.

    Priority order:
    1. If ``use_config_file`` is True and ``OAI_CONFIG_LIST`` points to a valid
       JSON config list, load from the file and optionally filter by model name.
    2. Fall back to provider-specific environment variables (OpenAI, Gemini).

    Parameters
    ----------
    model:
        Preferred model identifier. When omitted we use
        ``$DEFAULT_LLM_MODEL`` and fall back to ``DEFAULT_MODEL``.
    provider:
        Explicit provider override. When omitted we infer from the model name.
    seed:
        Optional caching seed passed to ``LLMConfig``.
    use_config_file:
        Disable to ignore ``OAI_CONFIG_LIST`` entirely.
    """

    resolved_model = model or DEFAULT_MODEL

    if use_config_file:
        config = _llm_config_from_file(resolved_model, seed=seed)
        if config is not None:
            return config

    resolved_provider = provider or _infer_provider(resolved_model)

    if resolved_provider == "openai":
        return _build_openai_config(resolved_model, seed=seed)
    if resolved_provider == "gemini":
        return _build_gemini_config(model or DEFAULT_GEMINI_MODEL, seed=seed)

    raise ValueError(
        f"Unsupported provider '{resolved_provider}'. Specify a valid provider or "
        "ensure the model name is recognised."
    )


def list_available_models(use_config_file: bool = True) -> Dict[str, Iterable[str]]:
    """Return a best-effort mapping of provider -> available model names."""

    available: Dict[str, Iterable[str]] = {}

    if use_config_file:
        path = _config_file_path()
        if path is not None and path.exists():
            config = LLMConfig.from_json(path=str(path))
            available["config_file"] = {entry["model"] for entry in config.config_list}

    if os.getenv("OPENAI_API_KEY"):
        available.setdefault("openai", set()).update({DEFAULT_MODEL})

    if os.getenv("GOOGLE_GEMINI_API_KEY") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
        available.setdefault("gemini", set()).update({DEFAULT_GEMINI_MODEL})

    return available


def _config_file_path() -> Optional[Path]:
    value = os.getenv(CONFIG_FILE_ENV)
    if not value:
        return None
    return Path(value).expanduser()


def _llm_config_from_file(model: Optional[str], seed: Optional[int]) -> Optional[LLMConfig]:
    path = _config_file_path()
    if path is None or not path.exists():
        return None

    config = LLMConfig.from_json(path=str(path), seed=seed)
    if model:
        try:
            return config.where(model=model)
        except ValueError:
            return config
    return config


def _infer_provider(model: str) -> str:
    if model.startswith("gemini"):
        return "gemini"
    return "openai"


def _build_openai_config(model: str, *, seed: Optional[int]) -> LLMConfig:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set and no config file was provided."
        )

    config_list = [
        {
            "model": model,
            "api_type": "openai",
            "api_key": api_key,
        }
    ]
    return LLMConfig(config_list=config_list, seed=seed)


def _build_gemini_config(model: str, *, seed: Optional[int]) -> LLMConfig:
    entry: Dict[str, Any] = {
        "model": model,
        "api_type": "google",
    }

    api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
    if api_key:
        entry["api_key"] = api_key

    project_id = os.getenv("GEMINI_PROJECT_ID")
    if project_id:
        entry["project_id"] = project_id

    location = os.getenv("GEMINI_LOCATION")
    if location:
        entry["location"] = location

    service_account = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if service_account:
        entry["google_application_credentials"] = service_account

    if "api_key" not in entry and "google_application_credentials" not in entry:
        raise RuntimeError(
            "Neither GOOGLE_GEMINI_API_KEY nor GOOGLE_APPLICATION_CREDENTIALS is set."
        )

    return LLMConfig(config_list=[entry], seed=seed)


__all__ = [
    "DEFAULT_MODEL",
    "DEFAULT_GEMINI_MODEL",
    "get_llm_config",
    "list_available_models",
]


