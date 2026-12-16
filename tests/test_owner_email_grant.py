"""Concesión automática de owner por huella del correo del propietario.

El correo real del propietario nunca va en el repo: en producción solo
vive su huella SHA-256 con sal (``OWNER_EMAIL_HASH``). Estas pruebas
sustituyen la huella por la de un correo de ejemplo.
"""
import pytest

import admin_system
import email_auth
from admin_system import (
    _owner_email_hash,
    can_use_reserved_name,
    effective_rank,
    ensure_owner_grant,
    is_owner,
)
from database import GameDatabase
from web_auth import session_account

PASSWORD = "clave-de-prueba-123"
OWNER_TEST_EMAIL = "propietario.prueba@gmail.com"
OWNER_TEST_CANONICAL = "propietarioprueba@gmail.com"


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(
        admin_system, "OWNER_EMAIL_HASH",
        _owner_email_hash(OWNER_TEST_CANONICAL))
    monkeypatch.delenv("OWNER_EMAIL", raising=False)
    monkeypatch.delenv("OWNER_CLAIM_CODE", raising=False)
    database = GameDatabase(tmp_path / "owner.sqlite3")
    database.initialize()
    return database


def _audit_count(db, account_id):
    with db.connection() as conn:
        return conn.execute(
            "SELECT COUNT(*) AS n FROM admin_audit_log "
            "WHERE idempotency_key=?",
            (f"owner-email-grant-{account_id}",)).fetchone()["n"]


def _stored_rank(db, account_id):
    with db.connection() as conn:
        row = conn.execute(
            "SELECT rank FROM account_admin_state WHERE telegram_id=?",
            (account_id,)).fetchone()
    return row["rank"] if row else None


def test_owner_email_hash_grants_owner_once_audited(db):
    # Cuenta ya creada antes de la concesión: al entrar queda owner.
    session = email_auth.register(db, OWNER_TEST_EMAIL, PASSWORD, None)
    account_id = session_account(db, session["token"])
    assert effective_rank(db, account_id) == "owner"
    assert _stored_rank(db, account_id) == "owner"
    assert _audit_count(db, account_id) == 1
    # Volver a entrar no duplica la concesión ni la auditoría.
    again = email_auth.login(
        db, "propietario.prueba+movil@googlemail.com", PASSWORD)
    assert session_account(db, again["token"]) == account_id
    assert ensure_owner_grant(db, account_id) is True
    assert _audit_count(db, account_id) == 1
    assert effective_rank(db, account_id) == "owner"


def test_other_email_gets_no_owner(db):
    session = email_auth.register(db, "jugador.normal@gmail.com",
                                  PASSWORD, None)
    account_id = session_account(db, session["token"])
    assert ensure_owner_grant(db, account_id) is False
    assert effective_rank(db, account_id) is None
    assert not is_owner(db, account_id)
    assert _stored_rank(db, account_id) is None
    assert _audit_count(db, account_id) == 0


def test_ank_name_only_after_owner(db):
    other = email_auth.register(db, "sin.rango@gmail.com", PASSWORD, None)
    other_id = session_account(db, other["token"])
    assert not can_use_reserved_name(db, other_id, "ANK")
    session = email_auth.register(db, OWNER_TEST_EMAIL, PASSWORD, None)
    account_id = session_account(db, session["token"])
    assert can_use_reserved_name(db, account_id, "ANK")
    import game_service as svc
    created = svc.create_character(db, account_id, "ANK", "pacto",
                                   "auralis", "bastion")
    assert created["display_name"].endswith("👑 Owner")
    state = svc.account_state(db, account_id)
    assert state["rank"] == "owner"
    assert state["is_owner"] is True
