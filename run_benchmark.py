"""CLI entrypoint — runs the benchmark and saves results to data/results/."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

if not os.getenv("ANTHROPIC_API_KEY"):
    print("ERROR: ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")
    sys.exit(1)

from agents import ClaudeNativeAgent, LangGraphAgent, LlamaIndexAgent
from eval.runner import run_benchmark
from tasks.schema import load_tasks

FRAMEWORK_MAP = {
    "claude_native": ClaudeNativeAgent,
    "langgraph": LangGraphAgent,
    "llamaindex": LlamaIndexAgent,
}


def parse_args():
    parser = argparse.ArgumentParser(description="agent-eval: benchmark LangGraph vs LlamaIndex vs Claude Native")
    parser.add_argument(
        "--frameworks",
        nargs="+",
        choices=list(FRAMEWORK_MAP.keys()) + ["all"],
        default=["all"],
        help="Which frameworks to benchmark (default: all)",
    )
    parser.add_argument(
        "--tasks",
        type=int,
        default=None,
        help="Number of tasks to run (default: all 20). Use 3 for a quick smoke test.",
    )
    parser.add_argument(
        "--difficulty",
        choices=["easy", "medium", "hard", "complex", "all"],
        default="all",
        help="Filter tasks by difficulty (default: all)",
    )
    parser.add_argument(
        "--skip-judge",
        action="store_true",
        help="Skip LLM-as-judge scoring (faster, deterministic metrics only)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run 3 tasks per framework, skip judge — for smoke testing",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output file path (default: data/results/run_TIMESTAMP.json)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if args.dry_run:
        args.tasks = 3
        args.skip_judge = True
        print("DRY RUN: 3 tasks per framework, judge skipped.")

    framework_names = list(FRAMEWORK_MAP.keys()) if "all" in args.frameworks else args.frameworks
    agents = [FRAMEWORK_MAP[name]() for name in framework_names]

    all_tasks = load_tasks()
    if args.difficulty != "all":
        all_tasks = [t for t in all_tasks if t.difficulty == args.difficulty]
    if args.tasks:
        all_tasks = all_tasks[: args.tasks]

    print(f"\nagent-eval benchmark")
    print(f"  Frameworks : {framework_names}")
    print(f"  Tasks      : {len(all_tasks)}")
    print(f"  Judge      : {'DISABLED' if args.skip_judge else 'Claude Opus 4.8'}")
    print(f"  Total runs : {len(agents) * len(all_tasks)}")
    print()

    results = run_benchmark(agents, all_tasks, skip_judge=args.skip_judge, verbose=True)

    if args.output:
        out_path = Path(args.output)
    elif args.dry_run:
        out_path = Path("data/results/dry_run.json")
    else:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        out_path = Path(f"data/results/run_{ts}.json")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nResults saved to: {out_path}")
    print(f"Total records  : {len(results)}")

    _print_summary(results, framework_names)


def _print_summary(results: list[dict], framework_names: list[str]):
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    header = f"{'Framework':<20} {'Tasks':>6} {'ToolAcc':>8} {'Latency':>10} {'Cost':>10} {'Completion':>11}"
    print(header)
    print("-" * 60)

    for fw in framework_names:
        fw_results = [r for r in results if r.get("framework") == fw and not r.get("error")]
        if not fw_results:
            print(f"{fw:<20} {'(no results)':>6}")
            continue

        avg_tool_acc = sum(r.get("tool_name_accuracy", 0) for r in fw_results) / len(fw_results)
        avg_latency = sum(r.get("total_latency_ms", 0) for r in fw_results) / len(fw_results)
        total_cost = sum(r.get("cost_usd", 0) for r in fw_results)
        completions = [r.get("task_completion") for r in fw_results if r.get("task_completion") is not None]
        avg_completion = sum(completions) / len(completions) if completions else float("nan")

        print(
            f"{fw:<20} {len(fw_results):>6} {avg_tool_acc:>7.1%} "
            f"{avg_latency:>9.0f}ms ${total_cost:>8.4f} "
            f"{avg_completion:>10.1f}/3"
        )

    print("=" * 60)


if __name__ == "__main__":
    main()
