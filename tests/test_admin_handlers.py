import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from database import GameDatabase
from handlers import account_command, accounts_command, admin_command


def make_db(path):
    db = GameDatabase(path)
    db.initialize()
    db.upsert_user(200, "tester", "Tester")
    db.create_character(200, "HeroAdminTest", "pacto", "auralis", "bastion")
    db.upsert_user(201, None, "NoUsername")
    return db


def fake_message(user_id, text):
    return SimpleNamespace(
        from_user=SimpleNamespace(id=user_id, username="nandos00"),
        text=text,
        answer=AsyncMock(),
    )


def test_admin_panel_requires_numeric_allowlist(monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "1562745564")
    message = fake_message(1562745564, "/admin")
    asyncio.run(admin_command(message))
    assert "Administración de GAME ANK" in message.answer.await_args.args[0]


def test_non_admin_cannot_read_accounts_or_ids(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "1562745564")
    db = make_db(tmp_path / "admin-denied.sqlite3")
    message = fake_message(200, "/cuentas")
    asyncio.run(accounts_command(message, db))
    response = message.answer.await_args.args[0]
    assert "No tienes permiso" in response
    assert "201" not in response
    assert "HeroAdminTest" not in response


def test_admin_accounts_report_includes_telegram_ids_and_characters(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "1562745564")
    db = make_db(tmp_path / "admin-accounts.sqlite3")
    message = fake_message(1562745564, "/cuentas")
    asyncio.run(accounts_command(message, db))
    rendered = "\n".join(call.args[0] for call in message.answer.await_args_list)
    assert "Cuentas registradas: 2" in rendered
    assert "ID Telegram: <code>200</code>" in rendered
    assert "HeroAdminTest" in rendered
    assert "sin username" in rendered


def test_admin_can_inspect_account_activity_by_numeric_id(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "1562745564")
    db = make_db(tmp_path / "admin-account-detail.sqlite3")
    message = fake_message(1562745564, "/cuenta 200")
    asyncio.run(account_command(message, db))
    rendered = "\n".join(call.args[0] for call in message.answer.await_args_list)
    assert "ID Telegram: <code>200</code>" in rendered
    assert "HeroAdminTest" in rendered
    assert "Actividad reciente" in rendered
    assert "account_registered" in rendered


def test_admin_account_command_validates_target_id(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "1562745564")
    db = make_db(tmp_path / "admin-account-invalid.sqlite3")
    message = fake_message(1562745564, "/cuenta @nandos00")
    asyncio.run(account_command(message, db))
    assert "Uso:" in message.answer.await_args.args[0]
