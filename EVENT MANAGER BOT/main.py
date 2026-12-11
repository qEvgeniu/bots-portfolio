# main.py
from __future__ import annotations

import asyncio
import logging

import discord
from discord.ext import commands

import config
from data.db import init_db
from utils.logger import setup_logging
from views.auth_views import AuthView
from views.link_views import LinkMainView

setup_logging()
log = logging.getLogger("bot")


class Bot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.members = True
        intents.guilds = True
        # intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        await init_db()
        log.info("SQLite инициализирован")


        self.add_view(AuthView())
        self.add_view(LinkMainView())
        log.info("Persistent views подключены")


        extensions = (
            "cogs.auth",
            "cogs.rules",
            "cogs.tasks",
            "cogs.admin",
            "cogs.voice",
            "cogs.links",
            "cogs.logging_cog",
        )
        for ext in extensions:
            await self.load_extension(ext)
            log.info("Модуль загружен: %s", ext)

        log.info("Роли руководства: %s", sorted(config.STAFF_ROLE_IDS))
        log.info("Отделы: %s", ", ".join(d["label"] for d in config.DEPARTMENTS.values()))

        guild = discord.Object(id=config.GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        log.info("Синхронизировано команд: %d", len(synced))
        for cmd in synced:
            log.debug("  /%s", cmd.name)

    async def on_ready(self) -> None:
        log.info("🎄 Бот запущен как %s (id=%s)", self.user, self.user.id)
        log.info("Серверов: %d", len(self.guilds))
        for g in self.guilds:
            log.info("  • %s (id=%s, участников=%s)", g.name, g.id, g.member_count)

    async def on_disconnect(self) -> None:
        log.warning("⚠️ Отключён от Discord Gateway")


async def main() -> None:
    bot = Bot()
    async with bot:
        await bot.start(config.TOKEN)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("👋 Бот остановлен вручную.")