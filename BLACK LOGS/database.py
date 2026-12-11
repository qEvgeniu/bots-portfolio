import sqlite3
import logging

class Database:
    def __init__(self, db_name='logging.db'):
        self.db_name = db_name
        self.init_db()
    
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    
    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS log_channels (
                    guild_id INTEGER PRIMARY KEY,
                    message_log_channel INTEGER,
                    voice_log_channel INTEGER
                )
            ''')
            
            conn.commit()
    
    def set_log_channel(self, guild_id, channel_type, channel_id):
        """Установка канала логирования"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if channel_type == 'message':
                cursor.execute('''
                    INSERT OR REPLACE INTO log_channels 
                    (guild_id, message_log_channel) 
                    VALUES (?, ?)
                ''', (guild_id, channel_id))
            elif channel_type == 'voice':
                cursor.execute('''
                    INSERT OR REPLACE INTO log_channels 
                    (guild_id, voice_log_channel) 
                    VALUES (?, ?)
                ''', (guild_id, channel_id))
            
            conn.commit()
    
    def get_log_channel(self, guild_id, channel_type):
        """Получение канала логирования"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if channel_type == 'message':
                cursor.execute('''
                    SELECT message_log_channel FROM log_channels 
                    WHERE guild_id = ?
                ''', (guild_id,))
            elif channel_type == 'voice':
                cursor.execute('''
                    SELECT voice_log_channel FROM log_channels 
                    WHERE guild_id = ?
                ''', (guild_id,))
            
            result = cursor.fetchone()
            return result[0] if result else None
    
    def remove_log_channel(self, guild_id, channel_type):
        """Удаление канала логирования"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if channel_type == 'message':
                cursor.execute('''
                    UPDATE log_channels 
                    SET message_log_channel = NULL 
                    WHERE guild_id = ?
                ''', (guild_id,))
            elif channel_type == 'voice':
                cursor.execute('''
                    UPDATE log_channels 
                    SET voice_log_channel = NULL 
                    WHERE guild_id = ?
                ''', (guild_id,))
            
            conn.commit()
