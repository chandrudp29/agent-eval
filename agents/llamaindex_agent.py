"""LlamaIndex Workflows 2.x agent — event-driven FunctionCallingAgent pattern."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from llama_index.core.llms import ChatMessage
from llama_index.core.memory import ChatMemoryBuffer
from llama_index.core.tools import FunctionTool, ToolSelection, ToolOutput
from llama_index.core.tools.types import BaseTool
from llama_index.core.workflow import (
    Context,
    Workflow,
    StartEvent,
    StopEvent,
    Event,
    step,
)
from llama_index.llms.anthropic import Anthropic as LlamaAnthropic

from .base import AgentResult, AgentRunner, ToolCallRecord, AGENT_MODEL, TEMPERATURE, SYSTEM_PROMPT
from tools import search_kb, query_logs, escalate, send_email
from tools.escalate import reset_escalations
from tools.send_email import reset_sent_emails


class InputEvent(Event):
    input: list[ChatMessage]


class ToolCallEvent(Event):
    tool_calls: list[ToolSelection]


class _FunctionCallingWorkflow(Workflow):
    def __init__(self, llm, tools: list[BaseTool], **kwargs):
        super().__init__(**kwargs)
        self.llm = llm
        self.tools = tools

    @step
    async def prepare_chat_history(self, ctx: Context, ev: StartEvent) -> InputEvent:
        await ctx.store.set("tool_records", [])
        memory = ChatMemoryBuffer.from_defaults(llm=self.llm)
        system_msg = ChatMessage(role="system", content=ev.system_prompt)
        user_msg = ChatMessage(role="user", content=ev.user_input)
        memory.put(system_msg)
        memory.put(user_msg)
        await ctx.store.set("memory", memory)
        return InputEvent(input=memory.get())

    @step
    async def handle_llm_input(self, ctx: Context, ev: InputEvent) -> ToolCallEvent | StopEvent:
        response = await self.llm.achat_with_tools(
            self.tools, chat_history=ev.input, allow_parallel_tool_calls=False
        )
        memory = await ctx.store.get("memory")
        memory.put(response.message)
        await ctx.store.set("memory", memory)

        tool_calls = self.llm.get_tool_calls_from_response(response, error_on_no_tool_call=False)
        if not tool_calls:
            text = response.message.content or ""
            return StopEvent(result={"output": text, "tool_records": await ctx.store.get("tool_records", default=[])})
        return ToolCallEvent(tool_calls=tool_calls)

    @step
    async def handle_tool_calls(self, ctx: Context, ev: ToolCallEvent) -> InputEvent:
        tools_by_name = {t.metadata.get_name(): t for t in self.tools}
        tool_msgs: list[ChatMessage] = []
        records: list[dict] = await ctx.store.get("tool_records", default=[])

        for tc in ev.tool_calls:
            t = tools_by_name.get(tc.tool_name)
            extra = {"tool_call_id": tc.tool_id, "name": tc.tool_name}
            if not t:
                tool_msgs.append(ChatMessage(role="tool", content=f"Tool {tc.tool_name} not found.", additional_kwargs=extra))
                continue
            try:
                output: ToolOutput = t(**tc.tool_kwargs)
                records.append({"tool_name": tc.tool_name, "args": tc.tool_kwargs, "output": output.content})
                tool_msgs.append(ChatMessage(role="tool", content=output.content, additional_kwargs=extra))
            except Exception as exc:
                tool_msgs.append(ChatMessage(role="tool", content=f"Error: {exc}", additional_kwargs=extra))

        await ctx.store.set("tool_records", records)
        memory = await ctx.store.get("memory")
        for m in tool_msgs:
            memory.put(m)
        await ctx.store.set("memory", memory)
        return InputEvent(input=memory.get())


def _make_tools() -> list[BaseTool]:
    def _search_kb(query: str) -> str:
        """Search the IT knowledge base for articles relevant to the query."""
        return search_kb(query=query)

    def _query_logs(service: str, event_type: str) -> str:
        """Query system logs for a specific service and event type."""
        return query_logs(service=service, event_type=event_type)

    def _escalate(team: str, priority: str, reason: str) -> str:
        """Escalate an IT issue to a specialist team. Priority: low, medium, high, critical."""
        return escalate(team=team, priority=priority, reason=reason)

    def _send_email(to: str, subject: str, body: str) -> str:
        """Send an email to a user or team with resolution steps."""
        return send_email(to=to, subject=subject, body=body)

    return [
        FunctionTool.from_defaults(_search_kb),
        FunctionTool.from_defaults(_query_logs),
        FunctionTool.from_defaults(_escalate),
        FunctionTool.from_defaults(_send_email),
    ]


class LlamaIndexAgent(AgentRunner):
    framework_name = "llamaindex"

    def __init__(self) -> None:
        self._llm = LlamaAnthropic(
            model=AGENT_MODEL,
            temperature=TEMPERATURE,
            max_tokens=4096,
        )
        self._tools = _make_tools()
        self._workflow = _FunctionCallingWorkflow(
            llm=self._llm, tools=self._tools, timeout=120
        )

    def run(self, task_input: str, context: str) -> AgentResult:
        reset_escalations()
        reset_sent_emails()

        result = AgentResult(task_id="", framework=self.framework_name, final_output="")
        start = time.perf_counter()

        user_input = f"Ticket:\n{task_input}\n\nContext:\n{context}"

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        wf_result = loop.run_until_complete(
            self._workflow.run(system_prompt=SYSTEM_PROMPT, user_input=user_input)
        )

        result.ttft_ms = self._elapsed_ms(start)
        result.total_latency_ms = self._elapsed_ms(start)
        result.final_output = wf_result.get("output", "")

        for rec in wf_result.get("tool_records", []):
            result.tool_calls.append(
                ToolCallRecord(
                    tool_name=rec["tool_name"],
                    args=rec["args"],
                    output=rec["output"],
                )
            )

        return result
