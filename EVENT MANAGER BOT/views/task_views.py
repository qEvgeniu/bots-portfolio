# views/task_views.py
from __future__ import annotations

import asyncio
import logging

import discord

import config
from content import tasks as tasks_content
from data import db
from utils.checks import has_staff_role
from utils.embeds import (
    base_embed,
    error,
    ok,
    result_dm_embed,
    task_answer_embed,
)

log = logging.getLogger("bot.tasks")


# ------- Состояние активных заданий -------
class TaskState:
    def __init__(self, number: int, message: discord.Message, correct_index: int):
        self.number = number
        self.message = message
        self.correct_index = correct_index
        self.published = False
        self.locked = False


ACTIVE_TASKS: dict[int, TaskState] = {}


# ------- Кнопка варианта (работает для КАЖДОГО участника) -------
class AnswerButton(discord.ui.Button):
    def __init__(self, task_number: int, option_index: int, label: str):
        super().__init__(
            label=label[:80],
            style=discord.ButtonStyle.secondary,
            custom_id=f"task:{task_number}:opt:{option_index}",
        )
        self.task_number = task_number
        self.option_index = option_index

    async def callback(self, interaction: discord.Interaction):
        state = ACTIVE_TASKS.get(self.task_number)
        if state is None or state.locked or state.published:
            await interaction.response.send_message(
                embed=error("Это задание больше не активно."),
                ephemeral=True,
            )
            return

        # Сохраняем ответ в БД. Повторный клик этим же юзером → False
        saved = await db.save_answer(
            interaction.user.id, self.task_number, self.option_index
        )
        if not saved:
            await interaction.response.send_message(
                embed=error(
                    "Ты уже отвечал на это задание. Изменить ответ нельзя."
                ),
                ephemeral=True,
            )
            return

        log.info(
            "Ответ сохранён | task=%d user=%s(%s) option=%d",
            self.task_number, interaction.user, interaction.user.id, self.option_index,
        )

        # Никаких подсказок про правильность — узнают после публикации
        await interaction.response.send_message(
            embed=ok(
                f"Ответ на задание №{self.task_number} принят!\n"
                "Результат придёт тебе в личку после того, как руководство "
                "опубликует правильный ответ.",
                title="📝 Ответ принят",
            ),
            ephemeral=True,
        )
        # ⚠️ Ничего НЕ лочим. Ждём остальных.


class AnswerView(discord.ui.View):
    def __init__(self, task_number: int, options: list[str]):
        super().__init__(timeout=config.ANSWER_TIMEOUT)
        for i, opt in enumerate(options):
            self.add_item(AnswerButton(task_number, i, opt))


