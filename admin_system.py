"""Administración de cuentas y rangos con auditoría (esquema v7 aditivo).

Rangos y permisos mínimos:
- ``moderador``: consultar cuentas, suspender y reactivar.
- ``admin``: lo anterior + recompensas y retiros de oro/objetos/XP.
- ``superadmin``: lo anterior + gestionar rangos y ver la auditoría.
- ``owner``: rango máximo del propietario; solo un owner puede concederlo
  y nadie por debajo puede tocar a un owner.

Los IDs numéricos de ``ADMIN_TELEGRAM_IDS`` (entorno privado) actúan como
owner de arranque: no se guardan en la base, no pueden ser suspendidos ni
degradados desde el bot (solo pueden persistir su propio rango ``owner``
con una acción auditada). Ningún rango se asigna automáticamente a cuentas
reales; solo lo hace un superadmin/owner con una acción auditada.

La palabra ANK está reservada para la cuenta owner: ningún otro jugador
puede usarla como nombre de personaje ni de gremio.

Toda acción sensible exige motivo y clave de idempotencia, se ejecuta en una
transacción y deja en ``admin_audit_log`` actor, objetivo, motivo,
antes/después y fecha. Repetir la misma clave no reaplica el efecto.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sqlite3
import unicodedata
from typing import Any

from admin_access import is_admin
from item_data import get_item
from progression import apply_experience

RANKS = ("moderador", "admin", "superadmin", "owner")
RANK_LEVEL = {rank: index + 1 for index, rank in enumerate(RANKS)}
PERMISSIONS: dict[str, frozenset[str]] = {
    "moderador": frozenset({"view", "suspend"}),
    "admin": frozenset({"view", "suspend", "economy"}),
    "superadmin": frozenset({"view", "suspend", "economy", "ranks", "audit"}),
    "owner": frozenset({"view", "suspend", "economy", "ranks", "audit"}),
}

RESERVED_NAME_MESSAGE = (
    "Ese nombre lleva la palabra ANK, que es un nombre reservado del juego "
    "y solo puede usarlo la cuenta propietaria. Prueba con otro nombre."
)
# Huella (SHA-256 con sal de aplicación) del correo canónico del
# propietario. El correo en claro nunca va en el repositorio: solo esta
# huella, que permite reconocer su cuenta al entrar y concederle el
# rango owner sin variables de entorno. Cambiar de propietario = cambiar
# esta huella en una PR.
OWNER_EMAIL_HASH = (
    "edeb2174e8f2ea3a18113f2236393d01e923d30dfa0e1e30ffdb0d01722ed65f"
)
_OWNER_EMAIL_SALT = "game-ank-owner-v1:"

MAX_GOLD_DELTA = 1_000_000
MAX_XP_GRANT = 1_000_000
MAX_ITEM_QUANTITY = 10_000


_ACCOUNT_ADMIN_STATE_DDL = """
    CREATE TABLE {name} (
        telegram_id INTEGER PRIMARY KEY,
        rank TEXT CHECK(rank IN ('moderador','admin','superadmin','owner')),
        suspended_at TEXT,
        suspension_reason TEXT,
        suspended_by INTEGER,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_by INTEGER,
        FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
    )
