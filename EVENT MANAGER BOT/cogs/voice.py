# cogs/voice.py
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.checks import is_staff, has_staff_role
from utils.embeds import ok, error

log = logging.getLogger("bot.voice")


# Войсы, в которых сейчас активна блокировка
LOCKED_VOICE_CHANNELS: set[int] = set()
# Кого именно замьютил бот — чтобы потом корректно снять
MUTED_BY_BOT: set[int] = set()


class Voice(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ---------- /voicelock ----------
    @app_commands.command(
        name="voicelock",
        description="Заблокировать микрофон всем в войсе, кроме руководства",
    )
    @app_commands.describe(
        channel="Голосовой канал (по умолчанию — тот, где сидишь ты)"
    )
    @is_staff()
    async def voicelock(
        self,
        interaction: discord.Interaction,
        channel: discord.VoiceChannel | None = None,
    ):
        if interaction.guild is None:
            await interaction.response.send_message(
                embed=error("Команда только для сервера."), ephemeral=True
            )
            return

        target = channel
        if target is None:
            member = interaction.user
            if isinstance(member, discord.Member) and member.voice and member.voice.channel:
                target = member.voice.channel

        if target is None:
            await interaction.response.send_message(
                embed=error(
                    "Ты не в войсе. Зайди в канал или укажи его в параметре `channel`."
                ),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        LOCKED_VOICE_CHANNELS.add(target.id)

        muted = 0
        skipped_staff = 0
        errors = 0

        for member in target.members:
            if member.bot:
                continue
            if has_staff_role(member):
                skipped_staff += 1
                continue
            if member.voice and member.voice.mute:
                MUTED_BY_BOT.add(member.id)
                continue
            try:
                await member.edit(
                    mute=True,
                    reason=f"Ивент: блокировка войса {target.name}",
                )
                MUTED_BY_BOT.add(member.id)
                muted += 1
                log.info("Замьючен: %s(%s) в #%s", member, member.id, target.name)
            except (discord.Forbidden, discord.HTTPException) as e:
                errors += 1
                log.warning("Не удалось замьютить %s(%s): %s", member, member.id, e)

        await interaction.followup.send(
            embed=ok(
                f"🔒 Войс **{target.mention}** заблокирован.\n\n"
                f"**Замьючено:** {muted}\n"
                f"**Пропущено (руководство):** {skipped_staff}\n"
                f"**Ошибок:** {errors}\n\n"
                "Новые участники будут автоматически мьютиться при входе.",
                title="🎙️ Войс заблокирован",
            ),
            ephemeral=True,
        )
        log.warning(
            "Voiсelock | канал=%s(%s) | замьючено=%d, staff=%d, ошибок=%d | инициатор=%s",
            target.name, target.id, muted, skipped_staff, errors, interaction.user,
        )

    # ---------- /voiceunlock ----------
    @app_commands.command(
        name="voiceunlock",
        description="Разблокировать войс и снять мут с тех, кого мьютил бот",
    )
    @app_commands.describe(
        channel="Голосовой канал (по умолчанию — тот, где сидишь ты)"
    )
    @is_staff()
    async def voiceunlock(
        self,
        interaction: discord.Interaction,
        channel: discord.VoiceChannel | None = None,
    ):
        if interaction.guild is None:
            await interaction.response.send_message(
                embed=error("Команда только для сервера."), ephemeral=True
            )
            return

        target = channel
        if target is None:
            member = interaction.user
            if isinstance(member, discord.Member) and member.voice and member.voice.channel:
                target = member.voice.channel

        # без параметра и не в войсе — снимаем все блокировки
        if target is None:
            if not LOCKED_VOICE_CHANNELS:
                await interaction.response.send_message(
                    embed=error("Нет заблокированных войсов."), ephemeral=True
                )
                return
            unlocked = list(LOCKED_VOICE_CHANNELS)
            LOCKED_VOICE_CHANNELS.clear()
            await interaction.response.send_message(
                embed=ok(
                    f"Разблокировано каналов: **{len(unlocked)}**.\n"
                    "Мьюты с участников **не сняты** (используй команду внутри канала)."
                ),
                ephemeral=True,
            )
            return

        if target.id not in LOCKED_VOICE_CHANNELS:
            await interaction.response.send_message(
                embed=error(f"Канал **{target.mention}** не был заблокирован."),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        LOCKED_VOICE_CHANNELS.discard(target.id)

        unmuted = 0
        errors = 0
        for member in target.members:
            if member.id not in MUTED_BY_BOT:
                continue
            try:
                await member.edit(
                    mute=False,
                    reason="Ивент: разблокировка войса",
                )
                MUTED_BY_BOT.discard(member.id)
                unmuted += 1
            except (discord.Forbidden, discord.HTTPException) as e:
                errors += 1
                log.warning("Не удалось размьютить %s(%s): %s", member, member.id, e)

        await interaction.followup.send(
            embed=ok(
                f"🔓 Войс **{target.mention}** разблокирован.\n\n"
                f"**Размьючено:** {unmuted}\n"
                f"**Ошибок:** {errors}",
                title="🎙️ Войс разблокирован",
            ),
            ephemeral=True,
        )
        log.warning(
            "Voiceunlock | канал=%s(%s) | размьючено=%d, ошибок=%d | инициатор=%s",
            target.name, target.id, unmuted, errors, interaction.user,
        )

    # ---------- Автомьют при входе ----------
    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ):
        if member.bot:
            return

        # зашёл в залоченный канал
        if (
            after.channel is not None
            and after.channel.id in LOCKED_VOICE_CHANNELS
            and not has_staff_role(member)
        ):
            if member.voice and not member.voice.mute:
                try:
                    await member.edit(
                        mute=True,
                        reason="Ивент: авто-мьют при входе в залоченный войс",
                    )
                    MUTED_BY_BOT.add(member.id)
                    log.info(
                        "Авто-мьют: %s(%s) → #%s",
                        member, member.id, after.channel.name,
                    )
                except (discord.Forbidden, discord.HTTPException) as e:
                    log.warning(
                        "Авто-мьют не удался для %s(%s): %s",
                        member, member.id, e,
                    )
            else:
                MUTED_BY_BOT.add(member.id)
            return

        # вышел из залоченного канала → снимаем мут, если его ставили мы
        if (
            before.channel is not None
            and before.channel.id in LOCKED_VOICE_CHANNELS
            and (after.channel is None or after.channel.id != before.channel.id)
            and member.id in MUTED_BY_BOT
        ):
            try:
                await member.edit(
                    mute=False,
                    reason="Ивент: покинул залоченный войс",
                )
                MUTED_BY_BOT.discard(member.id)
                log.info("Авто-размьют: %s(%s)", member, member.id)
            except (discord.Forbidden, discord.HTTPException) as e:
                log.warning(
                    "Авто-размьют не удался для %s(%s): %s",
                    member, member.id, e,
                )


async def setup(bot: commands.Bot):
    await bot.add_cog(Voice(bot))