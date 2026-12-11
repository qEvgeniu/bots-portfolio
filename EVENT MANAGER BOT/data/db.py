# data/db.py
from __future__ import annotations

from pathlib import Path

import aiosqlite

DB_PATH = Path(__file__).resolve().parent / "bot.db"


async def init_db() -> None:
    """Создаёт таблицы, если их нет."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id       INTEGER PRIMARY KEY,
                department    TEXT NOT NULL,
                authorized_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS answers (
                user_id      INTEGER NOT NULL,
                task_number  INTEGER NOT NULL,
                option_index INTEGER NOT NULL,
                answered_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, task_number)
            )
        """)
        await db.commit()


# ---------- Авторизация ----------
async def get_user_department(user_id: int) -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT department FROM users WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else None


async def set_user_department(user_id: int, department: str) -> bool:
    """True — сохранили. False — уже был отдел."""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO users (user_id, department) VALUES (?, ?)",
                (user_id, department),
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


# ---------- Ответы ----------
async def save_answer(user_id: int, task_number: int, option_index: int) -> bool:
    """True — сохранили. False — уже отвечал на это задание."""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO answers (user_id, task_number, option_index) VALUES (?, ?, ?)",
                (user_id, task_number, option_index),
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def get_answers_for_task(task_number: int) -> list[tuple[int, int]]:
    """[(user_id, option_index), ...]"""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, option_index FROM answers WHERE task_number = ?",
            (task_number,),
        ) as cur:
            return await cur.fetchall()


async def clear_answers_for_task(task_number: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM answers WHERE task_number = ?", (task_number,))
        await db.commit()


# ---------- Полный сброс (для отладки) ----------
async def reset_all() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM answers")
        await db.execute("DELETE FROM users")
        await db.commit()