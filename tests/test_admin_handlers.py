import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from database import GameDatabase
from handlers import _admin_chunks, account_command, accounts_command, admin_command


def make_db(path):
    db = GameDatabase(path)
    db.initialize()
    db.upsert_user(200, "tester", "Tester")
    db.create_character(200, "HeroAdminTest", "pacto", "auralis", "bastion")
    db.upsert_user(201, None, "NoUsername")
    return db


def fake_message(user_id, text, chat_type="private"):
    return SimpleNamespace(
        from_user=SimpleNamespace(id=user_id, username="nandos00"),
        chat=SimpleNamespace(type=chat_type),
        text=text,
        answer=AsyncMock(),
    )


def test_admin_panel_requires_numeric_allowlist(monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "987654321")
    message = fake_message(987654321, "/admin")
    asyncio.run(admin_command(message))
    assert "Administración de GAME ANK" in message.answer.await_args.args[0]


def test_non_admin_cannot_read_accounts_or_ids(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "987654321")
    db = make_db(tmp_path / "admin-denied.sqlite3")
    message = fake_message(200, "/cuentas")
    asyncio.run(accounts_command(message, db))
    response = message.answer.await_args.args[0]
    assert "No tienes permiso" in response
    assert "201" not in response
    assert "HeroAdminTest" not in response


def test_admin_accounts_report_includes_telegram_ids_and_characters(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "987654321")
    db = make_db(tmp_path / "admin-accounts.sqlite3")
    message = fake_message(987654321, "/cuentas")
    asyncio.run(accounts_command(message, db))
    rendered = "\n".join(call.args[0] for call in message.answer.await_args_list)
    assert "Cuentas registradas: 2" in rendered
    assert "ID Telegram: <code>200</code>" in rendered
    assert "HeroAdminTest" in rendered
    assert "sin username" in rendered


def test_admin_can_inspect_account_activity_by_numeric_id(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "987654321")
    db = make_db(tmp_path / "admin-account-detail.sqlite3")
    message = fake_message(987654321, "/cuenta 200")
    asyncio.run(account_command(message, db))
    rendered = "\n".join(call.args[0] for call in message.answer.await_args_list)
    assert "ID Telegram: <code>200</code>" in rendered
    assert "HeroAdminTest" in rendered
    assert "Actividad reciente" in rendered
    assert "account_registered" in rendered


def test_admin_account_command_validates_target_id(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "987654321")
    db = make_db(tmp_path / "admin-account-invalid.sqlite3")
    message = fake_message(987654321, "/cuenta @nandos00")
    asyncio.run(account_command(message, db))
    assert "Uso:" in message.answer.await_args.args[0]


def test_admin_commands_are_rejected_outside_private_chat(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "987654321")
    db = make_db(tmp_path / "admin-group-denied.sqlite3")

    admin_message = fake_message(987654321, "/admin", chat_type="group")
    asyncio.run(admin_command(admin_message))
    assert "chat privado" in admin_message.answer.await_args.args[0].lower()

    accounts_message = fake_message(987654321, "/cuentas", chat_type="supergroup")
    asyncio.run(accounts_command(accounts_message, db))
    accounts_response = "\n".join(call.args[0] for call in accounts_message.answer.await_args_list)
    assert "chat privado" in accounts_response.lower()
    assert "ID Telegram" not in accounts_response
    assert "HeroAdminTest" not in accounts_response

    account_message = fake_message(987654321, "/cuenta 200", chat_type="group")
    asyncio.run(account_command(account_message, db))
    account_response = "\n".join(call.args[0] for call in account_message.answer.await_args_list)
    assert "chat privado" in account_response.lower()
    assert "HeroAdminTest" not in account_response

def test_admin_chunks_split_oversized_account_blocks_without_losing_lines():
    block = "Cuenta\n" + "\n".join(
        f"Personaje {index:02d} · nivel 40 · XP 999999"
        for index in range(1, 30)
    )

    chunks = _admin_chunks([block], limit=120)

    assert len(chunks) > 1
    assert all(len(chunk) <= 120 for chunk in chunks)
    rendered = "\n".join(chunks)
    assert "Personaje 01" in rendered
    assert "Personaje 29" in rendered

def test_account_report_uses_latest_character_activity_not_only_start_command(tmp_path):
    db = make_db(tmp_path / "admin-last-activity.sqlite3")
    latest = "2099-01-01 00:00:00"
    with db.connection() as conn:
        conn.execute(
            "UPDATE account_activity SET created_at=? WHERE telegram_id=? AND event_type='character_created'",
            (latest, 200),
        )

    account = next(
        item for item in db.get_accounts_report(activity_limit=0)
        if item["telegram_id"] == 200
    )
    assert account["last_seen_at"] == latest

def test_account_report_keeps_a_newer_menu_visit_timestamp(tmp_path):
    db = make_db(tmp_path / "admin-last-visit.sqlite3")
    latest = "2099-02-01 12:00:00"
    with db.connection() as conn:
        conn.execute(
            "UPDATE users SET last_seen_at=? WHERE telegram_id=?",
            (latest, 200),
        )

    account = next(
        item for item in db.get_accounts_report(activity_limit=0)
        if item["telegram_id"] == 200
    )
    assert account["last_seen_at"] == latest
