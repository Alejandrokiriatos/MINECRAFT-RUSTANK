"""Persistencia SQLite con operaciones pequeñas y transacciones."""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

class GameDatabase:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 30000")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS characters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    faction_id TEXT NOT NULL, race_id TEXT NOT NULL, class_id TEXT NOT NULL,
                    level INTEGER NOT NULL DEFAULT 1 CHECK(level BETWEEN 1 AND 60),
                    xp INTEGER NOT NULL DEFAULT 0 CHECK(xp >= 0),
                    location_id TEXT NOT NULL DEFAULT 'refugio_inicial',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_characters_owner ON characters(telegram_id);
                CREATE TABLE IF NOT EXISTS creation_sessions (
                    telegram_id INTEGER PRIMARY KEY, faction_id TEXT, race_id TEXT, class_id TEXT,
                    step TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, telegram_id INTEGER,
                    event TEXT NOT NULL, details TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def upsert_user(self, telegram_id: int, username: str | None, first_name: str | None) -> None:
        with self.connection() as conn:
            conn.execute("""INSERT INTO users(telegram_id, username, first_name) VALUES(?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET username=excluded.username,
                first_name=excluded.first_name, last_seen_at=CURRENT_TIMESTAMP""",
                (telegram_id, username, first_name))

    def set_session(self, telegram_id: int, step: str, faction_id: str | None = None,
                    race_id: str | None = None, class_id: str | None = None) -> None:
        with self.connection() as conn:
            conn.execute("""INSERT INTO creation_sessions(telegram_id, faction_id, race_id, class_id, step)
                VALUES(?, ?, ?, ?, ?) ON CONFLICT(telegram_id) DO UPDATE SET
                faction_id=COALESCE(excluded.faction_id, creation_sessions.faction_id),
                race_id=COALESCE(excluded.race_id, creation_sessions.race_id),
                class_id=COALESCE(excluded.class_id, creation_sessions.class_id),
                step=excluded.step, updated_at=CURRENT_TIMESTAMP""",
                (telegram_id, faction_id, race_id, class_id, step))

    def get_session(self, telegram_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM creation_sessions WHERE telegram_id=?", (telegram_id,)).fetchone()
            return dict(row) if row else None

    def cancel_session(self, telegram_id: int) -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM creation_sessions WHERE telegram_id=?", (telegram_id,))

    def create_character(self, telegram_id: int, name: str, faction_id: str, race_id: str, class_id: str) -> int:
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.execute("""INSERT INTO characters(telegram_id, name, faction_id, race_id, class_id)
                VALUES(?, ?, ?, ?, ?)""", (telegram_id, name, faction_id, race_id, class_id))
            character_id = int(cursor.lastrowid)
            conn.execute("DELETE FROM creation_sessions WHERE telegram_id=?", (telegram_id,))
            conn.execute("INSERT INTO audit_log(telegram_id, event, details) VALUES(?, 'character_created', ?)",
                         (telegram_id, f"character_id={character_id}"))
            return character_id

    def get_character(self, character_id: int, telegram_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM characters WHERE id=? AND telegram_id=?",
                               (character_id, telegram_id)).fetchone()
            return dict(row) if row else None

    def list_characters(self, telegram_id: int) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM characters WHERE telegram_id=? ORDER BY created_at, id",
                                (telegram_id,)).fetchall()
            return [dict(row) for row in rows]
