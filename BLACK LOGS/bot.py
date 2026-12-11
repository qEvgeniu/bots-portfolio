import discord
from discord.ext import commands
from database import Database
from embeds import LogEmbeds
import logging
import asyncio

class LogBot(commands.Bot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.db = Database()
        self.setup_logging()
        self.edit_cache = {}
    
    def setup_logging(self):
        logging.basicConfig(level=logging.INFO)
    
    async def on_ready(self):
        print(f'Бот {self.user} запущен!')
        print(f'ID бота: {self.user.id}')
        print(f'Количество серверов: {len(self.guilds)}')
        
        await self.change_presence(activity=discord.Activity(
            type=discord.ActivityType.watching, 
            name="логи сервера"
        ))
    
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return
        
        log_channel_id = self.db.get_log_channel(message.guild.id, 'message')
        if not log_channel_id:
            return
        
        log_channel = self.get_channel(log_channel_id)
        if not log_channel:
            return
        
        try:
            embed = LogEmbeds.message_create_embed(message)
            await log_channel.send(embed=embed)
        except Exception as e:
            logging.error(f"Ошибка при логировании нового сообщения: {e}")
    
    async def on_message_delete(self, message):
        if message.author.bot or not message.guild:
            return
        
        log_channel_id = self.db.get_log_channel(message.guild.id, 'message')
        if not log_channel_id:
            return
        
        log_channel = self.get_channel(log_channel_id)
        if not log_channel:
            return
        
        try:
            embed = LogEmbeds.message_delete_embed(message)
            await log_channel.send(embed=embed)
        except Exception as e:
            logging.error(f"Ошибка при логировании удаления сообщения: {e}")
    
    async def on_message_edit(self, before, after):
        if before.author.bot or not before.guild:
            return
        
        if before.content == after.content and before.attachments == after.attachments:
            return
        
        cache_key = f"{before.guild.id}_{before.id}"
        current_time = asyncio.get_event_loop().time()
        
        if cache_key in self.edit_cache:
            last_time = self.edit_cache[cache_key]
            if current_time - last_time < 2:
                return
        
        self.edit_cache[cache_key] = current_time
        

        if len(self.edit_cache) > 1000:
            self.edit_cache = dict(list(self.edit_cache.items())[-500:])
        

        log_channel_id = self.db.get_log_channel(before.guild.id, 'message')
        if not log_channel_id:
            return
        
        log_channel = self.get_channel(log_channel_id)
        if not log_channel:
            return
        
        try:
            embed = LogEmbeds.message_edit_embed(before, after)
            await log_channel.send(embed=embed)
        except Exception as e:
            logging.error(f"Ошибка при логировании редактирования сообщения: {e}")
    
    async def on_voice_state_update(self, member, before, after):
      if member.bot:
            return
        
        log_channel_id = self.db.get_log_channel(member.guild.id, 'voice')
        if not log_channel_id:
            return
        
        log_channel = self.get_channel(log_channel_id)
        if not log_channel:
            return
        
        try:
            if not before.channel and after.channel:
                embed = LogEmbeds.voice_join_embed(member, after.channel)
                await log_channel.send(embed=embed)
            
            elif before.channel and not after.channel:
                embed = LogEmbeds.voice_leave_embed(member, before.channel)
                await log_channel.send(embed=embed)
            
            elif before.channel and after.channel and before.channel != after.channel:
                embed = LogEmbeds.voice_move_embed(member, before.channel, after.channel)
                await log_channel.send(embed=embed)
            
            elif before.channel and after.channel and before.channel == after.channel:
                state_changed = (
                    before.self_mute != after.self_mute or
                    before.self_deaf != after.self_deaf or
                    before.self_stream != after.self_stream or
                    before.self_video != after.self_video
                )
                
                if state_changed:
                    embed = LogEmbeds.voice_update_embed(member, before, after)
                    await log_channel.send(embed=embed)
                
        except Exception as e:
            logging.error(f"Ошибка при логировании голосовой активности: {e}")
    
    async def on_bulk_message_delete(self, messages):
        """Обработка массового удаления сообщений"""
        if not messages or not messages[0].guild:
            return
        
        guild_id = messages[0].guild.id
        
        log_channel_id = self.db.get_log_channel(guild_id, 'message')
        if not log_channel_id:
            return
        
        log_channel = self.get_channel(log_channel_id)
        if not log_channel:
            return
        
        try:
            embed = discord.Embed(
                title="💥 Массовое удаление сообщений",
                color=discord.Color.dark_red(),
                timestamp=discord.utils.utcnow()
            )
            
            user_messages = [msg for msg in messages if not msg.author.bot]
            
            embed.add_field(
                name="Количество сообщений", 
                value=f"Удалено {len(user_messages)} сообщений", 
                inline=True
            )
            
            if user_messages:
                recent_messages = user_messages[:5]
                messages_text = ""
                
                for msg in recent_messages:
                    author_name = msg.author.display_name
                    content_preview = msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                    messages_text += f"**{author_name}:** {content_preview or '[вложения]'}\n"
                
                if messages_text:
                    embed.add_field(
                        name="Последние сообщения", 
                        value=messages_text, 
                        inline=False
                    )
            
            embed.add_field(name="Канал", value=messages[0].channel.mention, inline=True)
            
            await log_channel.send(embed=embed)
            
        except Exception as e:
            logging.error(f"Ошибка при логировании массового удаления сообщений: {e}")
    
    async def setup_hook(self):
        pass
