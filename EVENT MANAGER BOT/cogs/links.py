# cogs/links.py
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

import config
from content import links as links_content
from utils.checks import is_staff
from utils.embeds import base_embed, ok, error
from views.link_views import LinkMainView

log = logging.getLogger("bot.links")


class Links(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="setup_links",
        description="Опубликовать сообщение со списком серверов проекта"
    )
    @is_staff()
    async def setup_links(self, interaction: discord.Interaction):
        # Меняем на ID канала, куда хочешь отправлять сообщение. 
        # Если хочешь, чтобы бот отправлял туда, где ввели команду — используй interaction.channel
        channel = interaction.channel
        
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message(
                embed=error("Команда доступна только в текстовом канале."), ephemeral=True
            )
            return

        embed = base_embed(
            title=links_content.LINKS_TITLE,
            description=links_content.LINKS_DESCRIPTION,
        )
        # Добавляем картинку справа (если нужно как на скрине)
        # embed.set_thumbnail(url="ССЫЛКА_НА_ТВОЮ_КАРТИНКУ")

        await channel.send(embed=embed, view=LinkMainView())
        
        await interaction.response.send_message(
            embed=ok("Сообщение со списком серверов опубликовано."), ephemeral=True
        )
        log.info("Сообщение со списком серверов опубликовано в #%s", channel.name)


async def setup(bot: commands.Bot):
    await bot.add_cog(Links(bot))