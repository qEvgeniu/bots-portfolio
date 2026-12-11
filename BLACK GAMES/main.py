import discord
from discord import app_commands
from config import Config
from database import Database
from economy import EconomySystem
from games import GameSystem
from roles import RoleSystem, RoleReviewView
from activity_tracker import ActivityTracker
from utils import *

class EconomyBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.voice_states = True
        super().__init__(intents=intents)
        
        self.tree = app_commands.CommandTree(self)
        self.db = Database()
        self.economy = EconomySystem(self, self.db)
        self.games = GameSystem(self, self.db)
        self.roles = RoleSystem(self, self.db)
        self.activity_tracker = ActivityTracker(self, self.db)

    async def setup_hook(self):
        self.add_view(RoleReviewView(0, 0, "", "", self.db, self))
        await self.tree.sync()
        print("Команды синхронизированы")

    async def on_ready(self):
        print(f'Бот {self.user} запущен!')

    async def on_message(self, message):
        """Отслеживание сообщений"""
        await self.activity_tracker.track_message(message)

    async def on_voice_state_update(self, member, before, after):
        """Отслеживание голосовой активности"""
        if before.channel is None and after.channel is not None:
            await self.activity_tracker.track_voice_join(member, after.channel)
        
        elif before.channel is not None and after.channel is None:
            await self.activity_tracker.track_voice_leave(member, before.channel)
        
        elif before.channel is not None and after.channel is not None and before.channel != after.channel:
            await self.activity_tracker.track_voice_leave(member, before.channel)
            await self.activity_tracker.track_voice_join(member, after.channel)

bot = EconomyBot()

@bot.tree.command(name="balance", description="Показать баланс пользователя")
async def balance(interaction: discord.Interaction, user: discord.Member = None):
    await bot.economy.balance_command(interaction, user)

@bot.tree.command(name="pay", description="Передать деньги пользователю")
@app_commands.describe(amount="Сумма для перевода", user="Пользователь")
async def pay(interaction: discord.Interaction, amount: int, user: discord.Member):
    await bot.economy.pay_command(interaction, amount, user)

@bot.tree.command(name="reward", description="Получить ежедневную награду")
async def reward(interaction: discord.Interaction):
    await bot.economy.reward_command(interaction)

@bot.tree.command(name="top_balance", description="Топ богатых пользователей")
async def top_balance(interaction: discord.Interaction):
    await bot.economy.top_balance_command(interaction)

@bot.tree.command(name="top_active", description="Топ активных пользователей")
async def top_active(interaction: discord.Interaction):
    await bot.economy.top_active_command(interaction)

@bot.tree.command(name="flip", description="Подбросить монетку")
@app_commands.describe(amount="Ставка", choice="Орел или решка")
@app_commands.choices(choice=[
    app_commands.Choice(name="Орел", value="орел"),
    app_commands.Choice(name="Решка", value="решка")
])
async def flip(interaction: discord.Interaction, amount: int, choice: app_commands.Choice[str]):
    await bot.games.flip_command(interaction, amount, choice.value)

@bot.tree.command(name="knd", description="Камень-ножницы-бумага")
@app_commands.describe(amount="Ставка", opponent="Противник")
async def knd(interaction: discord.Interaction, amount: int, opponent: discord.Member):
    await bot.games.knd_command(interaction, amount, opponent)

@bot.tree.command(name="role_create", description="Создать персональную роль")
@app_commands.describe(name="Название роли", color="Цвет в HEX формате (например, #FF0000)")
async def role_create(interaction: discord.Interaction, name: str, color: str):
    await bot.roles.role_create_command(interaction, name, color)

@bot.tree.command(name="role_info", description="Информация о вашей роли")
async def role_info(interaction: discord.Interaction):
    await bot.roles.role_info_command(interaction)

@bot.tree.command(name="role_inv", description="Ваш инвентарь ролей")
async def role_inv(interaction: discord.Interaction):
    await bot.roles.role_inv_command(interaction)

