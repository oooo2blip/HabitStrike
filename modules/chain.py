"""
HabitStrike — 链路图页面
显示习惯打卡时间线和连续统计
"""

import streamlit as st
import plotly.graph_objects as go
from datetime import date, timedelta
from typing import Optional

from modules.db import get_habits, get_checkins


def _get_all_dates(start_date: str, end_date: str) -> list:
    """获取从开始日期到结束日期的所有日期列表"""
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    dates = []
    current = start
    while current <= end:
        dates.append(str(current))
        current += timedelta(days=1)
    return dates


def _is_monday(date_str: str) -> bool:
    """判断日期是否是周一"""
    d = date.fromisoformat(date_str)
    return d.weekday() == 0


def _calculate_streaks(checkins: dict) -> dict:
    """计算最长连续和当前连续打卡天数"""
    dates = sorted(checkins.keys())
    if not dates:
        return {"max_streak": 0, "current_streak": 0}

    max_streak = 1
    current_streak = 1
    streaks = []

    for i in range(1, len(dates)):
        prev = date.fromisoformat(dates[i - 1])
        curr = date.fromisoformat(dates[i])
        if (curr - prev).days == 1 and checkins[dates[i]]["checked"] and checkins[dates[i - 1]]["checked"]:
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            streaks.append(current_streak)
            current_streak = 1
    streaks.append(current_streak)

    today = str(date.today())
    current_streak_from_today = 0
    if checkins.get(today, {}).get("checked", False):
        current_streak_from_today = 1
        check_dates = sorted([d for d in checkins if checkins[d]["checked"]], reverse=True)
        for i in range(1, len(check_dates)):
            prev = date.fromisoformat(check_dates[i - 1])
            curr = date.fromisoformat(check_dates[i])
            if (prev - curr).days == 1:
                current_streak_from_today += 1
            else:
                break
    else:
        current_streak_from_today = 0

    return {"max_streak": max_streak, "current_streak": current_streak_from_today}


def _generate_chain_data(habit_start_date: str) -> dict:
    """生成链路图数据"""
    today = str(date.today())
    all_dates = _get_all_dates(habit_start_date, today)
    return {d: {"checked": False, "note": "", "is_makeup": False} for d in all_dates}


