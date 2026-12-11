import discord
from discord.ext import commands
from discord import ui, ButtonStyle, Embed, PermissionOverwrite
import json
from database.db_handler import DatabaseHandler

class InterviewModal(ui.Modal, title="Создание обзвона"):
    name = ui.TextInput(
        label="Название обзвона",
        placeholder="Введите название для обзвона...",
        max_length=100,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            guild = interaction.guild
            
            category = await guild.create_category(f"{self.name.value}")
            
            overwrites_category = {
                guild.default_role: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    send_messages=False
                )
            }
            await category.edit(overwrites=overwrites_category)
            
            text_channel = await category.create_text_channel(f"📑・настройка-обзвона")
            
            voice_waiting = await category.create_voice_channel("🌑・Ожидание обзвона")
            voice_interview = await category.create_voice_channel("🌓・Прохождение обзвона")
            voice_results = await category.create_voice_channel("🌕・Ожидание итогов обзвона")
            
            role_waiting = await guild.create_role(name=f"{self.name.value} (ждет обзвона)")
            role_interview = await guild.create_role(name=f"{self.name.value} (обзванивается)")
            role_results = await guild.create_role(name=f"{self.name.value} (ждет результатов обзвона)")
            role_admin = await guild.create_role(name=f"{self.name.value} (администратор обзвона)")
            role_moderator = await guild.create_role(name=f"{self.name.value} (модератор обзвона)")
            
            await interaction.user.add_roles(role_admin)
            
            db = DatabaseHandler()
            voice_channels = [voice_waiting.id, voice_interview.id, voice_results.id]
            interview_roles = [role_waiting.id, role_interview.id, role_results.id, role_admin.id, role_moderator.id]
            
            await db.add_interview(
                self.name.value, 
                interaction.user.id, 
                category.id, 
                text_channel.id, 
                voice_channels, 
                interview_roles
            )
            
            full_access_role_ids = await db.get_full_access_roles(guild.id)
            
            text_channel_overwrites = {
                guild.default_role: PermissionOverwrite(
                    view_channel=False,
                    connect=False,
                    send_messages=False
                ),
                role_admin: PermissionOverwrite(
                    view_channel=True,
                    send_messages=True
                ),
                role_moderator: PermissionOverwrite(
                    view_channel=True,
                    send_messages=False
                )
            }
            

            
            base_voice_overwrites = {
                guild.default_role: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    send_messages=False
                )
            }
            
            voice_waiting_overwrites = base_voice_overwrites.copy()
            voice_waiting_overwrites.update({
                role_waiting: PermissionOverwrite(
                    view_channel=True,
                    connect=True,
                    speak=True,
                    send_messages=False
                ),
                role_interview: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    send_messages=False
                ),
                role_results: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    send_messages=False
                )
            })
            
            voice_interview_overwrites = base_voice_overwrites.copy()
            voice_interview_overwrites.update({
                role_waiting: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    send_messages=False
                ),
                role_interview: PermissionOverwrite(
                    view_channel=True,
                    connect=True,
                    speak=True,
                    send_messages=False
                ),
                role_results: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    send_messages=False
                )
            })
            
            voice_results_overwrites = base_voice_overwrites.copy()
            voice_results_overwrites.update({
                role_waiting: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    send_messages=False
                ),
                role_interview: PermissionOverwrite(
                    view_channel=True,
                    connect=False,
                    speak=False,
                    send_messages=False
                ),
                role_results: PermissionOverwrite(
                    view_channel=True,
                    connect=True,
                    speak=True,
                    send_messages=False
                )
            })
            
            admin_permissions = PermissionOverwrite(
                view_channel=True,
                connect=True,
                speak=True,
                send_messages=True,
                manage_channels=True,
                move_members=True,
                mute_members=True,
                deafen_members=True
            )
            
            moderator_permissions = PermissionOverwrite(
                view_channel=True,
                connect=True,
                speak=True,
                send_messages=False,
                manage_channels=False,
                move_members=True,
                mute_members=False,
                deafen_members=False
            )
            
            full_access_permissions = PermissionOverwrite(
                view_channel=True,
                connect=True,
                speak=True,
                send_messages=True,
                manage_channels=True,
                move_members=True,
                mute_members=True,
                deafen_members=True
            )
            
            for channel_overwrites in [voice_waiting_overwrites, voice_interview_overwrites, voice_results_overwrites]:
                channel_overwrites[role_admin] = admin_permissions
                channel_overwrites[role_moderator] = moderator_permissions
                text_channel_overwrites[role_admin] = PermissionOverwrite(view_channel=True, send_messages=True)
                text_channel_overwrites[role_moderator] = PermissionOverwrite(view_channel=True, send_messages=False)
            
            for role_id in full_access_role_ids:
                role = guild.get_role(role_id)
                if role:
                    text_channel_overwrites[role] = PermissionOverwrite(
                        view_channel=True,
                        send_messages=True
                    )
                    for channel_overwrites in [voice_waiting_overwrites, voice_interview_overwrites, voice_results_overwrites]:
                        channel_overwrites[role] = full_access_permissions
            
            await text_channel.edit(overwrites=text_channel_overwrites)
            await voice_waiting.edit(overwrites=voice_waiting_overwrites)
            await voice_interview.edit(overwrites=voice_interview_overwrites)
            await voice_results.edit(overwrites=voice_results_overwrites)
            
            logging_cog = interaction.client.get_cog('Logging')
            if logging_cog:
                await logging_cog.log_interview_created(interaction.user, self.name.value)
            
            embed = Embed(
                title="Настройка обзвона",
                description=(
                    "Вы можете **настроить** созданный **обзвон в соответствии с доступным функционалом**. "
                    "Чтобы это сделать воспользуйтесь меню под сообщением."
                ),
                color=0x9370DB
            )
            
            management_view = InterviewSettingsView(
                self.name.value, 
                text_channel.id, 
                category.id, 
                voice_channels, 
                interview_roles,
                interaction.user.id,
                full_access_role_ids
            )
            await text_channel.send(embed=embed, view=management_view)
            
            await interaction.followup.send(f"✅ Обзвон '{self.name.value}' создан!", ephemeral=True)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка при создании обзвона: {str(e)}", ephemeral=True)

