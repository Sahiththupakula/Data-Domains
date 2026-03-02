"""
registry.py — SQLite-backed deduplication tracker.
Tracks which PDFs have already been processed using SHA256 hash.
"""

import sqlite3
import hashlib
import os
from datetime import datetime
from rich.console import Console

console = Console()


def _hash_file(filepath: str) -> str:
    """Return SHA256 hex digest of a file."""
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


class Registry:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS processed_files (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    filepath    TEXT NOT NULL,
                    file_hash   TEXT NOT NULL UNIQUE,
                    summary_path TEXT,
                    processed_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def is_processed(self, filepath: str) -> bool:
        """Return True if a file with the same SHA256 hash has been processed."""
        try:
            file_hash = _hash_file(filepath)
        except Exception:
            return False
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT id FROM processed_files WHERE file_hash = ?", (file_hash,)
            ).fetchone()
        return row is not None

    def mark_processed(self, filepath: str, summary_path: str):
        """Record a successfully processed file."""
        file_hash = _hash_file(filepath)
        now = datetime.now().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT OR IGNORE INTO processed_files
                   (filepath, file_hash, summary_path, processed_at)
                   VALUES (?, ?, ?, ?)""",
                (filepath, file_hash, summary_path, now),
            )
            conn.commit()

    def list_processed(self) -> list:
        """Return all processed file records."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT filepath, summary_path, processed_at FROM processed_files ORDER BY processed_at DESC"
            ).fetchall()
        return rows