"""


def initialize_admin_schema(conn: sqlite3.Connection) -> None:
    """Tablas administrativas aditivas (v6) y rango owner (v7).

    La v7 solo amplía el CHECK de rangos para admitir ``owner``: si la tabla
    v6 ya existe, se reconstruye copiando todas sus filas, sin tocar
    personajes, progreso ni la auditoría.
    """
    existing = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' "
        "AND name='account_admin_state'"
    ).fetchone()
    if existing is None:
        conn.execute(_ACCOUNT_ADMIN_STATE_DDL.format(name="account_admin_state"))
    elif "'owner'" not in (existing[0] or ""):
        conn.execute(
            _ACCOUNT_ADMIN_STATE_DDL.format(name="account_admin_state_v7")
        )
        conn.execute(
            """INSERT INTO account_admin_state_v7(
                   telegram_id,rank,suspended_at,suspension_reason,
                   suspended_by,updated_at,updated_by)
               SELECT telegram_id,rank,suspended_at,suspension_reason,
                      suspended_by,updated_at,updated_by
               FROM account_admin_state"""
        )
        conn.execute("DROP TABLE account_admin_state")
        conn.execute(
            "ALTER TABLE account_admin_state_v7 RENAME TO account_admin_state"
        )
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS admin_audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idempotency_key TEXT NOT NULL UNIQUE,
            actor_id INTEGER NOT NULL,
            target_telegram_id INTEGER,
            target_character_id INTEGER,
            action TEXT NOT NULL,
            reason TEXT NOT NULL,
            before_json TEXT NOT NULL DEFAULT '{}',
            after_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_admin_audit_target_time
            ON admin_audit_log(target_telegram_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_admin_audit_actor_time
            ON admin_audit_log(actor_id, created_at DESC);
        """
    )


def _state_row(conn: sqlite3.Connection, telegram_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM account_admin_state WHERE telegram_id=?", (telegram_id,)
    ).fetchone()
    return dict(row) if row else None


def _canonical_email(raw: str) -> str:
    """Forma canónica de un correo, igual que en ``email_auth``."""
    email = str(raw or "").strip().lower()
    if "@" not in email:
        return ""
    local, domain = email.rsplit("@", 1)
    local = local.split("+", 1)[0]
    if domain in ("gmail.com", "googlemail.com"):
        local = local.replace(".", "")
        domain = "gmail.com"
    if not local or not domain:
        return ""
    return f"{local}@{domain}"


def _canonical_gmail(raw: str) -> str:
    return _canonical_email(raw)


def _owner_email_hash(canonical_email: str) -> str:
    return hashlib.sha256(
        (_OWNER_EMAIL_SALT + canonical_email).encode("utf-8")
    ).hexdigest()


def _account_email_normalized(db: Any, telegram_id: int) -> str:
    try:
        with db.connection() as conn:
            row = conn.execute(
                "SELECT email_normalized FROM account_credentials "
                "WHERE account_id=?", (int(telegram_id),)).fetchone()
    except (sqlite3.OperationalError, AttributeError):
        return ""
    return str(row[0] or "") if row else ""


def is_owner_email_account(db: Any, telegram_id: int | None) -> bool:
    """True si el correo de la cuenta es el del propietario.

    Se reconoce por la huella ``OWNER_EMAIL_HASH`` guardada en el código
    (sin correo en claro en el repo) o, si está puesta, por la variable
    privada ``OWNER_EMAIL``. El correo se compara en su forma canónica,
    así que las variantes con puntos/+sufijo/googlemail del mismo buzón
    cuentan como la misma cuenta (y el registro único impide que otra
    persona se cree una cuenta con esas variantes).
    """
    if telegram_id is None:
        return False
    normalized = _account_email_normalized(db, int(telegram_id))
    if not normalized:
        return False
    if hmac.compare_digest(
            _owner_email_hash(normalized), OWNER_EMAIL_HASH):
        return True
    owner_email = _canonical_email(os.getenv("OWNER_EMAIL", ""))
    return bool(owner_email) and normalized == owner_email


