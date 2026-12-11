from aiogram import Router, types
from aiogram.filters import Command
from aiogram.types import Message, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database import Database
from aiogram.utils.markdown import hbold, hitalic
import logging


router = Router()
db = Database()
logger = logging.getLogger(__name__)

@router.message(Command("add_vacancy"))
async def cmd_add_vacancy(message: Message):
    """Добавление новых вакансий"""
    try:
        args = message.text.split(maxsplit=2)
        if len(args) < 3:
            await message.answer(
                "❌ Неверный формат команды.\n"
                "Используйте: /add_vacancy <должность> <количество>\n"
                "Пример: " + hbold("/add_vacancy Модератор 3"),
                parse_mode="HTML"
            )
            return
        
        position = args[1]
        try:
            quantity = int(args[2])
            if quantity <= 0:
                raise ValueError
        except ValueError:
            await message.answer(
                "❌ Количество должно быть положительным числом\n"
                f"Пример: {hitalic('/add_vacancy Модератор 3')}",
                parse_mode="HTML"
            )
            return

        db.execute(
            "INSERT INTO vacancies (position, quantity) VALUES (%s, %s) "
            "ON DUPLICATE KEY UPDATE quantity = quantity + VALUES(quantity)",
            (position, quantity)
        )
        
        await message.answer(
            f"✅ Добавлено {hbold(str(quantity))} вакансий на должность {hbold(position)}",
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Add vacancy error: {e}")
        await message.answer(
            "❌ Ошибка при добавлении вакансии\n"
            f"Правильный формат: {hitalic('/add_vacancy Должность Количество')}",
            parse_mode="HTML"
        )

@router.message(Command("vacancies"))
async def cmd_list_vacancies(message: Message):
    """Список всех вакансий"""
    vacancies = db.execute(
        "SELECT position, quantity FROM vacancies WHERE quantity > 0 ORDER BY position",
        fetch_all=True
    )
    
    if not vacancies:
        await message.answer("📭 Нет активных вакансий")
        return
    
    response = ["📋 Список вакансий:\n"]
    for vac in vacancies:
        response.append(f"• {vac['position']}: {vac['quantity']} свободных мест")
    
    await message.answer("\n".join(response))
