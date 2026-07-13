"""Shared AgentResult dataclass and abstract AgentRunner interface."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

AGENT_MODEL = "claude-3-5-sonnet-20241022"
TEMPERATURE = 0

SYSTEM_PROMPT = """You are an IT support agent. Your job is to resolve IT support tickets.

You have access to four tools:
- search_kb: Search the IT knowledge base for relevant articles
- query_logs: Query system logs to diagnose issues
- escalate: Escalate to a specialist team when the issue is beyond Tier 1
- send_email: Send an email to the user or a team with resolution steps

Guidelines:
- Always search the KB first to find relevant information
- Use query_logs to get specific diagnostic data about the issue
- Provide clear, actionable resolution steps
- Escalate to the right team when the issue requires specialist involvement
- Send a confirmation email to the user with the resolution or next steps
- Be concise and professional"""


@dataclass
class ToolCallRecord:
    tool_name: str
    args: dict[str, Any]
    output: str


@dataclass
class AgentResult:
    task_id: str
    framework: str
    final_output: str
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    ttft_ms: float = 0.0
    total_latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    error: str | None = None

    @property
    def cost_usd(self) -> float:
        """Estimated cost at Claude 3.5 Sonnet pricing: $3/M input, $15/M output."""
        return (self.input_tokens / 1_000_000 * 3.0) + (self.output_tokens / 1_000_000 * 15.0)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "framework": self.framework,
            "final_output": self.final_output,
            "tool_calls": [
                {"tool_name": t.tool_name, "args": t.args, "output": t.output}
                for t in self.tool_calls
            ],
            "ttft_ms": round(self.ttft_ms, 1),
            "total_latency_ms": round(self.total_latency_ms, 1),
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cost_usd": round(self.cost_usd, 6),
            "error": self.error,
        }


class AgentRunner(ABC):
    """Abstract base class for all framework implementations."""

    framework_name: str = "base"

    @abstractmethod
    def run(self, task_input: str, context: str) -> AgentResult:
        """Run the agent on a task. Must be implemented by each framework."""

    def _make_result(self, task_id: str) -> AgentResult:
        return AgentResult(task_id=task_id, framework=self.framework_name, final_output="")

    def _elapsed_ms(self, start: float) -> float:
        return (time.perf_counter() - start) * 1000
