import discord
from discord.ext import commands
from discord import ui, ButtonStyle, Embed, PermissionOverwrite
import os
from dotenv import load_dotenv
from database.db_handler import DatabaseHandler
import datetime

load_dotenv()

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)
db = DatabaseHandler()

class PrivateRoomSettingsView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        
    @ui.select(
        placeholder="🎛️ Выберите действие для настройки комнаты...",
        options=[
            discord.SelectOption(
                label="✏️ Изменить название приватной комнаты",
                value="rename",
                description="Изменить название вашей приватной комнаты"
            ),
            discord.SelectOption(
                label="👥 Установить лимит пользователей",
                value="set_limit", 
                description="Установить максимальное количество пользователей"
            ),
            discord.SelectOption(
                label="✅ Выдать доступ к приватной комнате",
                value="grant_access",
                description="Выдать доступ конкретному пользователю"
            ),
            discord.SelectOption(
                label="❌ Забрать доступ к приватной комнате", 
                value="revoke_access",
                description="Забрать доступ у конкретного пользователя"
            ),
            discord.SelectOption(
                label="🔒 Закрыть приватную комнату для всех",
                value="close_room",
                description="Закрыть комнату для всех пользователей"
            ),
            discord.SelectOption(
                label="🔓 Открыть приватную комнату для всех",
                value="open_room", 
                description="Открыть комнату для всех пользователей"
            ),
            discord.SelectOption(
                label="🔇 Отключить пользователю микрофон",
                value="mute_user",
                description="Отключить микрофон конкретному пользователю"
            ),
            discord.SelectOption(
                label="🔊 Включить пользователю микрофон",
                value="unmute_user",
                description="Включить микрофон конкретному пользователю"
            ),
            discord.SelectOption(
                label="👢 Выгнать пользователя из приватной комнаты",
                value="kick_user",
                description="Выгнать пользователя из вашей комнаты"
            ),
            discord.SelectOption(
                label="👑 Назначить нового владельца приватной комнаты",
                value="transfer_ownership", 
                description="Передать права владельца другому пользователю"
            ),
            discord.SelectOption(
                label="🗑️ Удалить приватную комнату",
                value="delete_room",
                description="Полностью удалить приватную комнату"
            )
        ],
        custom_id="private_room_settings_select"
    )
    async def settings_select(self, interaction: discord.Interaction, select: ui.Select):
        db = DatabaseHandler()
        room = await db.get_private_room_by_owner(interaction.user.id)
        
        if not room:
            await interaction.response.send_message(
                "❌ У вас нет приватной комнаты! Создайте комнату в канале приватных комнат.",
                ephemeral=True
            )
            return
        
        voice_channel_id = room[2]
        value = select.values[0]
        
        from cogs.private_rooms import (
            RenameRoomModal, SetLimitModal, UserSelectModal, ConfirmDeleteView
        )
        
        if value == "rename":
            modal = RenameRoomModal(voice_channel_id)
            await interaction.response.send_modal(modal)
            
        elif value == "set_limit":
            modal = SetLimitModal(voice_channel_id)
            await interaction.response.send_modal(modal)
            
        elif value == "grant_access":
            modal = UserSelectModal(voice_channel_id, "grant_access")
            await interaction.response.send_modal(modal)
            
        elif value == "revoke_access":
            modal = UserSelectModal(voice_channel_id, "revoke_access")
            await interaction.response.send_modal(modal)
            
        elif value == "close_room":
            voice_channel = interaction.guild.get_channel(voice_channel_id)
            if voice_channel:
                overwrite = PermissionOverwrite(connect=False)
                await voice_channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
                await interaction.response.send_message("🔒 Комната закрыта для всех", ephemeral=True)
            
        elif value == "open_room":
            voice_channel = interaction.guild.get_channel(voice_channel_id)
            if voice_channel:
                overwrite = PermissionOverwrite(connect=True)
                await voice_channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
                await interaction.response.send_message("🔓 Комната открыта для всех", ephemeral=True)
            
        elif value == "mute_user":
            modal = UserSelectModal(voice_channel_id, "mute")
            await interaction.response.send_modal(modal)
            
        elif value == "unmute_user":
            modal = UserSelectModal(voice_channel_id, "unmute")
            await interaction.response.send_modal(modal)
            
        elif value == "kick_user":
            modal = UserSelectModal(voice_channel_id, "kick")
            await interaction.response.send_modal(modal)
            
        elif value == "transfer_ownership":
            modal = UserSelectModal(voice_channel_id, "transfer_ownership")
            await interaction.response.send_modal(modal)
            
        elif value == "delete_room":
            confirm_view = ConfirmDeleteView(voice_channel_id, interaction.user.id)
            await interaction.response.send_message(
                "⚠️ Вы уверены, что хотите удалить приватную комнату? Это действие нельзя отменить!",
                view=confirm_view,
                ephemeral=True
            )

