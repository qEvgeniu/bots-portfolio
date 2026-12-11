import sqlite3
import logging
from datetime import datetime
from config_values import EconomyConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.connection = sqlite3.connect('economy_bot.db', check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.init_tables()

    def init_tables(self):
        cursor = self.connection.cursor()
        
        try:
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT,
                    guild_id BIGINT,
                    balance BIGINT DEFAULT 1000,
                    daily_claimed TEXT,
                    PRIMARY KEY (user_id, guild_id)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    from_user BIGINT,
                    to_user BIGINT,
                    guild_id BIGINT,
                    amount BIGINT,
                    type VARCHAR(50),
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS personal_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id BIGINT,
                    guild_id BIGINT,
                    role_id BIGINT,
                    role_name VARCHAR(100),
                    role_color VARCHAR(7),
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME,
                    status TEXT DEFAULT 'pending',
                    shared_with TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS role_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id BIGINT,
                    guild_id BIGINT,
                    role_name VARCHAR(100),
                    role_color VARCHAR(7),
                    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    moderator_id BIGINT,
                    reason TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS server_settings (
                    guild_id BIGINT PRIMARY KEY,
                    game_channel_id BIGINT,
                    role_review_channel_id BIGINT,
                    moderator_role_ids TEXT,
                    economy_log_channel_id BIGINT,
                    role_log_channel_id BIGINT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id BIGINT,
                    guild_id BIGINT,
                    activity_type VARCHAR(20), -- 'message', 'voice_join', 'voice_leave'
                    channel_id BIGINT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_activity_user_guild_time 
                ON user_activity(user_id, guild_id, timestamp)
            ''')
            
            self.connection.commit()
            logger.info("Все таблицы успешно созданы или уже существуют")
            
        except Exception as e:
            logger.error(f"Ошибка при создании таблиц: {e}")
        finally:
            cursor.close()

    def execute_query(self, query, params=None):
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params or ())
            result = cursor.fetchall()
            self.connection.commit()
            cursor.close()
            return result
        except Exception as err:
            logger.error(f"Ошибка выполнения запроса: {err}")
            logger.error(f"Запрос: {query}")
            logger.error(f"Параметры: {params}")
            return None

    def get_user(self, user_id, guild_id):
        result = self.execute_query(
            "SELECT * FROM users WHERE user_id = ? AND guild_id = ?",
            (user_id, guild_id)
        )
        return result[0] if result else None

    def update_balance(self, user_id, guild_id, amount):
        self.execute_query(
            "UPDATE users SET balance = balance + ? WHERE user_id = ? AND guild_id = ?",
            (amount, user_id, guild_id)
        )

    def set_balance(self, user_id, guild_id, amount):
        self.execute_query(
            "UPDATE users SET balance = ? WHERE user_id = ? AND guild_id = ?",
            (amount, user_id, guild_id)
        )

    def log_activity(self, user_id, guild_id, activity_type, channel_id):
        """Логирование активности пользователя"""
        self.execute_query(
            "INSERT INTO user_activity (user_id, guild_id, activity_type, channel_id) VALUES (?, ?, ?, ?)",
            (user_id, guild_id, activity_type, channel_id)
        )

    def get_user_activity_count(self, user_id, guild_id, days=7):
        """Получить количество активностей пользователя за указанные дни"""
        result = self.execute_query(
            """SELECT COUNT(*) FROM user_activity 
               WHERE user_id = ? AND guild_id = ? AND timestamp > datetime('now', ?)""",
            (user_id, guild_id, f'-{days} days')
        )
        return result[0][0] if result else 0

    def get_top_active_users(self, guild_id, days=7, limit=10):
        """Получить топ активных пользователей за указанные дни"""
        result = self.execute_query(
            """SELECT user_id, COUNT(*) as activity_count 
               FROM user_activity 
               WHERE guild_id = ? AND timestamp > datetime('now', ?)
               GROUP BY user_id 
               ORDER BY activity_count DESC 
               LIMIT ?""",
            (guild_id, f'-{days} days', limit)
        )
        return result
