from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

import pytest

from main import prepare_database


def make_valid_database(path: Path) -> None:
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        conn.execute("CREATE TABLE characters (id INTEGER PRIMARY KEY)")
        conn.execute("CREATE TABLE character_stats (character_id INTEGER PRIMARY KEY)")
        for table in (
            "quest_progress", "inventory", "bank_storage", "equipment",
            "active_battles", "character_talents", "daily_quest_progress",
        ):
            conn.execute(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY)")
        conn.execute("CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("INSERT INTO schema_meta(key,value) VALUES('schema_version','1')")
        conn.commit()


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

        with pytest.raises(RuntimeError, match="archivos de recuperación"):
            asyncio.run(prepare_database(DisabledStore(), database_path))

        assert not database_path.exists()