@bot.event
async def on_ready():
    print(f'✅ Бот {bot.user} готов к работе!')
    print(f'📊 Серверов: {len(bot.guilds)}')
    await db.init_db()
    
    await register_persistent_views()
    
    await load_cogs()

async def register_persistent_views():
    """Регистрация всех постоянных View для работы после перезагрузки"""
    try:
        bot.add_view(PrivateRoomSettingsView())
        
        from cogs.private_rooms import PrivateRoomView
        from cogs.reports_system import ReportsView, InitialReportView, ReportManagementView
        from cogs.interviews import InterviewView, InterviewSettingsView
        
        bot.add_view(PrivateRoomView(db, bot))
        
        bot.add_view(ReportsView(db))
        bot.add_view(InitialReportView(0, db, bot))
        bot.add_view(ReportManagementView(0, db, bot))
        
        bot.add_view(InterviewView())
        
        print("✅ Все постоянные View зарегистрированы")
    except Exception as e:
        print(f"❌ Ошибка при регистрации View: {e}")

async def load_cogs():
    """Загрузка всех когов"""
    cogs = [
        'cogs.reports_system',
        'cogs.interviews', 
        'cogs.private_rooms',
        'cogs.sync',
        'cogs.logging'
    ]
    
    for cog in cogs:
        try:
            await bot.load_extension(cog)
            print(f'✅ {cog} loaded')
        except Exception as e:
            print(f'❌ Ошибка загрузки {cog}: {e}')

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_private_category(ctx, category: discord.CategoryChannel = None):
    """Настройка категории для приватных комнат"""
    if category is None:
        if isinstance(ctx.channel, discord.TextChannel) and ctx.channel.category:
            category = ctx.channel.category
        else:
            await ctx.send("❌ Укажите категорию или выполните команду в текстовом канале внутри категории")
            return
    
    await db.set_channel_config('private_rooms_category', category.id, ctx.guild.id)
    await ctx.send(f"✅ Категория {category.mention} настроена для приватных комнат!")

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_private_rooms(ctx):
    """Настройка канала для создания приватных комнат"""
    from cogs.private_rooms import PrivateRoomView
    
    await db.set_channel_config('private_rooms_channel', ctx.channel.id, ctx.guild.id)
    
    try:
        await ctx.channel.purge(limit=100)
    except:
        pass
    
    embed = discord.Embed(
        title="🔒 Приватные комнаты",
        description=(
            "Вы можете создать собственную приватную комнату с необходимым названием, "
            "а впоследствии гибко настроить в соответствии с имеющимся функционалом.\n\n"
            "**Нажмите кнопку ниже, чтобы создать приватную комнату:**"
        ),
        color=0x20B2AA
    )
    
    view = PrivateRoomView(db, bot)
    
    await ctx.send(embed=embed, view=view)

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_private_settings(ctx):
    """Настройка канала для управления приватными комнатами"""
    await db.set_channel_config('private_rooms_settings', ctx.channel.id, ctx.guild.id)
    
    try:
        await ctx.channel.purge(limit=100)
    except:
        pass
    
    embed = discord.Embed(
        title="Настройка приватной комнаты",
        description=(
            "Вы можете **настроить** созданную **приватную комнату в соответствии с доступным функционалом**. "
            "Чтобы это сделать воспользуйтесь меню под сообщением."
        ),
        color=0x20B2AA
    )
    
    view = PrivateRoomSettingsView()
    
    await ctx.send(embed=embed, view=view)

