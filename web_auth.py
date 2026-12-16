"""Identidad de la app web: código de enlace de un solo uso y sesiones.

La cuenta sigue siendo la de Telegram (``telegram_id`` es la identidad
canónica en toda la base). El jugador pide un código corto en el bot
(comando ``/app``, solo chat privado), lo pega en la app y recibe una
sesión con caducidad. No hay contraseñas nuevas.

Seguridad:
- El código y el token de sesión se guardan solo como hash SHA-256.
- El código caduca a los 10 minutos y se consume una sola vez.
- Generar un código nuevo invalida los anteriores de la cuenta.
- La sesión caduca a los 30 días y se puede revocar (salir).
- Una cuenta suspendida no puede enlazar ni usar la app.
"""
from __future__ import annotations

import hashlib
import secrets
import sqlite3
import time
from typing import Any

from admin_system import is_suspended

LINK_CODE_TTL_SECONDS = 10 * 60
SESSION_TTL_SECONDS = 30 * 24 * 60 * 60
# Sin caracteres ambiguos (0/O, 1/I/L) para dictarlo o copiarlo en el teléfono.
_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_CODE_LENGTH = 8


def initialize_web_schema(conn: sqlite3.Connection) -> None:
    """Tablas web (esquema v8, aditivo: no toca ninguna tabla existente)."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS web_link_codes (
            code_hash TEXT PRIMARY KEY,
            telegram_id INTEGER NOT NULL,
            expires_at REAL NOT NULL,
            used_at REAL,
            created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_web_link_codes_account
            ON web_link_codes(telegram_id);
        CREATE TABLE IF NOT EXISTS web_sessions (
            token_hash TEXT PRIMARY KEY,
            telegram_id INTEGER NOT NULL,
            expires_at REAL NOT NULL,
            created_at REAL NOT NULL,
            last_seen_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_web_sessions_account
            ON web_sessions(telegram_id);
        """
    )


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_code(raw: str | None) -> str:
    """Acepta el código con guiones, espacios y minúsculas."""
    if not raw:
        return ""
    return "".join(ch for ch in raw.upper() if ch.isalnum())


def format_code(code: str) -> str:
    return f"{code[:4]}-{code[4:]}" if len(code) == _CODE_LENGTH else code


def create_link_code(db: Any, telegram_id: int, now: float | None = None) -> str:
    """Crea un código de enlace para la cuenta y devuelve el texto a mostrar.

    Invalida cualquier código anterior sin usar de la misma cuenta.
    """
    now = time.time() if now is None else now
    code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(_CODE_LENGTH))
    with db.connection() as conn:
        initialize_web_schema(conn)
        conn.execute(
            "UPDATE web_link_codes SET used_at=? "
            "WHERE telegram_id=? AND used_at IS NULL",
            (now, int(telegram_id)),
        )
        conn.execute(
            "INSERT INTO web_link_codes(code_hash, telegram_id, expires_at, created_at) "
            "VALUES(?,?,?,?)",
            (_hash(code), int(telegram_id), now + LINK_CODE_TTL_SECONDS, now),
        )
    return format_code(code)


def redeem_link_code(
    db: Any, raw_code: str | None, now: float | None = None
) -> dict[str, Any] | None:
    """Canjea el código por una sesión. Devuelve None si no es válido.

    El consumo es atómico: dos canjes simultáneos del mismo código solo
    pueden producir una sesión.
    """
    now = time.time() if now is None else now
    code = normalize_code(raw_code)
    if len(code) != _CODE_LENGTH:
        return None
    with db.connection() as conn:
        initialize_web_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT telegram_id, expires_at, used_at FROM web_link_codes "
            "WHERE code_hash=?",
            (_hash(code),),
        ).fetchone()
        if not row or row["used_at"] is not None or float(row["expires_at"]) <= now:
            return None
        telegram_id = int(row["telegram_id"])
        cursor = conn.execute(
            "UPDATE web_link_codes SET used_at=? WHERE code_hash=? AND used_at IS NULL",
            (now, _hash(code)),
        )
        if cursor.rowcount != 1:
            return None
    if is_suspended(db, telegram_id):
        return None
    token = secrets.token_urlsafe(32)
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO web_sessions(token_hash, telegram_id, expires_at, created_at, last_seen_at) "
            "VALUES(?,?,?,?,?)",
            (_hash(token), telegram_id, now + SESSION_TTL_SECONDS, now, now),
        )
    return {"token": token, "telegram_id": telegram_id,
            "expires_at": now + SESSION_TTL_SECONDS}


def session_account(
    db: Any, token: str | None, now: float | None = None
) -> int | None:
    """Devuelve el telegram_id de una sesión válida, o None.

    Una cuenta suspendida pierde el acceso web igual que en el bot.
    """
    if not token:
        return None
    now = time.time() if now is None else now
    with db.connection() as conn:
        initialize_web_schema(conn)
        row = conn.execute(
            "SELECT telegram_id, expires_at FROM web_sessions WHERE token_hash=?",
            (_hash(token),),
        ).fetchone()
        if not row:
            return None
        if float(row["expires_at"]) <= now:
            conn.execute(
                "DELETE FROM web_sessions WHERE token_hash=?", (_hash(token),)
            )
            return None
        telegram_id = int(row["telegram_id"])
        conn.execute(
            "UPDATE web_sessions SET last_seen_at=? WHERE token_hash=?",
            (now, _hash(token)),
        )
    if is_suspended(db, telegram_id):
        return None
    return telegram_id


def revoke_session(db: Any, token: str | None) -> bool:
    if not token:
        return False
    with db.connection() as conn:
        initialize_web_schema(conn)
        cursor = conn.execute(
            "DELETE FROM web_sessions WHERE token_hash=?", (_hash(token),)
        )
        return cursor.rowcount == 1


def revoke_account_sessions(db: Any, telegram_id: int) -> int:
    """Cierra todas las sesiones web de una cuenta (p. ej. al suspenderla)."""
    with db.connection() as conn:
        initialize_web_schema(conn)
        cursor = conn.execute(
            "DELETE FROM web_sessions WHERE telegram_id=?", (int(telegram_id),)
        )
        return cursor.rowcount
