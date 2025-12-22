"""Smoke tests for AG2 demo scaffolding."""

import pytest

try:  # pragma: no cover - introspecting optional dependency
    import autogen  # noqa: F401
    from autogen.agentchat.group import patterns as _patterns  # noqa: F401
except Exception:  # pragma: no cover - dependency missing or old version
    _HAS_AG2 = False
else:
    _HAS_AG2 = True

from ag2_agent_system.group_workflows import run_delivery_pipeline, run_multistage_brief
from ag2_agent_system.patterns import prepare_two_agent_demo


def test_prepare_two_agent_demo_structure():
    if not _HAS_AG2:
        pytest.skip("AG2 not available")
    payload = prepare_two_agent_demo(execute=False)
    assert "explainer" in payload and "critic" in payload


def test_run_delivery_pipeline_no_execute(tmp_path, monkeypatch):
    if not _HAS_AG2:
        pytest.skip("AG2 not available")
    monkeypatch.setenv("AG2_OUTPUT_DIR", str(tmp_path))
    payload = run_delivery_pipeline(execute=False, persist=True)
    assert "pattern" in payload


def test_run_multistage_brief_structure():
    if not _HAS_AG2:
        pytest.skip("AG2 not available")
    payload = run_multistage_brief("Test Topic", execute=False)
    assert "sequential" in payload and "nested" in payload