@bot.command()
@commands.has_permissions(administrator=True)
async def set_forum(ctx, forum: discord.ForumChannel):
    """Быстрая настройка форума для репортов"""
    await db.set_channel_config('reports_forum', forum.id, ctx.guild.id)
    
    required_tags = ["Ожидание", "Рассмотрение", "Команде проекта", "Закрыто"]
    
    for tag_name in required_tags:
        if not any(tag.name == tag_name for tag in forum.available_tags):
            await forum.create_tag(name=tag_name)
    
    await ctx.send(f"✅ Форум {forum.mention} настроен для репортов!")

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_reports(ctx):
    """Настройка канала репортов"""
    await db.set_channel_config('reports_channel', ctx.channel.id, ctx.guild.id)
    
    embed = discord.Embed(
        title="Репорт",
        description=(
            f"Вы можете **связаться с модераторами и администраторами** при возникновении "
            "всевозможных проблем: начиная от обычных вопросов, заканчивая жалобами на пользователей.\n\n"
        ),
        color=0xFFA500
    )
    
    from cogs.reports_system import ReportsView
    view = ReportsView(db)
    
    await ctx.send(embed=embed, view=view)
    await ctx.send("✅ Система репортов настроена!")

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_interviews(ctx):
    """Настройка канала обзвонов"""
    await db.set_channel_config('interviews_channel', ctx.channel.id, ctx.guild.id)
    
    embed = discord.Embed(
        title="🎯 Обзвон",
        description=(
            "Вы можете создать специальную категорию со всеми необходимыми каналами "
            "и требуемым функционалом для удобного проведения обзвонов."
        ),
        color=0x9370DB
    )
    
    from cogs.interviews import InterviewView
    view = InterviewView()
    
    await ctx.send(embed=embed, view=view)
    await ctx.send("✅ Система обзвонов настроена!")

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_all_logs(ctx):
    """Быстрая настройка всех логов в текущем канале"""
    from config import config
    
    for log_type in config.LOG_CHANNELS.values():
        await db.set_log_channel(log_type, ctx.channel.id, ctx.guild.id)
    
    await ctx.send("✅ Все логи настроены в текущем канале")

@bot.command()
@commands.has_permissions(administrator=True)
async def show_config(ctx):
    """Показать текущую конфигурацию"""
    reports_channel_id = await db.get_channel_config('reports_channel', ctx.guild.id)
    reports_forum_id = await db.get_channel_config('reports_forum', ctx.guild.id)
    interviews_channel_id = await db.get_channel_config('interviews_channel', ctx.guild.id)
    private_rooms_channel_id = await db.get_channel_config('private_rooms_channel', ctx.guild.id)
    private_rooms_settings_id = await db.get_channel_config('private_rooms_settings', ctx.guild.id)
    private_rooms_category_id = await db.get_channel_config('private_rooms_category', ctx.guild.id)
    
    embed = discord.Embed(title="⚙️ Текущая конфигурация", color=0x0099ff)
    
    channels_config = {
        "Категория приватных комнат": private_rooms_category_id,
        "Канал создания приватных комнат": private_rooms_channel_id,
        "Канал настройки приватных комнат": private_rooms_settings_id,
        "Канал репортов": reports_channel_id,
        "Форум репортов": reports_forum_id,
        "Канал обзвонов": interviews_channel_id,
    }
    
    for name, channel_id in channels_config.items():
        if channel_id:
            channel = ctx.guild.get_channel(channel_id)
            if channel:
                embed.add_field(name=name, value=f"{channel.mention} (`{channel.id}`)", inline=False)
            else:
                embed.add_field(name=name, value=f"❌ Канал не найден (`{channel_id}`)", inline=False)
        else:
            embed.add_field(name=name, value="❌ Не настроен", inline=False)
    
    await ctx.send(embed=embed)

@bot.command()
async def test(ctx):
    await ctx.send('✅ Бот работает!')

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("❌ Команда не найдена")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ У вас недостаточно прав для выполнения этой команды")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Неверные аргументы команды")
    else:
        await ctx.send(f"❌ Произошла ошибка: {str(error)}")

if __name__ == "__main__":
    bot.run(os.getenv('BOT_TOKEN'))
