# config.py
from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()

# --- Токен ---
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "Не найден DISCORD_TOKEN. Создай файл .env рядом с main.py и добавь строку:\n"
        "DISCORD_TOKEN=твой_токен"
    )

# --- Сервер ---
GUILD_ID = 1552027107884933170

# --- Каналы ---
AUTH_CHANNEL_ID = 1552054472476463165
RULES_CHANNEL_ID = 1552038676031217665
TASKS_CHANNEL_ID = 1552054630781948024
STAFF_CHANNEL_ID = 1552054725833134162
LOG_CHANNEL_ID = 1552060646932357120

# --- Роли руководства ---
STAFF_ROLE_IDS = 1552033610641707048, 1552033765923225731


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

# --- Отделы ---
DEPARTMENTS = {
    "moderator": {"id": 1552034871218802858, "label": "Модератор (Discord)",     "emoji": "🛡️"},
    "admin":     {"id": 1552035013959360532, "label": "Администратор",            "emoji": "👑"},
    "tester":    {"id": 1552035207333543946, "label": "Тестировщик",              "emoji": "🧪"},
    "tech":      {"id": 1552035366758776912, "label": "Технический специалист",   "emoji": "🔧"},
}

# --- Время на ответ (сек) ---
ANSWER_TIMEOUT = 60

# --- Цвета эмбедов ---
COLOR_MAIN = 0xC0392B
COLOR_OK = 0x2ECC71
COLOR_ERR = 0xE74C3C
COLOR_INFO = 0x3498DB