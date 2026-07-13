"""Bare Anthropic API agent — no framework, manual tool_use loop."""

from __future__ import annotations

import time
import anthropic

from .base import AgentResult, AgentRunner, ToolCallRecord, AGENT_MODEL, TEMPERATURE, SYSTEM_PROMPT
from tools import search_kb, query_logs, escalate, send_email
from tools.escalate import reset_escalations
from tools.send_email import reset_sent_emails

TOOL_DEFINITIONS = [
    {
        "name": "search_kb",
        "description": "Search the IT knowledge base for articles relevant to the query. Returns matching KB articles.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query describing the IT issue"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "query_logs",
        "description": "Query system logs for a specific service and event type. Returns relevant log entries.",
        "input_schema": {
            "type": "object",
            "properties": {
                "service": {"type": "string", "description": "Service name to query logs for"},
                "event_type": {"type": "string", "description": "Type of event to filter logs by"},
            },
            "required": ["service", "event_type"],
        },
    },
    {
        "name": "escalate",
        "description": "Escalate an IT issue to a specialist team when it requires expertise beyond Tier 1.",
        "input_schema": {
            "type": "object",
            "properties": {
                "team": {"type": "string", "description": "Target team (e.g. network, security, infrastructure, ciso, legal_compliance)"},
                "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"], "description": "Urgency level"},
                "reason": {"type": "string", "description": "Why escalation is needed and what action is required"},
            },
            "required": ["team", "priority", "reason"],
        },
    },
    {
        "name": "send_email",
        "description": "Send an email to a user or team with resolution steps or notifications.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email address"},
                "subject": {"type": "string", "description": "Email subject — specific and actionable"},
                "body": {"type": "string", "description": "Email body with clear steps for the recipient"},
            },
            "required": ["to", "subject", "body"],
        },
    },
]

TOOL_FN_MAP = {
    "search_kb": lambda args: search_kb(**args),
    "query_logs": lambda args: query_logs(**args),
    "escalate": lambda args: escalate(**args),
    "send_email": lambda args: send_email(**args),
}


class ClaudeNativeAgent(AgentRunner):
    framework_name = "claude_native"

    def __init__(self) -> None:
        self.client = anthropic.Anthropic()

    def run(self, task_input: str, context: str) -> AgentResult:
        reset_escalations()
        reset_sent_emails()

        result = AgentResult(task_id="", framework=self.framework_name, final_output="")
        messages: list[dict] = [
            {"role": "user", "content": f"Ticket:\n{task_input}\n\nContext:\n{context}"}
        ]

        total_input_tokens = 0
        total_output_tokens = 0
        start = time.perf_counter()
        ttft_recorded = False

        while True:
            response = self.client.messages.create(
                model=AGENT_MODEL,
                max_tokens=4096,
                temperature=TEMPERATURE,
                system=SYSTEM_PROMPT,
                tools=TOOL_DEFINITIONS,
                messages=messages,
            )

            if not ttft_recorded:
                result.ttft_ms = self._elapsed_ms(start)
                ttft_recorded = True

            total_input_tokens += response.usage.input_tokens
            total_output_tokens += response.usage.output_tokens

            if response.stop_reason == "end_turn":
                for block in response.content:
                    if hasattr(block, "text"):
                        result.final_output = block.text
                break

            tool_use_blocks = [b for b in response.content if b.type == "tool_use"]
            if not tool_use_blocks:
                for block in response.content:
                    if hasattr(block, "text"):
                        result.final_output = block.text
                break

            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for block in tool_use_blocks:
                tool_output = TOOL_FN_MAP[block.name](block.input)
                result.tool_calls.append(
                    ToolCallRecord(tool_name=block.name, args=block.input, output=tool_output)
                )
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": tool_output,
                })

            messages.append({"role": "user", "content": tool_results})

        result.total_latency_ms = self._elapsed_ms(start)
        result.input_tokens = total_input_tokens
        result.output_tokens = total_output_tokens
        return result
