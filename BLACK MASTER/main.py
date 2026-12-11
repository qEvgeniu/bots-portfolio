import discord
from discord.ext import commands
import logging
import asyncio
import os
from database import Database
from config import BOT_TOKEN

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DiscordBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.messages = True
        intents.guilds = True
        intents.message_content = True
        
        super().__init__(command_prefix='!', intents=intents)
        self.db = Database()

    async def setup_hook(self):
        """Настройка бота при запуске"""
        await self.db.init_db()
        
        await self.load_extension('commands')
        
        try:
            logger.info("Starting command synchronization...")
            synced = await self.tree.sync()
            logger.info(f"Successfully synced {len(synced)} command(s)")
        except Exception as e:
            logger.error(f"Failed to sync commands: {e}")

    async def on_ready(self):
        """Событие при готовности бота"""
        logger.info(f'Bot {self.user} is ready!')
        logger.info(f'Connected to {len(self.guilds)} guilds')
        
        for guild in self.guilds:
            logger.info(f' - {guild.name} (ID: {guild.id})')

    async def on_guild_join(self, guild):
        """Событие при присоединении к серверу"""
        logger.info(f'Joined guild: {guild.name} (ID: {guild.id})')

    async def on_guild_remove(self, guild):
        """Событие при выходе с сервера"""
        logger.info(f'Left guild: {guild.name} (ID: {guild.id})')

async def main():
    """Основная функция запуска бота"""
    if not BOT_TOKEN:
        print("❌ ERROR: Please set your Discord bot token in .env file!")
        print("❌ Open .env file and replace 'your_actual_bot_token_here' with your real bot token!")
        return

    bot = DiscordBot()
    
    try:
        await bot.start(BOT_TOKEN)
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except discord.LoginFailure:
        logger.error("Invalid bot token! Please check your .env file")
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()

if __name__ == '__main__':
    asyncio.run(main())
