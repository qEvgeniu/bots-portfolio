import aiosqlite
from datetime import datetime
import json
from typing import Optional, List, Tuple
import os

class DatabaseHandler:
    def __init__(self, db_path="bot.db"):
        self.db_path = db_path

    async def init_db(self):
        """Инициализация базы данных с автоматическим обновлением структуры"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            
            await self._create_tables(db)
            await db.commit()
            
            await self._check_and_update_schema(db)
            
            await self._create_indexes(db)
            
        print("✅ База данных инициализирована и проверена")

    async def _create_tables(self, db):
        """Создание всех таблиц с полной структурой"""
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS channel_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                config_type TEXT NOT NULL,
                channel_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(config_type, guild_id)
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                user_name TEXT,
                channel_id INTEGER NOT NULL,
                thread_id INTEGER,
                report_type TEXT NOT NULL,
                message TEXT NOT NULL,
                server_name TEXT DEFAULT 'SPB',
                status TEXT DEFAULT 'waiting',
                proof_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                moderator_id INTEGER,
                moderator_name TEXT,
                resolved_at TIMESTAMP
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                creator_id INTEGER NOT NULL,
                category_id INTEGER,
                text_channel_id INTEGER,
                voice_channels TEXT,
                roles TEXT,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS private_rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                voice_channel_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                details TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS servers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_code TEXT UNIQUE NOT NULL,
                server_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS full_access_roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, role_id)
            )
        ''')

    async def _check_and_update_schema(self, db):
        """Проверяет и обновляет схему базы данных"""
        print("🔍 Проверка структуры базы данных...")
        
        tables_schema = {
            'reports': [
                ('id', 'INTEGER'), ('user_id', 'INTEGER'), ('user_name', 'TEXT'),
                ('channel_id', 'INTEGER'), ('thread_id', 'INTEGER'), 
                ('report_type', 'TEXT'), ('message', 'TEXT'), ('server_name', 'TEXT'),
                ('status', 'TEXT'), ('proof_url', 'TEXT'), ('created_at', 'TIMESTAMP'),
                ('moderator_id', 'INTEGER'), ('moderator_name', 'TEXT'), ('resolved_at', 'TIMESTAMP')
            ],
            'interviews': [
                ('id', 'INTEGER'), ('name', 'TEXT'), ('creator_id', 'INTEGER'),
                ('category_id', 'INTEGER'), ('text_channel_id', 'INTEGER'),
                ('voice_channels', 'TEXT'), ('roles', 'TEXT'), ('status', 'TEXT'),
                ('created_at', 'TIMESTAMP')
            ],
            'private_rooms': [
                ('id', 'INTEGER'), ('owner_id', 'INTEGER'), ('voice_channel_id', 'INTEGER'),
                ('created_at', 'TIMESTAMP')
            ],
            'logs': [
                ('id', 'INTEGER'), ('action', 'TEXT'), ('user_id', 'INTEGER'),
                ('details', 'TEXT'), ('timestamp', 'TIMESTAMP')
            ],
            'channel_config': [
                ('id', 'INTEGER'), ('config_type', 'TEXT'), ('channel_id', 'INTEGER'),
                ('guild_id', 'INTEGER'), ('created_at', 'TIMESTAMP')
            ],
            'servers': [
                ('id', 'INTEGER'), ('server_code', 'TEXT'), ('server_name', 'TEXT'),
                ('created_at', 'TIMESTAMP')
            ],
            'full_access_roles': [
                ('id', 'INTEGER'), ('guild_id', 'INTEGER'), ('role_id', 'INTEGER'),
                ('created_at', 'TIMESTAMP')
            ]
        }
        
        updated_tables = 0
        
        for table_name, expected_columns in tables_schema.items():
            try:
                async with db.execute(f"PRAGMA table_info({table_name})") as cursor:
                    existing_columns = await cursor.fetchall()
                    existing_column_names = [col[1] for col in existing_columns]
                
                for column_name, column_type in expected_columns:
                    if column_name not in existing_column_names:
                        print(f"🔄 Добавляем колонку {column_name} в таблицу {table_name}...")
                        await db.execute(f'''
                            ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}
                        ''')
                        updated_tables += 1
                        
            except Exception as e:
                print(f"⚠️ Ошибка при проверке таблицы {table_name}: {e}")
        
        if updated_tables > 0:
            await db.commit()
            print(f"✅ Обновлено {updated_tables} таблиц")
        else:
            print("✅ Структура базы данных актуальна")

    async def _create_indexes(self, db):
        """Создание индексов для улучшения производительности"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_reports_user_id ON reports(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status)",
            "CREATE INDEX IF NOT EXISTS idx_reports_created_at ON reports(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_reports_thread_id ON reports(thread_id)",
            
            "CREATE INDEX IF NOT EXISTS idx_interviews_creator_id ON interviews(creator_id)",
            "CREATE INDEX IF NOT EXISTS idx_interviews_text_channel_id ON interviews(text_channel_id)",
            
            "CREATE INDEX IF NOT EXISTS idx_private_rooms_owner_id ON private_rooms(owner_id)",
            "CREATE INDEX IF NOT EXISTS idx_private_rooms_voice_channel_id ON private_rooms(voice_channel_id)",
            
            "CREATE INDEX IF NOT EXISTS idx_logs_user_id ON logs(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_logs_action ON logs(action)",
            "CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp)",
            
            "CREATE INDEX IF NOT EXISTS idx_channel_config_guild_id ON channel_config(guild_id)",
            "CREATE INDEX IF NOT EXISTS idx_channel_config_type ON channel_config(config_type)",
            
            "CREATE INDEX IF NOT EXISTS idx_servers_code ON servers(server_code)",
            
            "CREATE INDEX IF NOT EXISTS idx_full_access_roles_guild_id ON full_access_roles(guild_id)",
            "CREATE INDEX IF NOT EXISTS idx_full_access_roles_role_id ON full_access_roles(role_id)"
        ]
        
        for index_sql in indexes:
            try:
                await db.execute(index_sql)
            except Exception as e:
                print(f"⚠️ Ошибка при создании индекса: {e}")
        
        await db.commit()
        print("✅ Индексы созданы/проверены")

    async def backup_database(self, backup_path: str = None):
        """Создание резервной копии базы данных"""
        if not backup_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"bot_backup_{timestamp}.db"
        
        try:
            async with aiosqlite.connect(self.db_path) as source:
                async with aiosqlite.connect(backup_path) as target:
                    await source.backup(target)
            print(f"✅ Резервная копия создана: {backup_path}")
            return True
        except Exception as e:
            print(f"❌ Ошибка создания резервной копии: {e}")
            return False

    async def get_database_info(self):
        """Получение информации о базе данных"""
        info = {
            'file_size': 0,
            'tables': {},
            'total_records': 0
        }
        
        if os.path.exists(self.db_path):
            info['file_size'] = os.path.getsize(self.db_path)
        
        async with aiosqlite.connect(self.db_path) as db:
            tables = ['reports', 'interviews', 'private_rooms', 'logs', 'channel_config', 'servers', 'full_access_roles']
            
            for table in tables:
                try:
                    async with db.execute(f"SELECT COUNT(*) FROM {table}") as cursor:
                        count = await cursor.fetchone()
                        info['tables'][table] = count[0] if count else 0
                        info['total_records'] += count[0] if count else 0
                except:
                    info['tables'][table] = 0
        
        return info


    async def set_channel_config(self, config_type: str, channel_id: int, guild_id: int):
        """Установка конфигурации канала"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT OR REPLACE INTO channel_config (config_type, channel_id, guild_id)
                VALUES (?, ?, ?)
            ''', (config_type, channel_id, guild_id))
            await db.commit()

    async def get_channel_config(self, config_type: str, guild_id: int) -> Optional[int]:
        """Получение конфигурации канала"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                'SELECT channel_id FROM channel_config WHERE config_type = ? AND guild_id = ?',
                (config_type, guild_id)
            ) as cursor:
                result = await cursor.fetchone()
                return result[0] if result else None

    async def set_log_channel(self, log_type: str, channel_id: int, guild_id: int):
        """Установка канала для логов"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT OR REPLACE INTO channel_config (config_type, channel_id, guild_id)
                VALUES (?, ?, ?)
            ''', (log_type, channel_id, guild_id))
            await db.commit()

    async def get_log_channel(self, log_type: str, guild_id: int) -> Optional[int]:
        """Получение канала для логов"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                'SELECT channel_id FROM channel_config WHERE config_type = ? AND guild_id = ?',
                (log_type, guild_id)
            ) as cursor:
                result = await cursor.fetchone()
                return result[0] if result else None

    async def get_all_channel_configs(self, guild_id: int) -> List[Tuple[str, int]]:
        """Получение всех конфигураций каналов для сервера"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                'SELECT config_type, channel_id FROM channel_config WHERE guild_id = ?',
                (guild_id,)
            ) as cursor:
                return await cursor.fetchall()


    async def add_full_access_role(self, guild_id: int, role_id: int):
        """Добавление роли с полным доступом для сервера"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT OR REPLACE INTO full_access_roles (guild_id, role_id)
                VALUES (?, ?)
            ''', (guild_id, role_id))
            await db.commit()

    async def remove_full_access_role(self, guild_id: int, role_id: int):
        """Удаление роли с полным доступом для сервера"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                DELETE FROM full_access_roles 
                WHERE guild_id = ? AND role_id = ?
            ''', (guild_id, role_id))
            await db.commit()

    async def get_full_access_roles(self, guild_id: int) -> List[int]:
        """Получение всех ролей с полным доступом для сервера"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                'SELECT role_id FROM full_access_roles WHERE guild_id = ?',
                (guild_id,)
            ) as cursor:
                results = await cursor.fetchall()
                return [row[0] for row in results] if results else []


    async def add_report(self, user_id: int, user_name: str, channel_id: int, report_type: str, 
                        message: str, server_name: str = "SPB", proof_url: str = None):
        """Добавление репорта в БД"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                INSERT INTO reports (user_id, user_name, channel_id, report_type, message, server_name, proof_url)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, user_name, channel_id, report_type, message, server_name, proof_url))
            await db.commit()
            return cursor.lastrowid

    async def get_report(self, report_id: int):
        """Получение репорта по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT * FROM reports WHERE id = ?', (report_id,)) as cursor:
                return await cursor.fetchone()

    async def update_report_status(self, report_id: int, status: str, moderator_id: int = None, moderator_name: str = None):
        """Обновление статуса репорта"""
        async with aiosqlite.connect(self.db_path) as db:
            if moderator_id:
                await db.execute('''
                    UPDATE reports SET status = ?, moderator_id = ?, moderator_name = ?, resolved_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (status, moderator_id, moderator_name, report_id))
            else:
                await db.execute('UPDATE reports SET status = ? WHERE id = ?', (status, report_id))
            await db.commit()

    async def set_report_thread(self, report_id: int, thread_id: int):
        """Установка ID треда для репорта"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('UPDATE reports SET thread_id = ? WHERE id = ?', (thread_id, report_id))
            await db.commit()

    async def get_user_reports(self, user_id: int):
        """Получение репортов пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT * FROM reports WHERE user_id = ? ORDER BY created_at DESC', (user_id,)) as cursor:
                return await cursor.fetchall()

    async def get_reports_by_status(self, status: str, guild_id: int = None):
        """Получение репортов по статусу"""
        async with aiosqlite.connect(self.db_path) as db:
            if guild_id:
                async with db.execute('''
                    SELECT r.* FROM reports r 
                    JOIN channel_config cc ON r.channel_id = cc.channel_id 
                    WHERE r.status = ? AND cc.guild_id = ?
                    ORDER BY r.created_at DESC
                ''', (status, guild_id)) as cursor:
                    return await cursor.fetchall()
            else:
                async with db.execute('SELECT * FROM reports WHERE status = ? ORDER BY created_at DESC', (status,)) as cursor:
                    return await cursor.fetchall()


    async def add_interview(self, name: str, creator_id: int, category_id: int, text_channel_id: int, voice_channels: list, roles: list):
        """Добавление обзвона в БД"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT INTO interviews (name, creator_id, category_id, text_channel_id, voice_channels, roles)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (name, creator_id, category_id, text_channel_id, json.dumps(voice_channels), json.dumps(roles)))
            await db.commit()

    async def get_interview_by_text_channel(self, text_channel_id: int):
        """Получение обзвона по ID текстового канала"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT * FROM interviews WHERE text_channel_id = ?', (text_channel_id,)) as cursor:
                return await cursor.fetchone()

    async def delete_interview(self, text_channel_id: int):
        """Удаление обзвона"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('DELETE FROM interviews WHERE text_channel_id = ?', (text_channel_id,))
            await db.commit()


    async def add_private_room(self, owner_id: int, voice_channel_id: int):
        """Добавление приватной комнаты в БД"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT INTO private_rooms (owner_id, voice_channel_id)
                VALUES (?, ?)
            ''', (owner_id, voice_channel_id))
            await db.commit()

    async def get_private_room_by_owner(self, owner_id: int):
        """Получение приватной комнаты по владельцу"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT * FROM private_rooms WHERE owner_id = ?', (owner_id,)) as cursor:
                return await cursor.fetchone()

    async def get_private_room_by_voice_channel(self, voice_channel_id: int):
        """Получение приватной комнаты по голосовому каналу"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT * FROM private_rooms WHERE voice_channel_id = ?', (voice_channel_id,)) as cursor:
                return await cursor.fetchone()

    async def delete_private_room(self, voice_channel_id: int):
        """Удаление приватной комнаты"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('DELETE FROM private_rooms WHERE voice_channel_id = ?', (voice_channel_id,))
            await db.commit()

    async def get_all_private_rooms(self):
        """Получение всех приватных комнат"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT * FROM private_rooms') as cursor:
                return await cursor.fetchall()


    async def log_action(self, action: str, user_id: int, details: str = None):
        """Логирование действий"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT INTO logs (action, user_id, details)
                VALUES (?, ?, ?)
            ''', (action, user_id, details))
            await db.commit()

    async def get_recent_logs(self, limit: int = 50):
        """Получение последних логов"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('''
                SELECT * FROM logs 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (limit,)) as cursor:
                return await cursor.fetchall()

    async def get_user_logs(self, user_id: int, limit: int = 20):
        """Получение логов конкретного пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('''
                SELECT * FROM logs 
                WHERE user_id = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (user_id,)) as cursor:
                return await cursor.fetchall()


    async def get_servers(self):
        """Получение списка серверов"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT server_code, server_name FROM servers ORDER BY server_name') as cursor:
                return await cursor.fetchall()

    async def update_server(self, server_code: str, server_name: str):
        """Обновление названия сервера"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT OR REPLACE INTO servers (server_code, server_name)
                VALUES (?, ?)
            ''', (server_code, server_name))
            await db.commit()


    async def cleanup_old_data(self, days: int = 30):
        """Очистка старых данных"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                DELETE FROM logs 
                WHERE timestamp < datetime('now', ?)
            ''', (f'-{days} days',))
            
            await db.execute('''
                DELETE FROM reports 
                WHERE status = 'closed' AND resolved_at < datetime('now', ?)
            ''', (f'-{days} days',))
            
            await db.commit()
        
        print(f"✅ Очищены данные старше {days} дней")

    async def get_database_stats(self):
        """Получение статистики базы данных"""
        stats = {}
        
        async with aiosqlite.connect(self.db_path) as db:
            tables = ['reports', 'interviews', 'private_rooms', 'logs', 'channel_config', 'servers', 'full_access_roles']
            
            for table in tables:
                async with db.execute(f'SELECT COUNT(*) FROM {table}') as cursor:
                    count = await cursor.fetchone()
                    stats[table] = count[0] if count else 0
            
            async with db.execute('''
                SELECT status, COUNT(*) FROM reports GROUP BY status
            ''') as cursor:
                status_stats = await cursor.fetchall()
                stats['report_statuses'] = dict(status_stats)
        
        return stats
