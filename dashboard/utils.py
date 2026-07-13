"""Shared chart helpers, color palette, and data loading for all dashboard tabs."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

FRAMEWORK_COLORS = {
    "claude_native": "#6366f1",   # indigo
    "langgraph": "#22c55e",       # green
    "llamaindex": "#f97316",      # orange
}

FRAMEWORK_LABELS = {
    "claude_native": "Claude Native",
    "langgraph": "LangGraph 1.2",
    "llamaindex": "LlamaIndex Workflows",
}

DIFFICULTY_ORDER = ["easy", "medium", "hard", "complex"]

QUALITY_METRICS = ["faithfulness", "argument_correctness", "task_completion", "step_efficiency"]
QUALITY_LABELS = {
    "faithfulness": "Faithfulness",
    "argument_correctness": "Arg Correctness",
    "task_completion": "Task Completion",
    "step_efficiency": "Step Efficiency",
}

PRECOMPUTED_PATH = Path(__file__).parent.parent / "data" / "precomputed" / "baseline_results.json"


def load_results(path: Path | str | None = None) -> pd.DataFrame:
    target = Path(path) if path else PRECOMPUTED_PATH
    with open(target, encoding="utf-8") as f:
        records = json.load(f)
    df = pd.DataFrame(records)
    df = df[df["has_error"] == False].copy()  # noqa: E712
    df["framework_label"] = df["framework"].map(FRAMEWORK_LABELS)
    df["difficulty"] = pd.Categorical(df["difficulty"], categories=DIFFICULTY_ORDER, ordered=True)
    return df


def fw_color_list(frameworks: list[str]) -> list[str]:
    return [FRAMEWORK_COLORS.get(fw, "#888888") for fw in frameworks]


def radar_categories() -> list[str]:
    return [
        "Tool Accuracy",
        "Faithfulness",
        "Arg Correctness",
        "Task Completion",
        "Step Efficiency",
        "Speed Score",
    ]


def compute_radar_values(df: pd.DataFrame) -> dict[str, list[float]]:
    """Normalise metrics to 0-1 for radar chart. Speed score inverted from latency."""
    result = {}
    max_latency = df["total_latency_ms"].max()
    for fw, grp in df.groupby("framework"):
        speed = 1.0 - (grp["total_latency_ms"].mean() / max_latency) if max_latency > 0 else 1.0
        result[fw] = [
            round(grp["tool_name_accuracy"].mean(), 3),
            round(grp["faithfulness"].mean() / 3, 3),
            round(grp["argument_correctness"].mean() / 3, 3),
            round(grp["task_completion"].mean() / 3, 3),
            round(grp["step_efficiency"].mean() / 3, 3),
            round(speed, 3),
        ]
    return result
