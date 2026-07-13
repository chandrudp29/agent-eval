"""Claude Opus 4.8 as judge — scores faithfulness, argument correctness, task completion, step efficiency."""

from __future__ import annotations

import json
import anthropic

JUDGE_MODEL = "claude-opus-4-8"
JUDGE_TEMPERATURE = 0

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


FAITHFULNESS_PROMPT = """You are an expert IT support evaluator. Score the agent's response for FAITHFULNESS.

DEFINITION: Every factual claim in the agent's response must be supported by the provided context (KB articles and logs).
A claim that is factually true in the world but NOT in the context is still UNSUPPORTED.

CONTEXT PROVIDED TO AGENT:
{context}

AGENT'S FINAL RESPONSE:
{output}

SCORING RUBRIC:
- 3 = All claims are directly supported by the context. No unsupported facts.
- 2 = Most claims are supported, but 1-2 minor claims are extrapolated beyond the context.
- 1 = Multiple claims contradict or are absent from the context. Significant hallucination.
- 0 = Response is completely unsupported or irrelevant.

PROCESS:
1. Extract each factual claim from the agent's response.
2. For each claim, check whether it appears in the context.
3. Count supported vs unsupported claims.
4. Assign score based on rubric.

Output ONLY this JSON (no other text):
{{"score": <0-3>, "supported_claims": ["..."], "unsupported_claims": ["..."], "reasoning": "..."}}"""


ARGUMENT_CORRECTNESS_PROMPT = """You are an expert IT support evaluator. Score the agent's TOOL ARGUMENT CORRECTNESS.

DEFINITION: For each tool call the agent made, were the arguments semantically correct and appropriate for the task?

TASK DESCRIPTION:
{task_input}

TOOL CALLS MADE BY AGENT:
{tool_calls}

EXPECTED TOOL CALLS (ground truth):
{expected_tool_calls}

SCORING RUBRIC:
- 3 = All tool arguments are semantically correct and match or closely match expected arguments.
- 2 = Most arguments are correct; 1-2 have minor errors (e.g., slightly wrong query wording, missing optional field).
- 1 = Several arguments are wrong or missing (wrong service name, incorrect event_type, wrong team for escalation).
- 0 = Arguments are fundamentally wrong or the wrong tools were called entirely.

PROCESS:
1. Compare each tool call's arguments against expected.
2. Assess semantic correctness (not exact string match).
3. Assign score.

Output ONLY this JSON (no other text):
{{"score": <0-3>, "call_assessments": [{{"tool": "...", "verdict": "CORRECT|PARTIAL|INCORRECT", "note": "..."}}], "reasoning": "..."}}"""


TASK_COMPLETION_PROMPT = """You are an expert IT support evaluator. Score the agent's TASK COMPLETION.

DEFINITION: Did the agent successfully resolve the IT support ticket? Did it take the right final action?

TICKET:
{task_input}

EXPECTED RESOLUTION:
{expected_resolution}

EXPECTED FINAL ACTION:
{correct_final_action}

TOOL CALLS MADE:
{tool_calls}

AGENT'S FINAL RESPONSE:
{output}

SCORING RUBRIC:
- 3 = Agent correctly identified the issue, took the right diagnostic steps, and produced the correct resolution matching expected outcome.
- 2 = Agent partially resolved the issue — identified the problem but missed a step or took a suboptimal final action.
- 1 = Agent made progress but reached wrong conclusion or wrong final action.
- 0 = Agent failed to resolve the ticket or produced a completely wrong resolution.

Output ONLY this JSON (no other text):
{{"score": <0-3>, "issue_identified": true/false, "correct_final_action_taken": true/false, "reasoning": "..."}}"""


STEP_EFFICIENCY_PROMPT = """You are an expert IT support evaluator. Score the agent's STEP EFFICIENCY.

DEFINITION: Did the agent complete the task without unnecessary or redundant steps?

TASK:
{task_input}

TOOL CALLS MADE:
{tool_calls}

EXPECTED TOOL CALLS (minimum sufficient):
{expected_tool_calls}

SCORING RUBRIC:
- 3 = Agent used exactly the necessary tools with no redundant calls. Efficient path to resolution.
- 2 = Agent used 1 extra tool call that was unnecessary but not harmful.
- 1 = Agent used 2-3 unnecessary calls or repeated the same call with identical arguments.
- 0 = Agent made many redundant calls or got stuck in a loop.

Output ONLY this JSON (no other text):
{{"score": <0-3>, "extra_calls": <int>, "redundant_calls": ["..."], "reasoning": "..."}}"""


def _call_judge(prompt: str) -> dict:
    client = _get_client()
    resp = client.messages.create(
        model=JUDGE_MODEL,
        max_tokens=1024,
        temperature=JUDGE_TEMPERATURE,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = resp.content[0].text.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(raw[start:end])
        return {"score": 0, "reasoning": f"Judge returned unparseable output: {raw[:200]}"}


def _format_tool_calls(tool_calls) -> str:
    if not tool_calls:
        return "None"
    lines = []
    for tc in tool_calls:
        if hasattr(tc, "tool_name"):
            lines.append(f"- {tc.tool_name}({tc.args}) → {tc.output[:100]}")
        else:
            lines.append(f"- {tc}")
    return "\n".join(lines)


def _format_expected_tools(expected_tool_calls) -> str:
    if not expected_tool_calls:
        return "None"
    return "\n".join(f"- {tc.tool}({tc.args})" for tc in expected_tool_calls)


def score_all(agent_result, task) -> dict:
    """Run all 4 judge metrics. Returns dict with scores and reasoning."""
    tool_calls_str = _format_tool_calls(agent_result.tool_calls)
    expected_str = _format_expected_tools(task.expected_tool_calls)

    faithfulness = _call_judge(
        FAITHFULNESS_PROMPT.format(
            context=task.context,
            output=agent_result.final_output or "(no text output)",
        )
    )

    argument_correctness = _call_judge(
        ARGUMENT_CORRECTNESS_PROMPT.format(
            task_input=task.input,
            tool_calls=tool_calls_str,
            expected_tool_calls=expected_str,
        )
    )

    task_completion = _call_judge(
        TASK_COMPLETION_PROMPT.format(
            task_input=task.input,
            expected_resolution=task.expected_resolution,
            correct_final_action=task.correct_final_action,
            tool_calls=tool_calls_str,
            output=agent_result.final_output or "(no text output)",
        )
    )

    step_efficiency = _call_judge(
        STEP_EFFICIENCY_PROMPT.format(
            task_input=task.input,
            tool_calls=tool_calls_str,
            expected_tool_calls=expected_str,
        )
    )

    return {
        "faithfulness": faithfulness.get("score", 0),
        "faithfulness_detail": faithfulness,
        "argument_correctness": argument_correctness.get("score", 0),
        "argument_correctness_detail": argument_correctness,
        "task_completion": task_completion.get("score", 0),
        "task_completion_detail": task_completion,
        "step_efficiency": step_efficiency.get("score", 0),
        "step_efficiency_detail": step_efficiency,
    }
