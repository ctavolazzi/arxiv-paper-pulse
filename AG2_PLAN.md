# AG2 Multi-Agent Refresh Plan

## 1. Tracking & Scaffolding

- Create work effort `/_work_efforts_/00-09_project_management/00_organization/00.11_ag2_multi_agent_refresh.md` plus index/devlog updates.
- Scaffold `/Users/ctavolazzi/Code/arxiv-paper-pulse/ag2_agent_system/` with `pyproject.toml`, `README.md`, `.env.example`, package init, and dependency guidance (core + optional extras like `[rag]`, `[realtime]`, `[gemini]`).

## 2. Core Config & Utilities

- Implement `ag2_agent_system/config.py` for loading environment variables and constructing `LLMConfig` entries per provider (OpenAI, Gemini, etc.).
- Add `ag2_agent_system/utils.py` wrapping existing arxiv modules (`core`, `article_generator`) and providing shared helper functions (logging, transcripts, context serialization).

## 3. Conversational Patterns Library

- Build `ag2_agent_system/agents.py` defining reusable agent factories (research triage, planner, writer, reviewer, human proxy, bot-class adapters).
- Implement demo modules:
  - `two_agent.py` (basic `initiate_chat`).
  - `sequential.py` (`initiate_chats` carryover).
  - `nested.py` (nested chat workflow producing refined brief).
  - `organic.py` (AutoPattern description-based routing without explicit handoffs).
  - `pipeline.py` (linear DefaultPattern with Pydantic stage payloads).
  - `star.py` (hub-and-spoke coordinator delegating to specialists).
- Document how these demos map back into the original bot-class / display workflow.

## 4. Group Orchestration & Context

- Create `ag2_agent_system/group_workflows.py` composing complex conversations (e.g., multi-stage summarization) reusing pattern modules and `utils` helpers.
- Ensure transcripts, context dumps, and logging persist under `ag2_agent_system/output/` for review.

## 5. Tools & Capabilities

- Add `ag2_agent_system/tools_demo.py` showcasing selector/executor tool registration (`register_function`, `register_for_llm`, `register_for_execution`) and secure dependency injection.
- Provide interoperability examples or notes for LangChain/CrewAI/PydanticAI.
- Implement DocAgent showcase `ag2_agent_system/rag_docagent.py` covering ingestion (Chroma vs in-memory), collection configuration, and natural-language query flows with environment prerequisites.
- Add `ag2_agent_system/rag_capability.py` demonstrating a GraphRAG-style capability injecting retrieved context into system messages or agent capabilities.

## 6. Realtime & Voice Integrations (Optional Stretch)

- Document RealtimeAgent setup and create `ag2_agent_system/realtime/` scaffolds for WebSocketAudioAdapter, WebRTC integration, and Twilio adapter (stub handlers + configuration guidance).
- Outline requirements (credentials, infrastructure) and note how to delegate to Swarm teams during live sessions.

## 7. Safety Layer

- Implement `ag2_agent_system/safety.py` with guardrail examples (regex + LLM-based) and a safeguard policy applied to one of the demos (e.g., pipeline) to validate behavior.

## 8. Execution & Tests

- Provide `ag2_agent_system/run.py` CLI for selecting demos (two-agent, sequential, nested, organic, pipeline, star, tools, RAG, realtime, safety) with clear instructions.
- Add smoke tests in `tests/ag2_agent_system/test_workflows.py` using fixtures/mocks to validate config wiring, tool execution order, DocAgent ingestion/query results (when dependencies available), and safeguard activation.
- Document minimal test cases per module to avoid gaps.

## 9. Documentation & Close-Out

- Expand `ag2_agent_system/README.md` covering setup, dependencies, demo usage, configuration, optional providers, and sample outputs.
- Ensure each module/demos includes inline notes about prerequisites or failure modes.
- Update work-effort doc with progress/outcomes; log summary in `00.03_devlog.md`.
- Reconcile the original bot-class objective with the new AG2 components, noting how to migrate or integrate existing workflows.


