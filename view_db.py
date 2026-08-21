import sqlite3

conn = sqlite3.connect('library.db')
cursor = conn.cursor()

tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()

for (table_name,) in tables:
    print(f"\n--- {table_name} ---")
    rows = cursor.execute(f"SELECT * FROM {table_name}").fetchall()
    if rows:
        for row in rows:
            print(row)
    else:
        print("(empty)")

conn.close()