import discord
from discord.ext import commands
from discord import Embed
import datetime
from database.db_handler import DatabaseHandler
from config import config

class Logging(commands.Cog):
    """Ког для логирования действий в разные каналы"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = DatabaseHandler()

    async def get_log_channel(self, guild_id: int, log_type: str):
        """Получение канала для логов по типу"""
        channel_id = await self.db.get_log_channel(log_type, guild_id)
        if channel_id:
            return self.bot.get_channel(channel_id)
        return None

    async def send_log(self, guild_id: int, log_type: str, title: str, description: str, color: int, user: discord.User = None):
        """Отправка лога в соответствующий канал"""
        try:
            channel = await self.get_log_channel(guild_id, log_type)
            if not channel:
                return False

            embed = Embed(
                title=title,
                description=description,
                color=color,
                timestamp=datetime.datetime.now()
            )
            
            if user:
                embed.add_field(name="Пользователь", value=f"{user.mention} ({user.id})", inline=True)
            
            embed.set_footer(text=f"Лог системы • {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}")
            
            await channel.send(embed=embed)
            return True
        except Exception as e:
            print(f"Ошибка отправки лога: {e}")
            return False

    async def log_report_created(self, user: discord.User, report_id: int, report_type: str, server: str):
        """Логирование создания репорта"""
        description = (
            f"**Создан новый репорт**\n"
            f"**ID репорта:** #{report_id}\n"
            f"**Тип проблемы:** {report_type}\n"
            f"**Сервер:** {server}"
        )
        
        await self.send_log(
            user.guild.id, 
            'reports_logs',
            "📋 Новый репорт",
            description,
            0xFFA500,
            user
        )
        
        await self.db.log_action("report_created", user.id, f"Report #{report_id}, Type: {report_type}")

    async def log_report_status(self, moderator: discord.User, report_id: int, old_status: str, new_status: str, server: str):
        """Логирование изменения статуса репорта"""
        status_colors = {
            "waiting": 0xFFFF00,
            "in_progress": 0x0099FF,
            "transferred": 0xFFA500,
            "closed": 0x00FF00
        }
        
        description = (
            f"**Изменен статус репорта**\n"
            f"**ID репорта:** #{report_id}\n"
            f"**Сервер:** {server}\n"
            f"**Старый статус:** {old_status}\n"
            f"**Новый статус:** {new_status}\n"
            f"**Модератор:** {moderator.mention}"
        )
        
        await self.send_log(
            moderator.guild.id,
            'reports_logs',
            "🔄 Изменение статуса репорта",
            description,
            status_colors.get(new_status, 0xFFFFFF),
            moderator
        )
        
        await self.db.log_action("report_status_changed", moderator.id, f"Report #{report_id}: {old_status} -> {new_status}")

    async def log_report_transferred(self, moderator: discord.User, report_id: int, department: str, server: str):
        """Логирование передачи репорта в отдел"""
        description = (
            f"**Репорт передан в отдел**\n"
            f"**ID репорта:** #{report_id}\n"
            f"**Сервер:** {server}\n"
            f"**Отдел:** {department}\n"
            f"**Модератор:** {moderator.mention}"
        )
        
        await self.send_log(
            moderator.guild.id,
            'reports_logs',
            "🔄 Передача репорта",
            description,
            0xFFA500,
            moderator
        )

    async def log_interview_created(self, user: discord.User, interview_name: str):
        """Логирование создания обзвона"""
        description = (
            f"**Создан новый обзвон**\n"
            f"**Название:** {interview_name}\n"
            f"**Создатель:** {user.mention}"
        )
        
        await self.send_log(
            user.guild.id,
            'interviews_logs',
            "🎯 Создан обзвон",
            description,
            0x9370DB,
            user
        )
        
        await self.db.log_action("interview_created", user.id, f"Interview: {interview_name}")

    async def log_interview_ended(self, user: discord.User, interview_name: str, deleted_channels: int, deleted_roles: int):
        """Логирование завершения обзвона"""
        description = (
            f"**Обзвон завершен**\n"
            f"**Название:** {interview_name}\n"
            f"**Удалено каналов:** {deleted_channels}\n"
            f"**Удалено ролей:** {deleted_roles}\n"
            f"**Завершил:** {user.mention}"
        )
        
        await self.send_log(
            user.guild.id,
            'interviews_logs',
            "🎯 Завершен обзвон",
            description,
            0x9370DB,
            user
        )
        
        await self.db.log_action("interview_ended", user.id, f"Interview: {interview_name}")

    async def log_interview_moderator_added(self, user: discord.User, interview_name: str, target_user: discord.User):
        """Логирование добавления модератора в обзвон"""
        description = (
            f"**Добавлен модератор в обзвон**\n"
            f"**Название:** {interview_name}\n"
            f"**Модератор:** {target_user.mention}\n"
            f"**Добавил:** {user.mention}"
        )
        
        await self.send_log(
            user.guild.id,
            'interviews_logs',
            "🎯 Добавлен модератор",
            description,
            0x9370DB,
            user
        )

    async def log_private_room_created(self, user: discord.User, room_id: int):
        """Логирование создания приватной комнаты"""
        description = (
            f"**Создана приватная комната**\n"
            f"**ID комнаты:** {room_id}\n"
            f"**Владелец:** {user.mention}"
        )
        
        await self.send_log(
            user.guild.id,
            'private_rooms_logs',
            "🔒 Создана приватная комната",
            description,
            0x20B2AA,
            user
        )
        
        await self.db.log_action("private_room_created", user.id, f"Room ID: {room_id}")

    async def log_private_room_renamed(self, user: discord.User, room_id: int, old_name: str, new_name: str):
        """Логирование переименования приватной комнаты"""
        description = (
            f"**Переименована приватная комната**\n"
            f"**ID комнаты:** {room_id}\n"
            f"**Старое название:** {old_name}\n"
            f"**Новое название:** {new_name}\n"
            f"**Владелец:** {user.mention}"
        )
        
        await self.send_log(
            user.guild.id,
            'private_rooms_logs',
            "🔒 Переименована комната",
            description,
            0x20B2AA,
            user
        )

    async def log_private_room_closed(self, user: discord.User, room_id: int, reason: str = "вручную"):
        """Логирование закрытия приватной комнаты"""
        description = (
            f"**Закрыта приватная комната**\n"
            f"**ID комнаты:** {room_id}\n"
            f"**Владелец:** {user.mention}\n"
            f"**Причина:** {reason}"
        )
        
        await self.send_log(
            user.guild.id,
            'private_rooms_logs',
            "🔒 Закрыта комната",
            description,
            0xFF0000,
            user
        )
        
        await self.db.log_action("private_room_closed", user.id, f"Room ID: {room_id}, Reason: {reason}")

    async def log_private_room_access_updated(self, user: discord.User, room_id: int):
        """Логирование изменения доступа к приватной комнате"""
        description = (
            f"**Изменены настройки доступа**\n"
            f"**ID комнаты:** {room_id}\n"
            f"**Владелец:** {user.mention}"
        )
        
        await self.send_log(
            user.guild.id,
            'private_rooms_logs',
            "🔒 Обновлен доступ",
            description,
            0x20B2AA,
            user
        )

    async def log_system_event(self, guild_id: int, title: str, description: str, color: int = 0x0099FF):
        """Логирование системных событий"""
        await self.send_log(
            guild_id,
            'system_logs',
            title,
            description,
            color
        )

    async def log_error(self, guild_id: int, error_message: str, command: str = None):
        """Логирование ошибок"""
        description = f"**Ошибка:** {error_message}"
        if command:
            description += f"\n**Команда:** {command}"
        
        await self.send_log(
            guild_id,
            'system_logs',
            "❌ Ошибка системы",
            description,
            0xFF0000
        )

    @commands.Cog.listener()
    async def on_ready(self):
        """Уведомление о загрузке кога"""
        print("📊 Logging cog loaded")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setup_logs(self, ctx, log_type: str, channel: discord.TextChannel = None):
        """Настройка каналов для логов"""
        if log_type not in config.LOG_CHANNELS.values():
            available_types = ', '.join(config.LOG_CHANNELS.values())
            await ctx.send(f"❌ Неверный тип логов. Доступные: {available_types}")
            return
        
        target_channel = channel or ctx.channel
        await self.db.set_log_channel(log_type, target_channel.id, ctx.guild.id)
        
        log_names = {
            'reports_logs': '📋 Логи репортов',
            'interviews_logs': '🎯 Логи обзвонов', 
            'private_rooms_logs': '🔒 Логи приватных комнат',
            'moderation_logs': '⚡ Логи модерации',
            'system_logs': '🖥️ Системные логи'
        }
        
        await ctx.send(f"✅ {log_names.get(log_type, log_type)} настроен в {target_channel.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def show_log_config(self, ctx):
        """Показать текущую конфигурацию логов"""
        log_types = config.LOG_CHANNELS.values()
        embed = Embed(title="⚙️ Конфигурация логов", color=0x0099FF)
        
        for log_type in log_types:
            channel_id = await self.db.get_log_channel(log_type, ctx.guild.id)
            if channel_id:
                channel = ctx.guild.get_channel(channel_id)
                if channel:
                    embed.add_field(
                        name=log_type,
                        value=f"✅ {channel.mention}",
                        inline=False
                    )
                else:
                    embed.add_field(
                        name=log_type,
                        value=f"❌ Канал не найден",
                        inline=False
                    )
            else:
                embed.add_field(
                    name=log_type,
                    value="❌ Не настроен",
                    inline=False
                )
        
        await ctx.send(embed=embed)

async def setup(bot: commands.Bot):
    """Настройка кога"""
    await bot.add_cog(Logging(bot))
