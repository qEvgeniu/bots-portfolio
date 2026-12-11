import discord
from datetime import datetime
import config

class Embeds:
    @staticmethod
    def get_verification_embed():
        embed_data = config.Config.VERIFICATION_EMBED
        embed = discord.Embed(
            title=embed_data["title"],
            description=embed_data["description"],
            color=embed_data["color"],
            timestamp=datetime.now()
        )
        embed.set_footer(text=embed_data["footer"])
        return embed
    
    @staticmethod
    def get_verification_success_embed(user, role):
        embed = discord.Embed(
            title="Верификация пройдена!",
            description=f"Пользователь {user.mention} успешно прошел верификацию.\nВыдана роль: {role.mention}",
            color=discord.Color.green(),
            timestamp=datetime.now()
        )
        embed.set_footer(text=f"ID: {user.id}")
        return embed
    
    @staticmethod
    def get_log_embed(user, action, details=None):
        embed = discord.Embed(
            title="Лог верификации",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        embed.add_field(name="Пользователь", value=f"{user.mention}\nID: {user.id}", inline=True)
        embed.add_field(name="Действие", value=action, inline=True)
        if details:
            embed.add_field(name="📋 Детали", value=details, inline=False)
        return embed
    
    @staticmethod
    def get_error_log_embed(user, action, error):
        embed = discord.Embed(
            title="Ошибка верификации",
            color=discord.Color.red(),
            timestamp=datetime.now()
        )
        embed.add_field(name="Пользователь", value=f"{user.mention}\nID: {user.id}", inline=True)
        embed.add_field(name="Действие", value=action, inline=True)
        embed.add_field(name="Ошибка", value=error, inline=False)
        return embed
    
    @staticmethod
    def get_already_verified_embed():
        embed = discord.Embed(
            title="Уже верифицирован",
            description="Вы уже прошли верификацию ранее!",
            color=discord.Color.orange()
        )
        return embed
    
    @staticmethod
    def get_error_embed(error_msg):
        embed = discord.Embed(
            title="Ошибка",
            description=error_msg,
            color=discord.Color.red()
        )
        return embed
    
    @staticmethod
    def get_welcome_embed(guild):
        embed = discord.Embed(
            title="Бот верификации активирован",
            description=f"Бот успешно добавлен на сервер **{guild.name}**\n\n"
                       "**Для настройки используйте команду:**\n"
                       "`!setup @роль #канал-верификации #канал-логов`\n\n"
                       "**Другие команды:**\n"
                       "`!sync` - обновить сообщение верификации\n"
                       "`!logs` - просмотреть логи\n"
                       "`!serverinfo` - информация о настройках\n"
                       "`!gsync` - глобальная синхронизация (владелец)",
            color=discord.Color.blue()
        )
        return embed
    
    @staticmethod
    def get_logs_embed(logs, guild_name):
        embed = discord.Embed(
            title=f"Логи верификации - {guild_name}",
            description=f"Последние {len(logs)} записей",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        for log in logs:
            timestamp = log['timestamp']
            if isinstance(timestamp, str):
                timestamp = timestamp[:16]
            else:
                timestamp = timestamp.strftime("%d.%m.%Y %H:%M")
                
            action_emoji = "✅" if log['action'] == 'verified' else "⚠️" if log['action'] == 'already_verified' else "❌"
            embed.add_field(
                name=f"{action_emoji} {timestamp}",
                value=f"**{log['user_name']}**\nДействие: `{log['action']}`\n{log['details'] or ''}",
                inline=False
            )
        
        return embed
    
    @staticmethod
    def get_server_info_embed(server_info, guild):
        embed = discord.Embed(
            title="Настройки сервера",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        role = guild.get_role(server_info['role_id'])
        channel = guild.get_channel(server_info['channel_id'])
        log_channel = guild.get_channel(server_info['log_channel_id'])
        
        embed.add_field(name="ID сервера", value=guild.id, inline=True)
        embed.add_field(name="Владелец", value=guild.owner.mention, inline=True)
        embed.add_field(name="Участников", value=guild.member_count, inline=True)
        
        embed.add_field(name="Роль верификации", 
                       value=f"{role.mention if role else 'Не найдена!'}\nID: {server_info['role_id']}", 
                       inline=True)
        embed.add_field(name="Канал верификации", 
                       value=f"{channel.mention if channel else 'Не найден!'}\nID: {server_info['channel_id']}", 
                       inline=True)
        embed.add_field(name="Канал логов", 
                       value=f"{log_channel.mention if log_channel else 'Не найден!'}\nID: {server_info['log_channel_id']}", 
                       inline=True)
        
        created_at = server_info['created_at']
        if isinstance(created_at, str):
            created_at = created_at[:16]
        embed.add_field(name="Настроен", value=created_at, inline=True)
        
        return embed
