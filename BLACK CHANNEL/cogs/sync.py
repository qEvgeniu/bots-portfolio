import discord
from discord.ext import commands
from discord import Embed, ui, ButtonStyle, TextChannel
from typing import Optional
from database.db_handler import DatabaseHandler
from texts import CHANNEL_EMBEDS

class Sync(commands.Cog):
    """Ког для синхронизации эмбедов"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = DatabaseHandler()

    @commands.command(name='sync')
    @commands.has_permissions(administrator=True)
    async def sync_command(self, ctx, channel_type: str, channel: Optional[TextChannel] = None):
        """Синхронизация эмбеда в текущем или указанном канале"""
        
        target_channel = channel or ctx.channel
        
        if channel_type not in CHANNEL_EMBEDS:
            available_types = ', '.join(CHANNEL_EMBEDS.keys())
            await ctx.send(f"❌ Неверный тип канала. Доступные типы: {available_types}")
            return

        await self.db.set_channel_config(channel_type, target_channel.id, ctx.guild.id)

        embed_config = CHANNEL_EMBEDS[channel_type]
        embed = Embed(
            title=embed_config["title"],
            description=embed_config["description"],
            color=embed_config["color"]
        )

        view = ui.View(timeout=None)
        for button_config in embed_config["buttons"]:
            button_style = getattr(ButtonStyle, button_config["style"])
            button = ui.Button(
                label=button_config["label"],
                style=button_style,
                custom_id=button_config["custom_id"]
            )
            view.add_item(button)

        try:
            await target_channel.purge(limit=100)
        except Exception:
            pass

        await target_channel.send(embed=embed, view=view)
        await ctx.send(f"✅ Эмбед для {channel_type} установлен в канале {target_channel.mention}")

    @commands.command(name='gsync')
    @commands.has_permissions(administrator=True)
    async def global_sync(self, ctx):
        """Глобальная синхронизация всех каналов"""
        
        configs = await self.db.get_all_channel_configs(ctx.guild.id)
        success_count = 0
        
        for channel_type, channel_id in configs:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                continue
                
            embed_config = CHANNEL_EMBEDS.get(channel_type)
            if not embed_config:
                continue

            embed = Embed(
                title=embed_config["title"],
                description=embed_config["description"],
                color=embed_config["color"]
            )

            view = ui.View(timeout=None)
            for button_config in embed_config["buttons"]:
                button_style = getattr(ButtonStyle, button_config["style"])
                button = ui.Button(
                    label=button_config["label"],
                    style=button_style,
                    custom_id=button_config["custom_id"]
                )
                view.add_item(button)

            try:
                await channel.purge(limit=100)
                await channel.send(embed=embed, view=view)
                success_count += 1
            except Exception:
                continue
        
        await ctx.send(f"✅ Синхронизировано {success_count}/{len(configs)} каналов")

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        """Обработчик ошибок команд"""
        if isinstance(error, commands.CommandNotFound):
            await ctx.send("❌ Команда не найдена. Доступные команды: `!sync <тип>`")
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ У вас недостаточно прав для использования этой команды")
        elif isinstance(error, commands.BadArgument):
            await ctx.send("❌ Неверный аргумент. Использование: `!sync <тип> [канал]`")

async def setup(bot):
    """Настройка кога"""
    await bot.add_cog(Sync(bot))
