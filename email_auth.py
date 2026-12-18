"""Cuentas con correo y gestión de cuenta (esquema v9, registro beta).

La identidad interna sigue siendo ``users.telegram_id``: las cuentas de
Telegram conservan su ID positivo y las cuentas creadas con correo
reciben un ID interno negativo, invisible para los jugadores. Así la
misma lógica, personajes, rangos y suspensión sirven para ambas vías.

Registro abierto beta (decisión del propietario, 2026-12-16): cualquiera
se crea cuenta con cualquier correo y contraseña y entra a jugar sin
código de verificación y sin Google. Se mantienen las protecciones que
no estorban:
- Una cuenta por correo en su forma canónica (en Gmail/Googlemail se
  ignoran puntos y sufijos ``+algo``; en el resto, el sufijo ``+algo``).
- Crear de nuevo un correo ya registrado no borra ni toca la cuenta
  existente, su contraseña, personajes ni sesiones.
- Contraseñas con scrypt y sal aleatoria; nunca en claro ni en logs.
- Bloqueo temporal tras intentos fallidos de entrada.
Las cuentas que quedaron pendientes de verificar con el sistema anterior
se activan al entrar con su contraseña.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from typing import Any, Callable

from admin_system import ensure_owner_grant, is_suspended
from web_auth import (
    consume_link_code,
    create_session,
    initialize_web_schema,
    list_sessions,
    revoke_account_sessions,
    revoke_other_sessions,
    revoke_session_by_id,
)

CODE_TTL_SECONDS = 15 * 60
CODE_MAX_ATTEMPTS = 5
CODE_RESEND_COOLDOWN = 60
CODE_MAX_PER_HOUR = 5
LOGIN_MAX_FAILURES = 5
LOGIN_LOCK_SECONDS = 15 * 60
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128

_GMAIL_DOMAINS = {"gmail.com", "googlemail.com"}
_DISPOSABLE_DOMAINS = {
    "mailinator.com", "tempmail.com", "temp-mail.org", "10minutemail.com",
    "guerrillamail.com", "yopmail.com", "throwawaymail.com", "sharklasers.com",
    "getnada.com", "maildrop.cc", "dispostable.com", "fakeinbox.com",
}
_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")

Sender = Callable[[str, str, str], None]


class AuthError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def initialize_email_schema(conn: sqlite3.Connection) -> None:
    """Tablas de credenciales de correo (v9, aditivo)."""
    initialize_web_schema(conn)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS account_credentials (
            account_id INTEGER PRIMARY KEY
                REFERENCES users(telegram_id) ON DELETE CASCADE,
            email TEXT,
            email_normalized TEXT,
            password_hash TEXT,
            email_verified_at REAL,
            pending_email TEXT,
            pending_normalized TEXT,
            failed_logins INTEGER NOT NULL DEFAULT 0,
            locked_until REAL,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_credentials_email
            ON account_credentials(email_normalized)
            WHERE email_normalized IS NOT NULL;
        CREATE UNIQUE INDEX IF NOT EXISTS idx_credentials_pending_email
            ON account_credentials(pending_normalized)
            WHERE pending_normalized IS NOT NULL;
        CREATE TABLE IF NOT EXISTS email_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL
                REFERENCES users(telegram_id) ON DELETE CASCADE,
            purpose TEXT NOT NULL
                CHECK(purpose IN ('register','link','change','reset')),
            email_normalized TEXT NOT NULL,
            code_hash TEXT NOT NULL,
            expires_at REAL NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            used_at REAL,
            created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_email_codes_account
            ON email_codes(account_id, purpose, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_email_codes_email
            ON email_codes(email_normalized, created_at DESC);
        """
    )
    # «Entrar con Google»: identidad Google enlazada (aditivo, mismo v9).
    columns = {row[1] for row in conn.execute(
        "PRAGMA table_info(account_credentials)")}
    if "google_sub" not in columns:
        conn.execute(
            "ALTER TABLE account_credentials ADD COLUMN google_sub TEXT")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_credentials_google_sub "
        "ON account_credentials(google_sub) WHERE google_sub IS NOT NULL")


# --- Correo y contraseña ---------------------------------------------------

