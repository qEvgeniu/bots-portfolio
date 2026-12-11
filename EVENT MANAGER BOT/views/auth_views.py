# views/auth_views.py
from __future__ import annotations

import logging

import discord

import config
from data import db
from utils.embeds import info, ok, error

log = logging.getLogger("bot.auth")


class DepartmentButton(discord.ui.Button):
    def __init__(self, key: str, label: str, emoji: str):
        super().__init__(
            label=label,
            emoji=emoji,
            style=discord.ButtonStyle.primary,
            custom_id=f"auth:dept:{key}",
        )
        self.key = key

    async def callback(self, interaction: discord.Interaction):
        dept = config.DEPARTMENTS[self.key]
        guild = interaction.guild
        member = interaction.user

        if guild is None or not isinstance(member, discord.Member):
            await interaction.response.send_message(
                embed=error("Команда доступна только на сервере."),
                ephemeral=True,
            )
            return

        # ---- 1. Проверка: уже авторизован в БД? ----
        existing = await db.get_user_department(member.id)
        if existing:
            label = config.DEPARTMENTS.get(existing, {}).get("label", existing)
            await interaction.response.send_message(
                embed=error(
                    f"Ты уже авторизован как **{label}**.\n"
                    "Сменить отдел нельзя."
                ),
                ephemeral=True,
            )
            return

        # ---- 2. Фолбэк: вдруг у человека уже есть роль отдела, а БД чистая ----
        dept_by_role = {d["id"]: k for k, d in config.DEPARTMENTS.items()}
        existing_role = next((r for r in member.roles if r.id in dept_by_role), None)
        if existing_role is not None:
            found_key = dept_by_role[existing_role.id]
            await db.set_user_department(member.id, found_key)
            label = config.DEPARTMENTS[found_key]["label"]
            await interaction.response.send_message(
                embed=error(
                    f"Ты уже авторизован как **{label}**.\n"
                    "Сменить отдел нельзя."
                ),
                ephemeral=True,
            )
            return

        # ---- 3. Выдаём роль ----
        role = guild.get_role(dept["id"])
        if role is None:
            await interaction.response.send_message(
                embed=error("Роль отдела не найдена. Сообщи руководству."),
                ephemeral=True,
            )
            return

        try:
            if role not in member.roles:
                await member.add_roles(role, reason="Авторизация на ивенте")
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=error("У бота нет прав выдать эту роль. Проверь иерархию ролей."),
                ephemeral=True,
            )
            return

        # ---- 4. Фиксируем выбор в БД ----
        saved = await db.set_user_department(member.id, self.key)
        if not saved:
            # гонка: параллельно кто-то уже сохранил
            await interaction.response.send_message(
                embed=error(
                    "Не удалось сохранить отдел — возможно, ты уже авторизован. "
                    "Обратись к руководству."
                ),
                ephemeral=True,
            )
            return

        log.info("Авторизация: %s(%s) → %s", member, member.id, self.key)

        await interaction.response.send_message(
            embed=ok(
                f"Ты авторизован как **{dept['label']}**! 🎉\n"
                "⚠️ Сменить отдел после авторизации нельзя.",
                title="🎄 Добро пожаловать",
            ),
            ephemeral=True,
        )


class DepartmentView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        for key, data in config.DEPARTMENTS.items():
            self.add_item(DepartmentButton(key, data["label"], data["emoji"]))


class AuthView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Авторизоваться",
        emoji="🎅",
        style=discord.ButtonStyle.success,
        custom_id="auth:start",
    )
    async def auth(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Заранее покажем в эфемерке: если уже авторизован — предупредим сразу
        existing = await db.get_user_department(interaction.user.id)
        if existing:
            label = config.DEPARTMENTS.get(existing, {}).get("label", existing)
            await interaction.response.send_message(
                embed=error(
                    f"Ты уже авторизован как **{label}**.\n"
                    "Сменить отдел нельзя."
                ),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            embed=info(
                "Выбери свой отдел",
                "⚠️ Выбор **финальный** — сменить отдел после авторизации нельзя.",
            ),
            view=DepartmentView(),
            ephemeral=True,
        )