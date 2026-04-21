"""
HabitStrike — 21天习惯挑战打卡
主入口 + Notion 风格 CSS
"""

import streamlit as st
from datetime import date

st.set_page_config(
    page_title="HabitStrike",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Notion 风格 CSS ──────────────────────────────────────
st.markdown("""
<style>
/* ── 全局 ─────────────────────────────────── */
.stApp {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    color: #37352F;
    background: #FFFFFF;
}

/* ── 侧边栏 ───────────────────────────────── */
[data-testid="stSidebar"] {
    background: #F7F6F3 !important;
    border-right: 1px solid #E8E8E8;
}

[data-testid="stSidebar"] * {
    color: #37352F !important;
}

/* 侧边栏导航 */
[data-testid="stSidebar"] [role="radiogroup"] label {
    border-radius: 0 !important;
    padding: 6px 10px !important;
    margin: 0 !important;
    transition: background 0.1s;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: #EDECEA !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label[data-checked="true"] {
    background: #EDECEA !important;
}

/* ── 按钮 ─────────────────────────────────── */
.stButton > button {
    border-radius: 4px !important;
    font-weight: 500 !important;
    transition: background 0.1s !important;
}

.stButton > button[kind="primary"] {
    background: #2EAADC !important;
    color: #FFFFFF !important;
    border: none !important;
}

.stButton > button[kind="primary"]:hover {
    background: #2395B8 !important;
}

/* ── 输入框 ───────────────────────────────── */
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stSelectbox > div > div > select,
.stDateInput > div > div > input {
    background: #FFFFFF !important;
    border: 1px solid #E3E2DE !important;
    border-radius: 4px !important;
    color: #37352F !important;
}

.stTextInput > div > div > input:focus,
.stNumberInput > div > div > input:focus {
    border-color: #2EAADC !important;
    box-shadow: none !important;
}

/* ── 滑块 ─────────────────────────────────── */
.stSlider [data-baseweb="slider"] [role="slider"] {
    background: #2EAADC !important;
}

/* ── Tab ───────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    gap: 16px !important;
    border-bottom: 1px solid #E8E8E8 !important;
}

.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    padding: 8px 4px !important;
    color: #9B9A97 !important;
    font-weight: 500 !important;
}

.stTabs [aria-selected="true"] {
    border-bottom-color: #2EAADC !important;
    color: #37352F !important;
}

/* ── Expander ──────────────────────────────── */
.streamlit-expanderHeader {
    background: transparent !important;
    border: 1px solid #E8E8E8 !important;
    border-radius: 4px !important;
    font-size: 14px !important;
}

/* ── 表单 ─────────────────────────────────── */
form [data-testid="stFormSubmitButton"] button {
    background: #2EAADC !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 4px !important;
}

/* ── 分隔线 ────────────────────────────────── */
hr {
    background: #E8E8E8 !important;
}

.stDivider {
    background: #E8E8E8 !important;
}

/* ── 滚动条 ────────────────────────────────── */
::-webkit-scrollbar {
    width: 6px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    background: #E3E2DE;
    border-radius: 3px;
}

/* ── 标题 ──────────────────────────────────── */
h1, h2, h3 {
    font-weight: 600 !important;
    color: #37352F !important;
}

/* ── 通知 toast ────────────────────────────── */
.stToast {
    border-radius: 4px !important;
    border: 1px solid #E8E8E8 !important;
}

/* ── Plotly 图表背景 ──────────────────────── */
.js-plotly-plot .plotly .main-svg {
    background: transparent !important;
}
</style>
""", unsafe_allow_html=True)


# ── 导入模块 ─────────────────────────────────────────────
from modules.habits import render as render_habits
from modules.achievements import render as render_achievements
from modules.stats import render as render_stats
from modules.chain import render as render_chain
from modules.pomodoro import render_pomodoro
from modules.db import get_habits, get_all_today_checkins, count_active_habits

# ── 侧边栏 ──────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        '<div style="font-size:18px; font-weight:600; padding:12px 0 4px;">HabitStrike</div>'
        '<div style="font-size:13px; color:#9B9A97; margin-bottom:16px;">21天习惯挑战</div>',
        unsafe_allow_html=True,
    )

    page = st.radio(
        "导航",
        ["我的挑战", "成就", "统计", "链路"],
        label_visibility="collapsed",
    )

    st.divider()

    # 今日概览
    active_count = count_active_habits()
    today_checked = get_all_today_checkins()
    today_done = len(today_checked & set(get_habits(status="active")["id"].tolist())) if not get_habits(status="active").empty else 0

    st.markdown(
        f'<div style="font-size:12px; color:#9B9A97;">今日进度</div>'
        f'<div style="font-size:13px; color:#37352F; margin-top:2px;">{today_done}/{active_count} 已打卡</div>',
        unsafe_allow_html=True,
    )

    st.divider()
    
    # 番茄钟计时器
    render_pomodoro()
    
    st.divider()
    st.caption("v0.1")

# ── 页面路由 ─────────────────────────────────────────────
if page == "我的挑战":
    render_habits()
elif page == "成就":
    render_achievements()
elif page == "统计":
    render_stats()
elif page == "链路":
    render_chain()