def ensure_owner_grant(db: Any, telegram_id: int | None) -> bool:
    """Concede y persiste ``owner`` a la cuenta del propietario.

    Se llama al entrar y al cargar la cuenta en la app: si el correo
    coincide con la huella del propietario y el rango aún no está
    persistido, se asigna una sola vez, auditado e idempotente. Volver
    a entrar no duplica la auditoría. Devuelve True si la cuenta es la
    propietaria.
    """
    if telegram_id is None or not is_owner_email_account(db, telegram_id):
        return False
    account_id = int(telegram_id)
    with db.connection() as conn:
        initialize_admin_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        before_row = _state_row(conn, account_id) or {}
        if before_row.get("rank") == "owner":
            return True
        duplicate = _duplicate(
            conn, f"owner-email-grant-{account_id}", account_id,
            "set_rank", account_id, None, {"rank": "owner"},
            "Rango owner concedido a la cuenta del propietario")
        if duplicate:
            return True
        conn.execute(
            """INSERT INTO account_admin_state(telegram_id,rank,updated_by)
               VALUES(?,?,?)
               ON CONFLICT(telegram_id) DO UPDATE SET
                   rank=excluded.rank, updated_by=excluded.updated_by,
                   updated_at=CURRENT_TIMESTAMP""",
            (account_id, "owner", account_id),
        )
        _audit(
            conn, key=f"owner-email-grant-{account_id}",
            actor_id=account_id, action="set_rank",
            target_telegram_id=account_id, target_character_id=None,
            reason="Rango owner concedido a la cuenta del propietario",
            before={"rank": before_row.get("rank")},
            after={"rank": "owner"},
        )
    return True


def claim_owner(db: Any, account_id: int, raw_code: str) -> dict[str, Any]:
    """Reclama el rango owner con el código privado OWNER_CLAIM_CODE.

    El código vive solo en el entorno privado de Render, nunca en el
    repo. Si además está OWNER_EMAIL, la cuenta debe tener ese correo.
    El rango queda persistido y auditado; el código puede retirarse del
    entorno tras reclamar.
    """
    expected = os.getenv("OWNER_CLAIM_CODE", "").strip()
    code = str(raw_code or "").strip()
    if not expected or not code or not hmac.compare_digest(code, expected):
        return _error("invalid_claim_code")
    owner_email = _canonical_email(os.getenv("OWNER_EMAIL", ""))
    with db.connection() as conn:
        initialize_admin_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        if owner_email:
            try:
                row = conn.execute(
                    "SELECT email_normalized FROM account_credentials "
                    "WHERE account_id=?", (int(account_id),)).fetchone()
            except sqlite3.OperationalError:
                row = None
            if not row or row[0] != owner_email:
                return _error("owner_email_mismatch")
        duplicate = _duplicate(
            conn, f"owner-claim-{int(account_id)}", int(account_id),
            "set_rank", int(account_id), None, {"rank": "owner"},
            "Reclamación de propietario con código privado")
        if duplicate:
            return duplicate
        before_row = _state_row(conn, int(account_id)) or {}
        before = {"rank": before_row.get("rank")}
        conn.execute(
            """INSERT INTO account_admin_state(telegram_id,rank,updated_by)
               VALUES(?,?,?)
               ON CONFLICT(telegram_id) DO UPDATE SET
                   rank=excluded.rank, updated_by=excluded.updated_by,
                   updated_at=CURRENT_TIMESTAMP""",
            (int(account_id), "owner", int(account_id)),
        )
        return _audit(
            conn, key=f"owner-claim-{int(account_id)}",
            actor_id=int(account_id), action="set_rank",
            target_telegram_id=int(account_id), target_character_id=None,
            reason="Reclamación de propietario con código privado",
            before=before, after={"rank": "owner"},
        )


def effective_rank(db: Any, telegram_id: int | None) -> str | None:
    """Rango efectivo: entorno privado = owner de arranque.

    Una cuenta suspendida no conserva permisos a nivel API, no solo por el
    middleware de Telegram.
    """
    if telegram_id is None:
        return None
    if is_admin(int(telegram_id)) or is_owner_email_account(db, telegram_id):
        return "owner"
    try:
        with db.connection() as conn:
            row = _state_row(conn, int(telegram_id))
    except (sqlite3.OperationalError, AttributeError):
        # Base aún sin inicializar: sin rango almacenado que consultar.
        return None
    if row and row.get("suspended_at"):
        return None
    return row["rank"] if row and row.get("rank") in RANK_LEVEL else None


def has_permission(db: Any, telegram_id: int | None, permission: str) -> bool:
    rank = effective_rank(db, telegram_id)
    return bool(rank and permission in PERMISSIONS[rank])


