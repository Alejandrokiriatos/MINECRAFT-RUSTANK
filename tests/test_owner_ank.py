"""Rango owner, palabra ANK reservada, etiqueta y botón Administración."""
import asyncio
import sqlite3
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import handlers
from admin_system import (
    adjust_gold, can_use_reserved_name, contains_reserved_ank, effective_rank,
    is_owner, set_rank, set_suspension,
)
from community_systems import create_guild
from database import GameDatabase
from keyboards import character_list_keyboard, intro_keyboard

OWNER = 9101
SUPER = 9102
PLAYER = 9103


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    database = GameDatabase(tmp_path / "owner.sqlite3")
    database.initialize()
    for telegram_id, name in [(OWNER, "Nando"), (SUPER, "Super"), (PLAYER, "Jugador")]:
        database.upsert_user(telegram_id, f"u{telegram_id}", name)
    set_rank(database, OWNER, SUPER, "superadmin", "equipo", "key-owner-super")
    return database


def hero(db, telegram_id=PLAYER, name="HeroeOwner"):
    return db.create_character(telegram_id, name, "pacto", "auralis", "bastion")


# --- Detección de la palabra reservada -------------------------------------

@pytest.mark.parametrize("name", [
    "ANK", "ank", "Ánk", "Lord ANK", "ANK_07", "x-ANK", "ANK07", "07ANK",
    "A.N.K", "A_N_K", "A N K", "Casa ANK Norte", "ANK-2",
])
def test_reserved_ank_detected(name):
    assert contains_reserved_ank(name)


@pytest.mark.parametrize("name", [
    "Frank", "Tank", "Banco", "Ankara", "Anka", "Flank", "Heroe", "Nando",
    "picadi_", "",
])
def test_innocent_names_not_blocked(name):
    assert not contains_reserved_ank(name)


# --- Reserva en personaje y gremio, con excepción owner --------------------

def test_character_name_ank_blocked_except_owner(db):
    with pytest.raises(ValueError, match="reserved_name"):
        hero(db, PLAYER, "Lord ANK")
    with pytest.raises(ValueError, match="reserved_name"):
        hero(db, SUPER, "ANK_07")
    # Frank/Tank siguen permitidos para cualquiera.
    assert hero(db, PLAYER, "Frank")
    assert hero(db, PLAYER, "Tank")
    # La cuenta owner sí puede usar ANK.
    assert hero(db, OWNER, "ANK")
    assert hero(db, OWNER, "Lord ANK")


def test_guild_name_ank_blocked_except_owner(db):
    player_hero = hero(db, PLAYER, "Fundador")
    assert create_guild(db, player_hero, "ANK") is None
    assert create_guild(db, player_hero, "Legión ANK") is None
    assert create_guild(db, player_hero, "Frank y Tank") is not None

    owner_hero = hero(db, OWNER, "picadi_")
    assert create_guild(db, owner_hero, "ANK") is not None


def test_reserved_exception_tied_to_rank_not_name(db, monkeypatch):
    # Llamarse Nando no concede nada: sin rango owner, ANK sigue reservado.
    db.upsert_user(9200, "nando_falso", "Nando")
    assert not can_use_reserved_name(db, 9200, "ANK")
    assert can_use_reserved_name(db, OWNER, "ANK")
    assert is_owner(db, OWNER)
    assert not is_owner(db, SUPER)


# --- Jerarquía owner --------------------------------------------------------

def test_only_owner_grants_owner_and_superadmin_cannot_touch_owner(db):
    # Un superadmin no puede conceder owner ni a sí mismo ni a otro.
    assert set_rank(db, SUPER, PLAYER, "owner", "intento", "key-own-0001")["code"] == "permission_denied"
    assert set_rank(db, SUPER, SUPER, "owner", "intento", "key-own-0002")["code"] in (
        "cannot_change_own_rank", "permission_denied")

    # El owner sí puede concederlo (queda auditado) y retirarlo.
    db.upsert_user(9201, "segundo", "Segundo")
    assert set_rank(db, OWNER, 9201, "owner", "confianza", "key-own-0003")["status"] == "ok"
    assert effective_rank(db, 9201) == "owner"
    # Nadie por debajo toca a un owner: ni rango, ni suspensión, ni economía.
    assert set_rank(db, SUPER, 9201, None, "degradar", "key-own-0004")["code"] == "target_rank_too_high"
    assert set_suspension(db, SUPER, 9201, True, "sanción", "key-own-0005")["code"] == "target_rank_too_high"
    owner_hero = hero(db, 9201, "SegundoHeroe")
    assert adjust_gold(db, SUPER, owner_hero, -10, "retiro", "key-own-0006")["code"] == "target_rank_too_high"
    # El owner de arranque tampoco puede ser degradado ni suspendido.
    assert set_rank(db, SUPER, OWNER, None, "degradar", "key-own-0007")["code"] == "bootstrap_owner_immutable"
    assert set_suspension(db, SUPER, OWNER, True, "sanción", "key-own-0008")["code"] == "bootstrap_owner_immutable"
    assert set_rank(db, OWNER, 9201, None, "fin", "key-own-0009")["status"] == "ok"
    assert effective_rank(db, 9201) is None


def test_bootstrap_owner_persists_own_rank(db):
    # El paso del propietario: /rango <su ID> owner | propietario.
    result = set_rank(db, OWNER, OWNER, "owner", "propietario", "key-own-0010")
    assert result["status"] == "ok"
    assert result["after"] == {"rank": "owner"}
    with db.connection() as conn:
        stored = conn.execute(
            "SELECT rank FROM account_admin_state WHERE telegram_id=?", (OWNER,)
        ).fetchone()[0]
    assert stored == "owner"
    # Pero no puede degradarse a sí mismo.
    assert set_rank(db, OWNER, OWNER, None, "salir", "key-own-0011")["code"] == "cannot_change_own_rank"


