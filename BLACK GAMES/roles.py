import discord
import datetime
from database import Database
from utils import *
from config_values import EconomyConfig, RolesConfig

class RoleReviewView(discord.ui.View):
    def __init__(self, user_id, guild_id, role_name, role_color, db, bot):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.guild_id = guild_id
        self.role_name = role_name
        self.role_color = role_color
        self.db = db
        self.bot = bot

    @discord.ui.button(label='Одобрить', style=discord.ButtonStyle.success, custom_id='role_approve')
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):
        settings = get_server_settings(self.db, self.guild_id)
        if settings and settings[3]:
            moderator_roles = [int(role_id) for role_id in settings[3].split(',')]
            user_roles = [role.id for role in interaction.user.roles]
            
            if not any(role_id in user_roles for role_id in moderator_roles):
                await interaction.response.send_message(embed=error_embed("У вас нет прав для одобрения ролей!"), ephemeral=True)
                return


        guild = self.bot.get_guild(self.guild_id)
        try:
            role = await guild.create_role(
                name=self.role_name,
                color=discord.Color(int(self.role_color.strip('#'), 16)),
                reason=f"Персональная роль для пользователя {self.user_id}"
            )
            

            member = guild.get_member(self.user_id)
            if member:
                await member.add_roles(role)
            

            expires_at = datetime.datetime.now() + datetime.timedelta(days=EconomyConfig.ROLE_DURATION_DAYS)
            self.db.execute_query(
                """INSERT INTO personal_roles 
                   (user_id, guild_id, role_id, role_name, role_color, expires_at, status) 
                   VALUES (?, ?, ?, ?, ?, ?, 'approved')""",
                (self.user_id, self.guild_id, role.id, self.role_name, self.role_color, expires_at.isoformat())
            )
            

            self.db.execute_query(
                "UPDATE role_requests SET status = 'approved', moderator_id = ? WHERE user_id = ? AND guild_id = ? AND status = 'pending'",
                (interaction.user.id, self.user_id, self.guild_id)
            )


            try:
                if settings and settings[5]:
                    log_channel = self.bot.get_channel(int(settings[5]))
                    if log_channel:
                        embed_log = create_embed(
                            "✅ Роль одобрена",
                            f"**Модератор:** {interaction.user.mention}\n"
                            f"**Пользователь:** <@{self.user_id}>\n"
                            f"**Роль:** {self.role_name}",
                            0x00ff00
                        )
                        await log_channel.send(embed=embed_log)
            except Exception as e:
                print(f"Ошибка при логировании одобрения роли: {e}")

            embed = success_embed("Роль успешно одобрена и создана!")
            await interaction.response.edit_message(embed=embed, view=None)

        except Exception as e:
            await interaction.response.send_message(embed=error_embed(f"Ошибка при создании роли: {str(e)}"), ephemeral=True)

    @discord.ui.button(label='Отклонить', style=discord.ButtonStyle.danger, custom_id='role_reject')
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):

        settings = get_server_settings(self.db, self.guild_id)
        if settings and settings[3]:
            moderator_roles = [int(role_id) for role_id in settings[3].split(',')]
            user_roles = [role.id for role in interaction.user.roles]
            
            if not any(role_id in user_roles for role_id in moderator_roles):
                await interaction.response.send_message(embed=error_embed("У вас нет прав для отклонения ролей!"), ephemeral=True)
                return


        modal = RejectReasonModal(self.user_id, self.guild_id, self.db, self.bot)
        await interaction.response.send_modal(modal)

