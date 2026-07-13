from dataclasses import dataclass, field
from typing import Literal


@dataclass
class ExpectedToolCall:
    tool: str
    args: dict


@dataclass
class Task:
    id: str
    difficulty: Literal["easy", "medium", "hard", "complex"]
    input: str
    context: str
    available_tools: list[str]
    expected_tool_calls: list[ExpectedToolCall]
    expected_resolution: str
    correct_final_action: str

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        return cls(
            id=d["id"],
            difficulty=d["difficulty"],
            input=d["input"],
            context=d["context"],
            available_tools=d["available_tools"],
            expected_tool_calls=[
                ExpectedToolCall(tool=t["tool"], args=t["args"])
                for t in d["expected_tool_calls"]
            ],
            expected_resolution=d["expected_resolution"],
            correct_final_action=d["correct_final_action"],
        )


def load_tasks(path: str | None = None) -> list[Task]:
    import json
    from pathlib import Path

    if path is None:
        path = Path(__file__).parent / "it_support.json"
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return [Task.from_dict(d) for d in raw]