def is_owner(db: Any, telegram_id: int | None) -> bool:
    """True solo para la cuenta propietaria (arranque o rango persistido)."""
    return effective_rank(db, telegram_id) == "owner"


def contains_reserved_ank(name: str | None) -> bool:
    """Detecta la palabra reservada ANK en un nombre propuesto.

    Insensible a mayúsculas y acentos. ANK cuenta como palabra/token
    separado por espacios, guiones, guiones bajos, puntos o números
    («ANK», «Lord ANK», «ANK_07», «x-ANK», «ANK07») y con separadores
    entre letras («A.N.K», «A_N_K», «A N K»). No bloquea nombres que solo
    contienen las letras dentro de otra palabra (Frank, Tank, Banco,
    Ankara).
    """
    if not name:
        return False
    decomposed = unicodedata.normalize("NFKD", str(name))
    plain = "".join(
        ch for ch in decomposed if not unicodedata.combining(ch)
    ).casefold()
    tokens = [token for token in re.split(r"[^a-z0-9]+", plain) if token]
    for token in tokens:
        if token == "ank" or re.fullmatch(r"ank[0-9]+|[0-9]+ank", token):
            return True
    for first, second, third in zip(tokens, tokens[1:], tokens[2:]):
        if first == "a" and second == "n" and re.fullmatch(r"k[0-9]*", third):
            return True
    return False


def can_use_reserved_name(db: Any, telegram_id: int | None, name: str | None) -> bool:
    """El nombre es usable si no lleva ANK o si la cuenta es la owner."""
    return not contains_reserved_ank(name) or is_owner(db, telegram_id)


def account_admin_state(db: Any, telegram_id: int) -> dict[str, Any]:
    with db.connection() as conn:
        row = _state_row(conn, int(telegram_id)) or {}
    return {
        "telegram_id": int(telegram_id),
        "rank": effective_rank(db, telegram_id),
        "stored_rank": row.get("rank"),
        "bootstrap_owner": is_admin(int(telegram_id)) or is_owner_email_account(db, telegram_id),
        "suspended": bool(row.get("suspended_at")),
        "suspended_at": row.get("suspended_at"),
        "suspension_reason": row.get("suspension_reason"),
        "suspended_by": row.get("suspended_by"),
    }


def is_suspended(db: Any, telegram_id: int | None) -> bool:
    if telegram_id is None or is_admin(int(telegram_id)) \
            or is_owner_email_account(db, telegram_id):
        return False
    with db.connection() as conn:
        row = conn.execute(
            "SELECT suspended_at FROM account_admin_state WHERE telegram_id=?",
            (int(telegram_id),),
        ).fetchone()
    return bool(row and row[0])


def _error(code: str) -> dict[str, Any]:
    return {"status": "error", "code": code}


def _validate_common(reason: str, idempotency_key: str) -> dict[str, Any] | None:
    if not reason or not reason.strip():
        return _error("reason_required")
    if len(reason.strip()) > 300:
        return _error("reason_too_long")
    if not idempotency_key or not (8 <= len(idempotency_key) <= 128):
        return _error("idempotency_key_required")
    return None


def _duplicate(
    conn: sqlite3.Connection, key: str, actor_id: int, action: str,
    target_telegram_id: int | None, target_character_id: int | None,
    expected_after: dict[str, Any] | None = None, reason: str | None = None,
) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM admin_audit_log WHERE idempotency_key=?", (key,)
    ).fetchone()
    if not row:
        return None
    after = json.loads(row["after_json"])
    payload_differs = bool(expected_after) and any(
        after.get(field) != value for field, value in expected_after.items()
    )
    if (
        int(row["actor_id"]) != int(actor_id)
        or row["action"] != action
        or row["target_telegram_id"] != target_telegram_id
        or row["target_character_id"] != target_character_id
        or payload_differs
        or (reason is not None and row["reason"] != reason.strip())
    ):
        return _error("idempotency_conflict")
    return {
        "status": "duplicate",
        "audit_id": int(row["id"]),
        "before": json.loads(row["before_json"]),
        "after": json.loads(row["after_json"]),
    }