def test_schema_v6_to_v7_migration_preserves_admin_rows(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    path = tmp_path / "v6.sqlite3"
    database = GameDatabase(path)
    database.initialize()
    database.upsert_user(OWNER, "dueno", "Nando")
    database.upsert_user(PLAYER, "jugador", "Jugador")
    hero(database, PLAYER, "HeroeV6")
    set_rank(database, OWNER, PLAYER, "moderador", "equipo", "key-v6-rank")
    # Se recrea la tabla tal como era en v6 (CHECK sin owner) y marca v6.
    with database.connection() as conn:
        conn.executescript(
            """
            CREATE TABLE account_admin_state_v6 (
                telegram_id INTEGER PRIMARY KEY,
                rank TEXT CHECK(rank IN ('moderador','admin','superadmin')),
                suspended_at TEXT, suspension_reason TEXT, suspended_by INTEGER,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_by INTEGER,
                FOREIGN KEY(telegram_id) REFERENCES users(telegram_id)
                    ON DELETE CASCADE
            );
            INSERT INTO account_admin_state_v6 SELECT * FROM account_admin_state;
            DROP TABLE account_admin_state;
            ALTER TABLE account_admin_state_v6 RENAME TO account_admin_state;
            UPDATE schema_meta SET value='6' WHERE key='schema_version';
            """
        )
    # La migración a v7 conserva filas y progreso, y admite owner.
    GameDatabase(path).initialize()
    migrated = GameDatabase(path)
    assert effective_rank(migrated, PLAYER) == "moderador"
    assert migrated.list_characters(PLAYER)[0]["name"] == "HeroeV6"
    assert set_rank(migrated, OWNER, OWNER, "owner", "propietario", "key-v7-own")["status"] == "ok"
    with migrated.connection() as conn:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()[0]
    assert version == "10"
    # Idempotente.
    GameDatabase(path).initialize()
    assert effective_rank(GameDatabase(path), OWNER) == "owner"


# --- Etiqueta Owner y botón Administración ---------------------------------

def test_owner_tag_only_for_owner_characters(db):
    characters = [{"id": 1, "name": "picadi_", "level": 5}]
    owner_markup = character_list_keyboard(characters, owner=True, show_admin=True)
    texts = [b.text for row in owner_markup.inline_keyboard for b in row]
    assert any("picadi_ 👑 Owner" in text for text in texts)
    assert "🛡️ Administración" in texts

    plain_markup = character_list_keyboard(characters)
    plain_texts = [b.text for row in plain_markup.inline_keyboard for b in row]
    assert not any("Owner" in text for text in plain_texts)
    assert "🛡️ Administración" not in plain_texts

    character = {
        "name": "picadi_", "faction_id": "pacto", "race_id": "auralis",
        "class_id": "bastion", "level": 5, "xp": 0, "gold": 0,
    }
    assert "picadi_</b> 👑 Owner" in handlers._character_text(character, owner=True)
    assert "Owner" not in handlers._character_text(character)


def test_admin_button_only_with_rank_in_main_menu(db):
    hero(db, OWNER, "picadi_")
    hero(db, PLAYER, "JugadorHeroe")
    assert handlers._main_menu_flags(db, OWNER) == (True, True)
    assert handlers._main_menu_flags(db, SUPER) == (False, True)
    assert handlers._main_menu_flags(db, PLAYER) == (False, False)
    intro_texts = [
        b.text for row in intro_keyboard(show_admin=True).inline_keyboard for b in row
    ]
    assert "🛡️ Administración" in intro_texts


def test_admin_open_callback_revalidates_rank(db):
    def make_callback(telegram_id, chat_type="private"):
        message = SimpleNamespace(
            chat=SimpleNamespace(id=telegram_id, type=chat_type),
            message_id=42,
            edit_text=AsyncMock(),
            answer=AsyncMock(),
        )
        return SimpleNamespace(
            data="admin:open",
            from_user=SimpleNamespace(id=telegram_id),
            message=message,
            answer=AsyncMock(),
        )

    owner_cb = make_callback(OWNER)
    asyncio.run(handlers.admin_open_callback(owner_cb, db))
    owner_cb.message.edit_text.assert_awaited_once()
    assert "Administración de GAME ANK" in owner_cb.message.edit_text.await_args.args[0]
    assert "Tu rango: <b>owner</b>" in owner_cb.message.edit_text.await_args.args[0]

    player_cb = make_callback(PLAYER)
    asyncio.run(handlers.admin_open_callback(player_cb, db))
    player_cb.message.edit_text.assert_not_awaited()
    assert player_cb.answer.await_args.kwargs.get("show_alert")

    group_cb = make_callback(OWNER, chat_type="supergroup")
    asyncio.run(handlers.admin_open_callback(group_cb, db))
    group_cb.message.edit_text.assert_not_awaited()


def test_admin_panel_shows_owner_rank_and_ank_note(db):
    text = handlers._admin_panel_text("owner")
    assert "Tu rango: <b>owner</b>" in text
    assert "moderador|admin|superadmin|owner|ninguno" in text
    assert "ANK" in text
    assert "owner|ninguno" in handlers._admin_panel_text("superadmin")
    assert "/rango" not in handlers._admin_panel_text("moderador")
