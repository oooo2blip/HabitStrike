"""
HabitStrike 数据库层
SQLite 封装，习惯 / 打卡 / 成就 三张表
"""

import sqlite3
from pathlib import Path
from datetime import date, timedelta
from typing import Optional

import pandas as pd

DB_PATH = Path(__file__).parent.parent / "data" / "habitstrike.db"

EMOJI_OPTIONS = ["📚", "🏃", "💪", "🧘", "🎵", "💧", "📝", "🎨", "🧹", "😴"]

# 预设成就
ACHIEVEMENT_DEFS = {
    "first_checkin":   {"name": "初次打卡", "emoji": "🔥", "desc": "完成第一次打卡"},
    "streak_3":        {"name": "连续3天",  "emoji": "🔥", "desc": "任意习惯连续打卡3天"},
    "streak_7":        {"name": "连续7天",  "emoji": "💪", "desc": "任意习惯连续打卡7天"},
    "complete_21":     {"name": "21天挑战", "emoji": "🏆", "desc": "完成一个21天挑战"},
    "multi_active":    {"name": "闪电解锁", "emoji": "⚡", "desc": "同时有3个以上进行中的挑战"},
    "all_daily":       {"name": "完美主义", "emoji": "🌟", "desc": "同一天所有活跃挑战全部打卡"},
}


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS habits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            emoji       TEXT    DEFAULT '📚',
            target_days INTEGER DEFAULT 21,
            start_date  TEXT    NOT NULL,
            status      TEXT    DEFAULT 'active',
            created_at  TEXT    DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS checkins (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id     INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
            checkin_date TEXT    NOT NULL,
            note         TEXT    DEFAULT '',
            is_makeup    INTEGER DEFAULT 0,
            UNIQUE(habit_id, checkin_date)
        );

        CREATE TABLE IF NOT EXISTS achievements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id        INTEGER,
            achievement_key TEXT    NOT NULL,
            unlocked_at     TEXT    DEFAULT (datetime('now','localtime'))
        );

        CREATE INDEX IF NOT EXISTS idx_checkins_habit ON checkins(habit_id);
        CREATE INDEX IF NOT EXISTS idx_checkins_date  ON checkins(checkin_date);
        CREATE INDEX IF NOT EXISTS idx_achievements_key ON achievements(achievement_key);
    """)
    
    # 迁移：为已有表添加 is_makeup 字段
    try:
        conn.execute("ALTER TABLE checkins ADD COLUMN is_makeup INTEGER DEFAULT 0")
        conn.commit()
    except sqlite3.OperationalError:
        pass  # 字段已存在
    
    conn.close()


# ── habits CRUD ──────────────────────────────────────────

def add_habit(name: str, emoji: str, target_days: int, start_date: str) -> int:
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO habits (name, emoji, target_days, start_date) VALUES (?, ?, ?, ?)",
        (name, emoji, target_days, start_date),
    )
    conn.commit()
    hid = cur.lastrowid
    conn.close()
    return hid


def get_habits(status: Optional[str] = None) -> pd.DataFrame:
    conn = get_conn()
    sql = "SELECT * FROM habits WHERE 1=1"
    params: list = []
    if status:
        sql += " AND status=?"
        params.append(status)
    sql += " ORDER BY created_at DESC"
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


def update_habit_status(habit_id: int, status: str):
    conn = get_conn()
    conn.execute("UPDATE habits SET status=? WHERE id=?", (status, habit_id))
    conn.commit()
    conn.close()


def delete_habit(habit_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM habits WHERE id=?", (habit_id,))
    conn.commit()
    conn.close()


def count_active_habits() -> int:
    conn = get_conn()
    row = conn.execute("SELECT COUNT(*) as cnt FROM habits WHERE status='active'").fetchone()
    conn.close()
    return row["cnt"] if row else 0


# ── checkins CRUD ────────────────────────────────────────

def checkin_today(habit_id: int, note: str = "") -> bool:
    """今日打卡，已打过返回 False"""
    today = str(date.today())
    return checkin_date(habit_id, today, note, is_makeup=False)


def checkin_date(habit_id: int, checkin_date_str: str, note: str = "", is_makeup: bool = False) -> bool:
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO checkins (habit_id, checkin_date, note, is_makeup) VALUES (?, ?, ?, ?)",
            (habit_id, checkin_date_str, note, 1 if is_makeup else 0),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_checkins(habit_id: int) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query(
        "SELECT * FROM checkins WHERE habit_id=? ORDER BY checkin_date DESC",
        conn, params=(habit_id,),
    )
    conn.close()
    return df


def get_checkin_count(habit_id: int) -> int:
    conn = get_conn()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM checkins WHERE habit_id=?", (habit_id,)
    ).fetchone()
    conn.close()
    return row["cnt"] if row else 0


def has_checked_today(habit_id: int) -> bool:
    today = str(date.today())
    conn = get_conn()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM checkins WHERE habit_id=? AND checkin_date=?",
        (habit_id, today),
    ).fetchone()
    conn.close()
    return (row["cnt"] > 0) if row else False


def has_checked_date(habit_id: int, checkin_date_str: str) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM checkins WHERE habit_id=? AND checkin_date=?",
        (habit_id, checkin_date_str),
    ).fetchone()
    conn.close()
    return (row["cnt"] > 0) if row else False


def get_streak(habit_id: int) -> int:
    """从今天往前算连续打卡天数"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT checkin_date FROM checkins WHERE habit_id=? ORDER BY checkin_date DESC",
        (habit_id,),
    ).fetchall()
    conn.close()

    if not rows:
        return 0

    dates = [row["checkin_date"] for row in rows]
    # 检查今天或昨天是否有打卡（允许今天还没打）
    today = date.today()
    latest = date.fromisoformat(dates[0])
    if (today - latest).days > 1:
        return 0

    streak = 0
    current = latest
    for d_str in dates:
        d = date.fromisoformat(d_str)
        if d == current:
            streak += 1
            current = d - timedelta(days=1)
        elif d < current:
            break
    return streak


