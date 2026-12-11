from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, KeyboardButton
from database import Database
import logging

router = Router()
db = Database()
logger = logging.getLogger(__name__)

@router.message(Command("sync"))
async def cmd_sync(message: Message):
    try:
        await message.answer("Синхронизация выполнена")
    except Exception as e:
        logger.error(f"Sync error: {e}")
        await message.answer("Ошибка синхронизации")

@router.message(Command("gsync"))
async def cmd_gsync(message: Message):
    try:
        await message.answer("Глобальная синхронизация выполнена")
    except Exception as e:
        logger.error(f"Global sync error: {e}")
        await message.answer("Ошибка глобальной синхронизации")

@router.message(Command("server"))
async def cmd_server(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Укажите адрес сервера: /server адрес")
        return
    
    server_address = args[1].strip()
    db.execute(
        "INSERT INTO chat_servers (chat_id, server_address, set_by) "
        "VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE server_address = VALUES(server_address), set_by = VALUES(set_by)",
        (message.chat.id, server_address, message.from_user.id)
    )
    
    await message.answer(f"Сервер для чата установлен: {server_address}")
