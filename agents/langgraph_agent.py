"""LangGraph 1.2 agent — StateGraph + ToolNode + tools_condition."""

from __future__ import annotations

import time
from typing import Annotated, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool as lc_tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from .base import AgentResult, AgentRunner, ToolCallRecord, AGENT_MODEL, TEMPERATURE, SYSTEM_PROMPT
from tools import search_kb, query_logs, escalate, send_email
from tools.escalate import reset_escalations
from tools.send_email import reset_sent_emails


@lc_tool
def lc_search_kb(query: str) -> str:
    """Search the IT knowledge base for articles relevant to the query."""
    return search_kb(query=query)


@lc_tool
def lc_query_logs(service: str, event_type: str) -> str:
    """Query system logs for a specific service and event type."""
    return query_logs(service=service, event_type=event_type)


@lc_tool
def lc_escalate(team: str, priority: str, reason: str) -> str:
    """Escalate an IT issue to a specialist team. Priority: low, medium, high, critical."""
    return escalate(team=team, priority=priority, reason=reason)


@lc_tool
def lc_send_email(to: str, subject: str, body: str) -> str:
    """Send an email to a user or team with resolution steps."""
    return send_email(to=to, subject=subject, body=body)


TOOLS = [lc_search_kb, lc_query_logs, lc_escalate, lc_send_email]


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


class LangGraphAgent(AgentRunner):
    framework_name = "langgraph"

    def __init__(self) -> None:
        self._llm = ChatAnthropic(
            model=AGENT_MODEL,
            temperature=TEMPERATURE,
            max_tokens=4096,
        ).bind_tools(TOOLS)
        self._graph = self._build_graph()

    def _build_graph(self):
        def call_model(state: AgentState):
            return {"messages": [self._llm.invoke(state["messages"])]}

        builder = StateGraph(AgentState)
        builder.add_node("agent", call_model)
        builder.add_node("tools", ToolNode(TOOLS))
        builder.add_edge(START, "agent")
        builder.add_conditional_edges("agent", tools_condition)
        builder.add_edge("tools", "agent")
        return builder.compile()

    def run(self, task_input: str, context: str) -> AgentResult:
        reset_escalations()
        reset_sent_emails()

        result = AgentResult(task_id="", framework=self.framework_name, final_output="")
        start = time.perf_counter()

        initial_messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Ticket:\n{task_input}\n\nContext:\n{context}"),
        ]

        final_state = self._graph.invoke(
            {"messages": initial_messages},
            config={"recursion_limit": 25},
        )

        result.ttft_ms = self._elapsed_ms(start)
        result.total_latency_ms = self._elapsed_ms(start)

        messages = final_state["messages"]

        total_input = 0
        total_output = 0
        for msg in messages:
            usage = getattr(msg, "usage_metadata", None)
            if usage:
                total_input += usage.get("input_tokens", 0)
                total_output += usage.get("output_tokens", 0)

            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_result = next(
                        (m.content for m in messages if getattr(m, "tool_call_id", None) == tc["id"]),
                        "",
                    )
                    result.tool_calls.append(
                        ToolCallRecord(
                            tool_name=tc["name"],
                            args=tc["args"],
                            output=str(tool_result),
                        )
                    )

        result.input_tokens = total_input
        result.output_tokens = total_output

        last_ai = next(
            (m for m in reversed(messages) if m.__class__.__name__ == "AIMessage" and getattr(m, "content", "")),
            None,
        )
        if last_ai:
            content = last_ai.content
            result.final_output = content if isinstance(content, str) else str(content)

        return result
