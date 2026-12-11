from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

import config
from data import db
from utils.checks import is_staff, has_staff_role
from utils.embeds import base_embed, ok, error

log = logging.getLogger("bot.admin")


class ConfirmResetView(discord.ui.View):
    """Подтверждение сброса БД + ролей (не persistent — 30 сек)."""

    def __init__(self, initiator_id: int):
        super().__init__(timeout=30)
        self.initiator_id = initiator_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.initiator_id:
            await interaction.response.send_message(
                embed=error("Эта кнопка не для тебя."), ephemeral=True
            )
            return False
        return True

    @discord.ui.button(
        label="Да, сбросить всё",
        style=discord.ButtonStyle.danger,
        emoji="🗑️",
    )
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if guild is None:
            await interaction.response.edit_message(
                embed=error("Команда только для сервера."),
                view=None,
            )
            return

        await interaction.response.defer()

        dept_ids = {d["id"] for d in config.DEPARTMENTS.values()}
        owner_id = guild.owner_id
        bot_id = interaction.client.user.id

        removed_members = 0
        removed_roles = 0
        skipped_staff = 0
        errors = 0

        for member in guild.members:
            if member.bot:
                continue
            if member.id == owner_id:
                continue
            if member.id == bot_id:
                continue
            if has_staff_role(member):
                skipped_staff += 1
                continue

            to_remove = [r for r in member.roles if r.id in dept_ids]
            if not to_remove:
                continue

            try:
                await member.remove_roles(
                    *to_remove,
                    reason=f"Сброс ивента | инициатор: {interaction.user}",
                )
                removed_members += 1
                removed_roles += len(to_remove)
                log.info(
                    "Сняты роли: %s(%s) → %s",
                    member, member.id, [r.name for r in to_remove],
                )
            except (discord.Forbidden, discord.HTTPException) as e:
                errors += 1
                log.warning(
                    "Не удалось снять роли у %s(%s): %s", member, member.id, e,
                )

        await db.reset_all()

        self.disable_all()
        await interaction.edit_original_response(
            embed=ok(
                f"**Ролей снято:** {removed_roles} "
                f"(у {removed_members} участников)\n"
                f"**Пропущено (staff):** {skipped_staff}\n"
                f"**Ошибок:** {errors}\n\n"
                "**БД очищена:** авторизации + ответы удалены.",
                title="🧹 Сброс выполнен",
            ),
            view=self,
        )
        log.warning(
            "Завершён /reset_event | ролей=%d у=%d, staff пропущено=%d, ошибок=%d | инициатор=%s",
            removed_roles, removed_members, skipped_staff, errors, interaction.user,
        )

    @discord.ui.button(label="Отмена", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.disable_all()
        await interaction.response.edit_message(embed=ok("Сброс отменён."), view=self)

    def disable_all(self):
        for child in self.children:
            child.disabled = True


class Admin(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="urkick",
        description="Кикнуть всех, кроме руководства, ботов и владельца",
    )
    @is_staff()
    async def urkick(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                embed=error("Команда только для сервера."), ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)
        log.warning("Запущен /urkick | инициатор=%s(%s)",
                    interaction.user, interaction.user.id)

        kicked = 0
        errors = 0
        owner_id = guild.owner_id

        for member in list(guild.members):
            if member.bot:
                continue
            if member.id == owner_id:
                continue
            if member.id == self.bot.user.id:
                continue
            if has_staff_role(member):
                continue

            try:
                await member.kick(reason="Завершение новогоднего ивента")
                kicked += 1
                log.info("Кикнут: %s(%s)", member, member.id)
            except (discord.Forbidden, discord.HTTPException) as e:
                errors += 1
                log.warning("Не удалось кикнуть %s(%s): %s", member, member.id, e)

        embed = base_embed(
            title="🧹 Ивент завершён",
            description=f"**Кикнуто:** {kicked}\n**Ошибок:** {errors}",
            color=config.COLOR_OK,
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        log.warning("Завершён /urkick: кикнуто=%d, ошибок=%d", kicked, errors)

    @app_commands.command(
        name="reset_event",
        description="Сбросить ивент: снять роли отделов + очистить БД (с подтверждением)",
    )
    @is_staff()
    async def reset_event(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            embed=base_embed(
                title="⚠️ Сброс данных ивента",
                description=(
                    "Будет сделано:\n"
                    "• сняты роли **всех отделов** у участников "
                    "(кроме руководства и владельца)\n"
                    "• очищена таблица авторизаций (`users`)\n"
                    "• очищена таблица ответов (`answers`)\n\n"
                    "**Роли руководства не снимаются.**\n\n"
                    "Продолжить?"
                ),
                color=config.COLOR_ERR,
            ),
            view=ConfirmResetView(interaction.user.id),
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(Admin(bot))
