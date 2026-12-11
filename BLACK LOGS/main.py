import os
import discord
from bot import LogBot
from config import DISCORD_TOKEN
import asyncio

async def main():
    if not DISCORD_TOKEN:
        print("Ошибка: DISCORD_TOKEN не найден в переменных окружения!")
        print("Создайте файл .env и добавьте: DISCORD_TOKEN=your_token_here")
        return
    
    intents = discord.Intents.all()
    intents.typing = False
    intents.presences = False
    
    bot = LogBot(
        command_prefix='!',
        intents=intents,
        help_command=None
    )
    
    try:
        await bot.start(DISCORD_TOKEN)
    except KeyboardInterrupt:
        print("\nОстановка бота...")
    except Exception as e:
        print(f"Произошла ошибка: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()

if __name__ == "__main__":
    asyncio.run(main())
