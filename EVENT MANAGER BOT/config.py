from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()


TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "Не найден DISCORD_TOKEN. Создай файл .env рядом с main.py и добавь строку:\n"
        "DISCORD_TOKEN=твой_токен"
    )


GUILD_ID = 
AUTH_CHANNEL_ID = 
RULES_CHANNEL_ID = 
TASKS_CHANNEL_ID = 
STAFF_CHANNEL_ID = 
LOG_CHANNEL_ID = 


STAFF_ROLE_IDS =


def _parse_ids(raw) -> set[int]:
    """Число | строка 'a,b,c' | кортеж | список → set[int]."""
    if raw is None:
        return set()
    if isinstance(raw, int):
        return {raw}
    if isinstance(raw, (list, tuple, set)):
        return {int(x) for x in raw}
    parts = [str(p).strip() for p in str(raw).split(",")]
    return {int(p) for p in parts if p}


STAFF_ROLE_IDS: set[int] = _parse_ids(STAFF_ROLE_IDS)


DEPARTMENTS = {
    "moderator": {"id": 123456789, "label": "Модератор (Discord)",     "emoji": "🛡️"},
    "admin":     {"id": 123456789, "label": "Администратор",            "emoji": "👑"},
    "tester":    {"id": 123456789, "label": "Тестировщик",              "emoji": "🧪"},
    "tech":      {"id": 123456789, "label": "Технический специалист",   "emoji": "🔧"},
}


ANSWER_TIMEOUT = 60


COLOR_MAIN = 0xC0392B
COLOR_OK = 0x2ECC71
COLOR_ERR = 0xE74C3C
COLOR_INFO = 0x3498DB
