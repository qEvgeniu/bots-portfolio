import discord
import random
from database import Database
from utils import *
from config_values import GamesConfig

class GameSystem:
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db
        self.active_games = {}

    async def get_or_create_user(self, user_id, guild_id):
        user = self.db.get_user(user_id, guild_id)
        if not user:
            self.db.execute_query(
                "INSERT OR IGNORE INTO users (user_id, guild_id, balance) VALUES (?, ?, ?)",
                (user_id, guild_id, 1000)
            )
            user = self.db.get_user(user_id, guild_id)
        return user

    async def check_game_channel(self, interaction):
        settings = get_server_settings(self.db, interaction.guild.id)
        if not settings or not settings[1]:
            return True
        
        if interaction.channel_id != settings[1]:
            game_channel = interaction.guild.get_channel(settings[1])
            if game_channel:
                await interaction.response.send_message(
                    embed=error_embed(f"Игры доступны только в канале {game_channel.mention}!"),
                    ephemeral=True
                )
            return False
        return True

    async def flip_command(self, interaction: discord.Interaction, amount: int, choice: str):
        if not await self.check_game_channel(interaction):
            return

        if amount < GamesConfig.MIN_BET:
            await interaction.response.send_message(embed=error_embed(f"Минимальная ставка: {format_money(GamesConfig.MIN_BET)}!"))
            return

        if amount > GamesConfig.MAX_BET:
            await interaction.response.send_message(embed=error_embed(f"Максимальная ставка: {format_money(GamesConfig.MAX_BET)}!"))
            return

        user_data = await self.get_or_create_user(interaction.user.id, interaction.guild.id)
        if user_data[2] < amount:
            await interaction.response.send_message(embed=error_embed("Недостаточно средств!"))
            return

        result = random.choice(['орел', 'решка'])
        win = (choice.lower() == result)

        embed = create_embed("🎲 Монетка", color=0x00ff00)
        embed.add_field(name="Ваш выбор", value=choice, inline=True)
        embed.add_field(name="Результат", value=result, inline=True)

        if win:
            win_amount = int(amount * GamesConfig.FLIP_WIN_MULTIPLIER)
            self.db.update_balance(interaction.user.id, interaction.guild.id, win_amount)
            embed.add_field(name="Результат", value=f"Вы выиграли {format_money(win_amount)}!", inline=False)
            embed.color = 0x00ff00
        else:
            self.db.update_balance(interaction.user.id, interaction.guild.id, -amount)
            embed.add_field(name="Результат", value=f"Вы проиграли {format_money(amount)}!", inline=False)
            embed.color = 0xff0000

        await interaction.response.send_message(embed=embed)

    async def knd_command(self, interaction: discord.Interaction, amount: int, opponent: discord.Member):
        if not await self.check_game_channel(interaction):
            return

        if amount < GamesConfig.MIN_BET:
            await interaction.response.send_message(embed=error_embed(f"Минимальная ставка: {format_money(GamesConfig.MIN_BET)}!"))
            return

        if amount > GamesConfig.MAX_BET:
            await interaction.response.send_message(embed=error_embed(f"Максимальная ставка: {format_money(GamesConfig.MAX_BET)}!"))
            return

        if opponent.id == interaction.user.id:
            await interaction.response.send_message(embed=error_embed("Нельзя играть против себя!"))
            return

        user1_data = await self.get_or_create_user(interaction.user.id, interaction.guild.id)
        user2_data = await self.get_or_create_user(opponent.id, interaction.guild.id)

        if user1_data[2] < amount or user2_data[2] < amount:
            await interaction.response.send_message(embed=error_embed("У одного из игроков недостаточно средств!"))
            return

        choices = ['камень', 'ножницы', 'бумага']
        bot_choice = random.choice(choices)
        
        embed = create_embed("✂️ Камень-Ножницы-Бумага", color=0x0099ff)
        embed.add_field(name="Ваш противник", value=opponent.mention, inline=True)
        embed.add_field(name="Ставка", value=format_money(amount), inline=True)
        embed.add_field(name="Выбор бота", value=bot_choice, inline=False)
        
        if bot_choice == 'камень':
            result = "Ничья! Деньги возвращены."
        elif bot_choice == 'ножницы':
            win_amount = int(amount * GamesConfig.KND_WIN_MULTIPLIER)
            self.db.update_balance(interaction.user.id, interaction.guild.id, win_amount)
            self.db.update_balance(opponent.id, interaction.guild.id, -amount)
            result = f"Вы выиграли {format_money(win_amount)}!"
            embed.color = 0x00ff00
        else:
            self.db.update_balance(interaction.user.id, interaction.guild.id, -amount)
            self.db.update_balance(opponent.id, interaction.guild.id, amount)
            result = f"Вы проиграли {format_money(amount)}!"
            embed.color = 0xff0000
            
        embed.add_field(name="Результат", value=result, inline=False)
        await interaction.response.send_message(embed=embed)
