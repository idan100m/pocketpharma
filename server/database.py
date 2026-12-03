import os
import sqlite3

# The tests set DB_PATH to use a separate, temporary database file.
DB_PATH = os.environ.get("DB_PATH", "pocketpharma.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def create_tables():
    conn = get_connection()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS drugs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        strength TEXT,
        instructions TEXT
    );

    -- One row per real bottle. The NFC tag is on the bottle,
    -- so the bottle knows which drug it holds and when it expires.
    CREATE TABLE IF NOT EXISTS bottles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nfc_code TEXT NOT NULL UNIQUE,
        drug_id INTEGER NOT NULL REFERENCES drugs(id),
        expiry_date TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS my_medications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        bottle_id INTEGER NOT NULL REFERENCES bottles(id),
        dose TEXT,
        active INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS doses_taken (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        my_medication_id INTEGER NOT NULL REFERENCES my_medications(id),
        taken_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        action TEXT NOT NULL,
        drug_id INTEGER REFERENCES drugs(id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_tables()
    print("Tables created!")