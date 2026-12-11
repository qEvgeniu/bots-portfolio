from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, KeyboardButton
from aiogram.methods import (
    BanChatMember,
    UnbanChatMember,
    RestrictChatMember,
    DeleteMessage
)
from aiogram.fsm.context import FSMContext
from datetime import datetime, timedelta
from config import Config
from database import Database
import logging

router = Router()
db = Database()
logger = logging.getLogger(__name__)

async def is_admin(message: Message) -> bool:
    """Проверка прав администратора"""
    if message.from_user.id not in Config.ADMIN_IDS:
        await message.answer("⛔ У вас нет прав для выполнения этой команды")
        return False
    return True

@router.message(Command("kick"))
async def cmd_kick(message: Message):
    """Кикнуть пользователя"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    try:
        await message.chat.ban(
            user_id=message.reply_to_message.from_user.id,
            revoke_messages=True
        )
        await message.answer(f"👢 Пользователь {message.reply_to_message.from_user.full_name} исключен")
    except Exception as e:
        logger.error(f"Kick error: {e}")
        await message.answer("❌ Ошибка при исключении пользователя")

@router.message(Command("ban"))
async def cmd_ban(message: Message):
    """Забанить пользователя"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    user_id = message.reply_to_message.from_user.id
    reason = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else "Не указана"
    
    try:
        await message.chat.ban(user_id=user_id)
        db.execute(
            "INSERT INTO banned_users (user_id, chat_id, ban_reason) VALUES (%s, %s, %s)",
            (user_id, message.chat.id, reason)
        )
        await message.answer(
            f"🔨 Пользователь {message.reply_to_message.from_user.full_name} заблокирован\n"
            f"📝 Причина: {reason}"
        )
    except Exception as e:
        logger.error(f"Ban error: {e}")
        await message.answer("❌ Ошибка при блокировке пользователя")

@router.message(Command("unban"))
async def cmd_unban(message: Message):
    """Разбанить пользователя"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    user_id = message.reply_to_message.from_user.id
    
    try:
        await message.chat.unban(user_id=user_id)
        db.execute(
            "DELETE FROM banned_users WHERE user_id = %s AND chat_id = %s",
            (user_id, message.chat.id)
        )
        await message.answer(f"🔓 Пользователь {message.reply_to_message.from_user.full_name} разблокирован")
    except Exception as e:
        logger.error(f"Unban error: {e}")
        await message.answer("❌ Ошибка при разблокировке пользователя")

@router.message(Command("mute"))
async def cmd_mute(message: Message):
    """Замутить пользователя"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    args = message.text.split()
    user_id = message.reply_to_message.from_user.id
    duration = 60
    
    if len(args) > 1:
        try:
            duration = int(args[1]) * 60
        except ValueError:
            pass
    
    until_date = datetime.now() + timedelta(minutes=duration)
    
    try:
        await message.chat.restrict(
            user_id=user_id,
            permissions=F.chat_permissions(can_send_messages=False),
            until_date=until_date
        )
        db.execute(
            "INSERT INTO muted_users (user_id, chat_id, until) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE until = VALUES(until)",
            (user_id, message.chat.id, until_date)
        )
        await message.answer(
            f"🔇 Пользователь {message.reply_to_message.from_user.full_name} замьючен\n"
            f"⏳ До: {until_date.strftime('%Y-%m-%d %H:%M')}"
        )
    except Exception as e:
        logger.error(f"Mute error: {e}")
        await message.answer("❌ Ошибка при мьюте пользователя")

@router.message(Command("unmute"))
async def cmd_unmute(message: Message):
    """Размутить пользователя"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    user_id = message.reply_to_message.from_user.id
    
    try:
        await message.chat.restrict(
            user_id=user_id,
            permissions=F.chat_permissions(can_send_messages=True)
        )
        db.execute(
            "DELETE FROM muted_users WHERE user_id = %s AND chat_id = %s",
            (user_id, message.chat.id)
        )
        await message.answer(f"🔊 Пользователь {message.reply_to_message.from_user.full_name} размьючен")
    except Exception as e:
        logger.error(f"Unmute error: {e}")
        await message.answer("❌ Ошибка при размьюте пользователя")

@router.message(Command("gban"))
async def cmd_gban(message: Message):
    """Глобальный бан пользователя"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    user_id = message.reply_to_message.from_user.id
    reason = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else "Не указана"
    
    try:
        db.execute(
            "INSERT INTO banned_users (user_id, is_global, ban_reason) VALUES (%s, TRUE, %s) "
            "ON DUPLICATE KEY UPDATE is_global = TRUE, ban_reason = VALUES(ban_reason)",
            (user_id, reason)
        )
        await message.answer(
            f"🌐 Пользователь {message.reply_to_message.from_user.full_name} глобально заблокирован\n"
            f"📝 Причина: {reason}"
        )
    except Exception as e:
        logger.error(f"Global ban error: {e}")
        await message.answer("❌ Ошибка при глобальной блокировке пользователя")

@router.message(Command("ungban"))
async def cmd_ungban(message: Message):
    """Снять глобальный бан"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    user_id = message.reply_to_message.from_user.id
    
    try:
        db.execute(
            "UPDATE banned_users SET is_global = FALSE WHERE user_id = %s",
            (user_id,)
        )
        await message.answer(f"🌐 С пользователя {message.reply_to_message.from_user.full_name} снят глобальный бан")
    except Exception as e:
        logger.error(f"Global unban error: {e}")
        await message.answer("❌ Ошибка при снятии глобального бана")

@router.message(Command("del"))
async def cmd_delete(message: Message):
    """Удалить сообщение"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение")
        return
    
    try:
        await message.reply_to_message.delete()
        await message.delete()
    except Exception as e:
        logger.error(f"Delete message error: {e}")
        await message.answer("❌ Ошибка при удалении сообщения")

@router.message(Command("warn"))
async def cmd_warn(message: Message):
    """Выдать предупреждение"""
    if not await is_admin(message):
        return
    
    if not message.reply_to_message:
        await message.answer("ℹ Команда должна быть ответом на сообщение пользователя")
        return
    
    user_id = message.reply_to_message.from_user.id
    reason = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else "Не указана"
    
    try:
        await message.answer(
            f"⚠ Пользователь {message.reply_to_message.from_user.full_name} получил предупреждение\n"
            f"📝 Причина: {reason}"
        )
    except Exception as e:
        logger.error(f"Warn error: {e}")
        await message.answer("❌ Ошибка при выдаче предупреждения")

@router.message(Command("add_admin"))
async def cmd_add_admin(message: Message):
    if not db.is_superadmin(message.from_user.id):
        return await message.answer("❌ Только суперадминистратор может добавлять администраторов")
    
    db.add_admin(
        user_id=message.reply_to_message.from_user.id,
        username=message.reply_to_message.from_user.username,
        full_name=message.reply_to_message.from_user.full_name,
        added_by=message.from_user.id
    )
    await message.answer("✅ Администратор добавлен")
