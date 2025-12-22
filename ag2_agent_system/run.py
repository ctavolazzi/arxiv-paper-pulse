"""CLI entry point for running AG2 demos."""

from __future__ import annotations

import argparse
import json
from pprint import pprint

from .group_workflows import run_delivery_pipeline, run_multistage_brief, run_star_brainstorm
from .patterns import (
    prepare_nested_demo,
    prepare_organic_demo,
    prepare_pipeline_demo,
    prepare_sequential_demo,
    prepare_star_demo,
    prepare_two_agent_demo,
)
from .rag_docagent import build_docagent, ensure_docagent_installed, ingest_paths, query_docagent
from .rag_capability import attach_context_summary_capability
from .realtime import build_twilio_adapter, build_websocket_audio_adapter
from .safety import register_basic_guardrails
from .tools_demo import build_tool_selector_demo


def _print_result(result) -> None:
    if hasattr(result, "summary"):
        print(result.summary)
    elif isinstance(result, dict):
        pprint(result)
    else:
        print(result)


def cmd_two_agent(args: argparse.Namespace) -> None:
    payload = prepare_two_agent_demo(execute=True)
    _print_result(payload.get("chat_result"))


def cmd_sequential(args: argparse.Namespace) -> None:
    payload = prepare_sequential_demo(subject=args.subject, execute=True)
    for result in payload.get("chat_results", []):
        _print_result(result.summary)


def cmd_nested(args: argparse.Namespace) -> None:
    payload = prepare_nested_demo(topic=args.topic, execute=True)
    _print_result(payload.get("chat_result"))


def cmd_organic(args: argparse.Namespace) -> None:
    payload = prepare_organic_demo(message=args.message, execute=True)
    _print_result(payload.get("chat_result"))


def cmd_pipeline(args: argparse.Namespace) -> None:
    payload = prepare_pipeline_demo(execute=True)
    if payload.get("chat_result") is not None:
        _print_result(payload["chat_result"].summary)


def cmd_star(args: argparse.Namespace) -> None:
    payload = prepare_star_demo(query=args.query, execute=True)
    _print_result(payload.get("chat_result"))


def cmd_workflow(args: argparse.Namespace) -> None:
    result = run_multistage_brief(args.topic, execute=True)
    pprint(result)


def cmd_pipeline_workflow(args: argparse.Namespace) -> None:
    result = run_delivery_pipeline(execute=True)
    pprint(result)


def cmd_star_workflow(args: argparse.Namespace) -> None:
    result = run_star_brainstorm(args.query, execute=True)
    pprint(result)


def cmd_tools(args: argparse.Namespace) -> None:
    agent = build_tool_selector_demo()
    print("Registered tools:", [f.__name__ for f in agent.functions])


def cmd_rag(args: argparse.Namespace) -> None:
    ensure_docagent_installed()
    agent = build_docagent()
    ingest_paths(agent, args.paths)
    answer = query_docagent(agent, args.question)
    print(answer)


def cmd_realtime(args: argparse.Namespace) -> None:
    ws_config = build_websocket_audio_adapter(url=args.url)
    twilio_config = build_twilio_adapter(
        args.account_sid,
        args.auth_token,
        args.twiml_app_sid,
        phone_number=args.phone_number,
    )
    pprint({"websocket": ws_config, "twilio": twilio_config})


def cmd_safety(args: argparse.Namespace) -> None:
    coordinator = build_tool_selector_demo()
    compliance = build_tool_selector_demo()
    escalation = build_tool_selector_demo()
    register_basic_guardrails(
        support_agent=coordinator,
        compliance_agent=compliance,
        escalation_agent=escalation,
        llm_config=coordinator.llm_config,
    )
    print("Guardrails registered successfully.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AG2 demo runner")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("two-agent").set_defaults(func=cmd_two_agent)

    seq = sub.add_parser("sequential")
    seq.add_argument("--subject", default="Create a release readiness checklist.")
    seq.set_defaults(func=cmd_sequential)

    nested = sub.add_parser("nested")
    nested.add_argument("--topic", default="Design a docs strategy for AG2 demos.")
    nested.set_defaults(func=cmd_nested)

    organic = sub.add_parser("organic")
    organic.add_argument("--message", default="Plan a Seattle weekend itinerary.")
    organic.set_defaults(func=cmd_organic)

    sub.add_parser("pipeline").set_defaults(func=cmd_pipeline)
    sub.add_parser("star").set_defaults(func=cmd_star)

    workflow = sub.add_parser("workflow")
    workflow.add_argument("topic", nargs="?", default="Ship the AG2 demo suite.")
    workflow.set_defaults(func=cmd_workflow)

    sub.add_parser("pipeline-workflow").set_defaults(func=cmd_pipeline_workflow)

    star_flow = sub.add_parser("star-workflow")
    star_flow.add_argument("query", nargs="?", default="Plan an AG2 training day.")
    star_flow.set_defaults(func=cmd_star_workflow)

    sub.add_parser("tools").set_defaults(func=cmd_tools)

    rag = sub.add_parser("rag")
    rag.add_argument("question")
    rag.add_argument("paths", nargs="+")
    rag.set_defaults(func=cmd_rag)

    realtime = sub.add_parser("realtime")
    realtime.add_argument("--url", default="wss://example.com/audio")
    realtime.add_argument("account_sid")
    realtime.add_argument("auth_token")
    realtime.add_argument("twiml_app_sid")
    realtime.add_argument("--phone-number")
    realtime.set_defaults(func=cmd_realtime)

    sub.add_parser("safety").set_defaults(func=cmd_safety)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return
    args.func(args)


if __name__ == "__main__":
    main()


