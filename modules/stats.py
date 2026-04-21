"""
HabitStrike — 统计概览页面
简单数字 + 柱状图
"""

import streamlit as st
import plotly.express as px

from modules.db import get_habits, get_checkin_count, get_streak, get_total_stats, get_max_streak


def render():
    st.header("统计")

    # ── 总览数字 ─────────────────────────────────────
    stats = get_total_stats()
    max_streak = get_max_streak()

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f'<div style="font-size:14px; color:#9B9A97;">总挑战数</div>'
            f'<div style="font-size:24px; font-weight:600; color:#37352F;">{stats["habits"]}</div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div style="font-size:14px; color:#9B9A97;">总打卡次数</div>'
            f'<div style="font-size:24px; font-weight:600; color:#37352F;">{stats["checkins"]}</div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div style="font-size:14px; color:#9B9A97;">最长连续天数</div>'
            f'<div style="font-size:24px; font-weight:600; color:#37352F;">{max_streak}</div>',
            unsafe_allow_html=True,
        )

    st.divider()

    # ── 各习惯打卡柱状图 ─────────────────────────────
    df = get_habits()
    if df.empty:
        st.markdown(
            '<div style="color:#9B9A97; text-align:center; padding:40px 0;">暂无数据</div>',
            unsafe_allow_html=True,
        )
        return

    chart_data = []
    for _, row in df.iterrows():
        count = get_checkin_count(row["id"])
        streak = get_streak(row["id"])
        chart_data.append({
            "习惯": f'{row["emoji"]} {row["name"]}',
            "打卡次数": count,
            "连续天数": streak,
        })

    import pandas as pd
    chart_df = pd.DataFrame(chart_data)

    fig = px.bar(
        chart_df, x="习惯", y="打卡次数",
        color_discrete_sequence=["#2EAADC"],
    )
    fig.update_layout(
        template="plotly_white",
        height=350,
        margin=dict(l=20, r=20, t=30, b=40),
        xaxis_title="",
        yaxis_title="打卡次数",
        font=dict(color="#37352F", family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif"),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
    )
    fig.update_xaxes(showgrid=False, tickangle=0)
    fig.update_yaxes(gridcolor="#F0F0F0", showgrid=True)

    st.plotly_chart(fig, use_container_width=True)