@bot.tree.command(name="role_manage", description="Управление вашей ролью")
async def role_manage(interaction: discord.Interaction):
    await bot.roles.role_manage_command(interaction)

@bot.tree.command(name="role_shop", description="Магазин ролей")
async def role_shop(interaction: discord.Interaction):
    await bot.roles.role_shop_command(interaction)

@bot.tree.command(name="my_activity", description="Показать вашу статистику активности")
async def my_activity(interaction: discord.Interaction):
    """Показать статистику активности пользователя"""
    try:
        today_count = bot.db.get_user_activity_count(interaction.user.id, interaction.guild.id, days=1)
        week_count = bot.db.get_user_activity_count(interaction.user.id, interaction.guild.id, days=7)
        month_count = bot.db.get_user_activity_count(interaction.user.id, interaction.guild.id, days=30)
        
        if week_count >= 100:
            level = "🔥 Мастер общения"
            level_emoji = "🔥"
        elif week_count >= 50:
            level = "⭐ Активный участник" 
            level_emoji = "⭐"
        elif week_count >= 20:
            level = "💫 Регулярный посетитель"
            level_emoji = "💫"
        else:
            level = "🌱 Новый участник"
            level_emoji = "🌱"
            
        embed = create_embed(
            f"{level_emoji} Ваша активность на сервере",
            f"**Уровень активности:** {level}\n",
            color=0x00ff00
        )
        
        embed.add_field(name="📊 Сегодня", value=f"{today_count} активностей", inline=True)
        embed.add_field(name="📈 За неделю", value=f"{week_count} активностей", inline=True)
        embed.add_field(name="📅 За месяц", value=f"{month_count} активностей", inline=True)
        
        if week_count < 20:
            embed.add_field(
                name="💡 Совет", 
                value="Будьте активнее в чатах и голосовых каналах чтобы подняться в рейтинге!",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    except Exception as e:
        await interaction.response.send_message(
            embed=error_embed("Ошибка при получении статистики активности"),
            ephemeral=True
        )

@bot.tree.command(name="setup_server", description="Настройка сервера для бота (только для администраторов)")
@app_commands.describe(
    game_channel="Канал для игр",
    role_review_channel="Канал для модерации ролей", 
    economy_log_channel="Канал для логов экономики",
    role_log_channel="Канал для логов ролей"
)
async def setup_server(
    interaction: discord.Interaction,
    game_channel: discord.TextChannel,
    role_review_channel: discord.TextChannel,
    economy_log_channel: discord.TextChannel,
    role_log_channel: discord.TextChannel
):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(embed=error_embed("Только администраторы могут настраивать сервер!"), ephemeral=True)
        return

    try:
        moderator_roles = []
        for role in interaction.guild.roles:
            if role.permissions.manage_roles or role.permissions.administrator:
                moderator_roles.append(role.id)
        
        bot.db.execute_query(
            """INSERT OR REPLACE INTO server_settings 
            (guild_id, game_channel_id, role_review_channel_id, moderator_role_ids, economy_log_channel_id, role_log_channel_id)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                interaction.guild.id,
                game_channel.id,
                role_review_channel.id,
                ','.join(map(str, moderator_roles)),
                economy_log_channel.id,
                role_log_channel.id
            )
        )

        embed = success_embed(
            f"Сервер успешно настроен!\n\n"
            f"**Канал для игр:** {game_channel.mention}\n"
            f"**Канал для модерации ролей:** {role_review_channel.mention}\n"
            f"**Канал логов экономики:** {economy_log_channel.mention}\n"
            f"**Канал логов ролей:** {role_log_channel.mention}\n\n"
            f"Автоматически добавлены роли с правами управления ролями как модераторы."
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    except Exception as e:
        await interaction.response.send_message(embed=error_embed(f"Ошибка при настройке сервера: {str(e)}"), ephemeral=True)

if __name__ == "__main__":
    bot.run(Config.TOKEN)