class RejectReasonModal(discord.ui.Modal, title='Причина отказа'):
    def __init__(self, user_id, guild_id, db, bot):
        super().__init__()
        self.user_id = user_id
        self.guild_id = guild_id
        self.db = db
        self.bot = bot

    reason = discord.ui.TextInput(
        label='Причина отказа',
        placeholder='Укажите причину отказа в создании роли...',
        max_length=500
    )

    async def on_submit(self, interaction: discord.Interaction):

        self.db.execute_query(
            "UPDATE role_requests SET status = 'rejected', moderator_id = ?, reason = ? WHERE user_id = ? AND guild_id = ? AND status = 'pending'",
            (interaction.user.id, self.reason.value, self.user_id, self.guild_id)
        )


        self.db.update_balance(self.user_id, self.guild_id, EconomyConfig.ROLE_CREATION_COST)


        try:
            settings = get_server_settings(self.db, self.guild_id)
            if settings and settings[5]:
                log_channel = self.bot.get_channel(int(settings[5]))
                if log_channel:
                    embed_log = create_embed(
                        "❌ Роль отклонена",
                        f"**Модератор:** {interaction.user.mention}\n"
                        f"**Пользователь:** <@{self.user_id}>\n"
                        f"**Причина:** {self.reason.value}",
                        0xff0000
                    )
                    await log_channel.send(embed=embed_log)
        except Exception as e:
            print(f"Ошибка при логировании отклонения роли: {e}")

        embed = success_embed("Заявка отклонена!")
        await interaction.response.edit_message(embed=embed, view=None)

