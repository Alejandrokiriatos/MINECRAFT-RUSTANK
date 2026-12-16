from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

import pytest

from main import prepare_database
from database import SCHEMA_VERSION, GameDatabase


def make_valid_database(path: Path) -> None:
    GameDatabase(path).initialize()


def test_startup_stops_when_remote_restore_fails_and_no_local_database_exists(tmp_path):
    database_path = tmp_path / "kame_ank.sqlite3"

    class UnavailableStore:
        enabled = True

        async def pull(self, destination):
            raise OSError("GitHub unavailable")

    with pytest.raises(RuntimeError, match="base local íntegra"):
        asyncio.run(prepare_database(UnavailableStore(), database_path))

    assert not database_path.exists()


def test_startup_keeps_a_valid_local_database_when_remote_restore_fails(tmp_path):
    database_path = tmp_path / "kame_ank.sqlite3"
    make_valid_database(database_path)

    class UnavailableStore:
        enabled = True

        async def pull(self, destination):
            raise OSError("GitHub unavailable")

    asyncio.run(prepare_database(UnavailableStore(), database_path))

    with sqlite3.connect(database_path) as conn:
        assert conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()


def test_startup_stops_when_remote_backup_is_missing_and_no_local_database_exists(tmp_path):
    database_path = tmp_path / "kame_ank.sqlite3"

    class MissingBackupStore:
        enabled = True

        async def pull(self, destination):
            return False

    with pytest.raises(RuntimeError, match="base local íntegra"):
        asyncio.run(prepare_database(MissingBackupStore(), database_path))

    assert not database_path.exists()


def test_startup_removes_old_sidecars_after_verified_restore(tmp_path):
    database_path = tmp_path / "kame_ank.sqlite3"
    wal_path = tmp_path / "kame_ank.sqlite3-wal"
    shm_path = tmp_path / "kame_ank.sqlite3-shm"

    class RestoringStore:
        enabled = True

        async def pull(self, destination):
            make_valid_database(destination)
            wal_path.write_bytes(b"stale wal")
            shm_path.write_bytes(b"stale shm")
            return True

    asyncio.run(prepare_database(RestoringStore(), database_path))

    assert database_path.exists()
    assert not wal_path.exists()
    assert not shm_path.exists()


def test_startup_allows_first_run_without_configured_remote_store(tmp_path):
    database_path = tmp_path / "new-game.sqlite3"

    class DisabledStore:
        enabled = False

        async def pull(self, destination):
            pytest.fail("Disabled store must not be contacted")

    asyncio.run(prepare_database(DisabledStore(), database_path))

    assert not database_path.exists()

def test_startup_refuses_an_invalid_local_database_when_sync_is_disabled(tmp_path):
    database_path = tmp_path / "broken.sqlite3"
    database_path.write_bytes(b"not a SQLite database")

    class DisabledStore:
        enabled = False

        async def pull(self, destination):
            pytest.fail("Disabled store must not be contacted")

    with pytest.raises(RuntimeError, match="base local existe"):
        asyncio.run(prepare_database(DisabledStore(), database_path))

    assert database_path.read_bytes() == b"not a SQLite database"


def test_startup_refuses_to_ignore_recovery_artifacts_when_sync_is_disabled(tmp_path):
    database_path = tmp_path / "old.sqlite3"
    database_path.with_name(database_path.name + "-wal").write_bytes(b"pending wal data")

    class DisabledStore:
        enabled = False

        async def pull(self, destination):
            pytest.fail("Disabled store must not be contacted")

    with pytest.raises(RuntimeError, match="archivos de recuperación"):
        asyncio.run(prepare_database(DisabledStore(), database_path))

    assert not database_path.exists()

def test_startup_refuses_orphan_restore_and_conflict_markers_when_sync_is_disabled(tmp_path):
    for suffix in (".restore.tmp", ".sync-conflict"):
        database_path = tmp_path / f"orphan{suffix}.sqlite3"
        artifact = database_path.with_name(database_path.name + suffix)
        artifact.write_text("recovery evidence", encoding="utf-8")

        class DisabledStore:
            enabled = False

            async def pull(self, destination):
                pytest.fail("Disabled store must not be contacted")

        expected_error = (
            "reconciliación manual" if suffix == ".sync-conflict"
            else "archivos de recuperación"
        )
        with pytest.raises(RuntimeError, match=expected_error):
            asyncio.run(prepare_database(DisabledStore(), database_path))

        assert not database_path.exists()

def test_startup_stops_when_local_and_remote_bases_need_manual_reconciliation(tmp_path):
    database_path = tmp_path / "kame_ank.sqlite3"
    make_valid_database(database_path)
    marker = database_path.with_name(database_path.name + ".sync-conflict")

    class DivergentStore:
        enabled = True

        async def pull(self, destination):
            marker.write_text("local-digest\\nremote-sha\\nmanual\\n", encoding="utf-8")
            return False

    with pytest.raises(RuntimeError, match="reconciliación manual"):
        asyncio.run(prepare_database(DivergentStore(), database_path))

    # El archivo local permanece disponible para reconciliación; no se inicia
    # el juego con una de dos copias que ya sabemos que son diferentes.
    assert database_path.exists()
    assert marker.exists()


def test_startup_does_not_ignore_a_previous_manual_conflict_when_github_is_down(tmp_path):
    database_path = tmp_path / "kame_ank.sqlite3"
    make_valid_database(database_path)
    marker = database_path.with_name(database_path.name + ".sync-conflict")
    marker.write_text("local-digest\\nremote-sha\\nmanual\\n", encoding="utf-8")

    class UnavailableStore:
        enabled = True

        async def pull(self, destination):
            raise OSError("GitHub unavailable")

    with pytest.raises(RuntimeError, match="reconciliación manual"):
        asyncio.run(prepare_database(UnavailableStore(), database_path))

    assert database_path.exists()
    assert marker.exists()

def test_offline_startup_stops_on_conflict_marker_even_when_local_database_is_valid(tmp_path):
    database_path = tmp_path / "kame_ank.sqlite3"
    make_valid_database(database_path)
    marker = database_path.with_name(database_path.name + ".sync-conflict")
    marker.write_text("local-digest\\nremote-sha\\nmanual\\n", encoding="utf-8")

    class DisabledStore:
        enabled = False

        async def pull(self, destination):
            pytest.fail("Disabled store must not be contacted")

    with pytest.raises(RuntimeError, match="reconciliación manual"):
        asyncio.run(prepare_database(DisabledStore(), database_path))

    assert database_path.exists()
    assert marker.exists()


def test_health_payload_reports_commit_and_code_schema_without_secrets(monkeypatch):
    from main import health_payload

    monkeypatch.setenv("RENDER_GIT_COMMIT", "763B509ABCDEF")
    assert health_payload() == {
        "status": "ok",
        "app": "GAME ANK",
        "commit": "763b509abcdef",
        "schema_version": SCHEMA_VERSION,
    }
    monkeypatch.setenv("RENDER_GIT_COMMIT", "no-es-un-commit")
    assert health_payload()["commit"] is None


def test_procfile_declares_only_web_process_to_avoid_double_polling():
    lines = [
        line.strip()
        for line in Path("Procfile").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert lines == ["web: python main.py"]


def test_global_error_handler_answers_instead_of_silence():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from main import global_error_handler

    message = SimpleNamespace(answer=AsyncMock())
    event = SimpleNamespace(
        exception=RuntimeError("boom"),
        update=SimpleNamespace(callback_query=None, message=message),
    )
    assert asyncio.run(global_error_handler(event)) is True
    assert "Tu progreso no ha cambiado" in message.answer.await_args.args[0]
