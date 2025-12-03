"""
勉強時間記録用データベースモジュール
SQLiteを使用してユーザーの勉強時間を記録
"""

import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Tuple
import os

DATABASE_PATH = os.getenv("DATABASE_PATH", "study_records.db")


def get_connection():
    """データベース接続を取得"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """データベースを初期化（テーブル作成）"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # ユーザーテーブル
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 勉強セッションテーブル
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            start_time TIMESTAMP NOT NULL,
            end_time TIMESTAMP,
            duration_seconds INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    
    # アクティブセッションテーブル（現在勉強中のユーザー）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS active_sessions (
            user_id INTEGER PRIMARY KEY,
            start_time TIMESTAMP NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    
    conn.commit()
    conn.close()
    print("✅ データベースを初期化しました")


def ensure_user_exists(user_id: int, username: str):
    """ユーザーが存在しない場合は作成"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT OR REPLACE INTO users (user_id, username)
        VALUES (?, ?)
    """, (user_id, username))
    
    conn.commit()
    conn.close()


def start_session(user_id: int, username: str) -> datetime:
    """勉強セッションを開始"""
    ensure_user_exists(user_id, username)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    start_time = datetime.now()
    
    # アクティブセッションに追加
    cursor.execute("""
        INSERT OR REPLACE INTO active_sessions (user_id, start_time)
        VALUES (?, ?)
    """, (user_id, start_time))
    
    conn.commit()
    conn.close()
    
    return start_time


def end_session(user_id: int) -> Optional[Tuple[datetime, datetime, int]]:
    """
    勉強セッションを終了
    戻り値: (開始時刻, 終了時刻, 勉強時間（秒）) または None
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # アクティブセッションを取得
    cursor.execute("""
        SELECT start_time FROM active_sessions WHERE user_id = ?
    """, (user_id,))
    
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    
    start_time = datetime.fromisoformat(row["start_time"])
    end_time = datetime.now()
    duration_seconds = int((end_time - start_time).total_seconds())
    
    # 勉強セッションを記録
    cursor.execute("""
        INSERT INTO study_sessions (user_id, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, ?)
    """, (user_id, start_time, end_time, duration_seconds))
    
    # アクティブセッションから削除
    cursor.execute("""
        DELETE FROM active_sessions WHERE user_id = ?
    """, (user_id,))
    
    conn.commit()
    conn.close()
    
    return (start_time, end_time, duration_seconds)


def is_in_session(user_id: int) -> bool:
    """ユーザーが現在勉強中かどうか"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 1 FROM active_sessions WHERE user_id = ?
    """, (user_id,))
    
    result = cursor.fetchone() is not None
    conn.close()
    
    return result


def get_monthly_study_time(user_id: int, year: int = None, month: int = None) -> int:
    """
    指定月の勉強時間（秒）を取得
    year, monthを省略すると今月
    """
    if year is None or month is None:
        now = datetime.now()
        year = now.year
        month = now.month
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # 月の開始日と終了日
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)
    
    cursor.execute("""
        SELECT COALESCE(SUM(duration_seconds), 0) as total
        FROM study_sessions
        WHERE user_id = ?
          AND start_time >= ?
          AND start_time < ?
    """, (user_id, start_date, end_date))
    
    result = cursor.fetchone()["total"]
    conn.close()
    
    return result


def get_total_study_time(user_id: int) -> int:
    """総勉強時間（秒）を取得"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT COALESCE(SUM(duration_seconds), 0) as total
        FROM study_sessions
        WHERE user_id = ?
    """, (user_id,))
    
    result = cursor.fetchone()["total"]
    conn.close()
    
    return result


def get_ranking(limit: int = 10, year: int = None, month: int = None) -> list:
    """
    勉強時間ランキングを取得
    year, monthを指定すると月間、省略すると総合
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    if year is not None and month is not None:
        # 月間ランキング
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        cursor.execute("""
            SELECT u.username, SUM(s.duration_seconds) as total
            FROM study_sessions s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.start_time >= ? AND s.start_time < ?
            GROUP BY s.user_id
            ORDER BY total DESC
            LIMIT ?
        """, (start_date, end_date, limit))
    else:
        # 総合ランキング
        cursor.execute("""
            SELECT u.username, SUM(s.duration_seconds) as total
            FROM study_sessions s
            JOIN users u ON s.user_id = u.user_id
            GROUP BY s.user_id
            ORDER BY total DESC
            LIMIT ?
        """, (limit,))
    
    results = [{"username": row["username"], "total": row["total"]} for row in cursor.fetchall()]
    conn.close()
    
    return results


def format_duration(seconds: int) -> str:
    """秒数を「○時間○分」形式に変換"""
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    
    if hours > 0:
        return f"{hours}時間{minutes}分"
    else:
        return f"{minutes}分"


# データベース初期化
if __name__ == "__main__":
    init_database()
