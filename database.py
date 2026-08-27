import sqlite3
import os

# =========================================================
# BASE DIRECTORY
# =========================================================

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

DATABASE_FOLDER = os.path.join(BASE_DIR, "database")
DATABASE = os.path.join(DATABASE_FOLDER, "parking.db")


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_connection():

    os.makedirs(DATABASE_FOLDER, exist_ok=True)

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    return conn


# =========================================================
# INITIALIZE DATABASE
# =========================================================

def init_database():

    os.makedirs(DATABASE_FOLDER, exist_ok=True)

    conn = get_connection()

    # -----------------------------------------------------
    # USERS TABLE
    # -----------------------------------------------------

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # -----------------------------------------------------
    # VEHICLE RECORDS TABLE
    # -----------------------------------------------------

    conn.execute("""
        CREATE TABLE IF NOT EXISTS vehicle_records (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER,

            vehicle_number TEXT,

            vehicle_type TEXT,

            owner_name TEXT,

            slot_number TEXT,

            entry_time TEXT,

            exit_time TEXT,

            status TEXT DEFAULT 'Detected',

            image TEXT,

            confidence REAL,

            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
            REFERENCES users(id)
        )
    """)

    # -----------------------------------------------------
    # PARKING SLOTS TABLE
    # -----------------------------------------------------

    conn.execute("""
        CREATE TABLE IF NOT EXISTS parking_slots (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            slot_number TEXT UNIQUE NOT NULL,

            status TEXT DEFAULT 'Available'
        )
    """)

    # -----------------------------------------------------
    # OLD DATABASE MIGRATION
    # -----------------------------------------------------

    columns = conn.execute(
        "PRAGMA table_info(vehicle_records)"
    ).fetchall()

    existing_columns = [
        column["name"] for column in columns
    ]

    # Add missing columns if old database exists

    if "vehicle_number" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN vehicle_number TEXT
        """)

    if "vehicle_type" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN vehicle_type TEXT
        """)

    if "owner_name" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN owner_name TEXT
        """)

    if "slot_number" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN slot_number TEXT
        """)

    if "entry_time" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN entry_time TEXT
        """)

    if "exit_time" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN exit_time TEXT
        """)

    if "status" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN status TEXT DEFAULT 'Detected'
        """)

    if "image" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN image TEXT
        """)

    if "confidence" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN confidence REAL
        """)

    if "detected_at" not in existing_columns:

        conn.execute("""
            ALTER TABLE vehicle_records
            ADD COLUMN detected_at TIMESTAMP
        """)

    # -----------------------------------------------------
    # CREATE 10 PARKING SLOTS
    # -----------------------------------------------------

    for i in range(1, 11):

        slot_number = f"S{i}"

        conn.execute("""
            INSERT OR IGNORE INTO parking_slots
            (slot_number, status)
            VALUES (?, 'Available')
        """, (slot_number,))

    conn.commit()

    conn.close()


# =========================================================
# RUN DATABASE INITIALIZATION
# =========================================================

if __name__ == "__main__":

    init_database()

    print("Database initialized successfully.")