def _audit(
    conn: sqlite3.Connection, *, key: str, actor_id: int, action: str,
    target_telegram_id: int | None, target_character_id: int | None,
    reason: str, before: dict[str, Any], after: dict[str, Any],
) -> dict[str, Any]:
    cursor = conn.execute(
        """INSERT INTO admin_audit_log(
               idempotency_key,actor_id,target_telegram_id,target_character_id,
               action,reason,before_json,after_json)
           VALUES(?,?,?,?,?,?,?,?)""",
        (
            key, int(actor_id), target_telegram_id, target_character_id, action,
            reason.strip(), json.dumps(before, ensure_ascii=False, sort_keys=True),
            json.dumps(after, ensure_ascii=False, sort_keys=True),
        ),
    )
    return {"status": "ok", "audit_id": int(cursor.lastrowid),
            "before": before, "after": after}


def _actor_rank_in_conn(conn: sqlite3.Connection, actor_id: int) -> str | None:
    if is_admin(int(actor_id)):
        return "owner"
    row = _state_row(conn, int(actor_id))
    if row and row.get("suspended_at"):
        return None
    return row["rank"] if row and row.get("rank") in RANK_LEVEL else None


def _target_rank_in_conn(conn: sqlite3.Connection, target_id: int) -> str | None:
    if is_admin(int(target_id)):
        return "owner"
    row = _state_row(conn, int(target_id))
    return row["rank"] if row and row.get("rank") in RANK_LEVEL else None


def _economy_guard(
    conn: sqlite3.Connection, actor_id: int, actor_rank: str, target_id: int,
) -> dict[str, Any] | None:
    """Sin auto-economía ni actuar sobre rango igual/superior (salvo arranque)."""
    if int(actor_id) == int(target_id) and not is_admin(int(actor_id)):
        return _error("cannot_adjust_self")
    if is_admin(int(target_id)) and not is_admin(int(actor_id)):
        return _error("target_rank_too_high")
    if not is_admin(int(actor_id)) and not _can_act_on_rank(
        actor_rank, _target_rank_in_conn(conn, target_id)
    ):
        return _error("target_rank_too_high")
    return None


def _can_act_on_rank(actor_rank: str, target_rank: str | None) -> bool:
    if target_rank is None:
        return True
    return RANK_LEVEL[actor_rank] > RANK_LEVEL[target_rank]


def set_rank(
    db: Any, actor_id: int, target_id: int, rank: str | None,
    reason: str, idempotency_key: str,
) -> dict[str, Any]:
    """Asigna o retira un rango (superadmin/owner, auditado).

    Solo un owner puede conceder ``owner`` o tocar el rango de otro owner.
    El owner de arranque no puede degradarse ni ser degradado: la única
    acción permitida sobre su cuenta es persistir su rango ``owner``.
    """
    invalid = _validate_common(reason, idempotency_key)
    if invalid:
        return invalid
    if rank is not None and rank not in RANK_LEVEL:
        return _error("invalid_rank")
    persisting_bootstrap_owner = is_admin(int(target_id)) and rank == "owner"
    if int(actor_id) == int(target_id) and not persisting_bootstrap_owner:
        return _error("cannot_change_own_rank")
    if is_admin(int(target_id)) and not persisting_bootstrap_owner:
        return _error("bootstrap_owner_immutable")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        actor_rank = _actor_rank_in_conn(conn, actor_id)
        if not actor_rank or "ranks" not in PERMISSIONS[actor_rank]:
            return _error("permission_denied")
        if rank == "owner" and actor_rank != "owner":
            return _error("permission_denied")
        duplicate = _duplicate(conn, idempotency_key, actor_id, "set_rank", int(target_id), None, {"rank": rank}, reason)
        if duplicate:
            return duplicate
        if not conn.execute(
            "SELECT 1 FROM users WHERE telegram_id=?", (int(target_id),)
        ).fetchone():
            return _error("target_not_found")
        before_row = _state_row(conn, int(target_id)) or {}
        before = {"rank": before_row.get("rank")}
        if not is_admin(int(actor_id)) and not _can_act_on_rank(
            actor_rank, before["rank"]
        ) and not (actor_rank == "owner" and before["rank"] == "owner"):
            return _error("target_rank_too_high")
        conn.execute(
            """INSERT INTO account_admin_state(telegram_id,rank,updated_by)
               VALUES(?,?,?)
               ON CONFLICT(telegram_id) DO UPDATE SET
                   rank=excluded.rank, updated_by=excluded.updated_by,
                   updated_at=CURRENT_TIMESTAMP""",
            (int(target_id), rank, int(actor_id)),
        )
        return _audit(
            conn, key=idempotency_key, actor_id=actor_id, action="set_rank",
            target_telegram_id=int(target_id), target_character_id=None,
            reason=reason, before=before, after={"rank": rank},
        )