# ------- Кнопка «Опубликовать ответ» в staff-канале -------
class PublishButton(discord.ui.Button):
    def __init__(self, task_number: int, task_data: dict, source_message: discord.Message):
        super().__init__(
            label="Опубликовать ответ",
            emoji="📢",
            style=discord.ButtonStyle.primary,
            custom_id=f"publish:{task_number}",
        )
        self.task_number = task_number
        self.task_data = task_data
        self.source_message = source_message

    async def callback(self, interaction: discord.Interaction):
        if not has_staff_role(interaction.user):
            await interaction.response.send_message(
                embed=error("Только руководство может публиковать ответ."),
                ephemeral=True,
            )
            return

        state = ACTIVE_TASKS.get(self.task_number)
        if state is None or state.published:
            await interaction.response.send_message(
                embed=error("Ответ на это задание уже опубликован."),
                ephemeral=True,
            )
            return

        state.published = True
        state.locked = True

        await interaction.response.defer(ephemeral=True)

        # 1. Редактируем исходное сообщение в #tasks
        correct_index = self.task_data["correct"]
        correct_answer = self.task_data["options"][correct_index]
        new_embed = task_answer_embed(
            self.task_number, self.task_data["question"], correct_answer
        )
        try:
            await self.source_message.edit(embed=new_embed, view=None)
        except discord.HTTPException as e:
            log.warning("Не удалось отредактировать сообщение задания: %s", e)

        # 2. Лочим кнопку публикации
        self.disabled = True
        try:
            await interaction.message.edit(view=self.view)
        except discord.HTTPException:
            pass

        # 3. Рассылаем результаты в ЛС
        answers = await db.get_answers_for_task(self.task_number)
        sent = 0
        failed = 0

        for user_id, option_index in answers:
            is_correct = (option_index == correct_index)
            user_answer = self.task_data["options"][option_index]

            embed_dm = result_dm_embed(
                task_number=self.task_number,
                user_answer=user_answer,
                correct_answer=correct_answer,
                is_correct=is_correct,
            )

            try:
                user = await interaction.client.fetch_user(user_id)
                await user.send(embed=embed_dm)
                sent += 1
            except (discord.Forbidden, discord.NotFound, discord.HTTPException) as e:
                failed += 1
                log.warning("Не удалось отправить ЛС %s: %s", user_id, e)

        # 4. Отчёт руководству
        await interaction.followup.send(
            embed=ok(
                f"Ответ на задание №{self.task_number} опубликован.\n\n"
                f"**Ответов получено:** {len(answers)}\n"
                f"**ЛС доставлено:** {sent}\n"
                f"**Ошибок доставки:** {failed}",
                title="📢 Публикация завершена",
            ),
            ephemeral=True,
        )

        log.info(
            "Задание №%d опубликовано | ответов=%d, ЛС=%d, ошибок=%d",
            self.task_number, len(answers), sent, failed,
        )

        ACTIVE_TASKS.pop(self.task_number, None)


class PublishView(discord.ui.View):
    def __init__(self, task_number: int, task_data: dict, source_message: discord.Message):
        super().__init__(timeout=None)
        self.add_item(PublishButton(task_number, task_data, source_message))


# ------- Отправка задания в staff-канал (сразу при публикации) -------
async def notify_staff_new_task(
    bot: discord.Client,
    task_number: int,
    task_data: dict,
    source_message: discord.Message,
) -> None:
    guild = bot.get_guild(config.GUILD_ID)
    if guild is None:
        return
    channel = guild.get_channel(config.STAFF_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return

    embed = base_embed(
        title=f"🎁 Задание №{task_number} — черновик",
        description=(
            f"**{task_data['question']}**\n\n"
            "Нажми кнопку ниже, чтобы опубликовать правильный ответ "
            "и разослать результаты в ЛС."
        ),
    )
    view = PublishView(task_number, task_data, source_message)
    try:
        await channel.send(embed=embed, view=view)
    except discord.HTTPException as e:
        log.error("Не удалось уведомить staff-канал: %s", e)


# ------- Таймер -------
async def start_task_timer(bot: discord.Client, task_number: int) -> None:
    await asyncio.sleep(config.ANSWER_TIMEOUT)

    state = ACTIVE_TASKS.get(task_number)
    if state is None or state.published:
        return

    state.locked = True

    # на случай, если discord.py по каким-то причинам не залочил кнопки
    try:
        new_view = discord.ui.View(timeout=None)
        for row in state.message.components:
            for comp in row.children:
                if isinstance(comp, discord.Button):
                    new_view.add_item(discord.ui.Button(
                        label=comp.label,
                        style=discord.ButtonStyle.secondary,
                        custom_id=comp.custom_id,
                        disabled=True,
                    ))
        await state.message.edit(view=new_view)
    except discord.HTTPException:
        pass

    guild = bot.get_guild(config.GUILD_ID)
    if guild is None:
        return
    channel = guild.get_channel(config.STAFF_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return

    try:
        await channel.send(embed=base_embed(
            title=f"⏰ Время на задание №{task_number} истекло",
            description="Кнопки ответов заблокированы. Можно публиковать ответ.",
            color=config.COLOR_INFO,
        ))
    except discord.HTTPException:
        pass