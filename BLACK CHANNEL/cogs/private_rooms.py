import discord
from discord.ext import commands, tasks
from discord import ui, ButtonStyle, Embed, PermissionOverwrite
from database.db_handler import DatabaseHandler
from texts import PRIVATE_ROOM_TEXTS
import asyncio
from datetime import datetime, timedelta
import aiosqlite

class CreatePrivateRoomModal(ui.Modal, title=PRIVATE_ROOM_TEXTS["modal_title"]):
    def __init__(self, db: DatabaseHandler, bot):
        super().__init__()
        self.db = db
        self.bot = bot

    room_name = ui.TextInput(
        label=PRIVATE_ROOM_TEXTS["name_label"],
        placeholder=PRIVATE_ROOM_TEXTS["name_placeholder"],
        max_length=100,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            guild = interaction.guild
            
            existing_room = await self.db.get_private_room_by_owner(interaction.user.id)
            if existing_room:
                await interaction.followup.send("❌ У вас уже есть приватная комната!", ephemeral=True)
                return
            
            category_id = await self.db.get_channel_config('private_rooms_category', guild.id)
            
            if not category_id:
                await interaction.followup.send(
                    "❌ Категория для приватных комнат не настроена!\n"
                    "Администратор должен настроить категорию с помощью команды `!setup_private_category`",
                    ephemeral=True
                )
                return
            
            category = guild.get_channel(category_id)
            if not category or not isinstance(category, discord.CategoryChannel):
                await interaction.followup.send("❌ Категория для приватных комнат не найдена", ephemeral=True)
                return

            voice_channel = await category.create_voice_channel(
                f"🔒・{self.room_name.value}",
            )

            overwrites = {
                guild.default_role: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    stream=False,
                    use_embedded_activities=False
                ),
                interaction.user: PermissionOverwrite(
                    view_channel=True,
                    connect=True,
                    speak=True,
                    stream=True,
                    use_embedded_activities=True,
                    manage_channels=True,
                    move_members=True,
                    mute_members=True,
                    deafen_members=True
                )
            }
            await voice_channel.edit(overwrites=overwrites)

            await self.db.add_private_room(interaction.user.id, voice_channel.id)

            logging_cog = self.bot.get_cog('Logging')
            if logging_cog:
                await logging_cog.log_private_room_created(interaction.user, voice_channel.id)

            await interaction.followup.send(
                f"✅ Приватная комната создана! Зайдите в {voice_channel.mention}\n",
                ephemeral=True
            )
            
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка при создании комнаты: {str(e)}", ephemeral=True)

