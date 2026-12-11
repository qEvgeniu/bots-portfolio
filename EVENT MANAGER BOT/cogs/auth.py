# cogs/auth.py
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.checks import is_staff
from utils.embeds import base_embed, ok, error
from views.auth_views import AuthView

log = logging.getLogger("bot.auth")


class Auth(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="setup_auth", description="Cообщение авторизации")
    @is_staff()
    async def setup_auth(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(config.AUTH_CHANNEL_ID) if interaction.guild else None
        if channel is None:
            await interaction.response.send_message(
                embed=error("Канал авторизации не найден."), ephemeral=True
            )
            return

        embed = base_embed(
            title="🎄 Добро пожаловать на «Новогодний переполох»!",
            description=(
                "Нажми кнопку ниже, чтобы **авторизоваться** и получить роль отдела.\n\n"
                "Доступные отделы:\n"
                + "\n".join(f"{d['emoji']} {d['label']}" for d in config.DEPARTMENTS.values())
            ),
        )
        await channel.send(embed=embed, view=AuthView())
        await interaction.response.send_message(
            embed=ok("Сообщение авторизации опубликовано."), ephemeral=True
        )
        log.info("Сообщение авторизации опубликовано в #%s", channel.name)


async def setup(bot: commands.Bot):
    await bot.add_cog(Auth(bot))