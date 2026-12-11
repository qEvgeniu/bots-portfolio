import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN = os.getenv('BOT_TOKEN',0)
    
    VERIFICATION_EMBED = {
        "title": "Получение доступа",
        "description": "Вам необходимо **пройти процесс верификации**, чтобы воспользоваться Discord сервером в полном объеме и **получить доступ** ко всем существующим функциям.\n\nЕсли получить доступ не удается — воспользуйтесь [официальным приложением Discord](https://discord.com/), либо обновите его до последней версии и попробуйте снова.",
        "color": 0x3498db,
        "footer": "Система верификации"
    }