class RenameRoomModal(ui.Modal, title="Изменение названия комнаты"):
    def __init__(self, voice_channel_id: int):
        super().__init__()
        self.voice_channel_id = voice_channel_id

    new_name = ui.TextInput(
        label="Новое название",
        placeholder="Введите новое название комнаты...",
        max_length=100,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        voice_channel = interaction.guild.get_channel(self.voice_channel_id)
        if voice_channel:
            old_name = voice_channel.name
            await voice_channel.edit(name=f"🔒・{self.new_name.value}")
            
            logging_cog = interaction.client.get_cog('Logging')
            if logging_cog:
                await logging_cog.log_private_room_renamed(interaction.user, self.voice_channel_id, old_name, self.new_name.value)
            
            await interaction.response.send_message(f"✅ Название изменено на: {self.new_name.value}", ephemeral=True)
        else:
            await interaction.response.send_message(PRIVATE_ROOM_TEXTS["room_not_found"], ephemeral=True)

class SetLimitModal(ui.Modal, title="Установка лимита пользователей"):
    def __init__(self, voice_channel_id: int):
        super().__init__()
        self.voice_channel_id = voice_channel_id

    limit = ui.TextInput(
        label="Лимит пользователей (0-99)",
        placeholder="Введите число от 0 до 99...",
        max_length=2,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            limit = int(self.limit.value)
            if limit < 0 or limit > 99:
                await interaction.response.send_message("❌ Лимит должен быть от 0 до 99", ephemeral=True)
                return
                
            voice_channel = interaction.guild.get_channel(self.voice_channel_id)
            if voice_channel:
                await voice_channel.edit(user_limit=limit)
                await interaction.response.send_message(f"✅ Лимит пользователей установлен: {limit}", ephemeral=True)
            else:
                await interaction.response.send_message(PRIVATE_ROOM_TEXTS["room_not_found"], ephemeral=True)
        except ValueError:
            await interaction.response.send_message("❌ Введите корректное число", ephemeral=True)

class UserSelectModal(ui.Modal, title="Выбор пользователя"):
    def __init__(self, voice_channel_id: int, action: str):
        super().__init__()
        self.voice_channel_id = voice_channel_id
        self.action = action

    user_id = ui.TextInput(
        label="ID пользователя",
        placeholder="Введите ID пользователя...",
        max_length=20,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            user_id = int(self.user_id.value)
            user = interaction.guild.get_member(user_id)
            
            if not user:
                await interaction.followup.send(PRIVATE_ROOM_TEXTS["user_not_found"], ephemeral=True)
                return
            
            voice_channel = interaction.guild.get_channel(self.voice_channel_id)
            if not voice_channel:
                await interaction.followup.send(PRIVATE_ROOM_TEXTS["room_not_found"], ephemeral=True)
                return
            
            if self.action == "grant_access":
                overwrite = PermissionOverwrite(
                    connect=True,
                    speak=True,
                    view_channel=True
                )
                await voice_channel.set_permissions(user, overwrite=overwrite)
                await interaction.followup.send(f"✅ Доступ выдан пользователю {user.mention}", ephemeral=True)
                
            elif self.action == "revoke_access":
                overwrite = PermissionOverwrite(
                    connect=False,
                    speak=False,
                    view_channel=True
                )
                await voice_channel.set_permissions(user, overwrite=overwrite)
                await interaction.followup.send(f"✅ Доступ забран у пользователя {user.mention}", ephemeral=True)
                
            elif self.action == "mute":
                if user.voice and user.voice.channel.id == self.voice_channel_id:
                    await user.edit(mute=True)
                    await interaction.followup.send(f"✅ Микрофон отключен у пользователя {user.mention}", ephemeral=True)
                else:
                    await interaction.followup.send(PRIVATE_ROOM_TEXTS["user_not_in_room"], ephemeral=True)
                    
            elif self.action == "unmute":
                if user.voice and user.voice.channel.id == self.voice_channel_id:
                    await user.edit(mute=False)
                    await interaction.followup.send(f"✅ Микрофон включен у пользователя {user.mention}", ephemeral=True)
                else:
                    await interaction.followup.send(PRIVATE_ROOM_TEXTS["user_not_in_room"], ephemeral=True)
                    
            elif self.action == "kick":
                if user.voice and user.voice.channel.id == self.voice_channel_id:
                    await user.move_to(None)
                    await interaction.followup.send(f"✅ Пользователь {user.mention} выгнан из комнаты", ephemeral=True)
                else:
                    await interaction.followup.send(PRIVATE_ROOM_TEXTS["user_not_in_room"], ephemeral=True)
                    
            elif self.action == "transfer_ownership":
                db = DatabaseHandler()
                await db.delete_private_room(self.voice_channel_id)
                await db.add_private_room(user.id, self.voice_channel_id)
                
                overwrite = PermissionOverwrite(
                    view_channel=True, 
                    connect=True, 
                    speak=True, 
                    manage_channels=True,
                    move_members=True,
                    mute_members=True,
                    deafen_members=True
                )
                await voice_channel.set_permissions(user, overwrite=overwrite)
                old_owner = interaction.guild.get_member(interaction.user.id)
                overwrite = PermissionOverwrite(
                    view_channel=True, 
                    connect=True, 
                    speak=True
                )
                await voice_channel.set_permissions(old_owner, overwrite=overwrite)
                
                await interaction.followup.send(f"✅ Владелец изменен на {user.mention}", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Введите корректный ID пользователя", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка: {str(e)}", ephemeral=True)

class ConfirmDeleteView(ui.View):
    def __init__(self, voice_channel_id: int, owner_id: int):
        super().__init__(timeout=30)
        self.voice_channel_id = voice_channel_id
        self.owner_id = owner_id

    @ui.button(label="✅ Да, удалить", style=ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(PRIVATE_ROOM_TEXTS["not_owner_error"], ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            voice_channel = interaction.guild.get_channel(self.voice_channel_id)
            if voice_channel:
                await voice_channel.delete()
            
            db = DatabaseHandler()
            await db.delete_private_room(self.voice_channel_id)
            
            logging_cog = interaction.client.get_cog('Logging')
            if logging_cog:
                await logging_cog.log_private_room_closed(interaction.user, self.voice_channel_id)
            
            await interaction.followup.send("🗑️ Комната удалена", ephemeral=True)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка при удалении комнаты: {str(e)}", ephemeral=True)

    @ui.button(label="❌ Отмена", style=ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_message("✅ Удаление отменено", ephemeral=True)

class PrivateRoomView(ui.View):
    def __init__(self, db: DatabaseHandler, bot):
        super().__init__(timeout=None)
        self.db = db
        self.bot = bot
    
    @ui.button(label="Создать приватную комнату", style=ButtonStyle.primary, custom_id="create_private_room")
    async def create_private_room(self, interaction: discord.Interaction, button: ui.Button):
        modal = CreatePrivateRoomModal(self.db, self.bot)
        await interaction.response.send_modal(modal)

class PrivateRooms(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = DatabaseHandler()
        self.cleanup_task.start()

    @commands.Cog.listener()
    async def on_ready(self):
        print('✅ PrivateRooms cog loaded')
        
        self.bot.add_view(PrivateRoomView(self.db, self.bot))

    @tasks.loop(minutes=1)
    async def cleanup_task(self):
        """Задача для автоматического удаления пустых комнат"""
        try:
            await self.check_inactive_rooms()
        except Exception as e:
            print(f"❌ Ошибка в cleanup_task: {e}")

    @cleanup_task.before_loop
    async def before_cleanup_task(self):
        await self.bot.wait_until_ready()

    async def check_inactive_rooms(self):
        """Проверка и удаление неактивных комнат"""
        try:
            all_rooms = await self.get_all_private_rooms()
            
            for room in all_rooms:
                room_id = room[0]
                owner_id = room[1]
                voice_channel_id = room[2]
                created_at = room[3]
                
                voice_channel = self.bot.get_channel(voice_channel_id)
                if not voice_channel:
                    await self.db.delete_private_room(voice_channel_id)
                    continue
                
                if len(voice_channel.members) == 0:
                    if isinstance(created_at, str):
                        created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    else:
                        created_time = created_at
                    
                    current_time = datetime.now().replace(tzinfo=created_time.tzinfo) if created_time.tzinfo else datetime.now()
                    time_diff = current_time - created_time
                    
                    if time_diff > timedelta(minutes=1.5):
                        try:
                            await voice_channel.delete()
                            await self.db.delete_private_room(voice_channel_id)
                            
                            logging_cog = self.bot.get_cog('Logging')
                            if logging_cog:
                                owner = self.bot.get_user(owner_id)
                                if owner:
                                    await logging_cog.log_private_room_closed(owner, voice_channel_id, reason="автоматическое удаление по неактивности")
                            
                            print(f"🗑️ Автоматически удалена неактивная комната {voice_channel_id}")
                            
                        except Exception as e:
                            print(f"❌ Ошибка при удалении комнаты {voice_channel_id}: {e}")
                
        except Exception as e:
            print(f"❌ Ошибка при проверке неактивных комнат: {e}")

    async def get_all_private_rooms(self):
        """Получение всех приватных комнат из БД"""
        async with aiosqlite.connect(self.db.db_path) as conn:
            async with conn.execute('SELECT * FROM private_rooms') as cursor:
                return await cursor.fetchall()

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        """Отслеживание активности в голосовых каналах"""
        try:
            if before.channel and before.channel != after.channel:
                room = await self.db.get_private_room_by_voice_channel(before.channel.id)
                if room:
                    if len(before.channel.members) == 0:
                        await asyncio.sleep(30)
                        voice_channel = self.bot.get_channel(before.channel.id)
                        if voice_channel and len(voice_channel.members) == 0:
                            room_data = await self.db.get_private_room_by_voice_channel(before.channel.id)
                            if room_data:
                                created_at = room_data[3]
                                if isinstance(created_at, str):
                                    created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                                else:
                                    created_time = created_at
                                
                                current_time = datetime.now().replace(tzinfo=created_time.tzinfo) if created_time.tzinfo else datetime.now()
                                time_diff = current_time - created_time                          
                                if time_diff > timedelta(minutes=1.5):
                                    try:
                                        await voice_channel.delete()
                                        await self.db.delete_private_room(before.channel.id)
                                        logging_cog = self.bot.get_cog('Logging')
                                        if logging_cog:
                                            owner = self.bot.get_user(room_data[1])
                                            if owner:
                                                await logging_cog.log_private_room_closed(owner, before.channel.id, reason="автоматическое удаление по неактивности")
                                        print(f"🗑️ Автоматически удалена неактивная комната {before.channel.id}")
                                        
                                    except Exception as e:
                                        print(f"❌ Ошибка при удалении комнаты {before.channel.id}: {e}")
                        
        except Exception as e:
            print(f"❌ Ошибка в on_voice_state_update: {e}")

    def cog_unload(self):
        """Остановка задач при выгрузке кога"""
        self.cleanup_task.cancel()

async def setup(bot):
    await bot.add_cog(PrivateRooms(bot))
