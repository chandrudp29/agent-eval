"""Verify all 3 agents return valid AgentResult schema.

Uses unittest.mock to patch the Anthropic SDK — no API key or real calls required.
"""

from __future__ import annotations

import sys
import types
from unittest.mock import MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Minimal stubs so imports don't require optional heavy packages
# ---------------------------------------------------------------------------

def _stub_module(name: str):
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    return mod


for _pkg in ["langchain_core", "langchain_anthropic", "langgraph", "langgraph.graph",
             "langgraph.prebuilt", "llama_index", "llama_index.core",
             "llama_index.core.workflow", "llama_index.core.tools",
             "llama_index.llms.anthropic"]:
    if _pkg not in sys.modules:
        _stub_module(_pkg)

# langgraph stubs
lg_graph = sys.modules["langgraph.graph"]
lg_graph.StateGraph = MagicMock()
lg_graph.END = "END"
lg_graph.START = "START"
lg_graph.add_messages = MagicMock()

lg_prebuilt = sys.modules["langgraph.prebuilt"]
lg_prebuilt.ToolNode = MagicMock()
lg_prebuilt.tools_condition = MagicMock()

lc_core = sys.modules["langchain_core"]
lc_core.messages = MagicMock()
lc_core.tools = MagicMock()
lc_tools_mod = _stub_module("langchain_core.tools")
lc_tools_mod.tool = lambda fn: fn

lc_anthropic = sys.modules["langchain_anthropic"]
lc_anthropic.ChatAnthropic = MagicMock()

# llama-index stubs
li_workflow = sys.modules["llama_index.core.workflow"]
li_workflow.Workflow = MagicMock()
li_workflow.step = lambda fn: fn
li_workflow.StartEvent = MagicMock()
li_workflow.StopEvent = MagicMock()
li_workflow.Event = MagicMock()

li_tools = sys.modules["llama_index.core.tools"]
li_tools.FunctionTool = MagicMock()

li_llms = sys.modules["llama_index.llms.anthropic"]
li_llms.Anthropic = MagicMock()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_text_block(text: str):
    blk = MagicMock()
    blk.type = "text"
    blk.text = text
    return blk


def _make_tool_use_block(tool_id: str, name: str, input_: dict):
    blk = MagicMock()
    blk.type = "tool_use"
    blk.id = tool_id
    blk.name = name
    blk.input = input_
    return blk


def _make_response(content_blocks, stop_reason="end_turn", in_tok=100, out_tok=50):
    resp = MagicMock()
    resp.content = content_blocks
    resp.stop_reason = stop_reason
    resp.usage.input_tokens = in_tok
    resp.usage.output_tokens = out_tok
    return resp


SIMPLE_TASK_INPUT = "User: I cannot access my work email. Error: Authentication failed."
SIMPLE_TASK_CONTEXT = "KB: AD passwords expire every 90 days. Reset via self-service portal."

# ---------------------------------------------------------------------------
# Claude Native Agent tests
# ---------------------------------------------------------------------------

