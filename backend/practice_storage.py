
import sqlite3
import json
from contextlib import closing

DB_FILE = "practice_history.db"


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_conn()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                findings TEXT NOT NULL,
                labels TEXT NOT NULL,
                duration_days INTEGER,
                measured_temp_c REAL,
                unsupported_text INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
                # Create index
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_history_created
            ON history (created_at DESC, id DESC)
        """)
        conn.commit()
        conn.close()


def save_record(record):
    with closing(get_conn()) as conn:
        conn.execute("""
            INSERT INTO history (
                text,
                findings,
                labels,
                duration_days,
                measured_temp_c,
                unsupported_text,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            record["text"],
            json.dumps(record["findings"]),
            json.dumps(record["labels"]),
            record["duration_days"],
            record["measured_temp_c"],
            int(record["unsupported_text"]),
            record["created_at"]
        ))
        conn.commit()


def get_history(limit=2):
    with closing(get_conn()) as conn:
        rows = conn.execute("""
            SELECT text, findings, labels,
                   duration_days, measured_temp_c,
                   unsupported_text, created_at
            FROM history
            ORDER BY created_at DESC, id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        records = []

        for row in rows:
            record = dict(row)
            record["findings"] = json.loads(record["findings"])
            record["labels"] = json.loads(record["labels"])
            record["unsupported_text"] = bool(int(record["unsupported_text"]))
            records.append(record)

        return records
