# Methodology

## Benchmark Design

### Research Question
Do LangGraph 1.2, LlamaIndex Workflows (v2.x), and the bare Claude API produce meaningfully different quality outcomes when given the same model, tools, and tasks?

### Fairness Constraints
All three framework implementations share:
- **Model**: `claude-3-5-sonnet-20241022` (hardcoded — no config override)
- **Temperature**: `0` (deterministic outputs)
- **System prompt**: verbatim identical (see below)
- **Tools**: same 4 mock function implementations with identical signatures
- **No framework-specific prompt tuning**: no few-shot examples, no chain-of-thought injections

### System Prompt (verbatim, shared across all agents)
```
You are an IT support agent. Your job is to resolve IT support tickets step by step.

Use the available tools to:
1. Search the knowledge base for known solutions
2. Query system logs to diagnose the issue  
3. Escalate to the appropriate team if needed
4. Send an email to the user confirming resolution

Be concise and accurate. Only make claims supported by the KB articles and logs you retrieve.
Do not hallucinate solutions not found in the knowledge base.
```

---

## Task Suite

**Domain**: Enterprise IT support ticket resolution  
**Why**: Known correct tool sequences exist, multiple difficulty levels, mirrors real helpdesk workloads, no proprietary data required.

**20 tasks across 4 difficulty levels**:
| Level | Count | Avg Tool Calls | Description |
|-------|-------|---------------|-------------|
| Easy | 5 | 1–2 | Single-step diagnosis: clear symptoms, one KB article |
| Medium | 7 | 2–3 | Multi-step: log interpretation + KB lookup + action |
| Hard | 5 | 3–5 | Ambiguous symptoms, multi-service investigation |
| Complex | 3 | 4–6 | Multi-team incident: diagnose + escalate + notify |

**Ground truth per task**:
- `expected_tool_calls`: ordered list of (tool, args) representing the minimum sufficient sequence
- `expected_resolution`: natural language description of correct resolution
- `correct_final_action`: which tool must be called last (`send_email` or `escalate`)

---

## Framework Implementations

### LangGraph 1.2 (`agents/langgraph_agent.py`)
- `StateGraph` with `TypedDict` state + `add_messages` reducer
- `ToolNode` for standard tool dispatch
- `tools_condition` for ReAct routing
- `recursion_limit=25` to prevent infinite loops
- Token counts from `usage_metadata` on the last `AIMessage`

### LlamaIndex Workflows (`agents/llamaindex_agent.py`)
- Subclasses `Workflow` (llama-index-core)
- Steps: `prepare_chat_history` → `handle_llm_input` → `handle_tool_calls` → loop or `StopEvent`
- `FunctionTool.from_defaults()` for tool wrapping
- Async workflow run via `asyncio.get_event_loop().run_until_complete()`
- Tool call history stored in `ctx.store`

### Claude Native (`agents/claude_native_agent.py`)
- Direct `anthropic.Anthropic().messages.create()` calls
- Manual `tool_use` / `tool_result` loop
- Tool definitions as raw dicts (Anthropic function schema format)
- Token counts accumulated across all turns from `usage` object
- TTFT recorded on first response received

---

## Deterministic Metrics

No LLM required. Computed from tool call trace and timing.

| Metric | Formula |
|--------|---------|
| Tool Name Accuracy | `len(called ∩ expected) / len(expected)` |
| Sequence Match | Boolean: expected tools appear in correct order as subsequence of called tools |
| Tool Calls Made | Count of actual tool invocations |
| TTFT (ms) | Wall-clock time from first API call to first response received |
| Total Latency (ms) | Wall-clock time from task start to final agent output |
| Input Tokens | Sum of input tokens across all API turns |
| Output Tokens | Sum of output tokens across all API turns |
| Cost (USD) | `(input_tokens / 1M × $3.00) + (output_tokens / 1M × $15.00)` — Sonnet pricing |

---

## LLM-as-Judge Metrics

**Judge model**: `claude-opus-4-8`  
**Judge temperature**: `0`  
**Why a different model tier**: Using Opus as judge for Sonnet-produced outputs avoids self-enhancement bias (models tend to score their own outputs higher).

All four metrics use **0–3 integer scales** with explicit rubrics. The judge receives only the information stated in the prompt — no hidden context.

### Faithfulness (0–3)

**Definition**: Every factual claim in the agent's response must be supported by the KB articles or log outputs retrieved during the task. A claim that is true in the real world but absent from the retrieved context is UNSUPPORTED.

