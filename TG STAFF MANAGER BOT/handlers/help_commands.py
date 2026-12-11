from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder
import logging

router = Router()
logger = logging.getLogger(__name__)

@router.message(Command("help"))
async def cmd_help(message: Message):
    """Показать все доступные команды"""
    help_text = """
<b>📚 Список всех команд бота:</b>

<u>👥 Управление сотрудниками:</u>
/addsot - Добавить сотрудника (формат: должность, имя, возраст, дата рождения, часовой пояс, контакт)
/sot - Список всех сотрудников
/nsot - Список открытых вакансий
/rsot - Уволить сотрудника

<u>📝 Управление вакансиями:</u>
/add_vacancy - Добавить вакансии (формат: должность количество)
/vacancies - Список всех вакансий

<u>⚙ Административные команды:</u>
/ban - Заблокировать пользователя
/unban - Разблокировать пользователя
/kick - Исключить пользователя
/mute - Ограничить отправку сообщений
/unmute - Снять ограничения
/gban - Глобальная блокировка

<u>🔄 Синхронизация:</u>
/sync - Синхронизация с базой данных
/gsync - Глобальная синхронизация

<u>🖥 Сервер:</u>
/server - Установить сервер для чата

<u>❓ Помощь:</u>
/help - Показать это сообщение
"""

    builder = ReplyKeyboardBuilder()
    commands = [
        "/sot", "/nsot", "/addsot",
        "/vacancies", "/help",
        "/ban", "/kick", "/mute"
    ]
    
    for cmd in commands:
        builder.add(KeyboardButton(text=cmd))
    
    builder.adjust(3, 3, 2)

    await message.answer(
        text=help_text,
        parse_mode="HTML",
        reply_markup=builder.as_markup(
            resize_keyboard=True,
            input_field_placeholder="Выберите команду..."
        )
    )
