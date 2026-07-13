"""Orchestrates: load tasks → run agent → compute metrics → return full result record."""

from __future__ import annotations

import datetime

from agents.base import AgentResult, AgentRunner
from tasks.schema import Task
from eval.metrics import compute_deterministic_metrics
from eval.judge import score_all


def run_single(agent: AgentRunner, task: Task, skip_judge: bool = False) -> dict:
    """Run one task with one agent and return the complete result record."""
    agent_result: AgentResult = agent.run(task_input=task.input, context=task.context)
    agent_result.task_id = task.id

    deterministic = compute_deterministic_metrics(agent_result, task)

    judge_scores = {}
    if not skip_judge and not agent_result.error:
        judge_scores = score_all(agent_result, task)

    return {
        "task_id": task.id,
        "difficulty": task.difficulty,
        "framework": agent.framework_name,
        "run_timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        **deterministic,
        "faithfulness": judge_scores.get("faithfulness", None),
        "argument_correctness": judge_scores.get("argument_correctness", None),
        "task_completion": judge_scores.get("task_completion", None),
        "step_efficiency": judge_scores.get("step_efficiency", None),
        "judge_details": {
            "faithfulness": judge_scores.get("faithfulness_detail"),
            "argument_correctness": judge_scores.get("argument_correctness_detail"),
            "task_completion": judge_scores.get("task_completion_detail"),
            "step_efficiency": judge_scores.get("step_efficiency_detail"),
        },
        "agent_output": agent_result.final_output,
        "tool_trace": [
            {"tool_name": tc.tool_name, "args": tc.args, "output": tc.output}
            for tc in agent_result.tool_calls
        ],
        "error": agent_result.error,
    }


def run_benchmark(
    agents: list[AgentRunner],
    tasks: list[Task],
    skip_judge: bool = False,
    verbose: bool = True,
) -> list[dict]:
    """Run all agents × all tasks and return list of result records."""
    results = []
    total = len(agents) * len(tasks)
    done = 0

    for task in tasks:
        for agent in agents:
            done += 1
            if verbose:
                print(f"[{done}/{total}] {agent.framework_name} — {task.id} ({task.difficulty})")
            try:
                record = run_single(agent, task, skip_judge=skip_judge)
            except Exception as exc:
                record = {
                    "task_id": task.id,
                    "difficulty": task.difficulty,
                    "framework": agent.framework_name,
                    "run_timestamp": datetime.datetime.utcnow().isoformat() + "Z",
                    "error": str(exc),
                }
            results.append(record)

    return results
