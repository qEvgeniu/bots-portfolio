import mysql.connector
from mysql.connector import Error
from config import Config
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.connection = self.connect()
        if self.connection:
            self.init_db()

    def connect(self):
        try:
            connection = mysql.connector.connect(
                host=Config.MYSQL_HOST,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
                database=Config.MYSQL_DB,
                port=Config.MYSQL_PORT,
                auth_plugin='mysql_native_password'
            )
            logger.info("Успешное подключение к MySQL")
            return connection
        except Error as e:
            logger.error(f"Ошибка подключения к MySQL: {e}")
            return None

    def init_db(self):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS employees (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        position VARCHAR(255) NOT NULL,
                        name VARCHAR(255) NOT NULL,
                        age INT NOT NULL,
                        birth_date DATE NOT NULL,
                        timezone VARCHAR(50) NOT NULL,
                        contact_link VARCHAR(255) NOT NULL,
                        is_active BOOLEAN DEFAULT TRUE,
                        chat_id BIGINT,
                        user_id BIGINT,
                        UNIQUE KEY unique_employee (name, birth_date)
                    )
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS admins (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        user_id BIGINT NOT NULL UNIQUE,
                        username VARCHAR(255),
                        full_name VARCHAR(255),
                        is_superadmin BOOLEAN DEFAULT FALSE,
                        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        added_by BIGINT
                    )
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS banned_users (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        chat_id BIGINT,
                        ban_reason VARCHAR(255),
                        banned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_global BOOLEAN DEFAULT FALSE,
                        UNIQUE KEY unique_ban (user_id, chat_id)
                    )
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_servers (
                        chat_id BIGINT PRIMARY KEY,
                        server_address VARCHAR(255) NOT NULL,
                        set_by BIGINT NOT NULL,
                        set_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS vacancies (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        position VARCHAR(255) NOT NULL,
                        quantity INT NOT NULL DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE KEY unique_position (position)
                    )
                """)

                self.connection.commit()
                logger.info("Таблицы успешно созданы")
        except Error as e:
            logger.error(f"Ошибка при создании таблиц: {e}")
            self.connection.rollback()

    def execute(self, query, params=None, fetch_one=False, fetch_all=False):
        cursor = None
        try:
            if not self.connection or not self.connection.is_connected():
                self.connection = self.connect()
                if not self.connection:
                    raise Exception("MySQL connection unavailable")

            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params or ())
            
            if fetch_one:
                result = cursor.fetchone()
            elif fetch_all:
                result = cursor.fetchall()
            else:
                self.connection.commit()
                result = cursor.lastrowid
            
            return result
        except Error as e:
            logger.error(f"Ошибка выполнения запроса: {e}")
            if self.connection:
                self.connection.rollback()
            return None
        finally:
            if cursor:
                cursor.close()

    def add_admin(self, user_id, username=None, full_name=None, is_superadmin=False, added_by=None):
        return self.execute(
            "INSERT INTO admins (user_id, username, full_name, is_superadmin, added_by) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE username = VALUES(username), full_name = VALUES(full_name)",
            (user_id, username, full_name, is_superadmin, added_by)
        )

    def remove_admin(self, user_id):
        return self.execute(
            "DELETE FROM admins WHERE user_id = %s",
            (user_id,)
        )

    def is_admin(self, user_id):
        admin = self.execute(
            "SELECT 1 FROM admins WHERE user_id = %s",
            (user_id,),
            fetch_one=True
        )
        return bool(admin)

    def is_superadmin(self, user_id):
        admin = self.execute(
            "SELECT is_superadmin FROM admins WHERE user_id = %s",
            (user_id,),
            fetch_one=True
        )
        return admin.get('is_superadmin', False) if admin else False

    def get_all_admins(self):
        return self.execute(
            "SELECT user_id, username, full_name, is_superadmin FROM admins",
            fetch_all=True
        )
