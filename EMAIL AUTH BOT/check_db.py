import sqlite3

conn = sqlite3.connect('spb_auth.db')
cursor = conn.cursor()

cursor.execute('SELECT * FROM config')
rows = cursor.fetchall()

print("Содержимое таблицы config:")
if rows:
    for row in rows:
        print(f"  {row[0]} = {row[1]}")
else:
    print("  Пусто")

conn.close()
