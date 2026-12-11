import discord
from discord.ext import commands
from discord import ui, ButtonStyle, Embed
import datetime
from database.db_handler import DatabaseHandler
from config import config

class CreateReportModal(ui.Modal, title="Создание репорта"):
    def __init__(self, db: DatabaseHandler):
        super().__init__()
        self.db = db

    violator = ui.TextInput(
        label="Никнейм нарушителя",
        placeholder="Если есть нарушитель",
        max_length=100,
        required=False
    )
    
    message = ui.TextInput(
        label="Содержание репорта *", 
        placeholder="Подробно опишите вашу проблему...",
        style=discord.TextStyle.paragraph,
        max_length=1000,
        required=True
    )
    
    proof_url = ui.TextInput(
        label="Доказательство (ссылка)",
        placeholder="https://vk.com/example",
        max_length=200,
        required=False
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            reports_forum_id = await self.db.get_channel_config('reports_forum', interaction.guild.id)
            if not reports_forum_id:
                await interaction.followup.send("❌ Форум для репортов не настроен", ephemeral=True)
                return
            
            reports_forum = interaction.guild.get_channel(reports_forum_id)
            if not reports_forum or not isinstance(reports_forum, discord.ForumChannel):
                await interaction.followup.send("❌ Форум для репортов не найден", ephemeral=True)
                return
            
            report_id = await self.db.add_report(
                user_id=interaction.user.id,
                user_name=str(interaction.user),
                channel_id=reports_forum_id,
                report_type="Репорт",
                message=self.message.value,
                server_name="SPB",
                proof_url=self.proof_url.value if self.proof_url.value else None
            )
            
            logging_cog = interaction.client.get_cog('Logging')
            if logging_cog:
                await logging_cog.log_report_created(interaction.user, report_id, "Репорт", "SPB")
            
            waiting_tag = next((tag for tag in reports_forum.available_tags if tag.name == "Ожидание"), None)
            applied_tags = [waiting_tag] if waiting_tag else []
            
            embed = Embed(
                title=f"Репорт №{report_id}",
                color=0xFFA500,
                timestamp=datetime.datetime.now()
            )
            
            embed.add_field(name="Отправитель", value=f"<@{interaction.user.id}>", inline=False)
            embed.add_field(name="Никнейм отправителя", value=interaction.user.display_name, inline=False)
            embed.add_field(name="Игровой сервер", value="SPB", inline=False)
            embed.add_field(name="\u200b", value="\u200b", inline=False)
            
            embed.add_field(name="Нарушитель", value=self.violator.value if self.violator.value else "Неизвестно", inline=False)
            embed.add_field(name="Никнейм нарушителя", value=self.violator.value if self.violator.value else "Обжалования", inline=False)
            embed.add_field(name="Содержание репорта", value=self.message.value, inline=False)
            
            if self.proof_url.value:
                embed.add_field(name="Доказательство", value=self.proof_url.value, inline=False)
            
            embed.add_field(name="\u200b", value=f"{datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}", inline=False)
            
            management_view = InitialReportView(report_id, self.db, interaction.client)
            
            thread_message = await reports_forum.create_thread(
                name=f"Репорт #{report_id}",
                embed=embed,
                applied_tags=applied_tags
            )
            
            await thread_message.thread.send("**Управление репортом:**", view=management_view)
            await self.db.set_report_thread(report_id, thread_message.thread.id)   
            await interaction.followup.send(f"✅ Ваш репорт #{report_id} создан!", ephemeral=True)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Ошибка: {str(e)}", ephemeral=True)

class InitialReportView(ui.View):
    def __init__(self, report_id: int, db: DatabaseHandler, bot):
        super().__init__(timeout=None)
        self.report_id = report_id
        self.db = db
        self.bot = bot

    @ui.button(label="Начать рассмотрение", style=ButtonStyle.primary, custom_id="start_review")
    async def start_review(self, interaction: discord.Interaction, button: ui.Button):
        """Начать рассмотрение репорта"""
        await self.update_to_full_view(interaction)

    @ui.button(label="Передать другому отделу", style=ButtonStyle.secondary, custom_id="transfer_department")
    async def transfer_department(self, interaction: discord.Interaction, button: ui.Button):
        """Передать репорт другому отделу"""
        modal = TransferDepartmentModal(self.report_id, self.db, interaction.user, self.bot)
        await interaction.response.send_modal(modal)

    async def update_to_full_view(self, interaction: discord.Interaction):
        """Обновляем вид на полный с 4 кнопками"""
        report = await self.db.get_report(self.report_id)
        if not report:
            await interaction.response.send_message("❌ Репорт не найден", ephemeral=True)
            return
        
        await self.db.update_report_status(
            self.report_id, 
            "in_progress", 
            interaction.user.id,
            interaction.user.display_name
        )
        
        logging_cog = interaction.client.get_cog('Logging')
        if logging_cog:
            await logging_cog.log_report_status(interaction.user, self.report_id, "waiting", "in_progress", report[7])
        
        try:
            user = await self.bot.fetch_user(report[1])
            embed = Embed(
                title=f"📋 Обновление по репорту №{report[0]}",
                description=(
                    f"От: {interaction.user.display_name}\n"
                    f"Новое сообщение в обращении №{report[0]}\n"
                    f"Начал рассматривать Ваше обращение!\n"
                    f"ID модератора: {interaction.user.id}"
                ),
                color=0x0099FF,
                timestamp=datetime.datetime.now()
            )
            await user.send(embed=embed)
        except discord.Forbidden:
            print(f"Не удалось отправить ЛС пользователю {report[1]}")
        except Exception as e:
            print(f"Ошибка при отправке ЛС: {e}")
        
        thread = interaction.channel
        if isinstance(thread.parent, discord.ForumChannel):
            in_progress_tag = next((tag for tag in thread.parent.available_tags if tag.name == "Рассмотрение"), None)
            if in_progress_tag:
                await thread.edit(applied_tags=[in_progress_tag])
        
        embed = Embed(
            title="🔄 Обращение рассматривается",
            description=f"Модератор {interaction.user.mention} начал рассматривать обращение Репорт №{report[0]}.",
            color=0x0099FF
        )
        
        full_view = ReportManagementView(self.report_id, self.db, self.bot)
        await interaction.message.edit(view=full_view)
        
        await interaction.response.send_message(embed=embed)

class ReportManagementView(ui.View):
    def __init__(self, report_id: int, db: DatabaseHandler, bot):
        super().__init__(timeout=None)
        self.report_id = report_id
        self.db = db
        self.bot = bot

    @ui.button(label="Начать рассмотрение", style=ButtonStyle.primary, custom_id="start_review", disabled=True)
    async def start_review(self, interaction: discord.Interaction, button: ui.Button):
        """Кнопка отключена после начала рассмотрения"""
        await interaction.response.send_message("✅ Рассмотрение уже начато", ephemeral=True)

    @ui.button(label="Вынести вердикт", style=ButtonStyle.success, custom_id="give_verdict")
    async def give_verdict(self, interaction: discord.Interaction, button: ui.Button):
        """Вынести вердикт по репорту"""
        modal = VerdictModal(self.report_id, self.db, interaction.user, self.bot)
        await interaction.response.send_modal(modal)

    @ui.button(label="Передать другому отделу", style=ButtonStyle.secondary, custom_id="transfer_department")
    async def transfer_department(self, interaction: discord.Interaction, button: ui.Button):
        """Передать репорт другому отделу"""
        modal = TransferDepartmentModal(self.report_id, self.db, interaction.user, self.bot)
        await interaction.response.send_modal(modal)

    @ui.button(label="Закрыть обращение", style=ButtonStyle.danger, custom_id="close_report")
    async def close_report(self, interaction: discord.Interaction, button: ui.Button):
        """Закрыть обращение"""
        await self.close_report_action(interaction)

    async def close_report_action(self, interaction: discord.Interaction):
        """Закрытие репорта"""
        report = await self.db.get_report(self.report_id)
        if not report:
            await interaction.response.send_message("❌ Репорт не найден", ephemeral=True)
            return
        
        await self.db.update_report_status(
            self.report_id, 
            "closed", 
            interaction.user.id,
            interaction.user.display_name
        )
        
        logging_cog = interaction.client.get_cog('Logging')
        if logging_cog:
            await logging_cog.log_report_status(interaction.user, self.report_id, report[8], "closed", report[7])
        
        try:
            user = await self.bot.fetch_user(report[1])
            embed = Embed(
                title=f"📋 Обновление по репорту №{report[0]}",
                description=(
                    f"От: {interaction.user.display_name}\n"
                    f"Новое сообщение в обращении №{report[0]}\n"
                    f"Закрываю Ваше обращение!\n"
                    f"ID модератора: {interaction.user.id}"
                ),
                color=0xFF0000,
                timestamp=datetime.datetime.now()
            )
            await user.send(embed=embed)
        except discord.Forbidden:
            print(f"Не удалось отправить ЛС пользователю {report[1]}")
        except Exception as e:
            print(f"Ошибка при отправке ЛС: {e}")
        
        thread = interaction.channel
        if isinstance(thread.parent, discord.ForumChannel):
            closed_tag = next((tag for tag in thread.parent.available_tags if tag.name == "Закрыто"), None)
            if closed_tag:
                await thread.edit(applied_tags=[closed_tag])
        
        embed = Embed(
            title="✅ Обращение закрыто",
            description=f"Модератор {interaction.user.mention} закрыл обращение Репорт №{report[0]}.",
            color=0x00FF00
        )
        
        for item in self.children:
            item.disabled = True
        await interaction.message.edit(view=self)
        
        await interaction.response.send_message(embed=embed)
        
        try:
            await interaction.channel.edit(archived=True, locked=True)
        except:
            pass

class VerdictModal(ui.Modal, title="Вердикт по репорту"):
    def __init__(self, report_id: int, db: DatabaseHandler, moderator: discord.User, bot):
        super().__init__()
        self.report_id = report_id
        self.db = db
        self.moderator = moderator
        self.bot = bot

    verdict_message = ui.TextInput(
        label="Вердикт",
        placeholder="Введите вердикт по репорту...",
        style=discord.TextStyle.paragraph,
        max_length=1000,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        report = await self.db.get_report(self.report_id)
        if not report:
            await interaction.followup.send("❌ Репорт не найден", ephemeral=True)
            return
        
        try:
            user = await self.bot.fetch_user(report[1])
            embed = Embed(
                title=f"📋 Обновление по репорту №{report[0]}",
                description=(
                    f"От: {self.moderator.display_name}\n"
                    f"Новое сообщение в обращении №{report[0]}\n"
                    f"Вердикт: {self.verdict_message.value}\n"
                    f"ID модератора: {self.moderator.id}"
                ),
                color=0x00FF00,
                timestamp=datetime.datetime.now()
            )
            await user.send(embed=embed)
        except discord.Forbidden:
            print(f"Не удалось отправить ЛС пользователю {report[1]}")
        except Exception as e:
            print(f"Ошибка при отправке ЛС: {e}")
        
        embed = Embed(
            title="✅ Вердикт вынесен",
            description=(
                f"Модератор {self.moderator.mention} вынес вердикт по обращению Репорт №{report[0]}.\n\n"
                f"**Вердикт:** {self.verdict_message.value}"
            ),
            color=0x00FF00,
            timestamp=datetime.datetime.now()
        )
        await interaction.followup.send(embed=embed)

class TransferDepartmentModal(ui.Modal, title="Передача обращения"):
    def __init__(self, report_id: int, db: DatabaseHandler, moderator: discord.User, bot):
        super().__init__()
        self.report_id = report_id
        self.db = db
        self.moderator = moderator
        self.bot = bot

    department = ui.TextInput(
        label="Название отдела",
        placeholder="Введите название отдела...",
        max_length=100,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        await self.db.update_report_status(
            self.report_id, 
            "transferred", 
            self.moderator.id,
            self.moderator.display_name
        )
        
        report = await self.db.get_report(self.report_id)
        if not report:
            await interaction.followup.send("❌ Репорт не найден", ephemeral=True)
            return
        
        logging_cog = interaction.client.get_cog('Logging')
        if logging_cog:
            await logging_cog.log_report_transferred(interaction.user, self.report_id, self.department.value, report[7])
        
        try:
            user = await self.bot.fetch_user(report[1])
            embed = Embed(
                title=f"📋 Обновление по репорту №{report[0]}",
                description=(
                    f"От: {self.moderator.display_name}\n"
                    f"Новое сообщение в обращении №{report[0]}\n"
                    f"Передал ваш репорт команде проекта!\n"
                    f"ID модератора: {self.moderator.id}"
                ),
                color=0xFFA500,
                timestamp=datetime.datetime.now()
            )
            await user.send(embed=embed)
        except discord.Forbidden:
            print(f"Не удалось отправить ЛС пользователю {report[1]}")
        except Exception as e:
            print(f"Ошибка при отправке ЛС: {e}")
        
        thread = interaction.channel
        if isinstance(thread.parent, discord.ForumChannel):
            transferred_tag = next((tag for tag in thread.parent.available_tags if tag.name == "Команде проекта"), None)
            if transferred_tag:
                await thread.edit(applied_tags=[transferred_tag])
        
        embed = Embed(
            title="🔄 Обращение передано",
            description=f"Модератор {self.moderator.mention} передал обращение Репорт №{report[0]} в отдел {self.department.value}.",
            color=0xFFA500,
            timestamp=datetime.datetime.now()
        )
        await interaction.followup.send(embed=embed)

class ReportsView(ui.View):
    def __init__(self, db: DatabaseHandler):
        super().__init__(timeout=None)
        self.db = db
    
    @ui.button(label="Связаться", style=ButtonStyle.primary, custom_id="create_report")
    async def create_report(self, interaction: discord.Interaction, button: ui.Button):
        modal = CreateReportModal(self.db)
        await interaction.response.send_modal(modal)
    
    @ui.button(label="Мои жалобы", style=ButtonStyle.secondary, custom_id="my_reports")
    async def my_reports(self, interaction: discord.Interaction, button: ui.Button):
        reports = await self.db.get_user_reports(interaction.user.id)
        
        if not reports:
            await interaction.response.send_message("📋 У вас нет отправленных репортов", ephemeral=True)
            return
        
        embed = Embed(title="📋 Ваши репорты", color=0xFFA500)
        
        for report in reports[:5]:
            status_info = config.REPORT_STATUS.get(report[8], {"name": "Неизвестно"})
            
            created_at = report[10]
            if isinstance(created_at, str):
                date_str = created_at.split()[0] if ' ' in created_at else created_at
            else:
                date_str = created_at.strftime('%d.%m.%Y') if hasattr(created_at, 'strftime') else 'Неизвестно'
            
            embed.add_field(
                name=f"Репорт #{report[0]} - {status_info['name']}",
                value=f"Сервер: {report[7]}\nДата: {date_str}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class ReportsSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = DatabaseHandler()

    @commands.Cog.listener()
    async def on_ready(self):
        print('✅ ReportsSystem cog loaded')
        
        self.bot.add_view(ReportsView(self.db))
        self.bot.add_view(InitialReportView(0, self.db, self.bot))
        self.bot.add_view(ReportManagementView(0, self.db, self.bot))

async def setup(bot):
    await bot.add_cog(ReportsSystem(bot))
