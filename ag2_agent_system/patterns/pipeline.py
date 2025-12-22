"""Pipeline (sequential) pattern demonstration."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from autogen import ConversableAgent
from autogen.agentchat.group import (
    AgentTarget,
    ContextVariables,
    ExpressionContextCondition,
    OnContextCondition,
    ReplyResult,
    RevertToUserTarget,
)
from autogen.agentchat.group.patterns import DefaultPattern
from pydantic import BaseModel, Field

from ..config import get_llm_config


class ValidationResult(BaseModel):
    ok: bool
    error: Optional[str] = None


class InventoryResult(BaseModel):
    ok: bool
    reserved_items: Dict[str, int] = Field(default_factory=dict)
    error: Optional[str] = None


class PaymentResult(BaseModel):
    ok: bool
    transaction_id: Optional[str] = None
    error: Optional[str] = None


# Simplified order used when callers do not provide their own payload.
DEFAULT_ORDER = {
    "order_id": "ORD-12345",
    "items": {"paper_summaries": 1, "demo_tokens": 2},
    "total": 149.99,
    "currency": "USD",
}


def prepare_pipeline_demo(
    *,
    order: Optional[Dict[str, Any]] = None,
    model: Optional[str] = None,
    seed: Optional[int] = None,
    execute: bool = False,
) -> Dict[str, Any]:
    """Build a pipeline pattern with validation, inventory, payment, and notification stages."""

    llm_config = get_llm_config(model=model, seed=seed)
    order_payload = order or DEFAULT_ORDER

    context = ContextVariables(
        {
            "pipeline_started": False,
            "validation_completed": False,
            "inventory_completed": False,
            "payment_completed": False,
            "notification_completed": False,
            "order_details": order_payload,
        }
    )

    def start_pipeline(payload: str, context_variables: ContextVariables) -> ReplyResult:
        context_variables["pipeline_started"] = True
        context_variables["order_details"] = json.loads(payload)
        return ReplyResult(
            message="Order received, sending to validation stage.",
            context_variables=context_variables,
            target=AgentTarget(validation_agent),
        )

    def run_validation(context_variables: ContextVariables) -> ReplyResult:
        data = ValidationResult(ok=True)
        context_variables["validation_completed"] = True
        context_variables["validation_result"] = data.model_dump()
        return ReplyResult(
            message="Validation passed.",
            context_variables=context_variables,
            target=AgentTarget(inventory_agent),
        )

    def run_inventory(context_variables: ContextVariables) -> ReplyResult:
        data = InventoryResult(ok=True, reserved_items={"paper_summaries": 1, "demo_tokens": 2})
        context_variables["inventory_completed"] = True
        context_variables["inventory_result"] = data.model_dump()
        return ReplyResult(
            message="Inventory reserved successfully.",
            context_variables=context_variables,
            target=AgentTarget(payment_agent),
        )

    def run_payment(context_variables: ContextVariables) -> ReplyResult:
        data = PaymentResult(ok=True, transaction_id="TX-demo-001")
        context_variables["payment_completed"] = True
        context_variables["payment_result"] = data.model_dump()
        return ReplyResult(
            message="Payment captured, notifying customer.",
            context_variables=context_variables,
            target=AgentTarget(notification_agent),
        )

    def send_notification(context_variables: ContextVariables) -> ReplyResult:
        context_variables["notification_completed"] = True
        return ReplyResult(
            message="Notification dispatched. Pipeline complete.",
            context_variables=context_variables,
            target=RevertToUserTarget(),
        )

    entry_agent = ConversableAgent(
        name="entry_agent",
        system_message="Receive orders and kick off the pipeline.",
        llm_config=llm_config,
        functions=[start_pipeline],
    )

    validation_agent = ConversableAgent(
        name="validation_agent",
        system_message="Validate orders before fulfilment.",
        llm_config=llm_config,
        functions=[run_validation],
    )

    inventory_agent = ConversableAgent(
        name="inventory_agent",
        system_message="Reserve inventory and report status.",
        llm_config=llm_config,
        functions=[run_inventory],
    )

    payment_agent = ConversableAgent(
        name="payment_agent",
        system_message="Process payments securely.",
        llm_config=llm_config,
        functions=[run_payment],
    )

    notification_agent = ConversableAgent(
        name="notification_agent",
        system_message="Send confirmations to customers.",
        llm_config=llm_config,
        functions=[send_notification],
    )

    pattern = DefaultPattern(
        initial_agent=entry_agent,
        agents=[
            entry_agent,
            validation_agent,
            inventory_agent,
            payment_agent,
            notification_agent,
        ],
        user_agent=None,
        context_variables=context,
        group_after_work=RevertToUserTarget(),
    )

    # Guarded handoffs ensure the stages follow the correct order.
    entry_agent.handoffs.add_context_condition(
        OnContextCondition(
            target=AgentTarget(validation_agent),
            condition=ExpressionContextCondition("${pipeline_started} == True and ${validation_completed} == False"),
        )
    )

    validation_agent.handoffs.add_context_condition(
        OnContextCondition(
            target=AgentTarget(inventory_agent),
            condition=ExpressionContextCondition("${validation_completed} == True and ${inventory_completed} == False"),
        )
    )

    inventory_agent.handoffs.add_context_condition(
        OnContextCondition(
            target=AgentTarget(payment_agent),
            condition=ExpressionContextCondition("${inventory_completed} == True and ${payment_completed} == False"),
        )
    )

    payment_agent.handoffs.add_context_condition(
        OnContextCondition(
            target=AgentTarget(notification_agent),
            condition=ExpressionContextCondition("${payment_completed} == True and ${notification_completed} == False"),
        )
    )

    payload: Dict[str, Any] = {
        "pattern": pattern,
        "context": context,
        "order": order_payload,
        "entry_agent": entry_agent,
    }

    if not execute:
        return payload

    order_json = json.dumps(order_payload)
    from autogen.agentchat import initiate_group_chat  # Lazy import for compatibility

    chat_result, ctx, last_agent = initiate_group_chat(
        pattern=pattern,
        messages=order_json,
        max_rounds=10,
    )

    payload.update({"chat_result": chat_result, "context": ctx, "last_agent": last_agent})
    return payload


__all__ = ["prepare_pipeline_demo"]