class RoleSystem:
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db

    async def role_create_command(self, interaction: discord.Interaction, name: str, color: str):

        try:
            discord_color = discord.Color(int(color.strip('#'), 16))
        except:
            await interaction.response.send_message(embed=error_embed("Неверный формат цвета! Используйте HEX формат (например, #FF0000)"))
            return


        if len(name) < RolesConfig.MIN_ROLE_NAME_LENGTH:
            await interaction.response.send_message(embed=error_embed(f"Название роли слишком короткое! Минимум {RolesConfig.MIN_ROLE_NAME_LENGTH} символов."))
            return
        
        if len(name) > RolesConfig.MAX_ROLE_NAME_LENGTH:
            await interaction.response.send_message(embed=error_embed(f"Название роли слишком длинное! Максимум {RolesConfig.MAX_ROLE_NAME_LENGTH} символов."))
            return


        if name.lower() in RolesConfig.FORBIDDEN_ROLE_NAMES:
            await interaction.response.send_message(embed=error_embed("Это название роли запрещено!"))
            return


        existing = self.db.execute_query(
            "SELECT * FROM personal_roles WHERE user_id = ? AND guild_id = ? AND status != 'rejected'",
            (interaction.user.id, interaction.guild.id)
        )
        
        if existing:
            await interaction.response.send_message(embed=error_embed("У вас уже есть активная или ожидающая рассмотрения роль!"))
            return


        user_data = self.db.get_user(interaction.user.id, interaction.guild.id)
        cost = EconomyConfig.ROLE_CREATION_COST
        
        if user_data[2] < cost:
            await interaction.response.send_message(embed=error_embed(f"Недостаточно средств! Стоимость создания роли: {format_money(cost)}"))
            return


        self.db.execute_query(
            "INSERT INTO role_requests (user_id, guild_id, role_name, role_color) VALUES (?, ?, ?, ?)",
            (interaction.user.id, interaction.guild.id, name, color)
        )


        self.db.update_balance(interaction.user.id, interaction.guild.id, -cost)

        settings = get_server_settings(self.db, interaction.guild.id)
        if settings and settings[2]:
            review_channel = self.bot.get_channel(settings[2])
            if review_channel:
                embed = create_embed(
                    "🛠️ Заявка на создание роли",
                    f"**Пользователь:** {interaction.user.mention}\n"
                    f"**ID пользователя:** {interaction.user.id}\n"
                    f"**Название роли:** {name}\n"
                    f"**Цвет роли:** {color}",
                    0x0099ff
                )
                
                view = RoleReviewView(interaction.user.id, interaction.guild.id, name, color, self.db, self.bot)
                await review_channel.send(embed=embed, view=view)

        embed = success_embed("Заявка на создание роли отправлена на рассмотрение!")
        await interaction.response.send_message(embed=embed)

    async def role_info_command(self, interaction: discord.Interaction):
        role_data = self.db.execute_query(
            "SELECT * FROM personal_roles WHERE user_id = ? AND guild_id = ? AND status = 'approved'",
            (interaction.user.id, interaction.guild.id)
        )
        
        if not role_data:
            await interaction.response.send_message(embed=error_embed("У вас нет активной персональной роли!"))
            return

        role_data = role_data[0]
        role = interaction.guild.get_role(role_data[3])
        
        if not role:
            await interaction.response.send_message(embed=error_embed("Роль не найдена на сервере!"))
            return

        expires_at = datetime.datetime.fromisoformat(role_data[7])
        days_left = (expires_at - datetime.datetime.now()).days
        
        embed = create_embed(f"Информация о роли: {role.name}", color=role.color)
        embed.add_field(name="Цвет", value=role_data[5], inline=True)
        embed.add_field(name="Осталось дней", value=days_left, inline=True)
        embed.add_field(name="Статус", value="Активна", inline=True)
        
        await interaction.response.send_message(embed=embed)

    async def role_shop_command(self, interaction: discord.Interaction):
        embed = create_embed("🛍️ Магазин ролей", color=0xffd700)
        embed.add_field(name="Создание роли", value=f"{format_money(EconomyConfig.ROLE_CREATION_COST)}", inline=False)
        embed.add_field(name="Продление роли (30 дней)", value=f"{format_money(EconomyConfig.ROLE_EXTEND_COST)}", inline=False)
        embed.add_field(name="Изменение цвета", value=f"{format_money(EconomyConfig.ROLE_COLOR_CHANGE_COST)}", inline=False)
        embed.add_field(name="Изменение названия", value=f"{format_money(EconomyConfig.ROLE_NAME_CHANGE_COST)}", inline=False)
        
        await interaction.response.send_message(embed=embed)

    async def role_manage_command(self, interaction: discord.Interaction):
        role_data = self.db.execute_query(
            "SELECT * FROM personal_roles WHERE user_id = ? AND guild_id = ? AND status = 'approved'",
            (interaction.user.id, interaction.guild.id)
        )
        
        if not role_data:
            await interaction.response.send_message(embed=error_embed("У вас нет активной персональной роли!"))
            return

        embed = create_embed("⚙️ Управление ролью", "Выберите действие:")
        view = RoleManageView(interaction.user.id, interaction.guild.id, self.db, self.bot)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def role_inv_command(self, interaction: discord.Interaction):
        roles = self.db.execute_query(
            "SELECT * FROM personal_roles WHERE user_id = ? AND guild_id = ?",
            (interaction.user.id, interaction.guild.id)
        )
        
        if not roles:
            await interaction.response.send_message(embed=error_embed("У вас нет персональных ролей!"))
            return

        embed = create_embed("🎒 Ваши роли", color=0x00ff00)
        
        for role in roles:
            status = "✅ Одобрена" if role[8] == 'approved' else "⏳ На рассмотрении" if role[8] == 'pending' else "❌ Отклонена"
            embed.add_field(
                name=role[4],
                value=f"Статус: {status}\nЦвет: {role[5]}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)

class RoleManageView(discord.ui.View):
    def __init__(self, user_id, guild_id, db, bot):
        super().__init__(timeout=60)
        self.user_id = user_id
        self.guild_id = guild_id
        self.db = db
        self.bot = bot

    @discord.ui.button(label='Продлить роль', style=discord.ButtonStyle.primary)
    async def extend(self, interaction: discord.Interaction, button: discord.ui.Button):
        cost = EconomyConfig.ROLE_EXTEND_COST
        user_data = self.db.get_user(self.user_id, self.guild_id)
        
        if user_data[2] < cost:
            await interaction.response.send_message(embed=error_embed(f"Недостаточно средств! Нужно {format_money(cost)}"), ephemeral=True)
            return

        new_expires = datetime.datetime.now() + datetime.timedelta(days=EconomyConfig.ROLE_DURATION_DAYS)
        self.db.execute_query(
            "UPDATE personal_roles SET expires_at = ? WHERE user_id = ? AND guild_id = ?",
            (new_expires.isoformat(), self.user_id, self.guild_id)
        )
        
        self.db.update_balance(self.user_id, self.guild_id, -cost)
        
        await interaction.response.send_message(embed=success_embed("Роль продлена на 30 дней!"), ephemeral=True)
