import sqlite3
from pathlib import Path
from datetime import datetime

# Database will live in the project root as FinGuard.db
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "FinGuard.db"


def get_connection():
    """Create a connection to the FinGuard SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # so we can access columns by name later
    return conn


def create_schema():
    """Create tables for uploads and transactions if they don't exist."""
    conn = get_connection()
    cur = conn.cursor()

    # Table for each upload batch
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS uploads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            total_transactions INTEGER NOT NULL,
            fraud_count INTEGER NOT NULL,
            legit_count INTEGER NOT NULL
        );
        """
    )

    # Table for individual transactions
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            account TEXT NOT NULL,
            date TEXT NOT NULL,
            merchant TEXT NOT NULL,
            amount REAL NOT NULL,
            label TEXT NOT NULL,   -- 'fraud' or 'legit'
            score REAL NOT NULL,   -- 0.0 - 1.0
            raw_data TEXT,         -- optional: original row as text
            FOREIGN KEY (batch_id) REFERENCES uploads(id)
        );
        """
    )

    conn.commit()
    conn.close()
    print(f"Database schema created/verified at: {DB_PATH}")


def seed_sample_data():
    """
    Insert one sample upload batch with 3 transactions
    (same as your dummy data in the results table).
    """
    conn = get_connection()
    cur = conn.cursor()

    # Clear old sample data so you don't get duplicates every time
    cur.execute("DELETE FROM transactions;")
    cur.execute("DELETE FROM uploads;")

    # Insert one upload batch
    uploaded_at = datetime.now().isoformat(timespec="seconds")
    cur.execute(
        """
        INSERT INTO uploads (filename, uploaded_at, total_transactions, fraud_count, legit_count)
        VALUES (?, ?, ?, ?, ?);
        """,
        ("FinGuard_MockTransactions.csv", uploaded_at, 3, 1, 2),
    )
    batch_id = cur.lastrowid

    # Insert 3 transactions (copy of your dummy ones)
    tx_rows = [
        (
            batch_id,
            "ACC-001",
            "2025-11-10 10:00",
            "Amazon",
            120.50,
            "legit",
            0.08,
            "ACC-001,2025-11-10 10:00,Amazon,120.50,legit,0.08",
        ),
        (
            batch_id,
            "ACC-002",
            "2025-11-11 19:30",
            "Talabat",
            18.00,
            "fraud",
            0.86,
            "ACC-002,2025-11-11 19:30,Talabat,18.00,fraud,0.86",
        ),
        (
            batch_id,
            "ACC-003",
            "2025-11-12 12:15",
            "Carrefour",
            250.99,
            "legit",
            0.12,
            "ACC-003,2025-11-12 12:15,Carrefour,250.99,legit,0.12",
        ),
    ]

    cur.executemany(
        """
        INSERT INTO transactions
        (batch_id, account, date, merchant, amount, label, score, raw_data)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """,
        tx_rows,
    )

    conn.commit()
    conn.close()
    print("Sample data inserted (1 upload batch + 3 transactions).")


if __name__ == "__main__":
    create_schema()
    seed_sample_data()
