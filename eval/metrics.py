"""Deterministic evaluation metrics — no LLM calls required."""

from __future__ import annotations

from agents.base import AgentResult, ToolCallRecord
from tasks.schema import Task


def tool_name_accuracy(result: AgentResult, task: Task) -> float:
    """Fraction of expected tools that were actually called (order-independent)."""
    expected = {tc.tool for tc in task.expected_tool_calls}
    called = {tc.tool_name for tc in result.tool_calls}
    if not expected:
        return 1.0
    return len(expected & called) / len(expected)


def tool_sequence_match(result: AgentResult, task: Task) -> bool:
    """True if the agent called tools in the same order as expected (subsequence check)."""
    expected = [tc.tool for tc in task.expected_tool_calls]
    called = [tc.tool_name for tc in result.tool_calls]
    it = iter(called)
    return all(tool in it for tool in expected)


def compute_deterministic_metrics(result: AgentResult, task: Task) -> dict:
    return {
        "tool_name_accuracy": round(tool_name_accuracy(result, task), 4),
        "tool_sequence_match": tool_sequence_match(result, task),
        "tool_calls_made": len(result.tool_calls),
        "tool_calls_expected": len(task.expected_tool_calls),
        "ttft_ms": round(result.ttft_ms, 1),
        "total_latency_ms": round(result.total_latency_ms, 1),
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "cost_usd": round(result.cost_usd, 6),
        "has_error": result.error is not None,
    }
