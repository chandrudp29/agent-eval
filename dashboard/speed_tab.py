"""Speed tab — TTFT and total latency box plots by framework and difficulty."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from dashboard.utils import DIFFICULTY_ORDER, FRAMEWORK_COLORS, FRAMEWORK_LABELS


def _box(df, col: str, title: str, unit: str = "ms"):
    fig = go.Figure()
    for fw in sorted(df["framework"].unique()):
        vals = df[df["framework"] == fw][col].dropna().tolist()
        fig.add_trace(go.Box(
            y=vals,
            name=FRAMEWORK_LABELS.get(fw, fw),
            marker_color=FRAMEWORK_COLORS.get(fw, "#888"),
            boxmean="sd",
        ))
    fig.update_layout(
        title=title,
        yaxis_title=unit,
        height=360,
        margin=dict(t=50, b=30),
    )
    return fig


def _latency_by_difficulty(df):
    fig = go.Figure()
    diffs = [d for d in DIFFICULTY_ORDER if d in df["difficulty"].values]
    for fw in sorted(df["framework"].unique()):
        means = []
        for diff in diffs:
            sub = df[(df["framework"] == fw) & (df["difficulty"] == diff)]
            means.append(sub["total_latency_ms"].mean() if not sub.empty else 0)
        fig.add_trace(go.Scatter(
            x=[d.capitalize() for d in diffs],
            y=means,
            mode="lines+markers",
            name=FRAMEWORK_LABELS.get(fw, fw),
            line=dict(color=FRAMEWORK_COLORS.get(fw, "#888"), width=2),
            marker=dict(size=8),
        ))
    fig.update_layout(
        title="Average Total Latency by Difficulty",
        yaxis_title="Latency (ms)",
        height=340,
        margin=dict(t=50, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=-0.3),
    )
    return fig


def render(df):
    st.subheader("Latency & Speed")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(_box(df, "ttft_ms", "Time to First Token (ms)"), use_container_width=True)
    with col2:
        st.plotly_chart(_box(df, "total_latency_ms", "Total Latency (ms)"), use_container_width=True)

    st.plotly_chart(_latency_by_difficulty(df), use_container_width=True)

    st.divider()
    st.subheader("Latency Statistics")

    rows = []
    for fw, grp in df.groupby("framework"):
        rows.append({
            "Framework": FRAMEWORK_LABELS.get(fw, fw),
            "TTFT p50 (ms)": f"{grp['ttft_ms'].quantile(0.5):.0f}",
            "TTFT p95 (ms)": f"{grp['ttft_ms'].quantile(0.95):.0f}",
            "Latency p50 (ms)": f"{grp['total_latency_ms'].quantile(0.5):.0f}",
            "Latency p95 (ms)": f"{grp['total_latency_ms'].quantile(0.95):.0f}",
            "Latency Max (ms)": f"{grp['total_latency_ms'].max():.0f}",
        })
    st.dataframe(rows, hide_index=True, use_container_width=True)