def _cancel_active_listings(conn: sqlite3.Connection, target_id: int) -> list[dict[str, Any]]:
    """Al suspender, retira ofertas activas y devuelve objetos a la mochila."""
    rows = conn.execute(
        """SELECT l.id,l.seller_character_id,l.item_id,l.quantity
           FROM market_listings l JOIN characters c ON c.id=l.seller_character_id
           WHERE c.telegram_id=? AND l.status='active'""",
        (int(target_id),),
    ).fetchall()
    cancelled = []
    for row in rows:
        conn.execute(
            "UPDATE market_listings SET status='cancelled' WHERE id=?", (row["id"],)
        )
        conn.execute(
            """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,?)
               ON CONFLICT(character_id,item_id)
               DO UPDATE SET quantity=quantity+excluded.quantity""",
            (row["seller_character_id"], row["item_id"], row["quantity"]),
        )
        cancelled.append({
            "listing_id": int(row["id"]),
            "character_id": int(row["seller_character_id"]),
            "item_id": row["item_id"],
            "quantity": int(row["quantity"]),
        })
    return cancelled


def set_suspension(
    db: Any, actor_id: int, target_id: int, suspended: bool,
    reason: str, idempotency_key: str,
) -> dict[str, Any]:
    """Suspende o reactiva una cuenta con jerarquía de rangos y auditoría."""
    invalid = _validate_common(reason, idempotency_key)
    if invalid:
        return invalid
    action = "suspend" if suspended else "reactivate"
    if int(actor_id) == int(target_id):
        return _error("cannot_suspend_self")
    if is_admin(int(target_id)):
        return _error("bootstrap_owner_immutable")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        actor_rank = _actor_rank_in_conn(conn, actor_id)
        if not actor_rank or "suspend" not in PERMISSIONS[actor_rank]:
            return _error("permission_denied")
        duplicate = _duplicate(conn, idempotency_key, actor_id, action, int(target_id), None, {"suspended": suspended}, reason)
        if duplicate:
            return duplicate
        if not conn.execute(
            "SELECT 1 FROM users WHERE telegram_id=?", (int(target_id),)
        ).fetchone():
            return _error("target_not_found")
        row = _state_row(conn, int(target_id)) or {}
        target_rank = row.get("rank") if row.get("rank") in RANK_LEVEL else None
        if not is_admin(int(actor_id)) and not _can_act_on_rank(actor_rank, target_rank):
            return _error("target_rank_too_high")
        was_suspended = bool(row.get("suspended_at"))
        before = {"suspended": was_suspended, "rank": target_rank}
        if was_suspended and not suspended and not is_admin(int(actor_id)):
            suspender_rank = _target_rank_in_conn(conn, int(row["suspended_by"])) \
                if row.get("suspended_by") else None
            if suspender_rank and not _can_act_on_rank(actor_rank, suspender_rank):
                return _error("target_rank_too_high")
        if was_suspended == suspended:
            # Auditar también el no-cambio: la clave queda registrada y no
            # puede reutilizarse después para aplicar de verdad.
            return _audit(
                conn, key=idempotency_key, actor_id=actor_id, action=action,
                target_telegram_id=int(target_id), target_character_id=None,
                reason=reason, before=before,
                after={"suspended": suspended, "rank": target_rank,
                       "cancelled_listings": []},
            )
        cancelled: list[dict[str, Any]] = []
        if suspended:
            cancelled = _cancel_active_listings(conn, int(target_id))
            conn.execute(
                """INSERT INTO account_admin_state(
                       telegram_id,suspended_at,suspension_reason,suspended_by,updated_by)
                   VALUES(?,CURRENT_TIMESTAMP,?,?,?)
                   ON CONFLICT(telegram_id) DO UPDATE SET
                       suspended_at=CURRENT_TIMESTAMP,
                       suspension_reason=excluded.suspension_reason,
                       suspended_by=excluded.suspended_by,
                       updated_by=excluded.updated_by,
                       updated_at=CURRENT_TIMESTAMP""",
                (int(target_id), reason.strip(), int(actor_id), int(actor_id)),
            )
        else:
            conn.execute(
                """UPDATE account_admin_state
                   SET suspended_at=NULL,suspension_reason=NULL,suspended_by=NULL,
                       updated_by=?,updated_at=CURRENT_TIMESTAMP
                   WHERE telegram_id=?""",
                (int(actor_id), int(target_id)),
            )
        after = {"suspended": suspended, "rank": target_rank,
                 "cancelled_listings": cancelled}
        return _audit(
            conn, key=idempotency_key, actor_id=actor_id, action=action,
            target_telegram_id=int(target_id), target_character_id=None,
            reason=reason, before=before, after=after,
        )


