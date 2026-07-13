"""Explore tab — filter by difficulty/framework, inspect individual task traces."""

from __future__ import annotations

import json

import streamlit as st

from dashboard.utils import DIFFICULTY_ORDER, FRAMEWORK_LABELS


def render(df):
    st.subheader("Explore Individual Task Runs")

    col1, col2, col3 = st.columns(3)
    with col1:
        fw_options = ["All"] + sorted(df["framework"].unique().tolist())
        selected_fw = st.selectbox("Framework", fw_options)
    with col2:
        diff_options = ["All"] + [d for d in DIFFICULTY_ORDER if d in df["difficulty"].values]
        selected_diff = st.selectbox("Difficulty", diff_options)
    with col3:
        min_completion = st.slider("Min Task Completion Score", 0, 3, 0)

    filtered = df.copy()
    if selected_fw != "All":
        filtered = filtered[filtered["framework"] == selected_fw]
    if selected_diff != "All":
        filtered = filtered[filtered["difficulty"] == selected_diff]
    filtered = filtered[filtered["task_completion"] >= min_completion]

    st.caption(f"{len(filtered)} runs match filters")

    display_cols = [
        "task_id", "framework", "difficulty",
        "tool_name_accuracy", "task_completion", "step_efficiency",
        "total_latency_ms", "cost_usd",
    ]
    available = [c for c in display_cols if c in filtered.columns]
    st.dataframe(
        filtered[available].rename(columns={"framework": "Framework", "task_id": "Task"}),
        hide_index=True,
        use_container_width=True,
        column_config={
            "tool_name_accuracy": st.column_config.ProgressColumn("Tool Acc", min_value=0, max_value=1),
            "task_completion": st.column_config.ProgressColumn("Completion", min_value=0, max_value=3),
            "step_efficiency": st.column_config.ProgressColumn("Efficiency", min_value=0, max_value=3),
            "total_latency_ms": st.column_config.NumberColumn("Latency (ms)", format="%.0f"),
            "cost_usd": st.column_config.NumberColumn("Cost ($)", format="$%.5f"),
        },
    )

    st.divider()
    st.subheader("Inspect a Task Trace")

    task_ids = filtered["task_id"].unique().tolist()
    if not task_ids:
        st.info("No tasks match the current filters.")
        return

    selected_task = st.selectbox("Task ID", task_ids)
    fw_for_task = filtered[filtered["task_id"] == selected_task]["framework"].unique().tolist()
    selected_fw_trace = st.selectbox("Framework", fw_for_task, key="trace_fw")

    row = filtered[(filtered["task_id"] == selected_task) & (filtered["framework"] == selected_fw_trace)]
    if row.empty:
        return

    r = row.iloc[0]

    col_a, col_b, col_c, col_d = st.columns(4)
    col_a.metric("Tool Accuracy", f"{r['tool_name_accuracy']:.0%}")
    col_b.metric("Task Completion", f"{r['task_completion']}/3")
    col_c.metric("Latency", f"{r['total_latency_ms']:.0f} ms")
    col_d.metric("Cost", f"${r['cost_usd']:.5f}")

    st.markdown("**Agent Output**")
    st.text_area("", value=r.get("agent_output", ""), height=120, disabled=True, label_visibility="collapsed")

    with st.expander("Tool Trace"):
        tool_trace = r.get("tool_trace", [])
        if isinstance(tool_trace, str):
            tool_trace = json.loads(tool_trace)
        st.json(tool_trace)

    with st.expander("Judge Details"):
        judge_details = r.get("judge_details", {})
        if isinstance(judge_details, str):
            judge_details = json.loads(judge_details)
        st.json(judge_details)
