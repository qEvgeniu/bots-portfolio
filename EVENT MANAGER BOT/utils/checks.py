# utils/checks.py
from __future__ import annotations

import logging

import discord
from discord import app_commands

import config
from utils.embeds import error

log = logging.getLogger("bot.checks")


async def _reply(interaction: discord.Interaction, embed: discord.Embed) -> None:
    try:
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)
    except discord.HTTPException:
        pass


def has_staff_role(member: discord.abc.User | discord.Member | None) -> bool:
    """True, если у участника есть хотя бы одна из ролей руководства."""
    if not isinstance(member, discord.Member):
        return False
    return any(r.id in config.STAFF_ROLE_IDS for r in member.roles)


async def _staff_predicate(interaction: discord.Interaction) -> bool:
    user = interaction.user
    guild = interaction.guild

    log.info(
        "Проверка прав | user=%s(id=%s) guild=%s type=%s",
        user, user.id, getattr(guild, "name", None), type(user).__name__,
    )

    if not isinstance(user, discord.Member):
        log.warning(
            "interaction.user НЕ Member (тип %s). Включён ли SERVER MEMBERS INTENT?",
            type(user).__name__,
        )
        await _reply(interaction, error(
            "Команда доступна только на сервере.\n"
            f"Тип пользователя: `{type(user).__name__}` — включи "
            "**SERVER MEMBERS INTENT** в Developer Portal → Bot."
        ))
        return False

    user_role_ids = {r.id for r in user.roles}
    log.info(
        "Роли пользователя=%s | ожидаются STAFF_ROLE_IDS=%s",
        sorted(user_role_ids), sorted(config.STAFF_ROLE_IDS),
    )

    if not (user_role_ids & config.STAFF_ROLE_IDS):
        roles_str = ", ".join(f"`{r.name}` (`{r.id}`)" for r in user.roles) or "нет"
        expected = ", ".join(f"`{rid}`" for rid in sorted(config.STAFF_ROLE_IDS))
        await _reply(interaction, error(
            "**Недостаточно прав.**\n\n"
            f"Твои роли: {roles_str}\n"
            f"Бот ждёт одну из ролей: {expected}\n\n"
            "Если ID совпадает — проверь, что роль **выше** роли бота "
            "и включён **SERVER MEMBERS INTENT**."
        ))
        log.warning("Отказано: у %s нет ни одной из %s", user.id, config.STAFF_ROLE_IDS)
        return False

    return True


def is_staff():
    return app_commands.check(_staff_predicate)