def _character_in_conn(conn: sqlite3.Connection, character_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM characters WHERE id=?", (int(character_id),)
    ).fetchone()
    return dict(row) if row else None


def adjust_gold(
    db: Any, actor_id: int, character_id: int, delta: int,
    reason: str, idempotency_key: str,
) -> dict[str, Any]:
    """Recompensa (delta>0) o retiro (delta<0) de oro, sin saldo negativo."""
    invalid = _validate_common(reason, idempotency_key)
    if invalid:
        return invalid
    if delta == 0 or abs(int(delta)) > MAX_GOLD_DELTA:
        return _error("invalid_amount")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        character = _character_in_conn(conn, character_id)
        target_id = int(character["telegram_id"]) if character else None
        actor_rank = _actor_rank_in_conn(conn, actor_id)
        if not actor_rank or "economy" not in PERMISSIONS[actor_rank]:
            return _error("permission_denied")
        duplicate = _duplicate(
            conn, idempotency_key, actor_id, "adjust_gold", target_id,
            int(character_id), {"delta": int(delta)}, reason,
        )
        if duplicate:
            return duplicate
        if not character:
            return _error("character_not_found")
        guard = _economy_guard(conn, actor_id, actor_rank, target_id)
        if guard:
            return guard
        before_gold = int(character["gold"])
        after_gold = before_gold + int(delta)
        if after_gold < 0:
            return _error("insufficient_gold")
        conn.execute(
            "UPDATE characters SET gold=? WHERE id=?", (after_gold, int(character_id))
        )
        return _audit(
            conn, key=idempotency_key, actor_id=actor_id, action="adjust_gold",
            target_telegram_id=target_id, target_character_id=int(character_id),
            reason=reason, before={"gold": before_gold},
            after={"gold": after_gold, "delta": int(delta)},
        )


