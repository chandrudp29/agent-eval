"""Streamlit dashboard — loads precomputed results by default, or a custom run file."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from dashboard.utils import PRECOMPUTED_PATH, load_results
import dashboard.overview_tab as overview_tab
import dashboard.quality_tab as quality_tab
import dashboard.speed_tab as speed_tab
import dashboard.cost_tab as cost_tab
import dashboard.explore_tab as explore_tab

st.set_page_config(
    page_title="agent-eval — Framework Benchmark",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Sidebar ---
with st.sidebar:
    st.title("agent-eval")
    st.caption("LangGraph 1.2 vs LlamaIndex Workflows vs Claude Native")
    st.divider()

    use_custom = st.toggle("Load custom results file", value=False)
    results_path = None
    if use_custom:
        uploaded = st.file_uploader("Upload run_*.json", type="json")
        if uploaded:
            import json, tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
                tmp.write(uploaded.read())
                results_path = tmp.name

    st.divider()
    st.markdown("""
**Benchmark details**
- Model: `claude-3-5-sonnet-20241022`
- Judge: `claude-opus-4-8`
- Tasks: 20 IT support tickets
- Tools: 4 mock implementations

[Methodology](docs/methodology.md) · [GitHub](https://github.com/Chandrudp29/agent-eval)
""")

# --- Load data ---
try:
    df = load_results(results_path)
except FileNotFoundError:
    st.error(
        f"Precomputed results not found at `{PRECOMPUTED_PATH}`.\n\n"
        "Run `python run_benchmark.py --dry-run` to generate results, "
        "or upload a results file in the sidebar."
    )
    st.stop()

if df.empty:
    st.warning("Results file loaded but contains no valid (error-free) records.")
    st.stop()

# --- Header ---
st.title("agent-eval: Framework Benchmark")
st.caption(
    f"Comparing LangGraph 1.2 · LlamaIndex Workflows · Claude Native  |  "
    f"{len(df)} task runs · {df['framework'].nunique()} frameworks · "
    f"{df['task_id'].nunique()} tasks"
)

# --- Tabs ---
tab_overview, tab_quality, tab_speed, tab_cost, tab_explore = st.tabs(
    ["Overview", "Quality", "Speed", "Cost", "Explore"]
)

with tab_overview:
    overview_tab.render(df)

with tab_quality:
    quality_tab.render(df)

with tab_speed:
    speed_tab.render(df)

with tab_cost:
    cost_tab.render(df)

with tab_explore:
    explore_tab.render(df)
