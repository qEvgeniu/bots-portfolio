import aiosqlite
import logging
from config import DATABASE_NAME

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.db_name = DATABASE_NAME

    async def init_db(self):
        """Инициализация базы данных"""
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS servers (
                    server_number INTEGER PRIMARY KEY,
                    discord_id TEXT UNIQUE NOT NULL,
                    server_type TEXT DEFAULT 'ODS',
                    permission_group_id TEXT
                )
            ''')
            await db.execute('''
                CREATE TABLE IF NOT EXISTS channels (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    server_number INTEGER NOT NULL,
                    channel_type TEXT NOT NULL,
                    channel_id TEXT NOT NULL,
                    UNIQUE(server_number, channel_type),
                    FOREIGN KEY (server_number) REFERENCES servers (server_number)
                )
            ''')
            await db.execute('''
                CREATE TABLE IF NOT EXISTS allowed_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    discord_id TEXT NOT NULL,
                    role_id TEXT NOT NULL,
                    UNIQUE(discord_id, role_id)
                )
            ''')
            await db.commit()
            logger.info("Database initialized successfully")

    async def add_server(self, server_number: int, discord_id: str):
        """Добавление сервера в базу данных"""
        async with aiosqlite.connect(self.db_name) as db:
            try:
                await db.execute(
                    'INSERT INTO servers (server_number, discord_id) VALUES (?, ?)',
                    (server_number, discord_id)
                )
                await db.commit()
                return True
            except aiosqlite.IntegrityError as e:
                logger.error(f"Integrity error in add_server: {e}")
                return False

    async def add_channel(self, server_number: int, channel_type: str, channel_id: str):
        """Добавление канала в базу данных"""
        async with aiosqlite.connect(self.db_name) as db:
            try:
                await db.execute(
                    'INSERT OR REPLACE INTO channels (server_number, channel_type, channel_id) VALUES (?, ?, ?)',
                    (server_number, channel_type, channel_id)
                )
                await db.commit()
                logger.info(f"Channel {channel_id} added for server #{server_number} (type: {channel_type})")
                return True
            except Exception as e:
                logger.error(f"Error adding channel: {e}")
                return False

    async def set_server_type(self, discord_id: str, server_type: str):
        """Установка типа сервера"""
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                'UPDATE servers SET server_type = ? WHERE discord_id = ?',
                (server_type, discord_id)
            )
            await db.commit()

    async def set_permission_group_id(self, discord_id: str, permission_group_id: str):
        """Установка ID группы разрешений"""
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                'UPDATE servers SET permission_group_id = ? WHERE discord_id = ?',
                (permission_group_id, discord_id)
            )
            await db.commit()

    async def get_server_by_number(self, server_number: int):
        """Получение информации о сервере по номеру"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute(
                'SELECT * FROM servers WHERE server_number = ?',
                (server_number,)
            )
            return await cursor.fetchone()

    async def get_server_by_discord_id(self, discord_id: str):
        """Получение информации о сервере по Discord ID"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute(
                'SELECT * FROM servers WHERE discord_id = ?',
                (discord_id,)
            )
            return await cursor.fetchone()

    async def get_all_servers(self):
        """Получение всех серверов"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute('SELECT * FROM servers')
            return await cursor.fetchall()

    async def get_servers_by_type(self, server_type: str):
        """Получение серверов по типу"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute(
                'SELECT * FROM servers WHERE server_type = ?',
                (server_type,)
            )
            return await cursor.fetchall()

    async def get_server_channels(self, server_number: int):
        """Получение всех каналов сервера"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute(
                'SELECT * FROM channels WHERE server_number = ?',
                (server_number,)
            )
            return await cursor.fetchall()

    async def get_server_channel_by_type(self, server_number: int, channel_type: str):
        """Получение канала сервера по типу"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute(
                'SELECT * FROM channels WHERE server_number = ? AND channel_type = ?',
                (server_number, channel_type)
            )
            return await cursor.fetchone()

    async def delete_server(self, server_number: int):
        """Удаление сервера из базы данных"""
        async with aiosqlite.connect(self.db_name) as db:
            try:
                await db.execute('DELETE FROM channels WHERE server_number = ?', (server_number,))
                await db.execute('DELETE FROM servers WHERE server_number = ?', (server_number,))
                await db.commit()
                return True
            except Exception as e:
                logger.error(f"Error deleting server: {e}")
                return False

    async def add_allowed_role(self, discord_id: str, role_id: str):
        """Добавление разрешенной роли для сервера"""
        async with aiosqlite.connect(self.db_name) as db:
            try:
                await db.execute(
                    'INSERT INTO allowed_roles (discord_id, role_id) VALUES (?, ?)',
                    (discord_id, role_id)
                )
                await db.commit()
                return True
            except aiosqlite.IntegrityError:
                return False

    async def remove_allowed_role(self, discord_id: str, role_id: str):
        """Удаление разрешенной роли для сервера"""
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                'DELETE FROM allowed_roles WHERE discord_id = ? AND role_id = ?',
                (discord_id, role_id)
            )
            await db.commit()
            return True

    async def get_allowed_roles(self, discord_id: str):
        """Получение всех разрешенных ролей для сервера"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute(
                'SELECT role_id FROM allowed_roles WHERE discord_id = ?',
                (discord_id,)
            )
            results = await cursor.fetchall()
            return [row[0] for row in results]

    async def is_role_allowed(self, discord_id: str, role_id: str):
        """Проверка, разрешена ли роль для сервера"""
        async with aiosqlite.connect(self.db_name) as db:
            cursor = await db.execute(
                'SELECT 1 FROM allowed_roles WHERE discord_id = ? AND role_id = ?',
                (discord_id, role_id)
            )
            return await cursor.fetchone() is not None
