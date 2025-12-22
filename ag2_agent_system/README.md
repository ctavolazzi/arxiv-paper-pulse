# AG2 Agent System

This package contains the new AG2-oriented components used to modernise the
`arxiv-paper-pulse` project. It focuses on three goals:

1. **Bridge the existing bot-class workflows with AG2 patterns.**
   Modules under this package expose reusable agent factories, orchestration
   examples, and utilities that plug into the original system without forcing a
   rewrite.
2. **Provide self-contained demonstrations of AG2 features.**
   Each demo lives in its own module so you can run it independently, harvest
   ideas, or integrate it into the main application.
3. **Document optional capabilities and dependencies clearly.**
   Optional extras (RAG, realtime, Gemini) are declared in the local
   `pyproject.toml` to make environment setup explicit.

## Layout

```
ag2_agent_system/
    config.py              # Centralised AG2 configuration helpers (TODO)
    utils.py               # Shared helpers wrapping existing project modules (TODO)
    agents.py              # Reusable agent factories (TODO)
    patterns/              # Two-agent, sequential, nested, organic, pipeline, star demos (TODO)
    group_workflows.py     # Composite orchestrations built from the pattern demos (TODO)
    tools_demo.py          # Selector/executor + secure secrets showcase (TODO)
    rag_docagent.py        # DocAgent walkthrough (TODO)
    rag_capability.py      # GraphRAG-style capability injection demo (TODO)
    realtime/              # Optional RealtimeAgent scaffolds (TODO)
    safety.py              # Guardrail and safeguard examples (TODO)
    run.py                 # CLI entry point for all demos (TODO)
    tests/                 # Smoke tests for demos (TODO)
    output/                # Persisted transcripts, summaries, etc. (created at runtime)
```

> Files marked `(TODO)` are created gradually as we implement the plan captured
> in `AG2_PLAN.md`.

## Optional Dependencies

This sub-package declares its own `pyproject.toml` so that the demos can be
installed with targeted extras:

- `rag` – DocAgent, Chroma, Docling, and related RAG tooling
- `realtime` – RealtimeAgent adapters (WebSocket/WebRTC/Twilio)
- `gemini` – Google Gemini provider support
- `dev` – Testing utilities used by the smoke tests

Install only what you need, for example:

```bash
pip install -e ag2_agent_system[rag]
```

or combine extras:

```bash
pip install -e ag2_agent_system[rag,realtime,dev]
```

## Environment Variables

Copy `.env.example` to `.env` and customise as needed. Each demo will also
document its specific requirements (API keys, connection strings, etc.).

## Development Workflow

1. Update dependencies: `pip install -e ag2_agent_system[dev]`
2. Implement or modify demos under `ag2_agent_system/`
3. Run the CLI (coming soon) or individual modules to verify behaviour
4. Execute smoke tests: `pytest tests/ag2_agent_system`
5. Commit changes alongside documentation updates in `AG2_PLAN.md` and the work
   effort log `/_work_efforts_/00-09_project_management/00_organization/00.11_ag2_multi_agent_refresh.md`

## Logging & Outputs

By default, demos will write transcripts, summaries, and other artefacts to
`ag2_agent_system/output/`. Clean up as needed or adjust the directory via
environment variables once the configuration module is in place.


