
import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent / "bugs.db"

conn = sqlite3.connect(DB_FILE)

conn.execute("""
CREATE TABLE IF NOT EXISTS bugs (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    priority TEXT NOT NULL,
    status TEXT NOT NULL
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user'
        CHECK (role IN ('user', 'admin'))
)
""")

conn.commit()
conn.close()

print("База данных создана!")