def normalize_email(raw: str | None) -> tuple[str, str]:
    """Devuelve (correo visible, forma canónica) o lanza AuthError.

    Beta: vale cualquier correo con formato válido, sin exigir Gmail ni
    que el dominio exista. La forma canónica evita cuentas duplicadas con
    variantes: en Gmail/Googlemail se ignoran puntos y sufijos ``+algo``
    y ambos dominios cuentan como el mismo; en el resto de dominios se
    ignora el sufijo ``+algo``.
    """
    email = str(raw or "").strip().lower()
    if len(email) > 254 or not _EMAIL_RE.match(email):
        raise AuthError("Escribe un correo válido, por ejemplo "
                        "nombre@ejemplo.com.")
    local, domain = email.rsplit("@", 1)
    if local.startswith(".") or local.endswith(".") or ".." in local \
            or domain.startswith((".", "-")) or domain.endswith((".", "-")) \
            or ".." in domain:
        raise AuthError("Escribe un correo válido, por ejemplo "
                        "nombre@ejemplo.com.")
    canonical_local = local.split("+", 1)[0]
    if domain in _GMAIL_DOMAINS:
        canonical_local = canonical_local.replace(".", "")
        domain = "gmail.com"
    if not canonical_local:
        raise AuthError("Escribe un correo válido, por ejemplo "
                        "nombre@ejemplo.com.")
    return email, f"{canonical_local}@{domain}"


