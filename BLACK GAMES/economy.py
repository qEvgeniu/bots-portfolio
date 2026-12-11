import discord
import datetime
from database import Database
from utils import *
from config_values import EconomyConfig

class EconomySystem:
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db

    async def get_or_create_user(self, user_id, guild_id):
        user = self.db.get_user(user_id, guild_id)
        if not user:
            self.db.execute_query(
                "INSERT OR IGNORE INTO users (user_id, guild_id, balance) VALUES (?, ?, ?)",
                (user_id, guild_id, EconomyConfig.STARTING_BALANCE)
            )
            user = self.db.get_user(user_id, guild_id)
        return user

    async def balance_command(self, interaction: discord.Interaction, user: discord.Member = None):
        target_user = user or interaction.user
        user_data = await self.get_or_create_user(target_user.id, interaction.guild.id)
        
        embed = create_embed(
            f"Баланс {target_user.display_name}",
            f"**Баланс:** {format_money(user_data[2])}",
            0x00ff00
        )
        await interaction.response.send_message(embed=embed)

    async def pay_command(self, interaction: discord.Interaction, amount: int, user: discord.Member):
        if amount <= 0:
            await interaction.response.send_message(embed=error_embed("Сумма должна быть положительной!"))
            return

        from_user_data = await self.get_or_create_user(interaction.user.id, interaction.guild.id)
        to_user_data = await self.get_or_create_user(user.id, interaction.guild.id)

        if from_user_data[2] < amount:
            await interaction.response.send_message(embed=error_embed("Недостаточно средств!"))
            return

        self.db.update_balance(interaction.user.id, interaction.guild.id, -amount)
        self.db.update_balance(user.id, interaction.guild.id, amount)

        self.db.execute_query(
            "INSERT INTO transactions (from_user, to_user, guild_id, amount, type) VALUES (?, ?, ?, ?, ?)",
            (interaction.user.id, user.id, interaction.guild.id, amount, "payment")
        )

        try:
            settings = get_server_settings(self.db, interaction.guild.id)
            if settings and settings[4]:
                log_channel = self.bot.get_channel(int(settings[4]))
                if log_channel:
                    embed = create_embed(
                        "💸 Перевод средств",
                        f"**От:** {interaction.user.mention}\n**Кому:** {user.mention}\n**Сумма:** {format_money(amount)}",
                        0x00ff00
                    )
                    await log_channel.send(embed=embed)
        except Exception as e:
            print(f"Ошибка при логировании перевода: {e}")

        embed = success_embed(f"Вы успешно перевели {format_money(amount)} пользователю {user.mention}")
        await interaction.response.send_message(embed=embed)

    async def reward_command(self, interaction: discord.Interaction):
        user_data = await self.get_or_create_user(interaction.user.id, interaction.guild.id)
        
        now = datetime.datetime.now()
        
        if user_data[3]:
            last_claimed = datetime.datetime.fromisoformat(user_data[3])
            if (now - last_claimed).days < 1:
                await interaction.response.send_message(embed=error_embed("Вы уже получали награду сегодня!"))
                return

        reward_amount = EconomyConfig.DAILY_REWARD
        self.db.update_balance(interaction.user.id, interaction.guild.id, reward_amount)
        self.db.execute_query(
            "UPDATE users SET daily_claimed = ? WHERE user_id = ? AND guild_id = ?",
            (now.isoformat(), interaction.user.id, interaction.guild.id)
        )

        embed = success_embed(f"Вы получили ежедневную награду: {format_money(reward_amount)}!")
        await interaction.response.send_message(embed=embed)

    async def top_balance_command(self, interaction: discord.Interaction):
        result = self.db.execute_query(
            "SELECT user_id, balance FROM users WHERE guild_id = ? ORDER BY balance DESC LIMIT 10",
            (interaction.guild.id,)
        )
        
        if not result:
            await interaction.response.send_message(embed=error_embed("Нет данных для топа!"))
            return

        embed = create_embed("🏆 Топ богатых пользователей", color=0xffd700)
        
        for i, row in enumerate(result, 1):
            user_id, balance = row[0], row[1]
            user = interaction.guild.get_member(user_id)
            username = user.display_name if user else f"Пользователь {user_id}"
            embed.add_field(
                name=f"{i}. {username}",
                value=format_money(balance),
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)

    async def top_active_command(self, interaction: discord.Interaction):
        """Топ активных пользователей по сообщениям и голосовой активности"""
        result = self.db.get_top_active_users(interaction.guild.id, days=7, limit=10)
        
        if not result:
            await interaction.response.send_message(
                embed=error_embed("Пока нет данных об активности пользователей!"),
                ephemeral=True
            )
            return

        embed = create_embed("🏆 Топ активных пользователей", 
                            "Рейтинг основан на активности в чатах и голосовых каналах за последние 7 дней", 
                            color=0xffd700)
        
        for i, row in enumerate(result, 1):
            user_id, activity_count = row[0], row[1]
            user = interaction.guild.get_member(user_id)
            
            if user:
                username = user.display_name
            else:
                username = f"Пользователь {user_id}"
                
            if activity_count >= 100:
                activity_level = "🔥 Очень активный"
            elif activity_count >= 50:
                activity_level = "⭐ Активный" 
            elif activity_count >= 20:
                activity_level = "💫 Средняя активность"
            else:
                activity_level = "🌱 Начинающий"
                
            embed.add_field(
                name=f"{i}. {username}",
                value=f"Активность: {activity_count}\nУровень: {activity_level}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)