class InterviewSettingsView(ui.View):
    def __init__(self, interview_name: str, text_channel_id: int, category_id: int, voice_channels: list, roles: list, creator_id: int, full_access_role_ids: list = None):
        super().__init__(timeout=None)
        self.interview_name = interview_name
        self.text_channel_id = text_channel_id
        self.category_id = category_id
        self.voice_channels = voice_channels
        self.roles = roles
        self.creator_id = creator_id
        self.full_access_role_ids = full_access_role_ids or []
        
        self.add_item(InterviewSettingsSelect(
            interview_name, 
            text_channel_id, 
            category_id, 
            voice_channels, 
            roles,
            creator_id,
            full_access_role_ids
        ))

class InterviewSettingsSelect(ui.Select):
    def __init__(self, interview_name: str, text_channel_id: int, category_id: int, voice_channels: list, roles: list, creator_id: int, full_access_role_ids: list = None):
        self.interview_name = interview_name
        self.text_channel_id = text_channel_id
        self.category_id = category_id
        self.voice_channels = voice_channels
        self.roles = roles
        self.creator_id = creator_id
        self.full_access_role_ids = full_access_role_ids or []
        
        options = [
            discord.SelectOption(
                label="✏️ Изменить название обзвона",
                value="rename",
                description="Изменить название обзвона"
            ),
            discord.SelectOption(
                label="➕ Добавить модератора обзвона",
                value="add_moderator",
                description="Добавить модератора обзвона"
            ),
            discord.SelectOption(
                label="➖ Убрать модератора обзвона",
                value="remove_moderator",
                description="Убрать модератора обзвона"
            ),
            discord.SelectOption(
                label="👤 Добавить кандидата на обзвон",
                value="add_candidate",
                description="Добавить кандидата на обзвон"
            ),
            discord.SelectOption(
                label="🎤 Обзвонить кандидата",
                value="interview_candidate",
                description="Начать обзвон кандидата"
            ),
            discord.SelectOption(
                label="⏳ Поместить кандидата в ожидание итогов",
                value="move_to_results",
                description="Переместить кандидата в ожидание итогов"
            ),
            discord.SelectOption(
                label="👢 Выгнать кандидата",
                value="kick_candidate",
                description="Убрать кандидата из обзвона"
            ),
            discord.SelectOption(
                label="✅ Завершить обзвон",
                value="end_interview",
                description="Завершить обзвон и удалить все каналы"
            )
        ]
        
        super().__init__(
            placeholder="Выберите действие",
            options=options,
            custom_id="interview_settings_select"
        )

    async def callback(self, interaction: discord.Interaction):
        value = self.values[0]
        
        is_creator = interaction.user.id == self.creator_id
        is_moderator = any(role.id == self.roles[4] for role in interaction.user.roles)  # role_moderator
        has_full_access = any(role.id in self.full_access_role_ids for role in interaction.user.roles)
        
        creator_only_actions = ["end_interview"]
        
        if value in creator_only_actions and not is_creator:
            await interaction.response.send_message("❌ Это действие доступно только создателю обзвона", ephemeral=True)
            return
        
        full_access_actions = ["rename", "add_moderator", "remove_moderator", "add_candidate", "kick_candidate"]
        
        if value in full_access_actions and not (is_creator or has_full_access):
            await interaction.response.send_message("❌ Это действие доступно только создателю", ephemeral=True)
            return
        
        moderator_actions = ["interview_candidate", "move_to_results"]
        
        if value in moderator_actions and not (is_creator or is_moderator or has_full_access):
            await interaction.response.send_message("❌ Это действие доступно только создателю", ephemeral=True)
            return
        
        if value == "rename":
            modal = RenameInterviewModal(self.interview_name, self.text_channel_id)
            await interaction.response.send_modal(modal)
            
        elif value == "add_moderator":
            modal = AddModeratorModal(self.interview_name, self.roles)
            await interaction.response.send_modal(modal)
            
        elif value == "remove_moderator":
            modal = RemoveModeratorModal(self.interview_name, self.roles)
            await interaction.response.send_modal(modal)
            
        elif value == "add_candidate":
            modal = AddCandidateModal(self.interview_name, self.roles)
            await interaction.response.send_modal(modal)
            
        elif value == "interview_candidate":
            candidates = []
            for member in interaction.guild.members:
                if any(role.id == self.roles[0] for role in member.roles):
                    candidates.append(member)
            
            if not candidates:
                await interaction.response.send_message("❌ Нет кандидатов для обзвона", ephemeral=True)
                return
                
            view = SelectCandidateView(candidates, "interview", self.voice_channels, self.roles)
            await interaction.response.send_message("🎤 Выберите кандидата для обзвона:", view=view, ephemeral=True)
            
        elif value == "move_to_results":
            candidates = []
            for member in interaction.guild.members:
                if any(role.id == self.roles[1] for role in member.roles):
                    candidates.append(member)
            
            if not candidates:
                await interaction.response.send_message("❌ Нет кандидатов в процессе обзвона", ephemeral=True)
                return
                
            view = SelectCandidateView(candidates, "move_to_results", self.voice_channels, self.roles)
            await interaction.response.send_message("⏳ Выберите кандидата для перемещения в ожидание итогов:", view=view, ephemeral=True)
            
        elif value == "kick_candidate":
            modal = KickCandidateModal(self.interview_name, self.roles)
            await interaction.response.send_modal(modal)
            
        elif value == "end_interview":
            await self.end_interview_action(interaction)

    async def end_interview_action(self, interaction: discord.Interaction):
        """Завершение обзвона"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            db = DatabaseHandler()
            interview_data = await db.get_interview_by_text_channel(self.text_channel_id)
            if interview_data:
                role_ids = json.loads(interview_data[6])
            else:
                role_ids = []
            
            category = interaction.guild.get_channel(self.category_id)
            deleted_channels = 0
            deleted_roles = 0
            
            if category:
                for channel in category.channels:
                    try:
                        await channel.delete()
                        deleted_channels += 1
                    except Exception as e:
                        print(f"Ошибка при удалении канала {channel.name}: {e}")
                
                try:
                    await category.delete()
                    deleted_channels += 1
                except Exception as e:
                    print(f"Ошибка при удалении категории: {e}")
            
            for role_id in role_ids:
                try:
                    role = interaction.guild.get_role(role_id)
                    if role:
                        await role.delete()
                        deleted_roles += 1
                except Exception as e:
                    print(f"Ошибка при удалении роли {role_id}: {e}")
            
            await db.delete_interview(self.text_channel_id)
            
            logging_cog = interaction.client.get_cog('Logging')
            if logging_cog:
                await logging_cog.log_interview_ended(interaction.user, self.interview_name, deleted_channels, deleted_roles)
            
            await interaction.followup.send(
                f"✅ Обзвон завершен!\n"
                f"🗑️ Удалено каналов: {deleted_channels}\n"
                f"👥 Удалено ролей: {deleted_roles}",
                ephemeral=True
            )
            
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка при завершении обзвона: {str(e)}", ephemeral=True)

class RenameInterviewModal(ui.Modal, title="Изменение названия обзвона"):
    def __init__(self, interview_name: str, text_channel_id: int):
        super().__init__()
        self.interview_name = interview_name
        self.text_channel_id = text_channel_id

    new_name = ui.TextInput(
        label="Новое название",
        placeholder="Введите новое название обзвона...",
        max_length=100,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            category = interaction.guild.get_channel(self.text_channel_id).category
            if category:
                await category.edit(name=f"{self.new_name.value}")
            
            await interaction.followup.send(f"✅ Название обзвона изменено на: {self.new_name.value}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка при изменении названия: {str(e)}", ephemeral=True)

class AddModeratorModal(ui.Modal, title="Добавление модератора"):
    def __init__(self, interview_name: str, roles: list):
        super().__init__()
        self.interview_name = interview_name
        self.roles = roles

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
                await interaction.followup.send("❌ Пользователь не найден", ephemeral=True)
                return
            
            moderator_role = interaction.guild.get_role(self.roles[4])
            if moderator_role:
                await user.add_roles(moderator_role)
                await interaction.followup.send(f"✅ Модератор {user.mention} добавлен в обзвон", ephemeral=True)
                
                logging_cog = interaction.client.get_cog('Logging')
                if logging_cog:
                    await logging_cog.log_interview_moderator_added(interaction.user, self.interview_name, user)
            else:
                await interaction.followup.send("❌ Роль модератора не найдена", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Введите корректный ID пользователя", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка: {str(e)}", ephemeral=True)

class RemoveModeratorModal(ui.Modal, title="Удаление модератора"):
    def __init__(self, interview_name: str, roles: list):
        super().__init__()
        self.interview_name = interview_name
        self.roles = roles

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
                await interaction.followup.send("❌ Пользователь не найден", ephemeral=True)
                return
            
            moderator_role = interaction.guild.get_role(self.roles[4])
            if moderator_role and moderator_role in user.roles:
                await user.remove_roles(moderator_role)
                await interaction.followup.send(f"✅ Модератор {user.mention} удален из обзвона", ephemeral=True)
            else:
                await interaction.followup.send("❌ Пользователь не является модератором этого обзвона", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Введите корректный ID пользователя", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка: {str(e)}", ephemeral=True)

class AddCandidateModal(ui.Modal, title="Добавление кандидата"):
    def __init__(self, interview_name: str, roles: list):
        super().__init__()
        self.interview_name = interview_name
        self.roles = roles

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
                await interaction.followup.send("❌ Пользователь не найден", ephemeral=True)
                return
            
            waiting_role = interaction.guild.get_role(self.roles[0])
            if waiting_role:
                await user.add_roles(waiting_role)
                await interaction.followup.send(f"✅ Кандидат {user.mention} добавлен в обзвон", ephemeral=True)
            else:
                await interaction.followup.send("❌ Роль ожидания не найдена", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Введите корректный ID пользователя", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка: {str(e)}", ephemeral=True)

class KickCandidateModal(ui.Modal, title="Удаление кандидата"):
    def __init__(self, interview_name: str, roles: list):
        super().__init__()
        self.interview_name = interview_name
        self.roles = roles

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
                await interaction.followup.send("❌ Пользователь не найден", ephemeral=True)
                return
            
            removed = False
            for role_id in self.roles[:3]:
                role = interaction.guild.get_role(role_id)
                if role and role in user.roles:
                    await user.remove_roles(role)
                    removed = True
            
            if removed:
                await interaction.followup.send(f"✅ Кандидат {user.mention} удален из обзвона", ephemeral=True)
            else:
                await interaction.followup.send("❌ Пользователь не является кандидатом этого обзвона", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Введите корректный ID пользователя", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка: {str(e)}", ephemeral=True)

class SelectCandidateView(ui.View):
    def __init__(self, candidates: list, action: str, voice_channels: list, roles: list):
        super().__init__(timeout=60)
        self.candidates = candidates
        self.action = action
        self.voice_channels = voice_channels
        self.roles = roles
        
        select = ui.Select(
            placeholder="Выберите кандидата...",
            options=[
                discord.SelectOption(
                    label=candidate.display_name,
                    value=str(candidate.id),
                    description=f"ID: {candidate.id}"
                ) for candidate in candidates
            ]
        )
        select.callback = self.on_select
        self.add_item(select)

    async def on_select(self, interaction: discord.Interaction):
        selected_id = int(interaction.data['values'][0])
        candidate = interaction.guild.get_member(selected_id)
        
        if not candidate:
            await interaction.response.send_message("❌ Кандидат не найден", ephemeral=True)
            return
        
        if self.action == "interview":
            interview_channel = interaction.guild.get_channel(self.voice_channels[1])
            interview_role = interaction.guild.get_role(self.roles[1])
            waiting_role = interaction.guild.get_role(self.roles[0])
            
            if candidate.voice:
                await candidate.move_to(interview_channel)
            if interview_role and waiting_role in candidate.roles:
                await candidate.remove_roles(waiting_role)
                await candidate.add_roles(interview_role)
            
            await interaction.response.send_message(f"🎤 Кандидат {candidate.mention} перемещен на обзвон", ephemeral=True)
            
        elif self.action == "move_to_results":
            results_channel = interaction.guild.get_channel(self.voice_channels[2])
            results_role = interaction.guild.get_role(self.roles[2])
            interview_role = interaction.guild.get_role(self.roles[1])
            
            if candidate.voice:
                await candidate.move_to(results_channel)
            if results_role and interview_role in candidate.roles:
                await candidate.remove_roles(interview_role)
                await candidate.add_roles(results_role)
            
            await interaction.response.send_message(f"⏳ Кандидат {candidate.mention} перемещен в ожидание итогов", ephemeral=True)

class InterviewView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @ui.button(label="Создать обзвон", style=ButtonStyle.primary, custom_id="create_interview")
    async def create_interview(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.manage_channels:
            await interaction.response.send_message("❌ У вас недостаточно прав для создания обзвона", ephemeral=True)
            return
        
        modal = InterviewModal()
        await interaction.response.send_modal(modal)

class Interviews(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = DatabaseHandler()

    @commands.Cog.listener()
    async def on_ready(self):
        print('✅ Interviews cog loaded')
        
        self.bot.add_view(InterviewView())

async def setup(bot):
    await bot.add_cog(Interviews(bot))
