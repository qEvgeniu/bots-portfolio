# cogs/logging_cog.py
from __future__ import annotations

import logging

import discord
from discord.ext import commands

import config
from utils.embeds import base_embed

log = logging.getLogger("bot.events")


class LoggingCog(commands.Cog):
    """Логирует всё важное в консоль и в LOG_CHANNEL_ID."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _send_log(
        self,
        title: str,
        description: str,
        color: int = config.COLOR_INFO,
    ) -> None:
        guild = self.bot.get_guild(config.GUILD_ID)
        if guild is None:
            return
        channel = guild.get_channel(config.LOG_CHANNEL_ID)
        if not isinstance(channel, discord.TextChannel):
            return
        try:
            await channel.send(embed=base_embed(title=title, description=description, color=color))
        except discord.HTTPException as e:
            log.error("Не удалось отправить лог в канал: %s", e)

    # ---------- Slash-команды ----------
    @commands.Cog.listener()
    async def on_app_command_completion(
        self,
        interaction: discord.Interaction,
        command: discord.app_commands.Command,
    ) -> None:
        user = interaction.user
        ch = interaction.channel.mention if interaction.channel else "—"
        log.info("Команда /%s | %s(%s) | канал=%s",
                 command.qualified_name, user, user.id, ch)
        await self._send_log(
            "✅ Команда выполнена",
            f"**Команда:** `/{command.qualified_name}`\n"
            f"**Пользователь:** {user.mention} (`{user.id}`)\n"
            f"**Канал:** {ch}",
            color=config.COLOR_OK,
        )

    @commands.Cog.listener()
    async def on_app_command_error(
        self,
        interaction: discord.Interaction,
        error: Exception,
    ) -> None:
        log.exception("Ошибка команды: %s", error)
        cmd = interaction.command.qualified_name if interaction.command else "?"
        await self._send_log(
            "❌ Ошибка команды",
            f"**Команда:** `/{cmd}`\n"
            f"**Пользователь:** {interaction.user.mention}\n"
            f"**Ошибка:** `{type(error).__name__}: {error}`",
            color=config.COLOR_ERR,
        )

    # ---------- Роли ----------
    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        added = [r for r in after.roles if r not in before.roles]
        removed = [r for r in before.roles if r not in after.roles]
        if not added and not removed:
            return

        our_ids = set(config.STAFF_ROLE_IDS) | {d["id"] for d in config.DEPARTMENTS.values()}
        added_our = [r for r in added if r.id in our_ids]
        removed_our = [r for r in removed if r.id in our_ids]
        if not added_our and not removed_our:
            return

        lines = [f"**Участник:** {after.mention} (`{after.id}`)"]
        if added_our:
            lines.append("**Выданы:** " + ", ".join(r.mention for r in added_our))
        if removed_our:
            lines.append("**Сняты:** " + ", ".join(r.mention for r in removed_our))

        log.info("Изменение ролей: %s | +%s -%s",
                 after,
                 [r.name for r in added_our],
                 [r.name for r in removed_our])
        await self._send_log("🎭 Изменение ролей", "\n".join(lines))

    # ---------- Участники ----------
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        log.info("Участник зашёл: %s(%s)", member, member.id)
        await self._send_log(
            "📥 Участник зашёл",
            f"**Участник:** {member.mention} (`{member.id}`)",
        )

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        log.info("Участник вышел/кикнут: %s(%s)", member, member.id)
        await self._send_log(
            "📤 Участник вышел / кикнут",
            f"**Участник:** {member} (`{member.id}`)",
        )

#    # ---------- Кнопки ----------
#    @commands.Cog.listener()
#    async def on_interaction(self, interaction: discord.Interaction) -> None:
#        if interaction.type is discord.InteractionType.component:
#            cid = interaction.data.get("custom_id") if interaction.data else "?"
#            log.info("Кнопка: custom_id=%s | %s(%s)",
#                     cid, interaction.user, interaction.user.id)
#            if cid and (cid.startswith("auth:") or cid.startswith("publish:")):
#                await self._send_log(
#                    "🖱️ Нажатие кнопки",
#                    f"**custom_id:** `{cid}`\n"
#                    f"**Пользователь:** {interaction.user.mention} (`{interaction.user.id}`)",
#                )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(LoggingCog(bot))