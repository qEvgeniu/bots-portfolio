import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DB = os.getenv('MYSQL_DB', 'telegram_bot_db')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', '3306'))
    
    ADMIN_IDS = list(map(int, os.getenv('ADMIN_IDS', '987654321').split(',')))