def get_all_today_checkins() -> set:
    """今天已打卡的 habit_id 集合"""
    today = str(date.today())
    conn = get_conn()
    rows = conn.execute(
        "SELECT habit_id FROM checkins WHERE checkin_date=?", (today,)
    ).fetchall()
    conn.close()
    return {row["habit_id"] for row in rows}


# ── achievements ─────────────────────────────────────────

def unlock_achievement(achievement_key: str, habit_id: Optional[int] = None) -> bool:
    """解锁成就，已解锁返回 False"""
    conn = get_conn()
    existing = conn.execute(
        "SELECT id FROM achievements WHERE achievement_key=?",
        (achievement_key,),
    ).fetchone()
    if existing:
        conn.close()
        return False
    conn.execute(
        "INSERT INTO achievements (achievement_key, habit_id) VALUES (?, ?)",
        (achievement_key, habit_id),
    )
    conn.commit()
    conn.close()
    return True


def get_unlocked_achievements() -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT achievement_key, habit_id, unlocked_at FROM achievements ORDER BY unlocked_at"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_unlocked_keys() -> set:
    conn = get_conn()
    rows = conn.execute("SELECT achievement_key FROM achievements").fetchall()
    conn.close()
    return {row["achievement_key"] for row in rows}


def check_achievements(habit_id: int):
    """打卡后检查成就，返回新解锁的 key 列表"""
    newly_unlocked = []

    # 初次打卡
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) as cnt FROM checkins").fetchone()["cnt"]
    conn.close()
    if total >= 1 and unlock_achievement("first_checkin", habit_id):
        newly_unlocked.append("first_checkin")

    # 连续3天
    streak = get_streak(habit_id)
    if streak >= 3 and unlock_achievement("streak_3", habit_id):
        newly_unlocked.append("streak_3")

    # 连续7天
    if streak >= 7 and unlock_achievement("streak_7", habit_id):
        newly_unlocked.append("streak_7")

    # 21天挑战完成
    count = get_checkin_count(habit_id)
    conn = get_conn()
    habit = conn.execute("SELECT target_days FROM habits WHERE id=?", (habit_id,)).fetchone()
    conn.close()
    if habit and count >= habit["target_days"]:
        update_habit_status(habit_id, "completed")
        if habit["target_days"] == 21 and unlock_achievement("complete_21", habit_id):
            newly_unlocked.append("complete_21")

    # 3个以上活跃挑战
    if count_active_habits() >= 3 and unlock_achievement("multi_active"):
        newly_unlocked.append("multi_active")

    # 完美主义：今天所有活跃挑战都打卡了
    active_df = get_habits(status="active")
    if not active_df.empty:
        today_checked = get_all_today_checkins()
        all_ids = set(active_df["id"].tolist())
        if all_ids and all_ids.issubset(today_checked):
            if unlock_achievement("all_daily"):
                newly_unlocked.append("all_daily")

    return newly_unlocked


# ── 统计快捷方法 ─────────────────────────────────────────

def get_total_stats() -> dict:
    conn = get_conn()
    row = conn.execute(
        "SELECT COUNT(DISTINCT habit_id) as habits, COUNT(*) as checkins FROM checkins"
    ).fetchone()
    conn.close()
    return dict(row) if row else {"habits": 0, "checkins": 0}


def get_max_streak() -> int:
    conn = get_conn()
    rows = conn.execute("SELECT id FROM habits").fetchall()
    conn.close()
    if not rows:
        return 0
    return max(get_streak(r["id"]) for r in rows)


# ── 初始化 ───────────────────────────────────────────────
init_db()
