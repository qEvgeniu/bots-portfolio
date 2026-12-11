from os import getenv
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    
    BOT_TOKEN: str = getenv('BOT_TOKEN')
    
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не найден в .env файле")
    
    DB_PATH: Path = Path("bot.db")
    
    COLORS: dict[str, int] = {
        "success": 0x00FF00,
        "error": 0xFF0000,
        "warning": 0xFFFF00,
        "info": 0x0099FF,
        "report": 0xFFA500,
        "interview": 0x9370DB,
        "private": 0x20B2AA
    }
    
    REPORT_STATUS: dict[str, dict] = {
        "waiting": {"name": "Ожидание", "tag": "Ожидание", "color": 0xFFFF00},
        "in_progress": {"name": "Рассмотрение", "tag": "Рассмотрение", "color": 0x0099FF},
        "transferred": {"name": "Команде проекта", "tag": "Команде проекта", "color": 0xFFA500},
        "closed": {"name": "Закрыто", "tag": "Закрыто", "color": 0x00FF00}
    }
    

    LOG_CHANNELS: dict[str, str] = {
        'reports_logs': 'reports_logs',
        'interviews_logs': 'interviews_logs',
        'private_rooms_logs': 'private_rooms_logs',
        'moderation_logs': 'moderation_logs',
        'system_logs': 'system_logs'
    }

config = Config()
