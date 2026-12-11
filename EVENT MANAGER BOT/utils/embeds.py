# utils/embeds.py
from __future__ import annotations

import discord
import config


def base_embed(
    title: str | None = None,
    description: str | None = None,
    color: int = config.COLOR_MAIN,
) -> discord.Embed:
    e = discord.Embed(title=title, description=description, color=color)
    e.set_footer(text="🎄 Новогодний переполох")
    return e


def ok(description: str, title: str = "✅ Успешно") -> discord.Embed:
    return base_embed(title=title, description=description, color=config.COLOR_OK)


def error(description: str, title: str = "❌ Ошибка") -> discord.Embed:
    return base_embed(title=title, description=description, color=config.COLOR_ERR)


def info(title: str, description: str) -> discord.Embed:
    return base_embed(title=title, description=description, color=config.COLOR_INFO)


def task_embed(number: int, question: str, options: list[str]) -> discord.Embed:
    lines = [f"**{i + 1}.** {opt}" for i, opt in enumerate(options)]
    e = base_embed(
        title=f"🎁 Задание №{number}",
        description=f"**{question}**\n\n" + "\n".join(lines),
    )
    e.set_footer(
        text=f"⏱ На ответ {config.ANSWER_TIMEOUT} секунд • 🎄 Новогодний переполох"
    )
    return e


def task_answer_embed(number: int, question: str, answer: str) -> discord.Embed:
    return base_embed(
        title=f"🎁 Задание №{number} — ответ",
        description=f"**Вопрос:**\n{question}\n\n**Ответ:**\n{answer}",
    )


def result_embed(correct: bool, correct_answer: str) -> discord.Embed:
    if correct:
        return base_embed(
            title="✅ Верно!",
            description=f"Ты ответил правильно: **{correct_answer}**",
            color=config.COLOR_OK,
        )
    return base_embed(
        title="❌ Неверно",
        description=f"Правильный ответ: **{correct_answer}**",
        color=config.COLOR_ERR,
    )


def result_dm_embed(
    task_number: int,
    user_answer: str,
    correct_answer: str,
    is_correct: bool,
) -> discord.Embed:
    """Личный эмбед в ЛС после публикации ответа."""
    if is_correct:
        return base_embed(
            title=f"✅ Задание №{task_number} — верно!",
            description=f"Твой ответ: **{user_answer}**",
            color=config.COLOR_OK,
        )
    return base_embed(
        title=f"❌ Задание №{task_number} — неверно",
        description=(
            f"Твой ответ: **{user_answer}**\n"
            f"Правильный ответ: **{correct_answer}**"
        ),
        color=config.COLOR_ERR,
    )