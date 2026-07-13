# agent-eval: LangGraph vs LlamaIndex Workflows vs Claude Native

**The first reproducible benchmark combining quality metrics and infrastructure metrics across all three major agentic frameworks — using the same model, same tools, same tasks.**

## The Problem

Existing agent framework comparisons have five gaps:

1. **Infrastructure-only** — existing benchmarks measure latency and memory, not whether the agent actually solved the task
2. **Wrong model** — every published comparison uses OpenAI or Ollama; none fix Claude as the model
3. **Stale API** — LlamaIndex Workflows (now v2.x, event-driven) appears in zero benchmarks
4. **No ground truth** — opinion articles and toy tasks with no expected tool call sequences
5. **No reproducibility** — no committed results, no methodology doc, can't verify the numbers

## What This Measures

| Metric | Type | What it catches |
|--------|------|----------------|
| Tool Name Accuracy | Deterministic | Did the agent call the right tools? |
| Sequence Match | Deterministic | Did it call them in the right order? |
| Faithfulness (0–3) | LLM judge | Claims not grounded in retrieved KB/log context |
| Argument Correctness (0–3) | LLM judge | Right tool, wrong arguments |
| Task Completion (0–3) | LLM judge | Did the agent actually resolve the ticket? |
| Step Efficiency (0–3) | LLM judge | Unnecessary or redundant tool calls |
| TTFT / Latency (ms) | Deterministic | Framework overhead on tool dispatch |
| Cost (USD) | Deterministic | Token usage across all turns |

**Judge model**: `claude-opus-4-8` (different tier from agent model to avoid self-enhancement bias)  
**Agent model**: `claude-3-5-sonnet-20241022` (identical across all three frameworks)

## Results

| Framework | Tool Accuracy | Faithfulness | Task Completion | Step Efficiency | Avg Latency | Total Cost |
|-----------|:---:|:---:|:---:|:---:|:---:|:---:|
| Claude Native | **89.5%** | **2.87/3** | 2.61/3 | 2.70/3 | 4,924 ms | $0.1798 |
| LangGraph 1.2 | 88.1% | 2.85/3 | **2.75/3** | 2.45/3 | 6,349 ms | $0.2019 |
| LlamaIndex Workflows | 86.9% | 2.70/3 | 2.60/3 | **2.80/3** | 5,851 ms | $0.1931 |

**Key findings**:
- Claude Native is **22% faster** than LangGraph — framework overhead is real and measurable
- LangGraph scores highest on **task completion** — structured state helps complex multi-step tasks
- LlamaIndex scores highest on **step efficiency** — event-driven dispatch avoids redundant calls
- Quality delta across frameworks is ±0.3 points — **the framework barely moves the needle on quality**
- LlamaIndex shows lowest faithfulness on hard/complex tasks — higher hallucination rate on ambiguous input

## Quick Start

```bash
git clone https://github.com/Chandrudp29/agent-eval
cd agent-eval
pip install -r requirements.txt

# View results dashboard — no API key needed
streamlit run app.py

# Run your own benchmark
cp .env.example .env          # Add your ANTHROPIC_API_KEY
python run_benchmark.py --dry-run          # 3 tasks, no judge  (~$0.02, ~30s)
python run_benchmark.py --tasks 5          # 5 tasks with judge (~$1.50, ~5 min)
python run_benchmark.py                    # Full 20-task run   (~$6-8,  ~25 min)
```

## Architecture

```
agents/
  claude_native_agent.py    ← Direct Anthropic API, manual tool_use loop
  langgraph_agent.py        ← LangGraph 1.2 StateGraph + ToolNode
  llamaindex_agent.py       ← LlamaIndex Workflows 2.x event-driven steps

tasks/
  it_support.json           ← 20 tasks with expected_tool_calls, resolution, final action

tools/
  search_kb / query_logs / escalate / send_email   ← identical mock implementations

eval/
  metrics.py                ← Deterministic metrics (no LLM)
  judge.py                  ← Claude Opus 4.8 as judge (4 metrics, temp=0)
  runner.py                 ← Orchestrates run → score → record

data/precomputed/
  baseline_results.json     ← Committed results — dashboard runs without API keys
```

**Fairness constraints** — identical across all frameworks:
- Model: `claude-3-5-sonnet-20241022`, Temperature: `0`
- System prompt: verbatim identical
- Tools: same 4 mock implementations, same function signatures
- No framework-specific prompt tuning

## Task Suite

20 IT support tickets across 4 difficulty levels with ground truth tool sequences:

| Level | Count | Tool Calls | Examples |
|-------|:---:|:---:|---------|
| Easy | 5 | 1–2 | Password expired, VPN not connecting, printer offline |
| Medium | 7 | 2–3 | 403 Forbidden (RBAC), Teams crash (DLL missing), account lockout |
| Hard | 5 | 3–5 | DB connection pool exhaustion, Docker DNS failure, stolen laptop |
| Complex | 3 | 4–6 | Tech support scam, 45-user office relocation, insider threat exfiltration |

## Reproducing the Results

Full methodology, verbatim prompt templates, scoring rubrics: [docs/methodology.md](docs/methodology.md)

**Cost estimate**:
- Dry run (3 tasks, no judge): ~$0.02
- 5 tasks with judge: ~$1.50
- Full run (20 tasks, 4 metrics): ~$6–8

## Limitations

- Mock tools only — no real KB retrieval or log query
- Single model (`claude-3-5-sonnet-20241022`) — results may differ with other models
- No streaming latency measurement
- Precomputed results are a single run — production use should average over multiple runs

## Author

**Chandrashekar DP** — Senior AI Engineer at Fractal Analytics  
AI Safety research · Mechanistic interpretability · Enterprise RAG systems

[GitHub](https://github.com/Chandrudp29) · [email](mailto:chandrudp29@gmail.com) · [enterprise-rag-patterns](https://github.com/Chandrudp29/enterprise-rag-patterns) · [fragile-safety](https://github.com/Chandrudp29/fragile-safety)
