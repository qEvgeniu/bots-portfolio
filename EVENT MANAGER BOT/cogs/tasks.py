# cogs/tasks.py
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

import config
from content import tasks as tasks_content
from utils.checks import is_staff
from utils.embeds import error, ok, task_embed
from views.task_views import (
    ACTIVE_TASKS,
    AnswerView,
    TaskState,
    notify_staff_new_task,
    start_task_timer,
)

log = logging.getLogger("bot.tasks")


class Tasks(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _publish_task(self, interaction: discord.Interaction, number: int) -> None:
        if number < 1 or number > len(tasks_content.TASKS):
            await interaction.response.send_message(
                embed=error(f"Задание №{number} не существует."), ephemeral=True
            )
            return

        channel = (
            interaction.guild.get_channel(config.TASKS_CHANNEL_ID)
            if interaction.guild else None
        )
        if channel is None:
            await interaction.response.send_message(
                embed=error("Канал заданий не найден."), ephemeral=True
            )
            return

        task = tasks_content.TASKS[number - 1]
        embed = task_embed(number, task["question"], task["options"])
        view = AnswerView(number, task["options"])

        message = await channel.send(embed=embed, view=view)

        ACTIVE_TASKS[number] = TaskState(number, message, task["correct"])

        # Таймер на автозакрытие
        self.bot.loop.create_task(start_task_timer(self.bot, number))

        # Сразу отправляем черновик в staff-канал с кнопкой «Опубликовать ответ»
        await notify_staff_new_task(self.bot, number, task, message)

        await interaction.response.send_message(
            embed=ok(
                f"Задание №{number} опубликовано. Ожидаю ответы "
                f"({config.ANSWER_TIMEOUT} сек)."
            ),
            ephemeral=True,
        )
        log.info("Задание №%d опубликовано (инициатор: %s)", number, interaction.user)

    @app_commands.command(name="task", description="Выдать задание по номеру")
    @app_commands.describe(number="Номер задания (1–10)")
    @is_staff()
    async def task(self, interaction: discord.Interaction, number: int):
        await self._publish_task(interaction, number)

    @app_commands.command(name="task1", description="Выдать задание №1")
    @is_staff()
    async def task1(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 1)

    @app_commands.command(name="task2", description="Выдать задание №2")
    @is_staff()
    async def task2(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 2)

    @app_commands.command(name="task3", description="Выдать задание №3")
    @is_staff()
    async def task3(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 3)

    @app_commands.command(name="task4", description="Выдать задание №4")
    @is_staff()
    async def task4(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 4)

    @app_commands.command(name="task5", description="Выдать задание №5")
    @is_staff()
    async def task5(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 5)

    @app_commands.command(name="task6", description="Выдать задание №6")
    @is_staff()
    async def task6(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 6)

    @app_commands.command(name="task7", description="Выдать задание №7")
    @is_staff()
    async def task7(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 7)

    @app_commands.command(name="task8", description="Выдать задание №8")
    @is_staff()
    async def task8(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 8)

    @app_commands.command(name="task9", description="Выдать задание №9")
    @is_staff()
    async def task9(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 9)

    @app_commands.command(name="task10", description="Выдать задание №10")
    @is_staff()
    async def task10(self, interaction: discord.Interaction):
        await self._publish_task(interaction, 10)


async def setup(bot: commands.Bot):
    await bot.add_cog(Tasks(bot))