class TestClaudeNativeAgent:
    def _make_agent(self, mock_create):
        from agents.claude_native_agent import ClaudeNativeAgent
        agent = ClaudeNativeAgent()
        agent._client = MagicMock()
        agent._client.messages.create = mock_create
        return agent

    def _mock_two_turn(self):
        first_resp = _make_response(
            [_make_tool_use_block("t1", "search_kb", {"query": "email authentication"})],
            stop_reason="tool_use", in_tok=120, out_tok=30,
        )
        second_resp = _make_response(
            [_make_text_block("The issue is an expired AD password. Please reset via the self-service portal.")],
            stop_reason="end_turn", in_tok=200, out_tok=60,
        )
        mock_create = MagicMock(side_effect=[first_resp, second_resp])
        return mock_create

    def test_returns_valid_result_schema(self):
        from agents.claude_native_agent import ClaudeNativeAgent
        with patch("anthropic.Anthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_cls.return_value = mock_instance
            mock_instance.messages.create = self._mock_two_turn()

            agent = ClaudeNativeAgent()
            result = agent.run(SIMPLE_TASK_INPUT, SIMPLE_TASK_CONTEXT)

        assert result.framework == "claude_native"
        assert isinstance(result.final_output, str)
        assert len(result.final_output) > 0
        assert result.input_tokens > 0
        assert result.output_tokens > 0
        assert result.total_latency_ms >= 0
        assert result.ttft_ms >= 0
        assert result.error is None

    def test_tool_calls_logged(self):
        from agents.claude_native_agent import ClaudeNativeAgent
        with patch("anthropic.Anthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_cls.return_value = mock_instance
            mock_instance.messages.create = self._mock_two_turn()

            agent = ClaudeNativeAgent()
            result = agent.run(SIMPLE_TASK_INPUT, SIMPLE_TASK_CONTEXT)

        assert len(result.tool_calls) >= 1
        tc = result.tool_calls[0]
        assert tc.tool_name == "search_kb"
        assert isinstance(tc.args, dict)
        assert isinstance(tc.output, str)

    def test_cost_property(self):
        from agents.claude_native_agent import ClaudeNativeAgent
        with patch("anthropic.Anthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_cls.return_value = mock_instance
            mock_instance.messages.create = self._mock_two_turn()

            agent = ClaudeNativeAgent()
            result = agent.run(SIMPLE_TASK_INPUT, SIMPLE_TASK_CONTEXT)

        assert result.cost_usd > 0
        expected = (result.input_tokens / 1_000_000 * 3.0) + (result.output_tokens / 1_000_000 * 15.0)
        assert abs(result.cost_usd - expected) < 1e-9


# ---------------------------------------------------------------------------
# AgentResult dataclass tests (framework-agnostic)
# ---------------------------------------------------------------------------

class TestAgentResult:
    def test_cost_calculation(self):
        from agents.base import AgentResult
        r = AgentResult(
            task_id="IT-001",
            framework="test",
            final_output="ok",
            tool_calls=[],
            ttft_ms=100.0,
            total_latency_ms=500.0,
            input_tokens=1_000_000,
            output_tokens=1_000_000,
            error=None,
        )
        assert r.cost_usd == pytest.approx(3.0 + 15.0)

    def test_zero_tokens(self):
        from agents.base import AgentResult
        r = AgentResult(
            task_id="IT-001",
            framework="test",
            final_output="",
            tool_calls=[],
            ttft_ms=0.0,
            total_latency_ms=0.0,
            input_tokens=0,
            output_tokens=0,
            error=None,
        )
        assert r.cost_usd == 0.0


# ---------------------------------------------------------------------------
# Deterministic metrics tests
# ---------------------------------------------------------------------------

class TestDeterministicMetrics:
    def _make_result(self, tool_names: list[str]):
        from agents.base import AgentResult, ToolCallRecord
        return AgentResult(
            task_id="IT-001",
            framework="test",
            final_output="done",
            tool_calls=[ToolCallRecord(tool_name=n, args={}, output="ok") for n in tool_names],
            ttft_ms=200.0,
            total_latency_ms=1000.0,
            input_tokens=500,
            output_tokens=100,
            error=None,
        )

    def _make_task(self, expected_tools: list[str]):
        from tasks.schema import Task, ExpectedToolCall
        return Task(
            id="IT-001",
            difficulty="easy",
            input="test input",
            context="test context",
            available_tools=["search_kb", "query_logs", "escalate", "send_email"],
            expected_tool_calls=[ExpectedToolCall(tool=t, args={}) for t in expected_tools],
            expected_resolution="test",
            correct_final_action="send_email",
        )

    def test_perfect_tool_accuracy(self):
        from eval.metrics import tool_name_accuracy
        result = self._make_result(["search_kb", "query_logs"])
        task = self._make_task(["search_kb", "query_logs"])
        assert tool_name_accuracy(result, task) == 1.0

    def test_partial_tool_accuracy(self):
        from eval.metrics import tool_name_accuracy
        result = self._make_result(["search_kb"])
        task = self._make_task(["search_kb", "query_logs"])
        assert tool_name_accuracy(result, task) == pytest.approx(0.5)

    def test_tool_sequence_match_true(self):
        from eval.metrics import tool_sequence_match
        result = self._make_result(["search_kb", "query_logs", "escalate"])
        task = self._make_task(["search_kb", "escalate"])
        assert tool_sequence_match(result, task) is True

    def test_tool_sequence_match_false(self):
        from eval.metrics import tool_sequence_match
        result = self._make_result(["escalate", "search_kb"])
        task = self._make_task(["search_kb", "escalate"])
        # subsequence: escalate appears before search_kb in called — subsequence fails
        assert tool_sequence_match(result, task) is False

    def test_compute_deterministic_metrics_fields(self):
        from eval.metrics import compute_deterministic_metrics
        result = self._make_result(["search_kb"])
        task = self._make_task(["search_kb"])
        metrics = compute_deterministic_metrics(result, task)
        required = {
            "tool_name_accuracy", "tool_sequence_match", "tool_calls_made",
            "tool_calls_expected", "ttft_ms", "total_latency_ms",
            "input_tokens", "output_tokens", "cost_usd", "has_error",
        }
        assert required.issubset(set(metrics.keys()))


# ---------------------------------------------------------------------------
# Mock tool tests
# ---------------------------------------------------------------------------

class TestMockTools:
    def setup_method(self):
        from tools import reset_escalations, reset_emails
        reset_escalations()
        reset_emails()

    def test_search_kb_returns_string(self):
        from tools.search_kb import search_kb
        result = search_kb("email authentication")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_query_logs_returns_string(self):
        from tools.query_logs import query_logs
        result = query_logs("email", "auth_failure")
        assert isinstance(result, str)

    def test_escalate_records_entry(self):
        from tools.escalate import escalate, get_escalations
        result = escalate("security", "high", "Phishing attempt detected")
        assert "ESC-" in result
        escalations = get_escalations()
        assert len(escalations) == 1
        assert escalations[0]["team"] == "security"

    def test_send_email_records_entry(self):
        from tools.send_email import send_email, get_sent_emails
        result = send_email("user@example.com", "Your ticket", "It has been resolved.")
        assert isinstance(result, str)
        emails = get_sent_emails()
        assert len(emails) == 1
        assert emails[0]["to"] == "user@example.com"
