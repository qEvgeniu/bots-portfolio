import logging
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from config import Config
from handlers import (
    admin_commands,
    employee_commands,
    sync_commands,
    vacancy_commands,
    help_commands
)

async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    )
    
    bot = Bot(
        token=Config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    dp = Dispatcher()
    
    dp.include_router(admin_commands.router)
    dp.include_router(employee_commands.router)
    dp.include_router(sync_commands.router)
    dp.include_router(vacancy_commands.router)
    dp.include_router(help_commands.router)
    

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
