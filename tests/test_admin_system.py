"""Rangos, suspensión, economía y auditoría administrativa (v6)."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import handlers
from admin_system import (
    account_admin_state, adjust_gold, adjust_item, effective_rank, grant_xp,
    has_permission, is_suspended, list_admin_audit, set_rank, set_suspension,
)
from community_systems import create_market_listing, get_market_listings
from database import GameDatabase
from github_store import is_valid_sqlite_database

BOOTSTRAP = 9001


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(BOOTSTRAP))
    database = GameDatabase(tmp_path / "admin.sqlite3")
    database.initialize()
    for telegram_id, name in [(BOOTSTRAP, "Dueno"), (100, "Mod"), (200, "Admin"), (300, "Jugador")]:
        database.upsert_user(telegram_id, f"u{telegram_id}", name)
    return database


def hero(db, telegram_id=300, name="HeroeAdmin", gold=100):
    cid = db.create_character(telegram_id, name, "pacto", "auralis", "bastion")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET gold=? WHERE id=?", (gold, cid))
    return cid


def test_schema_v6_is_additive_and_valid_backup(db, tmp_path):
    with db.connection() as conn:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()[0]
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    assert version == "6"
    assert {"account_admin_state", "admin_audit_log"} <= tables
    assert is_valid_sqlite_database(db.path)


def test_bootstrap_superadmin_and_rank_permissions(db):
    assert effective_rank(db, BOOTSTRAP) == "superadmin"
    assert has_permission(db, BOOTSTRAP, "ranks")
    assert effective_rank(db, 300) is None

    result = set_rank(db, BOOTSTRAP, 100, "moderador", "equipo de comunidad", "key-rank-0001")
    assert result["status"] == "ok"
    assert effective_rank(db, 100) == "moderador"
    assert has_permission(db, 100, "suspend")
    assert not has_permission(db, 100, "economy")
    assert not has_permission(db, 100, "ranks")

    # Un moderador no puede gestionar rangos ni tocar al arranque.
    assert set_rank(db, 100, 200, "admin", "intento", "key-rank-0002")["code"] == "permission_denied"
    assert set_rank(db, BOOTSTRAP, BOOTSTRAP, None, "intento", "key-rank-0003")["code"] in (
        "cannot_change_own_rank", "bootstrap_superadmin_immutable")
    assert set_suspension(db, 100, BOOTSTRAP, True, "intento", "key-susp-0001")["code"] == "bootstrap_superadmin_immutable"


def test_suspension_hierarchy_listings_and_reactivation(db):
    set_rank(db, BOOTSTRAP, 100, "moderador", "equipo", "key-rank-0010")
    set_rank(db, BOOTSTRAP, 200, "admin", "equipo", "key-rank-0011")
    cid = hero(db)
    assert db.add_item(cid, "aster_blade", 1)
    listing_id = create_market_listing(db, cid, "aster_blade", 1, 50)
    assert listing_id and get_market_listings(db)

    # Moderador no suspende a un admin.
    assert set_suspension(db, 100, 200, True, "conflicto", "key-susp-0010")["code"] == "target_rank_too_high"

    result = set_suspension(db, 100, 300, True, "spam en el chat", "key-susp-0011")
    assert result["status"] == "ok"
    assert is_suspended(db, 300)
    assert account_admin_state(db, 300)["suspension_reason"] == "spam en el chat"
    # La oferta activa se retiró y el objeto volvió a la mochila.
    assert get_market_listings(db) == []
    items = {row["item_id"]: row["quantity"] for row in db.get_items(cid)}
    assert items["aster_blade"] >= 1
    assert result["after"]["cancelled_listings"]

    # Idempotencia: misma clave no reaplica ni duplica auditoría.
    again = set_suspension(db, 100, 300, True, "spam en el chat", "key-susp-0011")
    assert again["status"] == "duplicate"
    # Ya suspendida: se audita el no-cambio y la clave queda consumida.
    assert set_suspension(db, 100, 300, True, "otra vez", "key-susp-0012")["status"] == "ok"

    result = set_suspension(db, 200, 300, False, "apelación aceptada", "key-susp-0013")
    assert result["status"] == "ok"
    assert not is_suspended(db, 300)


def test_economy_rewards_withdrawals_and_audit(db):
    set_rank(db, BOOTSTRAP, 100, "moderador", "equipo", "key-rank-0020")
    set_rank(db, BOOTSTRAP, 200, "admin", "equipo", "key-rank-0021")
    cid = hero(db, gold=100)

    # Moderador no toca economía.
    assert adjust_gold(db, 100, cid, 50, "premio", "key-gold-0020")["code"] == "permission_denied"
    # Motivo obligatorio.
    assert adjust_gold(db, 200, cid, 50, "", "key-gold-0021")["code"] == "reason_required"

    result = adjust_gold(db, 200, cid, 250, "premio de evento", "key-gold-0022")
    assert result["status"] == "ok"
    assert result["before"] == {"gold": 100}
    assert result["after"] == {"gold": 350, "delta": 250}
    duplicate = adjust_gold(db, 200, cid, 250, "premio de evento", "key-gold-0022")
    assert duplicate["status"] == "duplicate"
    assert db.get_character(cid, 300)["gold"] == 350

    assert adjust_gold(db, 200, cid, -1000, "retiro", "key-gold-0023")["code"] == "insufficient_gold"
    assert adjust_gold(db, 200, cid, -50, "corrección", "key-gold-0024")["status"] == "ok"
    assert db.get_character(cid, 300)["gold"] == 300

    assert adjust_item(db, 200, cid, "aster_blade", 2, "premio", "key-item-0020")["status"] == "ok"
    assert adjust_item(db, 200, cid, "aster_blade", -1, "corrección", "key-item-0021")["status"] == "ok"
    assert adjust_item(db, 200, cid, "no_existe", 1, "premio", "key-item-0022")["code"] == "unknown_item"

    before = db.get_character(cid, 300)
    result = grant_xp(db, 200, cid, 500, "premio de evento", "key-xp-0020")
    assert result["status"] == "ok"
    after = db.get_character(cid, 300)
    assert (after["level"], after["xp"]) != (before["level"], before["xp"])

    audit = list_admin_audit(db, 20)
    actions = [entry["action"] for entry in audit]
    assert "adjust_gold" in actions and "adjust_item" in actions and "grant_xp" in actions
    entry = next(e for e in audit if e["action"] == "adjust_gold" and e["after"].get("delta") == 250)
    assert entry["actor_id"] == 200
    assert entry["target_telegram_id"] == 300
    assert entry["target_character_id"] == cid
    assert entry["reason"] == "premio de evento"
    assert entry["created_at"]


def test_suspension_middleware_blocks_player_but_not_others(db):
    hero(db)
    set_suspension(db, BOOTSTRAP, 300, True, "prueba", "key-susp-0030")
    middleware = handlers.SuspensionMiddleware()
    called = []

    async def handler(event, data):
        called.append(event)
        return "ok"

    message = SimpleNamespace(
        from_user=SimpleNamespace(id=300),
        chat=SimpleNamespace(type="private"),
        answer=AsyncMock(),
    )
    result = asyncio.run(middleware(handler, message, {"db": db}))
    assert result is None and called == []
    assert "suspendida" in message.answer.await_args.args[0]

    message.from_user = SimpleNamespace(id=200)
    result = asyncio.run(middleware(handler, message, {"db": db}))
    assert result == "ok" and len(called) == 1


def test_admin_commands_require_private_chat_and_reason(db):
    hero(db)
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=BOOTSTRAP),
        chat=SimpleNamespace(type="group", id=-1),
        message_id=1,
        text="/suspender 300 | spam",
        answer=AsyncMock(),
    )
    asyncio.run(handlers.admin_suspension_command(message, db))
    assert "chat privado" in message.answer.await_args.args[0].lower()
    assert not is_suspended(db, 300)

    message.chat = SimpleNamespace(type="private", id=BOOTSTRAP)
    message.text = "/suspender 300"
    asyncio.run(handlers.admin_suspension_command(message, db))
    assert "motivo" in message.answer.await_args.args[0].lower()
    assert not is_suspended(db, 300)

    message.text = "/suspender 300 | spam"
    message.message_id = 2
    asyncio.run(handlers.admin_suspension_command(message, db))
    assert is_suspended(db, 300)
    assert "Auditoría" in message.answer.await_args.args[0]


def test_admin_hierarchy_idempotency_payload_and_suspended_actor(db):
    set_rank(db, BOOTSTRAP, 100, "moderador", "equipo", "key-rank-0100")
    set_rank(db, BOOTSTRAP, 200, "admin", "equipo", "key-rank-0101")
    own = hero(db, telegram_id=200, name="AdminHero")
    target = hero(db, telegram_id=300, name="TargetHero")

    # Sin auto-economía y sin tocar rango igual/superior.
    assert adjust_gold(db, 200, own, 50, "auto", "key-gold-0100")["code"] == "cannot_adjust_self"
    boot = hero(db, telegram_id=BOOTSTRAP, name="BootHero")
    assert adjust_gold(db, 200, boot, -10, "retiro", "key-gold-0101")["code"] == "target_rank_too_high"

    # Misma clave con otro importe = conflicto, no duplicado silencioso.
    assert adjust_gold(db, 200, target, 50, "premio", "key-gold-0102")["status"] == "ok"
    assert adjust_gold(db, 200, target, 999, "premio", "key-gold-0102")["code"] == "idempotency_conflict"
    assert adjust_gold(db, 200, target, 50, "otro motivo", "key-gold-0102")["code"] == "idempotency_conflict"
    assert adjust_gold(db, 200, target, 50, "premio", "key-gold-0102")["status"] == "duplicate"

    # Superadmin almacenado no degrada a otro superadmin; moderador no
    # reactiva una suspensión del arranque.
    set_rank(db, BOOTSTRAP, 200, "superadmin", "equipo", "key-rank-0102")
    db.upsert_user(400, "u400", "Otro")
    set_rank(db, BOOTSTRAP, 400, "superadmin", "equipo", "key-rank-0103")
    assert set_rank(db, 200, 400, None, "degradar", "key-rank-0104")["code"] == "target_rank_too_high"
    set_suspension(db, BOOTSTRAP, 300, True, "sanción", "key-susp-0100")
    assert set_suspension(db, 100, 300, False, "perdón", "key-susp-0101")["code"] == "target_rank_too_high"

    # El estado ya-aplicado audita y consume la clave.
    first = set_suspension(db, BOOTSTRAP, 300, True, "sigue", "key-susp-0102")
    assert first["status"] == "ok"
    set_suspension(db, BOOTSTRAP, 300, False, "fin", "key-susp-0103")
    assert set_suspension(db, BOOTSTRAP, 300, True, "sigue", "key-susp-0102")["status"] == "duplicate"
    assert not is_suspended(db, 300)

    # Suspendido = sin permisos a nivel API.
    set_suspension(db, BOOTSTRAP, 200, True, "sanción", "key-susp-0104")
    assert effective_rank(db, 200) is None
    assert not has_permission(db, 200, "economy")
    assert adjust_gold(db, 200, target, 10, "premio", "key-gold-0103")["code"] == "permission_denied"
