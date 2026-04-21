"""
HabitStrike — 成就墙页面
预设成就列表，展示解锁状态
"""

import streamlit as st

from modules.db import ACHIEVEMENT_DEFS, get_unlocked_achievements, get_unlocked_keys


def render():
    st.header("成就")

    unlocked = get_unlocked_achievements()
    unlocked_keys = get_unlocked_keys()
    unlock_count = len(unlocked)
    total_count = len(ACHIEVEMENT_DEFS)

    # ── 解锁进度 ─────────────────────────────────────
    pct = unlock_count / total_count if total_count > 0 else 0
    st.markdown(
        f"""
        <div style="margin-bottom: 20px;">
            <span style="color:#9B9A97; font-size:14px;">已解锁 {unlock_count}/{total_count}</span>
            <div style="margin-top:6px; background:#E8E8E8; border-radius:4px; height:6px; width:100%;">
                <div style="background:#2EAADC; border-radius:4px; height:6px; width:{pct*100}%;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── 成就列表 ─────────────────────────────────────
    for key, defn in ACHIEVEMENT_DEFS.items():
        is_unlocked = key in unlocked_keys

        if is_unlocked:
            # 找解锁时间
            unlocked_at = ""
            for u in unlocked:
                if u["achievement_key"] == key:
                    unlocked_at = u["unlocked_at"][:16]  # 截取到分钟
                    break

            st.markdown(
                f"""
                <div style="
                    background:#FFFFFF;
                    border: 1px solid #E8E8E8;
                    border-left: 3px solid #2EAADC;
                    border-radius: 4px;
                    padding: 14px 18px;
                    margin-bottom: 8px;
                    display: flex;
                    align-items: center;
                    gap: 14px;
                ">
                    <span style="font-size:24px;">{defn['emoji']}</span>
                    <div>
                        <div style="font-weight:600; color:#37352F;">{defn['name']}</div>
                        <div style="font-size:13px; color:#9B9A97;">{defn['desc']}</div>
                    </div>
                    <div style="margin-left:auto; font-size:12px; color:#9B9A97;">{unlocked_at}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div style="
                    background:#FFFFFF;
                    border: 1px solid #E8E8E8;
                    border-radius: 4px;
                    padding: 14px 18px;
                    margin-bottom: 8px;
                    display: flex;
                    align-items: center;
                    gap: 14px;
                    opacity: 0.45;
                ">
                    <span style="font-size:24px; filter:grayscale(1);">{defn['emoji']}</span>
                    <div>
                        <div style="font-weight:600; color:#9B9A97;">{defn['name']}</div>
                        <div style="font-size:13px; color:#9B9A97;">{defn['desc']}</div>
                    </div>
                    <div style="margin-left:auto; font-size:13px; color:#9B9A97;">🔒</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
