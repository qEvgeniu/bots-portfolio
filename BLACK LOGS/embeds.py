import discord
from datetime import datetime

class LogEmbeds:
    @staticmethod
    def message_create_embed(message):
        embed = discord.Embed(
            title="📝 Новое сообщение",
            color=discord.Color.green(),
            timestamp=datetime.utcnow()
        )
        
        if message.content:
            embed.add_field(
                name="Содержимое", 
                value=message.content[:1024] or "*Пустое сообщение*", 
                inline=False
            )
        else:
            embed.add_field(
                name="Тип сообщения", 
                value="Сообщение с вложениями/эмбедами", 
                inline=False
            )
        
        embed.add_field(name="Автор", value=f"{message.author.mention} ({message.author.id})", inline=True)
        embed.add_field(name="Канал", value=message.channel.mention, inline=True)
        embed.add_field(name="ID сообщения", value=message.id, inline=True)
        
        if message.attachments:
            attachments = "\n".join([f"[{att.filename}]({att.url})" for att in message.attachments[:5]])
            embed.add_field(name="Вложения", value=attachments[:1024], inline=False)
        
        if message.stickers:
            stickers = "\n".join([f"{sticker.name}" for sticker in message.stickers[:3]])
            embed.add_field(name="Стикеры", value=stickers[:1024], inline=False)
        
        embed.add_field(name="Ссылка", value=f"[Перейти к сообщению]({message.jump_url})", inline=False)
        
        return embed
    
    @staticmethod
    def message_delete_embed(message):
        embed = discord.Embed(
            title="🗑️ Сообщение удалено",
            color=discord.Color.red(),
            timestamp=datetime.utcnow()
        )
        
        if message.content:
            embed.add_field(
                name="Содержимое", 
                value=message.content[:1024] or "*Пустое сообщение*", 
                inline=False
            )
        else:
            embed.add_field(
                name="Тип сообщения", 
                value="Сообщение с вложениями/эмбедами", 
                inline=False
            )
        
        embed.add_field(name="Автор", value=f"{message.author.mention} ({message.author.id})", inline=True)
        embed.add_field(name="Канал", value=message.channel.mention, inline=True)
        embed.add_field(name="ID сообщения", value=message.id, inline=True)
        
        if message.attachments:
            attachments = "\n".join([f"{att.filename} (удалено)" for att in message.attachments[:5]])
            embed.add_field(name="Вложения", value=attachments[:1024], inline=False)
        
        if message.stickers:
            stickers = "\n".join([f"{sticker.name} (удалено)" for sticker in message.stickers[:3]])
            embed.add_field(name="Стикеры", value=stickers[:1024], inline=False)
        
        return embed
    
    @staticmethod
    def message_edit_embed(before, after):
        embed = discord.Embed(
            title="✏️ Сообщение отредактировано",
            color=discord.Color.orange(),
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="Автор", value=f"{before.author.mention} ({before.author.id})", inline=True)
        embed.add_field(name="Канал", value=before.channel.mention, inline=True)
        embed.add_field(name="ID сообщения", value=before.id, inline=True)
        
        if not before.content and after.content:
            embed.add_field(
                name="Добавлен текст", 
                value=after.content[:1010] + "..." if len(after.content) > 1010 else after.content or "*Пустое сообщение*", 
                inline=False
            )
        elif before.content and not after.content:
            embed.add_field(
                name="Удален текст", 
                value=before.content[:1010] + "..." if len(before.content) > 1010 else before.content or "*Пустое сообщение*", 
                inline=False
            )
        elif before.content and after.content:
            if before.content != after.content:
                embed.add_field(
                    name="Было", 
                    value=before.content[:500] + "..." if len(before.content) > 500 else before.content or "*Пустое сообщение*", 
                    inline=False
                )
                embed.add_field(
                    name="Стало", 
                    value=after.content[:500] + "..." if len(after.content) > 500 else after.content or "*Пустое сообщение*", 
                    inline=False
                )
        
        if before.attachments != after.attachments:
            if len(before.attachments) > len(after.attachments):
                removed_attachments = [att for att in before.attachments if att not in after.attachments]
                if removed_attachments:
                    attachments_list = "\n".join([f"{att.filename}" for att in removed_attachments[:3]])
                    embed.add_field(name="Удаленные вложения", value=attachments_list, inline=False)
            
            if len(after.attachments) > len(before.attachments):
                added_attachments = [att for att in after.attachments if att not in before.attachments]
                if added_attachments:
                    attachments_list = "\n".join([f"[{att.filename}]({att.url})" for att in added_attachments[:3]])
                    embed.add_field(name="Добавленные вложения", value=attachments_list, inline=False)
        
        embed.add_field(name="Ссылка", value=f"[Перейти к сообщению]({after.jump_url})", inline=False)
        
        return embed
    
    @staticmethod
    def voice_join_embed(member, channel):
        embed = discord.Embed(
            title="🎤 Подключение к голосовому каналу",
            color=discord.Color.green(),
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="Пользователь", value=f"{member.mention} ({member.id})", inline=True)
        embed.add_field(name="Канал", value=channel.name, inline=True)
        embed.add_field(name="ID канала", value=channel.id, inline=True)
        
        return embed
    
    @staticmethod
    def voice_leave_embed(member, channel):
        embed = discord.Embed(
            title="🔇 Отключение от голосового канала",
            color=discord.Color.red(),
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="Пользователь", value=f"{member.mention} ({member.id})", inline=True)
        embed.add_field(name="Канал", value=channel.name, inline=True)
        embed.add_field(name="ID канала", value=channel.id, inline=True)
        
        return embed
    
    @staticmethod
    def voice_move_embed(member, before, after):
        embed = discord.Embed(
            title="🔄 Перемещение по голосовым каналам",
            color=discord.Color.blue(),
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="Пользователь", value=f"{member.mention} ({member.id})", inline=True)
        embed.add_field(name="Из канала", value=before.name, inline=True)
        embed.add_field(name="В канал", value=after.name, inline=True)
        
        return embed
    
    @staticmethod
    def voice_update_embed(member, before, after):
        """Логирование изменений состояния в голосовом канале"""
        embed = discord.Embed(
            title="🎙️ Изменение в голосовом канале",
            color=discord.Color.purple(),
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="Пользователь", value=f"{member.mention} ({member.id})", inline=True)
        
        changes = []
        
        if before.self_mute != after.self_mute:
            changes.append(f"**Микрофон:** {'🔇 Заглушен' if after.self_mute else '🎤 Разглушен'}")
        
        if before.self_deaf != after.self_deaf:
            changes.append(f"**Звук:** {'🔇 Заглушен' if after.self_deaf else '🔊 Включен'}")
        
        if before.self_stream != after.self_stream:
            changes.append(f"**Стрим:** {'📹 Включен' if after.self_stream else '❌ Выключен'}")
        
        if before.self_video != after.self_video:
            changes.append(f"**Видео:** {'📹 Включено' if after.self_video else '❌ Выключено'}")
        
        if changes:
            embed.add_field(name="Изменения", value="\n".join(changes), inline=False)
        
        return embed
