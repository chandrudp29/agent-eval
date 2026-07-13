"""Overview tab — summary table + radar chart."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from dashboard.utils import (
    FRAMEWORK_COLORS,
    FRAMEWORK_LABELS,
    QUALITY_METRICS,
    compute_radar_values,
    radar_categories,
)


def render(df):
    st.subheader("Framework Comparison — Overview")

    # --- Summary table ---
    rows = []
    for fw, grp in df.groupby("framework"):
        rows.append({
            "Framework": FRAMEWORK_LABELS.get(fw, fw),
            "Tasks": len(grp),
            "Tool Accuracy": f"{grp['tool_name_accuracy'].mean():.1%}",
            "Seq Match": f"{grp['tool_sequence_match'].mean():.1%}",
            "Faithfulness": f"{grp['faithfulness'].mean():.2f}/3",
            "Arg Correct": f"{grp['argument_correctness'].mean():.2f}/3",
            "Task Completion": f"{grp['task_completion'].mean():.2f}/3",
            "Step Efficiency": f"{grp['step_efficiency'].mean():.2f}/3",
            "Avg Latency (ms)": f"{grp['total_latency_ms'].mean():.0f}",
            "TTFT (ms)": f"{grp['ttft_ms'].mean():.0f}",
            "Total Cost ($)": f"${grp['cost_usd'].sum():.4f}",
        })

    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.divider()

    # --- Radar chart ---
    st.subheader("Multi-Dimensional Radar")
    categories = radar_categories()
    radar_data = compute_radar_values(df)

    fig = go.Figure()
    for fw, values in radar_data.items():
        values_closed = values + [values[0]]
        cats_closed = categories + [categories[0]]
        fig.add_trace(go.Scatterpolar(
            r=values_closed,
            theta=cats_closed,
            fill="toself",
            name=FRAMEWORK_LABELS.get(fw, fw),
            line_color=FRAMEWORK_COLORS.get(fw, "#888"),
            opacity=0.6,
        ))

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
        showlegend=True,
        height=480,
        margin=dict(t=40, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=-0.15),
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- Per-difficulty breakdown ---
    st.divider()
    st.subheader("Results by Difficulty")
    for diff in ["easy", "medium", "hard", "complex"]:
        sub = df[df["difficulty"] == diff]
        if sub.empty:
            continue
        with st.expander(f"{diff.capitalize()} tasks ({len(sub)} runs)"):
            rows2 = []
            for fw, grp in sub.groupby("framework"):
                rows2.append({
                    "Framework": FRAMEWORK_LABELS.get(fw, fw),
                    "Tool Acc": f"{grp['tool_name_accuracy'].mean():.1%}",
                    "Completion": f"{grp['task_completion'].mean():.2f}/3",
                    "Latency": f"{grp['total_latency_ms'].mean():.0f} ms",
                    "Cost": f"${grp['cost_usd'].mean():.5f}",
                })
            st.dataframe(rows2, hide_index=True, use_container_width=True)