def adjust_item(
    db: Any, actor_id: int, character_id: int, item_id: str, delta: int,
    reason: str, idempotency_key: str, location: str = "inventory",
) -> dict[str, Any]:
    """Entrega o retira objetos de mochila/banco. No toca el equipo puesto."""
    invalid = _validate_common(reason, idempotency_key)
    if invalid:
        return invalid
    if location not in ("inventory", "bank_storage"):
        return _error("invalid_location")
    if not get_item(item_id):
        return _error("unknown_item")
    if delta == 0 or abs(int(delta)) > MAX_ITEM_QUANTITY:
        return _error("invalid_amount")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        character = _character_in_conn(conn, character_id)
        target_id = int(character["telegram_id"]) if character else None
        actor_rank = _actor_rank_in_conn(conn, actor_id)
        if not actor_rank or "economy" not in PERMISSIONS[actor_rank]:
            return _error("permission_denied")
        duplicate = _duplicate(
            conn, idempotency_key, actor_id, "adjust_item", target_id,
            int(character_id),
            {"item_id": item_id, "location": location, "delta": int(delta)}, reason,
        )
        if duplicate:
            return duplicate
        if not character:
            return _error("character_not_found")
        guard = _economy_guard(conn, actor_id, actor_rank, target_id)
        if guard:
            return guard
        row = conn.execute(
            f"SELECT quantity FROM {location} WHERE character_id=? AND item_id=?",
            (int(character_id), item_id),
        ).fetchone()
        before_qty = int(row[0]) if row else 0
        after_qty = before_qty + int(delta)
        if after_qty < 0:
            return _error("insufficient_items")
        if after_qty == 0:
            conn.execute(
                f"DELETE FROM {location} WHERE character_id=? AND item_id=?",
                (int(character_id), item_id),
            )
        else:
            conn.execute(
                f"""INSERT INTO {location}(character_id,item_id,quantity) VALUES(?,?,?)
                    ON CONFLICT(character_id,item_id)
                    DO UPDATE SET quantity=excluded.quantity""",
                (int(character_id), item_id, after_qty),
            )
        return _audit(
            conn, key=idempotency_key, actor_id=actor_id, action="adjust_item",
            target_telegram_id=target_id, target_character_id=int(character_id),
            reason=reason,
            before={"item_id": item_id, "location": location, "quantity": before_qty},
            after={"item_id": item_id, "location": location,
                   "quantity": after_qty, "delta": int(delta)},
        )


def grant_xp(
    db: Any, actor_id: int, character_id: int, amount: int,
    reason: str, idempotency_key: str,
) -> dict[str, Any]:
    """Recompensa de XP con la curva central y crecimiento por nivel."""
    invalid = _validate_common(reason, idempotency_key)
    if invalid:
        return invalid
    if amount <= 0 or int(amount) > MAX_XP_GRANT:
        return _error("invalid_amount")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        character = _character_in_conn(conn, character_id)
        target_id = int(character["telegram_id"]) if character else None
        actor_rank = _actor_rank_in_conn(conn, actor_id)
        if not actor_rank or "economy" not in PERMISSIONS[actor_rank]:
            return _error("permission_denied")
        duplicate = _duplicate(
            conn, idempotency_key, actor_id, "grant_xp", target_id,
            int(character_id), {"amount": int(amount)}, reason,
        )
        if duplicate:
            return duplicate
        if not character:
            return _error("character_not_found")
        guard = _economy_guard(conn, actor_id, actor_rank, target_id)
        if guard:
            return guard
        before = {"level": int(character["level"]), "xp": int(character["xp"])}
        level, xp = apply_experience(before["level"], before["xp"], int(amount))
        conn.execute(
            "UPDATE characters SET level=?,xp=? WHERE id=?",
            (level, xp, int(character_id)),
        )
        db._apply_level_growth(conn, int(character_id), level)
        return _audit(
            conn, key=idempotency_key, actor_id=actor_id, action="grant_xp",
            target_telegram_id=target_id, target_character_id=int(character_id),
            reason=reason, before=before,
            after={"level": level, "xp": xp, "amount": int(amount)},
        )


def list_admin_audit(db: Any, limit: int = 20) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 100))
    with db.connection() as conn:
        rows = conn.execute(
            "SELECT * FROM admin_audit_log ORDER BY id DESC LIMIT ?", (safe_limit,)
        ).fetchall()
    result = []
    for row in rows:
        entry = dict(row)
        entry["before"] = json.loads(entry.pop("before_json"))
        entry["after"] = json.loads(entry.pop("after_json"))
        result.append(entry)
    return result
