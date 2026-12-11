# cogs/rules.py
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

import config
from content import rules as rules_content
from utils.checks import is_staff
from utils.embeds import base_embed, ok, error

log = logging.getLogger("bot.rules")


class Rules(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="rules", description="Опубликовать правила ивента")
    @is_staff()
    async def rules(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(config.RULES_CHANNEL_ID) if interaction.guild else None
        if channel is None:
            await interaction.response.send_message(
                embed=error("Канал правил не найден."), ephemeral=True
            )
            return

        embed = base_embed(
            title=rules_content.RULES_TITLE,
            description=rules_content.RULES_TEXT,
        )
        await channel.send(embed=embed)
        await interaction.response.send_message(
            embed=ok("Правила опубликованы."), ephemeral=True
        )
        log.info("Правила опубликованы в #%s", channel.name)


async def setup(bot: commands.Bot):
    await bot.add_cog(Rules(bot))