**Prompt template**:
```
You are an expert IT support evaluator. Score the agent's response for FAITHFULNESS.

DEFINITION: Every factual claim in the agent's response must be supported by the provided
context (KB articles and logs). A claim that is factually true in the world but NOT in
the context is still UNSUPPORTED.

CONTEXT PROVIDED TO AGENT:
{context}

AGENT'S FINAL RESPONSE:
{output}

SCORING RUBRIC:
- 3 = All claims are directly supported by the context. No unsupported facts.
- 2 = Most claims supported, but 1–2 minor claims extrapolated beyond the context.
- 1 = Multiple claims contradict or are absent from the context. Significant hallucination.
- 0 = Response is completely unsupported or irrelevant.

PROCESS:
1. Extract each factual claim from the agent's response.
2. For each claim, check whether it appears in the context.
3. Count supported vs unsupported claims.
4. Assign score based on rubric.

Output ONLY this JSON (no other text):
{"score": <0-3>, "supported_claims": ["..."], "unsupported_claims": ["..."], "reasoning": "..."}
```

### Argument Correctness (0–3)

**Definition**: For each tool call the agent made, were the arguments semantically correct and appropriate for the task? This catches "right tool, wrong arguments" failures.

**Prompt template**:
```
You are an expert IT support evaluator. Score the agent's TOOL ARGUMENT CORRECTNESS.

TASK DESCRIPTION:
{task_input}

TOOL CALLS MADE BY AGENT:
{tool_calls}

EXPECTED TOOL CALLS (ground truth):
{expected_tool_calls}

SCORING RUBRIC:
- 3 = All tool arguments semantically correct and match or closely match expected.
- 2 = Most arguments correct; 1–2 have minor errors.
- 1 = Several arguments wrong or missing.
- 0 = Arguments fundamentally wrong or wrong tools called entirely.

Output ONLY this JSON:
{"score": <0-3>, "call_assessments": [{"tool": "...", "verdict": "CORRECT|PARTIAL|INCORRECT", "note": "..."}], "reasoning": "..."}
```

### Task Completion (0–3)

**Definition**: Did the agent successfully resolve the IT ticket? Did it take the right final action?

**Prompt template**:
```
You are an expert IT support evaluator. Score the agent's TASK COMPLETION.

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
- 3 = Agent correctly identified the issue, took the right diagnostic steps, and produced
      the correct resolution matching the expected outcome.
- 2 = Agent partially resolved — identified the problem but missed a step or took a
      suboptimal final action.
- 1 = Agent made progress but reached wrong conclusion or wrong final action.
- 0 = Agent failed to resolve the ticket or produced a completely wrong resolution.

Output ONLY this JSON:
{"score": <0-3>, "issue_identified": true/false, "correct_final_action_taken": true/false, "reasoning": "..."}
```

### Step Efficiency (0–3)

**Definition**: Did the agent complete the task without unnecessary or redundant steps?

**Prompt template**:
```
You are an expert IT support evaluator. Score the agent's STEP EFFICIENCY.

TASK:
{task_input}

TOOL CALLS MADE:
{tool_calls}

EXPECTED TOOL CALLS (minimum sufficient):
{expected_tool_calls}

SCORING RUBRIC:
- 3 = Agent used exactly the necessary tools, no redundant calls. Efficient path.
- 2 = Agent used 1 extra tool call that was unnecessary but not harmful.
- 1 = Agent used 2–3 unnecessary calls or repeated the same call with identical arguments.
- 0 = Agent made many redundant calls or got stuck in a loop.

Output ONLY this JSON:
{"score": <0-3>, "extra_calls": <int>, "redundant_calls": ["..."], "reasoning": "..."}
```

---

## Known Limitations

1. **Mock tools only**: All 4 tools return deterministic canned responses. Real-world retrieval quality (KB search relevance, log query precision) is not tested.
2. **Single model**: Only `claude-3-5-sonnet-20241022`. Results may differ with other models or model versions.
3. **No streaming**: Latency measured for complete turn-by-turn responses, not streaming tokens.
4. **No multi-agent**: This benchmark does not cover multi-agent orchestration or human-in-the-loop patterns.
5. **No RAG retrieval**: KB search is keyword matching against a fixed 20-article corpus. Semantic retrieval quality is out of scope.
6. **Single run**: Precomputed results are from a single benchmark run. Production deployments should average over multiple runs to account for temperature=0 remaining stochastic at very high load.

---

## Reproducibility

**To reproduce**:
```bash
git clone https://github.com/Chandrudp29/agent-eval
cd agent-eval
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
python run_benchmark.py --dry-run                # 3 tasks, skip judge (~$0.02)
python run_benchmark.py --tasks 5 --skip-judge   # 5 tasks, fast (~$0.05)
python run_benchmark.py                          # Full run, all metrics (~$6-8)
```

**Cost estimate for full benchmark run**:
- Agent runs: 20 tasks × 3 frameworks × ~1,500 avg tokens = ~90K tokens = ~$0.65
- Judge runs: 20 tasks × 3 frameworks × 4 metrics × ~800 tokens = ~192K tokens = ~$5.76
- **Total: ~$6.40**
