"""Cost tab — cost per task bar + cost vs quality scatter."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from dashboard.utils import DIFFICULTY_ORDER, FRAMEWORK_COLORS, FRAMEWORK_LABELS


def render(df):
    st.subheader("Cost Analysis")

    col1, col2 = st.columns(2)

    # --- Average cost per task ---
    with col1:
        avg_cost = df.groupby("framework")["cost_usd"].mean().reset_index()
        fig_bar = go.Figure(go.Bar(
            x=[FRAMEWORK_LABELS.get(r["framework"], r["framework"]) for _, r in avg_cost.iterrows()],
            y=avg_cost["cost_usd"],
            marker_color=[FRAMEWORK_COLORS.get(r["framework"], "#888") for _, r in avg_cost.iterrows()],
            text=[f"${v:.5f}" for v in avg_cost["cost_usd"]],
            textposition="outside",
        ))
        fig_bar.update_layout(
            title="Average Cost per Task (USD)",
            yaxis_title="USD",
            height=360,
            margin=dict(t=50, b=30),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # --- Total cost breakdown ---
    with col2:
        total_cost = df.groupby("framework")["cost_usd"].sum().reset_index()
        fig_total = go.Figure(go.Bar(
            x=[FRAMEWORK_LABELS.get(r["framework"], r["framework"]) for _, r in total_cost.iterrows()],
            y=total_cost["cost_usd"],
            marker_color=[FRAMEWORK_COLORS.get(r["framework"], "#888") for _, r in total_cost.iterrows()],
            text=[f"${v:.4f}" for v in total_cost["cost_usd"]],
            textposition="outside",
        ))
        fig_total.update_layout(
            title="Total Cost — All 20 Tasks (USD)",
            yaxis_title="USD",
            height=360,
            margin=dict(t=50, b=30),
        )
        st.plotly_chart(fig_total, use_container_width=True)

    # --- Cost vs Quality scatter ---
    st.divider()
    st.subheader("Cost vs. Task Completion Quality")
    fig_scatter = go.Figure()
    for fw in sorted(df["framework"].unique()):
        sub = df[df["framework"] == fw]
        fig_scatter.add_trace(go.Scatter(
            x=sub["cost_usd"],
            y=sub["task_completion"],
            mode="markers",
            name=FRAMEWORK_LABELS.get(fw, fw),
            marker=dict(
                color=FRAMEWORK_COLORS.get(fw, "#888"),
                size=8,
                opacity=0.7,
            ),
            text=sub["task_id"],
            hovertemplate="%{text}<br>Cost: $%{x:.5f}<br>Completion: %{y}/3<extra></extra>",
        ))
    fig_scatter.update_layout(
        xaxis_title="Cost per Task (USD)",
        yaxis_title="Task Completion Score (0–3)",
        height=420,
        margin=dict(t=30, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=-0.2),
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # --- Token breakdown ---
    st.divider()
    st.subheader("Token Usage")
    rows = []
    for fw, grp in df.groupby("framework"):
        rows.append({
            "Framework": FRAMEWORK_LABELS.get(fw, fw),
            "Avg Input Tokens": f"{grp['input_tokens'].mean():.0f}",
            "Avg Output Tokens": f"{grp['output_tokens'].mean():.0f}",
            "Total Input Tokens": f"{grp['input_tokens'].sum():,}",
            "Total Output Tokens": f"{grp['output_tokens'].sum():,}",
            "Total Cost": f"${grp['cost_usd'].sum():.4f}",
        })
    st.dataframe(rows, hide_index=True, use_container_width=True)

    # --- Cost by difficulty ---
    st.divider()
    st.subheader("Average Cost by Difficulty")
    diffs = [d for d in DIFFICULTY_ORDER if d in df["difficulty"].values]
    fig_diff = go.Figure()
    for fw in sorted(df["framework"].unique()):
        means = []
        for diff in diffs:
            sub = df[(df["framework"] == fw) & (df["difficulty"] == diff)]
            means.append(sub["cost_usd"].mean() if not sub.empty else 0)
        fig_diff.add_trace(go.Bar(
            name=FRAMEWORK_LABELS.get(fw, fw),
            x=[d.capitalize() for d in diffs],
            y=means,
            marker_color=FRAMEWORK_COLORS.get(fw, "#888"),
        ))
    fig_diff.update_layout(
        yaxis_title="USD",
        barmode="group",
        height=320,
        margin=dict(t=20, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=-0.35),
    )
    st.plotly_chart(fig_diff, use_container_width=True)
