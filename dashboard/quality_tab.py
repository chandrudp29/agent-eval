"""Quality tab — faithfulness, arg correctness, task completion, step efficiency by difficulty."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from dashboard.utils import (
    DIFFICULTY_ORDER,
    FRAMEWORK_COLORS,
    FRAMEWORK_LABELS,
    QUALITY_LABELS,
    QUALITY_METRICS,
)


def _grouped_bar(df, metric: str, title: str):
    fig = go.Figure()
    diffs = [d for d in DIFFICULTY_ORDER if d in df["difficulty"].values]
    frameworks = sorted(df["framework"].unique())

    for fw in frameworks:
        means = []
        for diff in diffs:
            sub = df[(df["framework"] == fw) & (df["difficulty"] == diff)]
            means.append(sub[metric].mean() if not sub.empty else 0)
        fig.add_trace(go.Bar(
            name=FRAMEWORK_LABELS.get(fw, fw),
            x=[d.capitalize() for d in diffs],
            y=means,
            marker_color=FRAMEWORK_COLORS.get(fw, "#888"),
        ))

    fig.update_layout(
        title=title,
        yaxis=dict(title="Score (0–3)", range=[0, 3.2]),
        barmode="group",
        height=340,
        margin=dict(t=50, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=-0.3),
    )
    return fig


def render(df):
    st.subheader("Quality Metrics by Difficulty")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            _grouped_bar(df, "faithfulness", "Faithfulness (0–3)"),
            use_container_width=True,
        )
        st.plotly_chart(
            _grouped_bar(df, "task_completion", "Task Completion (0–3)"),
            use_container_width=True,
        )
    with col2:
        st.plotly_chart(
            _grouped_bar(df, "argument_correctness", "Argument Correctness (0–3)"),
            use_container_width=True,
        )
        st.plotly_chart(
            _grouped_bar(df, "step_efficiency", "Step Efficiency (0–3)"),
            use_container_width=True,
        )

    st.divider()

    # Tool accuracy (deterministic)
    st.subheader("Tool Name Accuracy & Sequence Match (Deterministic)")

    col3, col4 = st.columns(2)
    with col3:
        fig_acc = go.Figure()
        diffs = [d for d in DIFFICULTY_ORDER if d in df["difficulty"].values]
        for fw in sorted(df["framework"].unique()):
            means = []
            for diff in diffs:
                sub = df[(df["framework"] == fw) & (df["difficulty"] == diff)]
                means.append(sub["tool_name_accuracy"].mean() if not sub.empty else 0)
            fig_acc.add_trace(go.Bar(
                name=FRAMEWORK_LABELS.get(fw, fw),
                x=[d.capitalize() for d in diffs],
                y=means,
                marker_color=FRAMEWORK_COLORS.get(fw, "#888"),
            ))
        fig_acc.update_layout(
            title="Tool Name Accuracy",
            yaxis=dict(title="Fraction (0–1)", range=[0, 1.1]),
            barmode="group", height=320,
            margin=dict(t=50, b=30),
            legend=dict(orientation="h", yanchor="bottom", y=-0.35),
        )
        st.plotly_chart(fig_acc, use_container_width=True)

    with col4:
        seq_data = (
            df.groupby("framework")["tool_sequence_match"]
            .mean()
            .reset_index()
        )
        fig_seq = go.Figure(go.Bar(
            x=[FRAMEWORK_LABELS.get(r["framework"], r["framework"]) for _, r in seq_data.iterrows()],
            y=seq_data["tool_sequence_match"],
            marker_color=[FRAMEWORK_COLORS.get(r["framework"], "#888") for _, r in seq_data.iterrows()],
        ))
        fig_seq.update_layout(
            title="Tool Sequence Match Rate",
            yaxis=dict(title="Fraction (0–1)", range=[0, 1.1]),
            height=320,
            margin=dict(t=50, b=30),
        )
        st.plotly_chart(fig_seq, use_container_width=True)