def render():
    st.header("链路")

    # ── 选择习惯 ─────────────────────────────────────
    df = get_habits()
    if df.empty:
        st.markdown(
            '<div style="color:#9B9A97; text-align:center; padding:40px 0;">暂无习惯数据</div>',
            unsafe_allow_html=True,
        )
        return

    habit_options = [f'{row["emoji"]} {row["name"]}' for _, row in df.iterrows()]
    selected = st.selectbox("选择习惯", habit_options)

    if not selected:
        return

    # 获取选中习惯的数据
    selected_index = habit_options.index(selected)
    habit_row = df.iloc[selected_index]
    habit_id = habit_row["id"]
    habit_start_date = habit_row["start_date"]

    # 获取打卡记录
    checkins_df = get_checkins(habit_id)

    # 生成完整日期数据
    chain_data = _generate_chain_data(habit_start_date)

    # 填充打卡数据
    for _, row in checkins_df.iterrows():
        checkin_date_val = row["checkin_date"]
        if checkin_date_val in chain_data:
            chain_data[checkin_date_val]["checked"] = True
            chain_data[checkin_date_val]["note"] = row.get("note", "") or ""
            chain_data[checkin_date_val]["is_makeup"] = bool(row.get("is_makeup", 0))

    # 计算统计数据
    total_days = len(chain_data)
    checked_days = sum(1 for d in chain_data if chain_data[d]["checked"])
    unchecked_days = total_days - checked_days
    streaks = _calculate_streaks(chain_data)

    # ── 显示统计 ─────────────────────────────────────
    st.markdown(
        f'<div style="font-size:13px; color:#9B9A97; margin-bottom:16px;">'
        f'总天数: <span style="color:#37352F; font-weight:500;">{total_days}</span> 天 · '
        f'已打卡: <span style="color:#2EAADC; font-weight:500;">{checked_days}</span> 天 · '
        f'未打卡: <span style="color:#9B9A97; font-weight:500;">{unchecked_days}</span> 天 · '
        f'最长连续: <span style="color:#2EAADC; font-weight:500;">{streaks["max_streak"]}</span> 天 · '
        f'当前连续: <span style="color:#2EAADC; font-weight:500;">{streaks["current_streak"]}</span> 天'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── 绘制链路图 ─────────────────────────────────────
    dates = sorted(chain_data.keys())
    if not dates:
        st.markdown(
            '<div style="color:#9B9A97; text-align:center; padding:40px 0;">暂无数据</div>',
            unsafe_allow_html=True,
        )
        return

    # 根据日期数量动态调整节点大小和图表高度
    total_dates = len(dates)
    if total_dates <= 30:
        marker_size = 14
        chart_height = 200
    elif total_dates <= 90:
        marker_size = 10
        chart_height = 200
    elif total_dates <= 180:
        marker_size = 7
        chart_height = 180
    else:
        marker_size = 5
        chart_height = 160

    # 准备绘图数据
    x_values = list(range(len(dates)))
    y_values = [0] * len(dates)

    # 准备悬停文本（统一风格）
    hover_texts = []
    for d in dates:
        data = chain_data[d]
        if data["checked"]:
            if data["is_makeup"]:
                status = "补签打卡"
                status_color = "#FF9800"
            else:
                status = "正常打卡"
                status_color = "#2EAADC"
        else:
            status = "未打卡"
            status_color = "#9B9A97"
        note_text = f"<br><b>备注:</b> {data['note']}" if data["note"] else ""
        hover_text = (
            f"<b>日期:</b> {d}<br>"
            f"<b>状态:</b> <span style='color:{status_color};'>{status}</span>"
            f"{note_text}"
        )
        hover_texts.append(hover_text)

    # 准备颜色和样式
    # 补签打卡: 橙色 (#FF9800), 正常打卡: 蓝色 (#2EAADC), 没打卡: 灰色 (#9B9A97)
    colors = []
    fill_colors = []
    for d in dates:
        if chain_data[d]["checked"]:
            if chain_data[d]["is_makeup"]:
                colors.append("#FF9800")
                fill_colors.append("#FF9800")
            else:
                colors.append("#2EAADC")
                fill_colors.append("#2EAADC")
        else:
            colors.append("#9B9A97")
            fill_colors.append("rgba(0,0,0,0)")

    # 创建图表
    fig = go.Figure()

    # 绘制连接线（只连接正常打卡，补签不参与连线）
    for i in range(len(dates) - 1):
        d1 = dates[i]
        d2 = dates[i + 1]
        # 只有两个都是正常打卡才连接
        if (chain_data[d1]["checked"] and not chain_data[d1]["is_makeup"] and 
            chain_data[d2]["checked"] and not chain_data[d2]["is_makeup"]):
            fig.add_trace(go.Scatter(
                x=[i, i + 1],
                y=[0, 0],
                mode="lines",
                line=dict(color="#2EAADC", width=2),
                hoverinfo="skip",
                showlegend=False,
            ))

    # 绘制节点
    fig.add_trace(go.Scatter(
        x=x_values,
        y=y_values,
        mode="markers",
        marker=dict(
            size=marker_size,
            color=fill_colors,
            line=dict(color=colors, width=2),
        ),
        text=hover_texts,
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    ))

    # 设置横轴标签（只显示周一）
    tickvals = []
    ticktext = []
    for i, d in enumerate(dates):
        if _is_monday(d):
            tickvals.append(i)
            ticktext.append(d)

    # 如果没有周一（数据太少），则显示第一个和最后一个日期
    if not tickvals:
        tickvals = [0, len(dates) - 1]
        ticktext = [dates[0], dates[-1]]

    # 布局设置
    fig.update_layout(
        template="plotly_white",
        height=chart_height,
        margin=dict(l=20, r=20, t=10, b=60),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            tickmode="array",
            tickvals=tickvals,
            ticktext=ticktext,
            tickangle=45,
            title=None,
            range=[-0.5, len(dates) - 0.5],
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            title=None,
            range=[-0.5, 0.5],
        ),
        font=dict(
            color="#37352F",
            family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif",
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#E8E8E8",
            font=dict(
                color="#37352F",
                family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif",
                size=13,
            ),
        ),
    )

    st.plotly_chart(fig, use_container_width=True)
