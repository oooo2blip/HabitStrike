import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime, date, timedelta
from typing import Optional, List
import json

# 数据库配置
DB_PATH = "habit_strike.db"

# 图标选项
ICONS = {
    "📖 阅读": "📖",
    "💪 健身": "💪",
    "🧘 冥想": "🧘",
    "📝 学习": "📝",
    "🏃 跑步": "🏃",
    "💤 早睡": "💤",
    "🥗 健康饮食": "🥗",
    "💧 喝水": "💧",
    "🎨 创作": "🎨",
    "🎵 音乐": "🎵",
    "🌱 其他": "🌱"
}

# 数据库操作类
class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 创建习惯表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            target_days INTEGER NOT NULL DEFAULT 21,
            icon TEXT NOT NULL,
            start_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # 创建打卡记录表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS check_ins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            check_in_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (habit_id) REFERENCES habits (id),
            UNIQUE(habit_id, check_in_date)
        )
        ''')
        
        conn.commit()
        conn.close()
    
    def create_habit(self, name: str, target_days: int, icon: str, start_date: date) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO habits (name, target_days, icon, start_date) VALUES (?, ?, ?, ?)',
            (name, target_days, icon, start_date.isoformat())
        )
        habit_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return habit_id
    
    def get_all_habits(self) -> pd.DataFrame:
        conn = self.get_connection()
        df = pd.read_sql_query(
            'SELECT * FROM habits ORDER BY created_at DESC',
            conn
        )
        conn.close()
        return df
    
    def get_habit(self, habit_id: int) -> Optional[dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM habits WHERE id = ?', (habit_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(row)
        return None
    
    def delete_habit(self, habit_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM check_ins WHERE habit_id = ?', (habit_id,))
        cursor.execute('DELETE FROM habits WHERE id = ?', (habit_id,))
        conn.commit()
        conn.close()
    
    def check_in(self, habit_id: int, check_date: date = None) -> bool:
        if check_date is None:
            check_date = date.today()
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO check_ins (habit_id, check_in_date) VALUES (?, ?)',
                (habit_id, check_date.isoformat())
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            conn.close()
            return False
    
    def get_check_ins(self, habit_id: int) -> pd.DataFrame:
        conn = self.get_connection()
        df = pd.read_sql_query(
            'SELECT * FROM check_ins WHERE habit_id = ? ORDER BY check_in_date',
            conn,
            params=(habit_id,)
        )
        conn.close()
        return df
    
    def is_checked_in_today(self, habit_id: int) -> bool:
        today = date.today().isoformat()
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM check_ins WHERE habit_id = ? AND check_in_date = ?',
            (habit_id, today)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    
    def get_streak_days(self, habit_id: int) -> int:
        check_ins = self.get_check_ins(habit_id)
        if check_ins.empty:
            return 0
        
        check_ins['check_in_date'] = pd.to_datetime(check_ins['check_in_date']).dt.date
        check_ins = check_ins.sort_values('check_in_date', ascending=False)
        
        today = date.today()
        streak = 0
        current_date = today
        
        for _, row in check_ins.iterrows():
            check_date = row['check_in_date']
            if check_date == current_date or check_date == current_date - timedelta(days=1):
                streak += 1
                current_date = check_date
            else:
                break
        
        return streak
    
    def get_total_check_ins(self, habit_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM check_ins WHERE habit_id = ?', (habit_id,))
        count = cursor.fetchone()[0]
        conn.close()
        return count

# 初始化数据库
db = Database(DB_PATH)

# 页面配置
st.set_page_config(
    page_title="21天习惯挑战",
    page_icon="🎯",
    layout="wide"
)

# 自定义CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
    }
    .habit-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        border-left: 5px solid #1f77b4;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
    }
    .habit-card:hover {
        box-shadow: 0 4px 10px rgba(0,0,0,0.15);
        transform: translateY(-2px);
    }
    .habit-icon {
        font-size: 2rem;
        margin-right: 1rem;
    }
    .progress-container {
        background-color: #e9ecef;
        border-radius: 5px;
        height: 20px;
        margin: 1rem 0;
        overflow: hidden;
    }
    .progress-bar {
        background-color: #1f77b4;
        height: 100%;
        border-radius: 5px;
        transition: width 0.5s ease;
    }
    .status-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: bold;
        margin-left: 0.5rem;
    }
    .status-active {
        background-color: #d4edda;
        color: #155724;
    }
    .status-completed {
        background-color: #cce5ff;
        color: #004085;
    }
    .check-in-btn {
        background-color: #1f77b4;
        color: white;
        border: none;
        padding: 0.5rem 1.5rem;
        border-radius: 5px;
        cursor: pointer;
        transition: all 0.3s ease;
        font-weight: bold;
    }
    .check-in-btn:hover {
        background-color: #155d7a;
        transform: scale(1.05);
    }
    .check-in-btn:disabled {
        background-color: #6c757d;
        cursor: not-allowed;
        opacity: 0.7;
    }
    .check-in-success {
        animation: checkInAnimation 0.6s ease-out;
    }
    @keyframes checkInAnimation {
        0% { transform: scale(1); }
        50% { transform: scale(1.2); background-color: #28a745; }
        100% { transform: scale(1); background-color: #6c757d; }
    }
    .detail-section {
        background-color: #ffffff;
        border-radius: 10px;
        padding: 1.5rem;
        margin-top: 1rem;
        border: 1px solid #e9ecef;
    }
    .sidebar-section {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# 主标题
st.markdown('<h1 class="main-header">🎯 21天习惯挑战</h1>', unsafe_allow_html=True)

# 侧边栏：创建新挑战
st.sidebar.markdown("## ➕ 创建新挑战")

with st.sidebar.form("create_habit_form"):
    habit_name = st.text_input("习惯名称", placeholder="例如：每天阅读30分钟")
    target_days = st.slider("目标天数", min_value=7, max_value=90, value=21, step=1)
    icon_label = st.selectbox("选择图标", list(ICONS.keys()), index=0)
    start_date = st.date_input("开始日期", value=date.today())
    
    submit_button = st.form_submit_button(label="创建挑战", use_container_width=True)
    
    if submit_button:
        if habit_name.strip():
            icon = ICONS[icon_label]
            db.create_habit(habit_name.strip(), target_days, icon, start_date)
            st.sidebar.success(f"挑战「{habit_name.strip()}」创建成功！")
        else:
            st.sidebar.error("请输入习惯名称")

# 主区域：挑战卡片列表
habits_df = db.get_all_habits()

if habits_df.empty:
    st.markdown("### 📋 暂无挑战")
    st.info("请在左侧边栏创建您的第一个习惯挑战！")
else:
    # 统计概览
    total_habits = len(habits_df)
    total_check_ins = sum(db.get_total_check_ins(habit_id) for habit_id in habits_df['id'])
    active_habits = 0
    completed_habits = 0
    
    for _, habit in habits_df.iterrows():
        total = db.get_total_check_ins(habit['id'])
        if total >= habit['target_days']:
            completed_habits += 1
        else:
            active_habits += 1
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("总挑战数", total_habits)
    with col2:
        st.metric("进行中", active_habits)
    with col3:
        st.metric("已完成", completed_habits)
    with col4:
        st.metric("总打卡次数", total_check_ins)
    
    st.markdown("---")
    
    # 习惯卡片列表
    st.markdown("### 📅 我的挑战")
    
    for _, habit in habits_df.iterrows():
        habit_id = habit['id']
        name = habit['name']
        icon = habit['icon']
        target_days = habit['target_days']
        start_date = habit['start_date']
        
        # 计算统计数据
        total_check_ins = db.get_total_check_ins(habit_id)
        streak_days = db.get_streak_days(habit_id)
        checked_today = db.is_checked_in_today(habit_id)
        progress = min(total_check_ins / target_days * 100, 100)
        is_completed = total_check_ins >= target_days
        
        # 状态文本
        status_text = "进行中" if not is_completed else "已完成"
        status_class = "status-active" if not is_completed else "status-completed"
        
        # 创建卡片
        with st.container():
            st.markdown(f"""
            <div class="habit-card">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                    <div style="display: flex; align-items: center;">
                        <span class="habit-icon">{icon}</span>
                        <div>
                            <h3 style="margin: 0; color: #333;">{name}</h3>
                            <small style="color: #666;">开始于: {start_date}</small>
                        </div>
                    </div>
                    <span class="status-badge {status_class}">{status_text}</span>
                </div>
                <div class="progress-container">
                    <div class="progress-bar" style="width: {progress}%;"></div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 1rem;">
                    <div>
                        <span style="margin-right: 1.5rem;">
                            <strong>进度:</strong> {total_check_ins}/{target_days} 天
                        </span>
                        <span style="margin-right: 1.5rem;">
                            <strong>连续:</strong> {streak_days} 天
                        </span>
                        <span>
                            <strong>完成度:</strong> {progress:.1f}%
                        </span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # 操作按钮区域
            col1, col2, col3 = st.columns([2, 2, 1])
            
            with col1:
                # 打卡按钮
                button_key = f"checkin_{habit_id}"
                animation_key = f"animation_{habit_id}"
                
                if checked_today or is_completed:
                    # 已打卡或已完成，显示禁用状态
                    st.markdown(f"""
                    <button class="check-in-btn" disabled style="width: 100%;">
                        {"✓ 今日已打卡" if checked_today else "🎉 挑战已完成"}
                    </button>
                    """, unsafe_allow_html=True)
                else:
                    # 未打卡，显示可点击按钮
                    if st.button(
                        "📌 今日打卡", 
                        key=button_key, 
                        use_container_width=True,
                        type="primary"
                    ):
                        if db.check_in(habit_id):
                            st.balloons()
                            st.rerun()
                        else:
                            st.error("打卡失败，请稍后重试")
            
            with col2:
                # 查看详情按钮
                detail_key = f"detail_{habit_id}"
                if st.button(
                    "🔍 查看详情", 
                    key=detail_key, 
                    use_container_width=True
                ):
                    st.session_state[f"show_detail_{habit_id}"] = not st.session_state.get(f"show_detail_{habit_id}", False)
            
            with col3:
                # 删除按钮
                delete_key = f"delete_{habit_id}"
                if st.button(
                    "🗑️", 
                    key=delete_key, 
                    use_container_width=True
                ):
                    if st.session_state.get(f"confirm_delete_{habit_id}", False):
                        db.delete_habit(habit_id)
                        st.rerun()
                    else:
                        st.session_state[f"confirm_delete_{habit_id}"] = True
                        st.warning("再次点击确认删除")
            
            # 显示详情区域
            if st.session_state.get(f"show_detail_{habit_id}", False):
                with st.expander("挑战详情", expanded=True):
                    check_ins_df = db.get_check_ins(habit_id)
                    
                    if not check_ins_df.empty:
                        check_ins_df['check_in_date'] = pd.to_datetime(check_ins_df['check_in_date'])
                        check_ins_df['day'] = check_ins_df['check_in_date'].dt.day_name()
                        check_ins_df['date_str'] = check_ins_df['check_in_date'].dt.strftime('%Y-%m-%d')
                        
                        # 可视化：打卡日历
                        st.markdown("#### 📊 打卡统计")
                        
                        # 准备图表数据
                        all_dates = pd.date_range(
                            start=pd.to_datetime(start_date),
                            end=date.today(),
                            freq='D'
                        )
                        dates_df = pd.DataFrame({'date': all_dates})
                        dates_df['date_str'] = dates_df['date'].dt.strftime('%Y-%m-%d')
                        dates_df['checked'] = dates_df['date_str'].isin(check_ins_df['date_str'])
                        
                        # 打卡热力图
                        fig = px.bar(
                            dates_df,
                            x='date',
                            y='checked',
                            color='checked',
                            color_discrete_map={True: '#1f77b4', False: '#e9ecef'},
                            title='打卡日历',
                            labels={'checked': '已打卡', 'date': '日期'}
                        )
                        fig.update_layout(showlegend=False)
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # 连续打卡趋势
                        st.markdown("#### 🔥 连续打卡记录")
                        check_ins_list = check_ins_df['date_str'].tolist()
                        
                        if check_ins_list:
                            # 计算连续打卡区间
                            streaks = []
                            current_streak_start = None
                            current_streak_count = 0
                            
                            # 按日期排序
                            sorted_dates = sorted(dates_df['date_str'].tolist())
                            
                            for date_str in sorted_dates:
                                is_checked = date_str in check_ins_list
                                
                                if is_checked:
                                    if current_streak_start is None:
                                        current_streak_start = date_str
                                    current_streak_count += 1
                                else:
                                    if current_streak_start is not None:
                                        streaks.append({
                                            'start': current_streak_start,
                                            'end': sorted_dates[sorted_dates.index(date_str) - 1] if sorted_dates.index(date_str) > 0 else current_streak_start,
                                            'days': current_streak_count
                                        })
                                        current_streak_start = None
                                        current_streak_count = 0
                            
                            # 处理最后一个连续区间
                            if current_streak_start is not None:
                                streaks.append({
                                    'start': current_streak_start,
                                    'end': sorted_dates[-1],
                                    'days': current_streak_count
                                })
                            
                            if streaks:
                                streaks_df = pd.DataFrame(streaks)
                                st.dataframe(streaks_df, use_container_width=True)
                        
                        # 详细打卡记录
                        st.markdown("#### 📝 打卡记录")
                        display_df = check_ins_df[['date_str', 'day']].sort_values('date_str', ascending=False)
                        display_df.columns = ['日期', '星期']
                        st.dataframe(display_df, use_container_width=True)
                    else:
                        st.info("暂无打卡记录")
            
            st.markdown("---")

# 页脚
st.markdown("""
<div style="text-align: center; margin-top: 3rem; padding: 1rem; color: #666;">
    <p>🎯 21天习惯挑战 - 坚持21天，养成好习惯！</p>
    <small>行为心理学研究表明：21天以上的重复会形成习惯，90天的重复会形成稳定的习惯。</small>
</div>
""", unsafe_allow_html=True)
