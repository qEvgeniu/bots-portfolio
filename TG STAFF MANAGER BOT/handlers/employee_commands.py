from aiogram import Router, types
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database import Database
from datetime import datetime
import logging

router = Router()
db = Database()
logger = logging.getLogger(__name__)

def parse_employee_data(text: str):
    """Парсинг данных сотрудника из команды /addsot"""
    try:
        if not text.strip():
            raise ValueError("Пустая команда")
            
        parts = [p.strip() for p in text.split(maxsplit=1)[1].split(',')]
        
        if len(parts) != 6:
            raise ValueError("Нужно 6 параметров через запятую")
            
        position, name, age_str, birth_date_str, timezone, contact = parts
        
        try:
            age = int(age_str)
            if age < 18 or age > 100:
                raise ValueError("Возраст должен быть от 18 до 100 лет")
        except ValueError:
            raise ValueError("Возраст должен быть числом")
        
        try:
            birth_date = datetime.strptime(birth_date_str, "%d.%m.%Y").date()
        except ValueError:
            raise ValueError("Дата должна быть в формате ДД.ММ.ГГГГ")
            
        return {
            'position': position,
            'name': name,
            'age': age,
            'birth_date': birth_date,
            'timezone': timezone,
            'contact': contact
        }
        
    except IndexError:
        raise ValueError("Неверный формат команды. Используйте: /addsot должность, имя, возраст, дата, часовой пояс, контакт")
    except Exception as e:
        raise ValueError(str(e))

@router.message(Command("addsot"))
async def handle_add_employee(message: Message):
    """Обработчик команды добавления сотрудника"""
    try:
        employee_data = parse_employee_data(message.text)
        
        vacancy = db.execute(
            "SELECT quantity FROM vacancies WHERE position = %s AND quantity > 0",
            (employee_data['position'],),
            fetch_one=True
        )
        
        if not vacancy:
            await message.answer(f"❌ Нет вакансий на должность '{employee_data['position']}'")
            return
            
        db.execute(
            "INSERT INTO employees (position, name, age, birth_date, timezone, contact_link, chat_id, user_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (
                employee_data['position'],
                employee_data['name'],
                employee_data['age'],
                employee_data['birth_date'],
                employee_data['timezone'],
                employee_data['contact'],
                message.chat.id,
                message.from_user.id
            )
        )
        
        db.execute(
            "UPDATE vacancies SET quantity = quantity - 1 WHERE position = %s",
            (employee_data['position'],)
        )
        
        await message.answer(
            f"✅ Сотрудник добавлен:\n"
            f"👤 Имя: {employee_data['name']}\n"
            f"💼 Должность: {employee_data['position']}\n"
            f"🎂 Возраст: {employee_data['age']}\n"
            f"📅 Дата рождения: {employee_data['birth_date'].strftime('%d.%m.%Y')}\n"
            f"🕒 Часовой пояс: {employee_data['timezone']}\n"
            f"📞 Контакт: {employee_data['contact']}\n\n"
            f"Осталось вакансий: {vacancy['quantity'] - 1}"
        )
        
    except ValueError as e:
        await message.answer(
            f"❌ Ошибка в команде:\n"
            f"Формат: /addsot должность, имя, возраст, дата(ДД.ММ.ГГГГ), часовой пояс, контакт\n\n"
            f"Пример:\n"
            f"/addsот Модератор, Иван Петров, 25, 15.05.1998, UTC+3, @ivan\n\n"
            f"Ошибка: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Add employee error: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка при добавлении сотрудника")

@router.message(Command("rsot"))
async def cmd_rsot(message: Message):
    """Увольнение сотрудника с интерактивными кнопками"""
    try:
        employees = db.execute(
            "SELECT id, name, position FROM employees WHERE is_active = TRUE",
            fetch_all=True
        )
        
        if not employees:
            await message.answer("📂 Нет активных сотрудников для увольнения")
            return
        
        builder = InlineKeyboardBuilder()
        for emp in employees:
            builder.add(InlineKeyboardButton(
                text=f"{emp['name']} | {emp['position']}",
                callback_data=f"fire_{emp['id']}"
            ))
        builder.adjust(1)
        
        await message.answer(
            "🔴 Кого вы хотели бы уволить?",
            reply_markup=builder.as_markup()
        )
        
    except Exception as e:
        logger.error(f"Employee list error: {e}")
        await message.answer("❌ Ошибка при получении списка сотрудников")

@router.callback_query(lambda c: c.data.startswith('fire_'))
async def process_fire(callback: types.CallbackQuery):
    """Обработка выбора сотрудника для увольнения"""
    employee_id = int(callback.data.split('_')[1])
    
    try:
        employee = db.execute(
            "SELECT name, position FROM employees WHERE id = %s",
            (employee_id,),
            fetch_one=True
        )
        
        if not employee:
            await callback.answer("Сотрудник не найден!")
            return
        
        db.execute(
            "UPDATE employees SET is_active = FALSE WHERE id = %s",
            (employee_id,)
        )
        
        db.execute(
            "UPDATE vacancies SET quantity = quantity + 1 WHERE position = %s",
            (employee['position'],)
        )
        
        await callback.message.edit_text(
            f"✅ Сотрудник {employee['name']} ({employee['position']}) уволен\n"
            f"Вакансия {employee['position']} обновлена"
        )
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Fire employee error: {e}")
        await callback.answer("❌ Ошибка при увольнении")

@router.message(Command("sot"))
async def cmd_list_employees(message: Message):
    """Список всех активных сотрудников"""
    try:
        employees = db.execute(
            "SELECT name, position, age, birth_date, timezone, contact_link "
            "FROM employees WHERE is_active = TRUE ORDER BY name",
            fetch_all=True
        )
        
        if not employees:
            await message.answer("📂 Список сотрудников пуст")
            return
            
        response = ["📋 Список всех сотрудников:\n"]
        for i, emp in enumerate(employees, 1):
            response.append(
                f"{i}. {emp['name']} ({emp['position']})\n"
                f"   🎂 Возраст: {emp['age']}\n"
                f"   📅 Дата рождения: {emp['birth_date']}\n"
                f"   🕒 Часовой пояс: {emp['timezone']}\n"
                f"   📞 Контакт: {emp['contact_link']}\n"
            )
        
        message_text = "\n".join(response)
        if len(message_text) > 4000:
            for part in [message_text[i:i+4000] for i in range(0, len(message_text), 4000)]:
                await message.answer(part)
        else:
            await message.answer(message_text)
            
    except Exception as e:
        logger.error(f"List employees error: {e}")
        await message.answer("❌ Ошибка при получении списка сотрудников")

@router.message(Command("nsot"))
async def cmd_missing_employees(message: Message):
    """Список недостающих должностей с количеством вакансий"""
    try:
        vacancies = db.execute(
            "SELECT position, quantity FROM vacancies WHERE quantity > 0",
            fetch_all=True
        )
        
        if not vacancies:
            await message.answer("✅ Все ключевые должности укомплектованы")
            return
            
        response = ["🚩 Требуются сотрудники:\n"]
        total = 0
        for vac in vacancies:
            response.append(f"• {vac['position']}: {vac['quantity']} вакансий")
            total += vac['quantity']
        
        response.append(f"\nВсего свободных вакансий: {total}")
        await message.answer("\n".join(response))
        
    except Exception as e:
        logger.error(f"Missing employees error: {e}")
        await message.answer("❌ Ошибка при проверке вакансий")

# Обновим обработчик добавления сотрудника для уменьшения вакансий
