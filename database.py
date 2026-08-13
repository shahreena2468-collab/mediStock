"""
database.py
Handles all SQLite database operations for MediStock.
Two tables:
  - medicines: master record for each medicine
  - dose_logs: one row per day a dose was taken or skipped (used for ML prediction)
"""

import sqlite3
from datetime import date

DB_NAME = "medistock.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create tables if they don't exist yet. Safe to call every app startup."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS medicines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            daily_dose INTEGER NOT NULL,
            expiry_date TEXT,
            date_added TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS dose_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medicine_id INTEGER NOT NULL,
            log_date TEXT NOT NULL,
            taken INTEGER NOT NULL,  -- 1 = taken as scheduled, 0 = skipped
            FOREIGN KEY (medicine_id) REFERENCES medicines (id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


def add_medicine(name, quantity, daily_dose, expiry_date):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO medicines (name, quantity, daily_dose, expiry_date, date_added) VALUES (?, ?, ?, ?, ?)",
        (name, quantity, daily_dose, expiry_date, date.today().isoformat())
    )
    conn.commit()
    conn.close()


def get_all_medicines():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, quantity, daily_dose, expiry_date, date_added FROM medicines ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return rows


def update_quantity(medicine_id, new_quantity):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE medicines SET quantity = ? WHERE id = ?", (new_quantity, medicine_id))
    conn.commit()
    conn.close()


def delete_medicine(medicine_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM medicines WHERE id = ?", (medicine_id,))
    conn.commit()
    conn.close()


def log_dose(medicine_id, taken: bool, log_date=None):
    """Record whether today's dose was taken (1) or skipped (0)."""
    if log_date is None:
        log_date = date.today().isoformat()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO dose_logs (medicine_id, log_date, taken) VALUES (?, ?, ?)",
        (medicine_id, log_date, 1 if taken else 0)
    )
    conn.commit()
    conn.close()


def get_dose_history(medicine_id):
    """Return list of (log_date, taken) ordered oldest to newest."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT log_date, taken FROM dose_logs WHERE medicine_id = ? ORDER BY log_date ASC",
        (medicine_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return rows
