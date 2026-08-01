"""SQLite backed quarantine for responses that fail schema validation."""

import json
import sqlite3
from pathlib import Path

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS quarantined (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_line INTEGER NOT NULL,
    reason TEXT NOT NULL,
    payload TEXT NOT NULL,
    seen_at TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


class Quarantine:
    def __init__(self, path):
        self.path = Path(path)
        if self.path.parent and str(self.path.parent) != "":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.executescript(TABLE_SQL)

    def add(self, source_line, reasons, payload):
        self._conn.execute(
            "INSERT INTO quarantined (source_line, reason, payload) VALUES (?, ?, ?)",
            (int(source_line), "; ".join(reasons), json.dumps(payload, sort_keys=True)),
        )
        self._conn.commit()

    def count(self):
        row = self._conn.execute("SELECT COUNT(*) FROM quarantined").fetchone()
        return int(row[0])

    def rows(self, limit=20):
        cursor = self._conn.execute(
            "SELECT source_line, reason FROM quarantined ORDER BY id LIMIT ?",
            (int(limit),),
        )
        return cursor.fetchall()

    def close(self):
        self._conn.close()
