import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.getenv("DB_PATH", "bot_database.db"))

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            generations_left INTEGER DEFAULT 5,
            referred_by INTEGER DEFAULT NULL
        )
    """)
    
    # Авто-миграция: если таблица создавалась раньше без колонки referred_by
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    if "referred_by" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN referred_by INTEGER DEFAULT NULL")
    
    # Таблица проектов
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            topic TEXT,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

def get_or_create_user(user_id: int, referrer_id: int | None = None) -> tuple[int, bool]:
    """
    Возвращает: (generations_left, is_new_user)
    is_new_user = True ТОЛЬКО при первой регистрации.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT generations_left FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()

    if row is None:
        # Проверяем, существует ли пригласивший пользователь в базе
        valid_referrer = None
        if referrer_id and referrer_id != user_id:
            cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (referrer_id,))
            if cursor.fetchone() is not None:
                valid_referrer = referrer_id

        cursor.execute(
            "INSERT INTO users (user_id, generations_left, referred_by) VALUES (?, 5, ?)",
            (user_id, valid_referrer)
        )
        conn.commit()
        conn.close()
        return 5, True
    else:
        conn.close()
        return row[0], False

def add_generations(user_id: int, amount: int = 3):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET generations_left = generations_left + ? WHERE user_id = ?",
        (amount, user_id)
    )
    conn.commit()
    conn.close()

def get_referral_stats(user_id: int) -> tuple[int, int]:
    """Возвращает (количество приглашенных, текущий баланс)"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE referred_by = ?", (user_id,))
    invited_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT generations_left FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    balance = row[0] if row else 0
    conn.close()
    return invited_count, balance

def deduct_generation(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET generations_left = generations_left - 1 WHERE user_id = ? AND generations_left > 0",
        (user_id,)
    )
    conn.commit()
    conn.close()

def save_project(user_id: int, topic: str, content: str) -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO projects (user_id, topic, content) VALUES (?, ?, ?)",
        (user_id, topic, content)
    )
    project_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return project_id

def get_user_projects(user_id: int, limit: int = 5):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, topic FROM projects WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_project_by_id(project_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT topic, content FROM projects WHERE id = ?", (project_id,))
    row = cursor.fetchone()
    conn.close()
    return row
