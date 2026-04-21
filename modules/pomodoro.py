"""
HabitStrike — 番茄钟计时器模块
大号圆环倒计时，支持开始、暂停、重置
"""

import streamlit as st
import time
from datetime import timedelta


def init_pomodoro_state():
    """初始化番茄钟状态"""
    if "pomodoro_duration" not in st.session_state:
        st.session_state.pomodoro_duration = 25  # 默认25分钟
    if "pomodoro_remaining" not in st.session_state:
        st.session_state.pomodoro_remaining = 25 * 60  # 秒
    if "pomodoro_running" not in st.session_state:
        st.session_state.pomodoro_running = False
    if "pomodoro_start_time" not in st.session_state:
        st.session_state.pomodoro_start_time = None


def render_pomodoro():
    """渲染番茄钟计时器"""
    init_pomodoro_state()
    
    st.markdown(
        '<div style="font-size:16px; font-weight:600; margin-bottom:12px;">🍅 番茄钟</div>',
        unsafe_allow_html=True,
    )
    
    # 时长选择
    duration_options = [5, 10, 15, 20, 25, 30, 45, 60]
    selected_duration = st.selectbox(
        "时长（分钟）",
        duration_options,
        index=duration_options.index(st.session_state.pomodoro_duration),
        key="pomodoro_duration_select",
        disabled=st.session_state.pomodoro_running
    )
    
    # 如果时长改变且未运行，更新剩余时间
    if selected_duration != st.session_state.pomodoro_duration and not st.session_state.pomodoro_running:
        st.session_state.pomodoro_duration = selected_duration
        st.session_state.pomodoro_remaining = selected_duration * 60
        st.rerun()
    
    # 渲染圆环倒计时
    _render_circle_timer()
    
    # 控制按钮
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        if not st.session_state.pomodoro_running:
            if st.button("开始", key="pomodoro_start", use_container_width=True):
                st.session_state.pomodoro_running = True
                st.session_state.pomodoro_start_time = time.time()
                st.rerun()
        else:
            if st.button("暂停", key="pomodoro_pause", use_container_width=True):
                st.session_state.pomodoro_running = False
                st.rerun()
    
    with col2:
        if st.button("重置", key="pomodoro_reset", use_container_width=True):
            st.session_state.pomodoro_running = False
            st.session_state.pomodoro_remaining = st.session_state.pomodoro_duration * 60
            st.session_state.pomodoro_start_time = None
            st.rerun()
    
    # 自动更新倒计时
    if st.session_state.pomodoro_running:
        _update_timer()


def _render_circle_timer():
    """渲染大号圆环倒计时"""
    remaining = st.session_state.pomodoro_remaining
    total = st.session_state.pomodoro_duration * 60
    
    # 计算百分比
    if total > 0:
        progress = 1 - (remaining / total) if remaining > 0 else 1
    else:
        progress = 0
    
    # 格式化时间显示
    minutes = int(remaining // 60)
    seconds = int(remaining % 60)
    time_str = f"{minutes:02d}:{seconds:02d}"
    
    # SVG圆环参数
    radius = 80
    stroke_width = 8
    circumference = 2 * 3.14159 * radius
    offset = circumference * (1 - progress)
    
    # 颜色
    base_color = "#E8E8E8"
    progress_color = "#2EAADC" if st.session_state.pomodoro_running else "#9B9A97"
    text_color = "#37352F"
    
    # 生成SVG
    svg = f"""
    <div style="display: flex; justify-content: center; margin: 16px 0;">
        <svg width="200" height="200" viewBox="0 0 200 200">
            <!-- 背景圆环 -->
            <circle
                cx="100"
                cy="100"
                r="{radius}"
                fill="none"
                stroke="{base_color}"
                stroke-width="{stroke_width}"
            />
            <!-- 进度圆环 -->
            <circle
                cx="100"
                cy="100"
                r="{radius}"
                fill="none"
                stroke="{progress_color}"
                stroke-width="{stroke_width}"
                stroke-dasharray="{circumference}"
                stroke-dashoffset="{offset}"
                stroke-linecap="round"
                transform="rotate(-90 100 100)"
            />
            <!-- 时间文字 -->
            <text
                x="100"
                y="100"
                text-anchor="middle"
                dominant-baseline="middle"
                font-size="36"
                font-weight="600"
                fill="{text_color}"
                font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
            >
                {time_str}
            </text>
        </svg>
    </div>
    """
    
    st.markdown(svg, unsafe_allow_html=True)


def _update_timer():
    """更新倒计时（使用Streamlit的自动刷新机制）"""
    if st.session_state.pomodoro_running and st.session_state.pomodoro_start_time:
        current_time = time.time()
        elapsed = current_time - st.session_state.pomodoro_start_time
        
        # 更新剩余时间
        new_remaining = st.session_state.pomodoro_remaining - elapsed
        
        if new_remaining <= 0:
            # 时间到
            st.session_state.pomodoro_remaining = 0
            st.session_state.pomodoro_running = False
            st.session_state.pomodoro_start_time = None
            st.toast("🍅 番茄钟结束！", icon="🎉")
            st.rerun()
        else:
            # 更新剩余时间和开始时间
            st.session_state.pomodoro_remaining = new_remaining
            st.session_state.pomodoro_start_time = current_time
            
            # 使用Streamlit的自动刷新
            time.sleep(1)
            st.rerun()
