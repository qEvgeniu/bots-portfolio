import sqlite3
from contextlib import contextmanager
from config import DATABASE_NAME

class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DATABASE_NAME)
        self.create_tables()
    
    @contextmanager
    def cursor(self):
        cursor = self.conn.cursor()
        try:
            yield cursor
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e
        finally:
            cursor.close()
    
    def create_tables(self):
        with self.cursor() as cursor:
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    email TEXT UNIQUE,
                    is_verified BOOLEAN DEFAULT 0,
                    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS temp_codes (
                    user_id INTEGER PRIMARY KEY,
                    email TEXT,
                    code TEXT,
                    code_message_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS failed_attempts (
                    user_id INTEGER PRIMARY KEY,
                    attempts INTEGER DEFAULT 0,
                    last_attempt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    action TEXT,
                    user_id INTEGER,
                    user_name TEXT,
                    details TEXT,
                    status TEXT
                )
            ''')
            
            try:
                cursor.execute('ALTER TABLE temp_codes ADD COLUMN code_message_id INTEGER')
            except sqlite3.OperationalError:
                pass
    
    def get_config(self, key, default=None):
        with self.cursor() as cursor:
            cursor.execute('SELECT value FROM config WHERE key = ?', (key,))
            result = cursor.fetchone()
            return result[0] if result else default
    
    def set_config(self, key, value):
        with self.cursor() as cursor:
            cursor.execute('REPLACE INTO config (key, value) VALUES (?, ?)', (key, value))
    
    def email_exists(self, email):
        with self.cursor() as cursor:
            cursor.execute('SELECT user_id FROM users WHERE email = ?', (email,))
            return cursor.fetchone() is not None
    
    def get_user_by_email(self, email):
        with self.cursor() as cursor:
            cursor.execute('SELECT user_id, is_verified FROM users WHERE email = ?', (email,))
            return cursor.fetchone()
    
    def save_temp_code(self, user_id, email, code, code_message_id=0):
        with self.cursor() as cursor:
            cursor.execute('''
                INSERT OR REPLACE INTO temp_codes (user_id, email, code, code_message_id, created_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (user_id, email, code, code_message_id))
    
    def get_temp_code(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('SELECT email, code, code_message_id FROM temp_codes WHERE user_id = ?', (user_id,))
            return cursor.fetchone()
    
    def delete_temp_code(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('DELETE FROM temp_codes WHERE user_id = ?', (user_id,))
    
    def verify_user(self, user_id, email):
        with self.cursor() as cursor:
            cursor.execute('''
                INSERT OR REPLACE INTO users (user_id, email, is_verified, verified_at)
                VALUES (?, ?, 1, CURRENT_TIMESTAMP)
            ''', (user_id, email))
            cursor.execute('DELETE FROM temp_codes WHERE user_id = ?', (user_id,))
    
    def is_verified(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('SELECT is_verified FROM users WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            return result[0] if result else False
    
    def get_user_email(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('SELECT email FROM users WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            return result[0] if result else None
    
    def reset_verification(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM temp_codes WHERE user_id = ?', (user_id,))
    
    def cleanup_old_codes(self, minutes=10):
        with self.cursor() as cursor:
            cursor.execute('''
                DELETE FROM temp_codes 
                WHERE datetime(created_at) < datetime('now', '-? minutes')
            ''', (minutes,))
    
    def get_failed_attempts(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('SELECT attempts FROM failed_attempts WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            return result[0] if result else 0
    
    def increment_failed_attempts(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('''
                INSERT INTO failed_attempts (user_id, attempts) 
                VALUES (?, 1)
                ON CONFLICT(user_id) DO UPDATE SET 
                    attempts = attempts + 1,
                    last_attempt = CURRENT_TIMESTAMP
            ''', (user_id,))
    
    def reset_failed_attempts(self, user_id):
        with self.cursor() as cursor:
            cursor.execute('DELETE FROM failed_attempts WHERE user_id = ?', (user_id,))
    
    def add_log(self, action, user_id=None, user_name=None, details=None, status=None):
        with self.cursor() as cursor:
            cursor.execute('''
                INSERT INTO logs (timestamp, action, user_id, user_name, details, status)
                VALUES (CURRENT_TIMESTAMP, ?, ?, ?, ?, ?)
            ''', (action, user_id, user_name, details, status))
    
    def get_logs(self, limit=50, action=None):
        with self.cursor() as cursor:
            if action:
                cursor.execute('''
                    SELECT timestamp, action, user_name, details, status 
                    FROM logs 
                    WHERE action = ? 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (action, limit))
            else:
                cursor.execute('''
                    SELECT timestamp, action, user_name, details, status 
                    FROM logs 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (limit,))
            return cursor.fetchall()
    
    def close(self):
        self.conn.close()

db = Database()
