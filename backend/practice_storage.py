
import sqlite3
import json
from contextlib import closing
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent / "practice_history.db"


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_conn()) as conn:

        # Create the history table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                text TEXT NOT NULL,
                findings TEXT NOT NULL,
                labels TEXT NOT NULL,
                duration_days INTEGER,
                measured_temp_c REAL,
                unsupported_text INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Check the existing table schema
        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(history)"
            )
        ]

        # Migrate the existing database
        if "session_id" not in columns:
            conn.execute("""
                ALTER TABLE history
                ADD COLUMN session_id TEXT
            """)

        # Keep the original index
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_history_created
            ON history (created_at DESC, id DESC)
        """)

        # Create a session-based composite index
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_history_session_created
            ON history (session_id, created_at DESC, id DESC)
        """)

        conn.commit()


# MODIFIED: Pass session_id as a separate parameter
def save_record(session_id, record):
    with closing(get_conn()) as conn:

        conn.execute("""
            INSERT INTO history (
                session_id,
                text,
                findings,
                labels,
                duration_days,
                measured_temp_c,
                unsupported_text,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session_id,  # MODIFIED
            record["text"],
            json.dumps(record["findings"]),
            json.dumps(record["labels"]),
            record["duration_days"],
            record["measured_temp_c"],
            int(record["unsupported_text"]),
            record["created_at"]
        ))

        conn.commit()


# Retrieve history for the current session
def get_history(session_id, limit=2):
    with closing(get_conn()) as conn:

        rows = conn.execute("""
            SELECT text, findings, labels,
                   duration_days, measured_temp_c,
                   unsupported_text, created_at
            FROM history
            WHERE session_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ?
        """, (session_id, limit)).fetchall()

        records = []

        for row in rows:
            record = dict(row)
            record["findings"] = json.loads(record["findings"])
            record["labels"] = json.loads(record["labels"])
            record["unsupported_text"] = bool(
                int(record["unsupported_text"])
            )
            records.append(record)

        return records
