import discord
from database import Database
from utils import *

class ActivityTracker:
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db

    async def track_message(self, message):
        """Отслеживание сообщений пользователя"""
        if message.author.bot:
            return
            
        if not message.guild:
            return
            
        self.db.log_activity(
            user_id=message.author.id,
            guild_id=message.guild.id,
            activity_type='message',
            channel_id=message.channel.id
        )

    async def track_voice_join(self, member, channel):
        """Отслеживание входа в голосовой канал"""
        if member.bot:
            return
            
        self.db.log_activity(
            user_id=member.id,
            guild_id=member.guild.id,
            activity_type='voice_join',
            channel_id=channel.id
        )

    async def track_voice_leave(self, member, channel):
        """Отслеживание выхода из голосового канала"""
        if member.bot:
            return
            
        self.db.log_activity(
            user_id=member.id,
            guild_id=member.guild.id,
            activity_type='voice_leave', 
            channel_id=channel.id
        )
