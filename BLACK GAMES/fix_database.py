import sqlite3
import os

def check_and_fix_database():
    """Проверка и исправление структуры базы данных"""
    print("=== ПРОВЕРКА И ИСПРАВЛЕНИЕ БАЗЫ ДАННЫХ ===")
    
    if not os.path.exists('economy_bot.db'):
        print("❌ База данных не найдена! Создайте новую запустив бота.")
        return
    
    conn = sqlite3.connect('economy_bot.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [table[0] for table in cursor.fetchall()]
        
        required_tables = ['users', 'transactions', 'personal_roles', 'role_requests', 'server_settings']
        
        print("Найденные таблицы:")
        for table in tables:
            print(f"  - {table}")
            
        missing_tables = [table for table in required_tables if table not in tables]
        if missing_tables:
            print(f"\n❌ Отсутствуют таблицы: {missing_tables}")
            print("Пересоздайте базу данных удалив файл economy_bot.db и перезапустив бота")
            return
        
        print("\n=== ПРОВЕРКА ТАБЛИЦЫ TRANSACTIONS ===")
        cursor.execute("PRAGMA table_info(transactions)")
        columns = cursor.fetchall()
        transaction_columns = [col[1] for col in columns]
        
        print("Колонки таблицы transactions:")
        for col in transaction_columns:
            print(f"  - {col}")
            
        required_columns = ['from_user', 'to_user', 'guild_id', 'amount', 'type', 'timestamp']
        missing_columns = [col for col in required_columns if col not in transaction_columns]
        
        if missing_columns:
            print(f"❌ Отсутствуют колонки: {missing_columns}")
            print("Пересоздайте базу данных")
        else:
            print("✅ Структура таблицы transactions в порядке")
            
        print("\n=== ПРОВЕРКА ДАННЫХ ===")
        
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"Пользователей: {user_count}")
        
        cursor.execute("SELECT COUNT(*) FROM transactions")
        transaction_count = cursor.fetchone()[0]
        print(f"Транзакций: {transaction_count}")
        
        cursor.execute("SELECT COUNT(*) FROM server_settings")
        settings_count = cursor.fetchone()[0]
        print(f"Настроек серверов: {settings_count}")
        
        if settings_count == 0:
            print("⚠️  Настройки серверов не настроены! Используйте команду /setup_server")
        
        print("\n✅ Проверка завершена!")
        
    except Exception as e:
        print(f"❌ Ошибка при проверке базы данных: {e}")
    finally:
        conn.close()

def test_transactions_query():
    """Тестирование запроса для топа активности"""
    print("\n=== ТЕСТИРОВАНИЕ ЗАПРОСА ТОПА АКТИВНОСТИ ===")
    
    if not os.path.exists('economy_bot.db'):
        print("❌ База данных не найдена!")
        return
        
    conn = sqlite3.connect('economy_bot.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT COUNT(*) FROM transactions")
        if cursor.fetchone()[0] == 0:
            print("Создание тестовых данных...")
            test_transactions = [
                (123456789, 987654321, 1427330382147358884, 100, "payment", "datetime('now', '-1 day')"),
                (987654321, 123456789, 1427330382147358884, 50, "payment", "datetime('now', '-2 days')"),
                (555666777, 123456789, 1427330382147358884, 200, "payment", "datetime('now', '-3 days')"),
            ]
            
            for from_user, to_user, guild_id, amount, type, timestamp in test_transactions:
                cursor.execute(
                    f"INSERT INTO transactions (from_user, to_user, guild_id, amount, type, timestamp) VALUES (?, ?, ?, ?, ?, {timestamp})",
                    (from_user, to_user, guild_id, amount, type)
                )
            conn.commit()
            print("✅ Тестовые данные созданы")
        
        print("Тестирование запроса топа активности...")
        cursor.execute("""
            SELECT user_id, COUNT(*) as transaction_count 
            FROM (
                SELECT from_user as user_id FROM transactions WHERE guild_id = ? AND timestamp > datetime('now', '-7 days')
                UNION ALL
                SELECT to_user as user_id FROM transactions WHERE guild_id = ? AND timestamp > datetime('now', '-7 days')
            ) 
            WHERE user_id IS NOT NULL
            GROUP BY user_id 
            ORDER BY transaction_count DESC 
            LIMIT 10
        """, (1427330382147358884, 1427330382147358884))
        
        result = cursor.fetchall()
        print("Результат запроса:")
        for row in result:
            print(f"  Пользователь {row[0]}: {row[1]} операций")
            
        if result:
            print("✅ Запрос работает корректно!")
        else:
            print("⚠️  Запрос выполнен, но данных нет")
            
    except Exception as e:
        print(f"❌ Ошибка при тестировании запроса: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    check_and_fix_database()
    test_transactions_query()
