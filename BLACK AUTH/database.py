import sqlite3
from datetime import datetime

class Database:
    def __init__(self):
        self.db_file = 'verification.db'
        self.connection = None
        self.connect()
        self.init_tables()
    
    def connect(self):
        """Подключение к SQLite базе данных"""
        try:
            self.connection = sqlite3.connect(self.db_file, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row
            print("✅ Успешное подключение к SQLite базе данных")
        except Exception as e:
            print(f"❌ Ошибка подключения к SQLite: {e}")
    
    def init_tables(self):
        """Создание таблиц если их нет"""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS verification_roles (
                    guild_id INTEGER PRIMARY KEY,
                    role_id INTEGER NOT NULL,
                    channel_id INTEGER NOT NULL,
                    log_channel_id INTEGER NOT NULL DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS verification_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    user_name TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            self.connection.commit()
            cursor.close()
            print("✅ Таблицы базы данных созданы/проверены")
            
        except Exception as e:
            print(f"❌ Ошибка создания таблиц: {e}")
    
    def get_verification_settings(self, guild_id):
        """Получить все настройки верификации для сервера"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT role_id, channel_id, log_channel_id FROM verification_roles WHERE guild_id = ?",
                (guild_id,)
            )
            result = cursor.fetchone()
            cursor.close()
            if result:
                return dict(result)
            return None
        except Exception as e:
            print(f"❌ Ошибка получения настроек: {e}")
            return None
    
    def set_verification_settings(self, guild_id, role_id, channel_id, log_channel_id):
        """Установить настройки верификации для сервера"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """INSERT OR REPLACE INTO verification_roles 
                   (guild_id, role_id, channel_id, log_channel_id) 
                   VALUES (?, ?, ?, ?)""",
                (guild_id, role_id, channel_id, log_channel_id)
            )
            self.connection.commit()
            cursor.close()
            print(f"✅ Настройки сохранены для сервера {guild_id}")
            return True
        except Exception as e:
            print(f"❌ Ошибка установки настроек: {e}")
            return False
    
    def get_all_servers(self):
        """Получить все сервера из базы"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT guild_id, role_id, channel_id, log_channel_id FROM verification_roles")
            results = cursor.fetchall()
            cursor.close()
            return [dict(row) for row in results]
        except Exception as e:
            print(f"❌ Ошибка получения серверов: {e}")
            return []
    
    def add_verification_log(self, guild_id, user_id, user_name, action, details=None):
        """Добавить запись в лог верификации"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT INTO verification_logs (guild_id, user_id, user_name, action, details) VALUES (?, ?, ?, ?, ?)",
                (guild_id, user_id, user_name, action, details)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Exception as e:
            print(f"❌ Ошибка записи лога: {e}")
            return False
    
    def get_server_logs(self, guild_id, limit=50):
        """Получить логи для конкретного сервера"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT * FROM verification_logs WHERE guild_id = ? ORDER BY timestamp DESC LIMIT ?",
                (guild_id, limit)
            )
            results = cursor.fetchall()
            cursor.close()
            return [dict(row) for row in results]
        except Exception as e:
            print(f"❌ Ошибка получения логов: {e}")
            return []
    
    def get_server_info(self, guild_id):
        """Получить информацию о сервере"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM verification_roles WHERE guild_id = ?", (guild_id,))
            result = cursor.fetchone()
            cursor.close()
            return dict(result) if result else None
        except Exception as e:
            print(f"❌ Ошибка получения информации о сервере: {e}")
            return None
