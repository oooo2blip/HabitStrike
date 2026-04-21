"""
HabitStrike — 我的挑战页面
创建挑战 / 每日打卡 / 查看进度
"""

import streamlit as st
from datetime import date, timedelta

from modules.db import (
    EMOJI_OPTIONS,
    add_habit,
    get_habits,
    delete_habit,
    checkin_today,
    checkin_date,
    get_checkin_count,
    get_streak,
    has_checked_today,
    has_checked_date,
    check_achievements,
)


def render():
    st.header("我的挑战")

    # ── 新建挑战 ─────────────────────────────────────
    with st.expander("+ 新建挑战", expanded=False):
        with st.form("new_habit", clear_on_submit=True):
            c1, c2 = st.columns([3, 1])
            with c1:
                name = st.text_input("习惯名称", placeholder="比如：每天读书30分钟")
            with c2:
                emoji = st.selectbox("图标", EMOJI_OPTIONS)

            c3, c4 = st.columns(2)
            with c3:
                target = st.slider("目标天数", 7, 100, 21)
            with c4:
                start = st.date_input("开始日期", value=date.today())

            submitted = st.form_submit_button("创建")
            if submitted and name:
                add_habit(name, emoji, target, str(start))
                st.success(f"已创建「{emoji} {name}」")
                st.rerun()

    # ── 挑战列表 ─────────────────────────────────────
    tabs = st.tabs(["进行中", "已完成"])

    with tabs[0]:
        df = get_habits(status="active")
        if df.empty:
            st.markdown(
                '<div style="color:#9B9A97; padding:40px 0; text-align:center;">'
                '还没有挑战，点击上方「+ 新建挑战」开始吧</div>',
                unsafe_allow_html=True,
            )
        else:
            for _, row in df.iterrows():
                _render_habit_card(row)

    with tabs[1]:
        df = get_habits(status="completed")
        if df.empty:
            st.markdown(
                '<div style="color:#9B9A97; padding:40px 0; text-align:center;">'
                '还没有完成的挑战</div>',
                unsafe_allow_html=True,
            )
        else:
            for _, row in df.iterrows():
                _render_habit_card(row, completed=True)


def _render_habit_card(row, completed=False):
    habit_id = row["id"]
    count = get_checkin_count(habit_id)
    target = row["target_days"]
    streak = get_streak(habit_id)
    checked = has_checked_today(habit_id) if not completed else True
    pct = min(count / target, 1.0) if target > 0 else 0

    # 补卡状态
    makeup_key = f"makeup_{habit_id}"
    if makeup_key not in st.session_state:
        st.session_state[makeup_key] = False

    # ── 卡片容器 ─────────────────────────────────────
    card = st.container()

    with card:
        col1, col2, col3 = st.columns([4, 2, 2])

        with col1:
            # 习惯名 + emoji
            name_html = f'<span style="font-size:18px;">{row["emoji"]}</span> <b>{row["name"]}</b>'
            if completed:
                name_html += ' <span style="color:#2EAADC; font-size:13px;">已完成 ✓</span>'
            st.markdown(name_html, unsafe_allow_html=True)

            # 进度条
            bar_color = "#2EAADC" if not completed else "#9B9A97"
            bar_html = f"""
            <div style="margin: 6px 0; background:#E8E8E8; border-radius:4px; height:6px; width:100%;">
                <div style="background:{bar_color}; border-radius:4px; height:6px; width:{pct*100}%;"></div>
            </div>
            """
            st.markdown(bar_html, unsafe_allow_html=True)

            # 底部信息
            meta_parts = [f"第 {count}/{target} 天"]
            if streak > 0:
                meta_parts.append(f"🔥 连续 {streak} 天")
            meta_parts.append(f"开始于 {row['start_date']}")
            st.caption("  ·  ".join(meta_parts))

        with col2:
            if not completed:
                if not st.session_state[makeup_key]:
                    if st.button("补卡", key=f"mkb_{habit_id}"):
                        st.session_state[makeup_key] = True
                        st.rerun()

        with col3:
            if not completed:
                if checked:
                    st.markdown(
                        '<div style="color:#9B9A97; font-size:13px; padding-top:8px;">✓ 已打卡</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    if st.button("打卡", key=f"ck_{habit_id}"):
                        checkin_today(habit_id)
                        newly = check_achievements(habit_id)
                        if newly:
                            for key in newly:
                                from modules.db import ACHIEVEMENT_DEFS
                                a = ACHIEVEMENT_DEFS.get(key, {})
                                st.toast(f'🏆 解锁成就：{a.get("emoji","")} {a.get("name","")}')
                        st.rerun()

    # 补卡面板
    if not completed and st.session_state[makeup_key]:
        with st.expander("补卡", expanded=True):
            today = date.today()
            start_date = date.fromisoformat(row["start_date"])
            max_date = today - timedelta(days=1)  # 最多只能选昨天
            min_date = start_date
            
            # 如果开始日期大于max_date（即习惯是今天开始的），则不允许补卡
            if start_date > max_date:
                st.info("暂无历史日期可补签")
            else:
                default_date = max_date if max_date >= start_date else start_date
                
                makeup_date = st.date_input(
                    "选择补卡日期",
                    value=default_date,
                    min_value=min_date,
                    max_value=max_date,
                    key=f"mkdt_{habit_id}"
                )
                
                is_already_checked = has_checked_date(habit_id, str(makeup_date))
                
                if is_already_checked:
                    st.warning(f"{makeup_date} 已打卡")
                
                col_mk1, col_mk2 = st.columns([1, 1])
                with col_mk1:
                    if st.button("确认补签", key=f"mksub_{habit_id}", disabled=is_already_checked):
                        if not is_already_checked:
                            checkin_date(habit_id, str(makeup_date), is_makeup=True)
                            st.session_state[makeup_key] = False
                            st.success(f"已补签 {makeup_date}")
                            st.rerun()
                with col_mk2:
                    if st.button("取消", key=f"mkcan_{habit_id}"):
                        st.session_state[makeup_key] = False
                        st.rerun()

    # 删除按钮（小灰色文字）
    if not completed:
        del_col1, del_col2 = st.columns([9, 1])
        with del_col2:
            if st.button("删除", key=f"del_{habit_id}"):
                delete_habit(habit_id)
                st.rerun()

    st.divider()