def _validate_password(password: str | None) -> str:
    value = str(password or "")
    if len(value) < PASSWORD_MIN_LENGTH:
        raise AuthError(
            f"La contraseña debe tener al menos {PASSWORD_MIN_LENGTH} "
            "caracteres.")
    if len(value) > PASSWORD_MAX_LENGTH:
        raise AuthError("La contraseña es demasiado larga.")
    return value


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt,
                            n=16384, r=8, p=1, dklen=32)
    return "scrypt$16384$8$1${}${}".format(
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"))


def verify_password(password: str | None, stored: str | None) -> bool:
    if not stored:
        # Mismo coste aproximado que una verificación real.
        hashlib.scrypt(str(password or "").encode("utf-8"),
                       salt=b"game-ank-dummy!", n=16384, r=8, p=1, dklen=32)
        return False
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(
            str(password or "").encode("utf-8"),
            salt=base64.b64decode(salt_b64),
            n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(
            digest, base64.b64decode(digest_b64))
    except (ValueError, TypeError):
        return False


# --- Códigos de verificación ----------------------------------------------

def _code_hash(account_id: int, purpose: str, code: str) -> str:
    return hashlib.sha256(
        f"{account_id}:{purpose}:{code}".encode("utf-8")).hexdigest()


def _issue_code(conn: sqlite3.Connection, account_id: int, purpose: str,
                email: str, normalized: str, now: float) -> str:
    recent = conn.execute(
        "SELECT created_at FROM email_codes WHERE email_normalized=? "
        "AND purpose=? ORDER BY created_at DESC LIMIT ?",
        (normalized, purpose, CODE_MAX_PER_HOUR)).fetchall()
    if recent and now - float(recent[0]["created_at"]) < CODE_RESEND_COOLDOWN:
        raise AuthError("Espera un minuto antes de pedir otro código.", 429)
    if len(recent) >= CODE_MAX_PER_HOUR and \
            now - float(recent[-1]["created_at"]) < 3600:
        raise AuthError("Demasiados códigos para ese correo. "
                        "Inténtalo dentro de una hora.", 429)
    conn.execute(
        "UPDATE email_codes SET used_at=? WHERE account_id=? AND purpose=? "
        "AND used_at IS NULL", (now, account_id, purpose))
    code = f"{secrets.randbelow(1_000_000):06d}"
    conn.execute(
        "INSERT INTO email_codes(account_id, purpose, email_normalized, "
        "code_hash, expires_at, created_at) VALUES(?,?,?,?,?,?)",
        (account_id, purpose, normalized,
         _code_hash(account_id, purpose, code), now + CODE_TTL_SECONDS, now))
    return code


def _send_code(sender: Sender | None, email: str, code: str,
               purpose: str) -> None:
    if sender is None:
        raise AuthError(
            "El registro por correo se está activando. Vuelve en un rato.", 503)
    action = {
        "register": "confirmar tu cuenta",
        "link": "enlazar tu Gmail",
        "change": "confirmar tu nuevo correo",
        "reset": "recuperar tu contraseña",
    }[purpose]
    sender(
        email,
        f"GAME ANK: tu código para {action} es {code}",
        "Hola:\n\n"
        f"Tu código de GAME ANK para {action} es: {code}\n\n"
        "Vale 15 minutos y solo sirve una vez. "
        "Si no pediste este código, ignora este correo.\n")


def _check_code(conn: sqlite3.Connection, account_id: int, purpose: str,
                raw_code: str | None, now: float) -> sqlite3.Row:
    code = "".join(ch for ch in str(raw_code or "") if ch.isdigit())
    row = conn.execute(
        "SELECT * FROM email_codes WHERE account_id=? AND purpose=? "
        "AND used_at IS NULL ORDER BY created_at DESC LIMIT 1",
        (account_id, purpose)).fetchone()
    if not row or float(row["expires_at"]) <= now:
        raise AuthError("Código no válido o caducado. Pide uno nuevo.", 401)
    if int(row["attempts"]) >= CODE_MAX_ATTEMPTS:
        conn.execute("UPDATE email_codes SET used_at=? WHERE id=?",
                     (now, row["id"]))
        raise AuthError("Demasiados intentos. Pide un código nuevo.", 429)
    if not hmac.compare_digest(
            row["code_hash"], _code_hash(account_id, purpose, code)):
        conn.execute(
            "UPDATE email_codes SET attempts=attempts+1 WHERE id=?",
            (row["id"],))
        conn.commit()  # el intento cuenta aunque la petición falle
        raise AuthError("Código incorrecto.", 401)
    conn.execute("UPDATE email_codes SET used_at=? WHERE id=?",
                 (now, row["id"]))
    return row


def _credential(conn: sqlite3.Connection, account_id: int):
    return conn.execute(
        "SELECT * FROM account_credentials WHERE account_id=?",
        (int(account_id),)).fetchone()


def _credential_by_email(conn: sqlite3.Connection, normalized: str):
    return conn.execute(
        "SELECT * FROM account_credentials WHERE email_normalized=? "
        "OR pending_normalized=?", (normalized, normalized)).fetchone()


def _require_sender(sender: Sender | None) -> Sender:
    if sender is None:
        raise AuthError(
            "El registro por correo se está activando. Vuelve en un rato.", 503)
    return sender


# --- Registro y entrada ----------------------------------------------------

def register(db: Any, raw_email: str, password: str,
             sender: Sender | None = None, now: float | None = None,
             user_agent: str | None = None,
             referral_code: str | None = None) -> dict[str, Any]:
    """Crea la cuenta activa y devuelve una sesión (beta, sin verificar).

    ``sender`` se acepta por compatibilidad y ya no se usa: no se envía
    ningún código. Si el correo ya existe (activo o pendiente del sistema
    anterior), se rechaza sin tocar la cuenta existente.
    """
    now = time.time() if now is None else now
    email, normalized = normalize_email(raw_email)
    password_hash = hash_password(_validate_password(password))
    normalized_referral = str(referral_code or "").strip().upper()
    referral_registered = False
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        existing = _credential_by_email(conn, normalized)
        if existing is not None:
            # Jamás se sobrescribe ni se borra al intentar crearla de
            # nuevo: contraseña, personajes y sesiones quedan intactos.
            raise AuthError(
                "Esa cuenta ya existe. Entra con tu contraseña.", 409)
        referrer_id = None
        if normalized_referral:
            referral = conn.execute(
                "SELECT telegram_id FROM referral_codes WHERE code=?",
                (normalized_referral,)).fetchone()
            if referral is None:
                raise AuthError("Ese código de referido no existe. "
                                "Revísalo o deja el campo vacío.", 400)
            referrer_id = int(referral["telegram_id"])
        account_id = int(conn.execute(
            "SELECT COALESCE(MIN(telegram_id),0)-1 AS next_id "
            "FROM users WHERE telegram_id<0").fetchone()["next_id"])
        conn.execute(
            "INSERT INTO users(telegram_id, username, first_name) "
            "VALUES(?,NULL,NULL)", (account_id,))
        conn.execute(
            "INSERT INTO account_credentials(account_id, email, "
            "email_normalized, password_hash, email_verified_at, "
            "created_at, updated_at) VALUES(?,?,?,?,?,?,?)",
            (account_id, email, normalized, password_hash, now, now, now))
        if referrer_id is not None:
            conn.execute(
                "INSERT INTO referrals(referred_telegram_id,referrer_telegram_id) "
                "VALUES(?,?)", (account_id, referrer_id))
            referral_registered = True
    if is_suspended(db, account_id):
        raise AuthError("Esta cuenta está suspendida.", 403)
    ensure_owner_grant(db, account_id)
    session = create_session(db, account_id, now=now, user_agent=user_agent)
    return {**session, "ok": True, "email": email,
            "referral_registered": referral_registered,
            "message": "🎉 Cuenta creada. Bienvenido a Alderyn."}


def resend_registration_code(db: Any, raw_email: str,
                             sender: Sender | None,
                             now: float | None = None) -> dict[str, Any]:
    sender = _require_sender(sender)
    now = time.time() if now is None else now
    email, normalized = normalize_email(raw_email)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential_by_email(conn, normalized)
        if row is None or row["pending_normalized"] != normalized:
            # Respuesta genérica: no revelar si el correo existe.
            return {"ok": True,
                    "message": "Si ese Gmail tiene un registro pendiente, "
                               "te enviamos un código nuevo."}
        account_id = int(row["account_id"])
        code = _issue_code(conn, account_id, "register", email, normalized, now)
    _send_code(sender, email, code, "register")
    return {"ok": True,
            "message": "Si ese Gmail tiene un registro pendiente, "
                       "te enviamos un código nuevo."}


def verify_registration(db: Any, raw_email: str, raw_code: str,
                        now: float | None = None,
                        user_agent: str | None = None) -> dict[str, Any]:
    """Activa la cuenta pendiente y devuelve una sesión."""
    now = time.time() if now is None else now
    email, normalized = normalize_email(raw_email)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential_by_email(conn, normalized)
        if row is None or row["pending_normalized"] != normalized:
            raise AuthError("Código no válido o caducado. Pide uno nuevo.", 401)
        account_id = int(row["account_id"])
        _check_code(conn, account_id, "register", raw_code, now)
        conn.execute(
            "UPDATE account_credentials SET email=?, email_normalized=?, "
            "email_verified_at=?, pending_email=NULL, pending_normalized=NULL, "
            "updated_at=? WHERE account_id=?",
            (row["pending_email"], normalized, now, now, account_id))
    if is_suspended(db, account_id):
        raise AuthError("Esta cuenta está suspendida.", 403)
    ensure_owner_grant(db, account_id)
    return create_session(db, account_id, now=now, user_agent=user_agent)


def login(db: Any, raw_email: str, password: str,
          now: float | None = None,
          user_agent: str | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    _, normalized = normalize_email(raw_email)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        # También entra una cuenta que quedó pendiente de verificar con
        # el sistema anterior: al acertar su contraseña se activa.
        row = _credential_by_email(conn, normalized)
        if row is not None and row["locked_until"] and \
                float(row["locked_until"]) > now:
            raise AuthError(
                "Demasiados intentos. Espera unos minutos y vuelve a "
                "intentarlo.", 429)
        ok = row is not None and verify_password(password, row["password_hash"])
        if not ok:
            if row is not None:
                failures = int(row["failed_logins"]) + 1
                locked_until = now + LOGIN_LOCK_SECONDS \
                    if failures >= LOGIN_MAX_FAILURES else None
                conn.execute(
                    "UPDATE account_credentials SET failed_logins=?, "
                    "locked_until=?, updated_at=? WHERE account_id=?",
                    (0 if locked_until else failures, locked_until, now,
                     int(row["account_id"])))
                conn.commit()  # el fallo cuenta aunque la petición falle
            raise AuthError("Correo o contraseña incorrectos.", 401)
        account_id = int(row["account_id"])
        if row["pending_normalized"] == normalized and \
                not row["email_normalized"]:
            conn.execute(
                "UPDATE account_credentials SET email=?, "
                "email_normalized=?, email_verified_at=?, "
                "pending_email=NULL, pending_normalized=NULL, "
                "failed_logins=0, locked_until=NULL, updated_at=? "
                "WHERE account_id=?",
                (row["pending_email"], normalized, now, now, account_id))
            conn.execute(
                "UPDATE email_codes SET used_at=? WHERE account_id=? "
                "AND used_at IS NULL", (now, account_id))
        else:
            conn.execute(
                "UPDATE account_credentials SET failed_logins=0, "
                "locked_until=NULL, updated_at=? WHERE account_id=?",
                (now, account_id))
    if is_suspended(db, account_id):
        raise AuthError("Esta cuenta está suspendida.", 403)
    ensure_owner_grant(db, account_id)
    return create_session(db, account_id, now=now, user_agent=user_agent)


def google_login(db: Any, raw_email: str, google_sub: str,
                 now: float | None = None,
                 user_agent: str | None = None) -> dict[str, Any]:
    """Entra (o se registra) con un Gmail ya verificado por Google.

    Una cuenta por Gmail canónico: si ese Gmail ya tiene cuenta, entra en
    esa cuenta sin duplicar ni tocar personajes. Si estaba pendiente de
    verificar por código, Google la activa y la contraseña puesta en el
    registro pendiente se invalida (pudo ponerla otra persona).
    """
    now = time.time() if now is None else now
    email, normalized = normalize_email(raw_email)
    sub = str(google_sub or "").strip()
    if not sub:
        raise AuthError("Google no confirmó tu cuenta. Inténtalo de nuevo.",
                        401)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        by_sub = conn.execute(
            "SELECT * FROM account_credentials WHERE google_sub=?",
            (sub,)).fetchone()
        by_email = _credential_by_email(conn, normalized)
        if by_sub is not None and by_email is not None and \
                int(by_sub["account_id"]) != int(by_email["account_id"]):
            raise AuthError(
                "Ese Gmail ya está enlazado a otra cuenta. "
                "Entra con tu correo y contraseña.", 409)
        row = by_sub or by_email
        if row is None:
            account_id = int(conn.execute(
                "SELECT COALESCE(MIN(telegram_id),0)-1 AS next_id "
                "FROM users WHERE telegram_id<0").fetchone()["next_id"])
            conn.execute(
                "INSERT INTO users(telegram_id, username, first_name) "
                "VALUES(?,NULL,NULL)", (account_id,))
            conn.execute(
                "INSERT INTO account_credentials(account_id, email, "
                "email_normalized, password_hash, email_verified_at, "
                "google_sub, created_at, updated_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (account_id, email, normalized, None, now, sub, now, now))
        else:
            account_id = int(row["account_id"])
            if row["email_normalized"] == normalized:
                # Cuenta ya verificada: se enlaza Google y no se toca
                # contraseña, personajes ni sesiones.
                conn.execute(
                    "UPDATE account_credentials SET google_sub=?, "
                    "email_verified_at=COALESCE(email_verified_at, ?), "
                    "updated_at=? WHERE account_id=?",
                    (sub, now, now, account_id))
            elif by_sub is not None:
                # Misma identidad Google con otro Gmail: se actualiza el
                # correo verificado sin tocar nada más.
                conn.execute(
                    "UPDATE account_credentials SET email=?, "
                    "email_normalized=?, email_verified_at=?, "
                    "pending_email=NULL, pending_normalized=NULL, "
                    "updated_at=? WHERE account_id=?",
                    (email, normalized, now, now, account_id))
            else:
                # Registro pendiente de verificar: Google confirma que el
                # Gmail es suyo; se activa y se invalida la contraseña
                # puesta en el registro pendiente.
                conn.execute(
                    "UPDATE account_credentials SET email=?, "
                    "email_normalized=?, password_hash=NULL, "
                    "email_verified_at=?, pending_email=NULL, "
                    "pending_normalized=NULL, google_sub=?, updated_at=? "
                    "WHERE account_id=?",
                    (email, normalized, now, sub, now, account_id))
                conn.execute(
                    "UPDATE email_codes SET used_at=? WHERE account_id=? "
                    "AND used_at IS NULL", (now, account_id))
    if is_suspended(db, account_id):
        raise AuthError("Esta cuenta está suspendida.", 403)
    ensure_owner_grant(db, account_id)
    return create_session(db, account_id, now=now, user_agent=user_agent)


def request_password_reset(db: Any, raw_email: str,
                           sender: Sender | None,
                           now: float | None = None) -> dict[str, Any]:
    if sender is None:
        raise AuthError(
            "En esta versión beta la recuperación de contraseña por "
            "correo no está disponible. Guarda bien tu contraseña; si "
            "la olvidas, crea una cuenta nueva.", 503)
    now = time.time() if now is None else now
    email, normalized = normalize_email(raw_email)
    generic = {"ok": True,
               "message": "Si ese Gmail tiene cuenta, te enviamos un código "
                          "para crear una contraseña nueva."}
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM account_credentials WHERE email_normalized=?",
            (normalized,)).fetchone()
        if row is None:
            return generic
        account_id = int(row["account_id"])
        try:
            code = _issue_code(conn, account_id, "reset", email, normalized, now)
        except AuthError:
            return generic
    try:
        _send_code(sender, email, code, "reset")
    except Exception:
        pass
    return generic


def reset_password(db: Any, raw_email: str, raw_code: str,
                   new_password: str, now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    _, normalized = normalize_email(raw_email)
    password_hash = hash_password(_validate_password(new_password))
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM account_credentials WHERE email_normalized=?",
            (normalized,)).fetchone()
        if row is None:
            raise AuthError("Código no válido o caducado. Pide uno nuevo.", 401)
        account_id = int(row["account_id"])
        _check_code(conn, account_id, "reset", raw_code, now)
        conn.execute(
            "UPDATE account_credentials SET password_hash=?, failed_logins=0, "
            "locked_until=NULL, updated_at=? WHERE account_id=?",
            (password_hash, now, account_id))
    revoke_account_sessions(db, account_id)
    return {"ok": True,
            "message": "Contraseña cambiada. Entra con la nueva."}


# --- Configuración / gestión de cuenta -------------------------------------

def settings_view(db: Any, account_id: int,
                  current_token: str | None = None) -> dict[str, Any]:
    with db.connection() as conn:
        initialize_email_schema(conn)
        row = _credential(conn, account_id)
        user = conn.execute(
            "SELECT username FROM users WHERE telegram_id=?",
            (int(account_id),)).fetchone()
    return {
        "email": row["email"] if row else None,
        "email_verified": bool(row and row["email_verified_at"]),
        "pending_email": row["pending_email"] if row else None,
        "has_password": bool(row and row["password_hash"]),
        "google_linked": bool(row and row["google_sub"]),
        "telegram_linked": int(account_id) > 0,
        "telegram_username": user["username"] if user and int(account_id) > 0 else None,
        "sessions": list_sessions(db, account_id, current_token),
    }


def link_email_start(db: Any, account_id: int, raw_email: str,
                     password: str, sender: Sender | None = None,
                     now: float | None = None) -> dict[str, Any]:
    """Enlaza un correo (con contraseña) a la cuenta actual, sin código."""
    now = time.time() if now is None else now
    email, normalized = normalize_email(raw_email)
    password_hash = hash_password(_validate_password(password))
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        owner = _credential_by_email(conn, normalized)
        if owner is not None and int(owner["account_id"]) != int(account_id):
            raise AuthError("Ese correo ya está enlazado a otra cuenta.", 409)
        row = _credential(conn, account_id)
        if row is not None and row["email_normalized"]:
            raise AuthError(
                "Tu cuenta ya tiene un correo enlazado. "
                "Usa «Cambiar correo».", 409)
        if row is None:
            conn.execute(
                "INSERT INTO account_credentials(account_id, email, "
                "email_normalized, password_hash, email_verified_at, "
                "created_at, updated_at) VALUES(?,?,?,?,?,?,?)",
                (int(account_id), email, normalized, password_hash, now,
                 now, now))
        else:
            conn.execute(
                "UPDATE account_credentials SET email=?, "
                "email_normalized=?, password_hash=?, email_verified_at=?, "
                "pending_email=NULL, pending_normalized=NULL, updated_at=? "
                "WHERE account_id=?",
                (email, normalized, password_hash, now, now,
                 int(account_id)))
    return {"ok": True,
            "message": "Correo enlazado. Ya puedes entrar también con "
                       "correo y contraseña."}


def verify_link_email(db: Any, account_id: int, raw_code: str,
                      now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential(conn, account_id)
        if row is None or not row["pending_normalized"]:
            raise AuthError("No hay ningún Gmail pendiente de verificar.", 400)
        _check_code(conn, int(account_id), "link", raw_code, now)
        conn.execute(
            "UPDATE account_credentials SET email=?, email_normalized=?, "
            "email_verified_at=?, pending_email=NULL, pending_normalized=NULL, "
            "updated_at=? WHERE account_id=?",
            (row["pending_email"], row["pending_normalized"], now, now,
             int(account_id)))
    return {"ok": True, "message": "Gmail enlazado. Ya puedes entrar "
                                   "también con correo y contraseña."}


def change_email_start(db: Any, account_id: int, raw_email: str,
                       current_password: str,
                       sender: Sender | None = None,
                       now: float | None = None) -> dict[str, Any]:
    """Cambia el correo confirmando la contraseña actual, sin código."""
    now = time.time() if now is None else now
    email, normalized = normalize_email(raw_email)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential(conn, account_id)
        if row is None or not row["email_normalized"]:
            raise AuthError("Primero enlaza un correo a tu cuenta.", 400)
        if not verify_password(current_password, row["password_hash"]):
            raise AuthError("La contraseña actual no es correcta.", 401)
        if normalized == row["email_normalized"]:
            raise AuthError("Ese ya es tu correo actual.", 400)
        owner = _credential_by_email(conn, normalized)
        if owner is not None and int(owner["account_id"]) != int(account_id):
            raise AuthError("Ese correo ya está enlazado a otra cuenta.", 409)
        conn.execute(
            "UPDATE account_credentials SET email=?, email_normalized=?, "
            "email_verified_at=?, pending_email=NULL, "
            "pending_normalized=NULL, updated_at=? WHERE account_id=?",
            (email, normalized, now, now, int(account_id)))
    return {"ok": True, "message": "Correo cambiado."}


def verify_change_email(db: Any, account_id: int, raw_code: str,
                        now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential(conn, account_id)
        if row is None or not row["pending_normalized"]:
            raise AuthError("No hay ningún cambio de correo pendiente.", 400)
        _check_code(conn, int(account_id), "change", raw_code, now)
        conn.execute(
            "UPDATE account_credentials SET email=?, email_normalized=?, "
            "email_verified_at=?, pending_email=NULL, pending_normalized=NULL, "
            "updated_at=? WHERE account_id=?",
            (row["pending_email"], row["pending_normalized"], now, now,
             int(account_id)))
    return {"ok": True, "message": "Correo cambiado."}


def change_password(db: Any, account_id: int, current_password: str,
                    new_password: str, current_token: str | None = None,
                    now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    password_hash = hash_password(_validate_password(new_password))
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential(conn, account_id)
        if row is None:
            raise AuthError(
                "Tu cuenta aún no tiene Gmail enlazado. Enlázalo primero "
                "para crear una contraseña.", 400)
        creating = not row["password_hash"]
        if not creating and not verify_password(
                current_password, row["password_hash"]):
            raise AuthError("La contraseña actual no es correcta.", 401)
        conn.execute(
            "UPDATE account_credentials SET password_hash=?, failed_logins=0, "
            "locked_until=NULL, updated_at=? WHERE account_id=?",
            (password_hash, now, int(account_id)))
    closed = revoke_other_sessions(db, account_id, current_token)
    return {"ok": True, "closed_sessions": closed,
            "message": ("Contraseña creada. Ya puedes entrar también con "
                        "tu Gmail y tu contraseña. Cerramos las demás "
                        "sesiones." if creating else
                        "Contraseña cambiada. Cerramos las demás sesiones.")}


def unlink_email(db: Any, account_id: int, password: str,
                 now: float | None = None) -> dict[str, Any]:
    if int(account_id) < 0:
        raise AuthError(
            "No puedes quitar el Gmail: es tu única forma de entrar.", 400)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential(conn, account_id)
        if row is None or not row["email_normalized"]:
            raise AuthError("Tu cuenta no tiene Gmail enlazado.", 400)
        if not verify_password(password, row["password_hash"]):
            raise AuthError("La contraseña no es correcta.", 401)
        conn.execute("DELETE FROM account_credentials WHERE account_id=?",
                     (int(account_id),))
        conn.execute("DELETE FROM email_codes WHERE account_id=?",
                     (int(account_id),))
    return {"ok": True,
            "message": "Gmail desvinculado. Seguirás entrando con Telegram."}


# --- Enlace con Telegram (fusión segura) -----------------------------------

def _move_account(conn: sqlite3.Connection, old_id: int, new_id: int) -> None:
    """Mueve todo lo de una cuenta a otro ID interno, en una transacción."""
    conn.execute("PRAGMA defer_foreign_keys=ON")
    # Amistades: hay que reordenar user_low/user_high tras el cambio.
    friendships = conn.execute(
        "SELECT * FROM friendships WHERE user_low=? OR user_high=?",
        (old_id, old_id)).fetchall()
    conn.execute("DELETE FROM friendships WHERE user_low=? OR user_high=?",
                 (old_id, old_id))
    for row in friendships:
        low = new_id if int(row["user_low"]) == old_id else int(row["user_low"])
        high = new_id if int(row["user_high"]) == old_id else int(row["user_high"])
        requested = new_id if int(row["requested_by"]) == old_id \
            else int(row["requested_by"])
        if low == high:
            continue
        conn.execute(
            "INSERT OR IGNORE INTO friendships(user_low,user_high,requested_by,"
            "status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
            (min(low, high), max(low, high), requested, row["status"],
             row["created_at"], row["updated_at"]))
    updates = [
        ("characters", "telegram_id"), ("creation_sessions", "telegram_id"),
        ("audit_log", "telegram_id"), ("account_activity", "telegram_id"),
        ("account_admin_state", "telegram_id"),
        ("referral_codes", "telegram_id"),
        ("referrals", "referred_telegram_id"),
        ("referrals", "referrer_telegram_id"),
        ("game_group_invites", "invited_telegram_id"),
        ("game_guild_invites", "invited_telegram_id"),
        ("game_group_messages", "sender_telegram_id"),
        ("game_guild_messages", "sender_telegram_id"),
        ("guild_text_inputs", "telegram_id"),
        ("community_text_inputs", "telegram_id"),
        ("community_events", "created_by"),
        ("community_event_signups", "telegram_id"),
        ("web_link_codes", "telegram_id"), ("web_sessions", "telegram_id"),
        ("account_credentials", "account_id"), ("email_codes", "account_id"),
        ("admin_audit_log", "actor_id"),
        ("admin_audit_log", "target_telegram_id"),
    ]
    tables = {row["name"] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    for table, column in updates:
        if table in tables:
            conn.execute(
                f"UPDATE {table} SET {column}=? WHERE {column}=?",
                (new_id, old_id))
    conn.execute("DELETE FROM users WHERE telegram_id=?", (old_id,))


def link_telegram(db: Any, account_id: int, raw_code: str,
                  now: float | None = None) -> dict[str, Any]:
    """Enlaza Telegram a una cuenta Gmail fusionando solo si está vacía."""
    if int(account_id) > 0:
        raise AuthError("Tu cuenta ya está enlazada a Telegram.", 400)
    telegram_id = consume_link_code(db, raw_code, now=now)
    if telegram_id is None:
        raise AuthError("Código no válido, caducado o ya usado. "
                        "Pide uno nuevo con /app en el bot.", 401)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        characters = conn.execute(
            "SELECT COUNT(*) AS n FROM characters WHERE telegram_id=?",
            (telegram_id,)).fetchone()["n"]
        admin = conn.execute(
            "SELECT rank, suspended_at FROM account_admin_state "
            "WHERE telegram_id=?", (telegram_id,)).fetchone()
        credential = _credential(conn, telegram_id)
        social = conn.execute(
            "SELECT (SELECT COUNT(*) FROM friendships WHERE user_low=? "
            "OR user_high=?) + (SELECT COUNT(*) FROM referral_codes "
            "WHERE telegram_id=?) + (SELECT COUNT(*) FROM referrals "
            "WHERE referred_telegram_id=? OR referrer_telegram_id=?) AS n",
            (telegram_id, telegram_id, telegram_id, telegram_id,
             telegram_id)).fetchone()["n"]
        if characters or credential or social or (
                admin and (admin["rank"] or admin["suspended_at"])):
            raise AuthError(
                "Esa cuenta de Telegram ya tiene progreso propio y no se "
                "puede fusionar sin riesgo. Entra con el código del bot "
                "para jugar con ella, o usa un Telegram sin personajes.",
                409)
        conn.execute("DELETE FROM creation_sessions WHERE telegram_id=?",
                     (telegram_id,))
        conn.execute("DELETE FROM guild_text_inputs WHERE telegram_id=?",
                     (telegram_id,))
        conn.execute("DELETE FROM community_text_inputs WHERE telegram_id=?",
                     (telegram_id,))
        _move_account(conn, int(account_id), int(telegram_id))
    return {"ok": True, "account_id": int(telegram_id),
            "message": "Telegram enlazado. Tus personajes ahora están "
                       "también en el bot."}


def unlink_telegram(db: Any, account_id: int, password: str,
                    current_token: str | None = None) -> dict[str, Any]:
    """Desvincula Telegram dejando la cuenta solo con Gmail verificado."""
    if int(account_id) < 0:
        raise AuthError("Tu cuenta no está enlazada a Telegram.", 400)
    with db.connection() as conn:
        initialize_email_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = _credential(conn, account_id)
        if row is None or not row["email_normalized"] or \
                not row["email_verified_at"]:
            raise AuthError(
                "Primero enlaza y verifica tu Gmail: sin él te quedarías "
                "sin forma de entrar.", 400)
        if not verify_password(password, row["password_hash"]):
            raise AuthError("La contraseña no es correcta.", 401)
        new_id = int(conn.execute(
            "SELECT COALESCE(MIN(telegram_id),0)-1 AS next_id "
            "FROM users WHERE telegram_id<0").fetchone()["next_id"])
        conn.execute(
            "INSERT INTO users(telegram_id, username, first_name) "
            "VALUES(?,NULL,NULL)", (new_id,))
        conn.execute("DELETE FROM creation_sessions WHERE telegram_id=?",
                     (int(account_id),))
        _move_account(conn, int(account_id), new_id)
    revoke_other_sessions(db, new_id, current_token)
    return {"ok": True, "account_id": new_id,
            "message": "Telegram desvinculado. Entrarás con tu Gmail."}


def close_session(db: Any, account_id: int, session_id: str) -> dict[str, Any]:
    if not revoke_session_by_id(db, account_id, session_id):
        raise AuthError("Esa sesión ya no existe.", 404)
    return {"ok": True, "message": "Sesión cerrada."}


def close_other_sessions(db: Any, account_id: int,
                         current_token: str | None) -> dict[str, Any]:
    closed = revoke_other_sessions(db, account_id, current_token)
    return {"ok": True, "closed_sessions": closed,
            "message": "Cerramos las demás sesiones."}
