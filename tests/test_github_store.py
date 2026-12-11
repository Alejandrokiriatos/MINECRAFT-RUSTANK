"""Pruebas de la copia consistente y del interruptor de sincronización."""
from __future__ import annotations

import asyncio
import base64
import sqlite3

import pytest

import github_store
from github_store import GitHubStore, GitHubStoreError, snapshot_sqlite


def test_snapshot_incluye_wal(tmp_path):
    db_path = tmp_path / "juego.sqlite3"
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("CREATE TABLE heroes (id INTEGER PRIMARY KEY, nombre TEXT)")
        conn.execute("INSERT INTO heroes (nombre) VALUES ('Ank')")
        conn.commit()
        data = snapshot_sqlite(db_path)
        assert data
        restore = tmp_path / "copia.sqlite3"
        restore.write_bytes(data)
        with sqlite3.connect(restore) as copia:
            assert copia.execute("SELECT nombre FROM heroes").fetchone() == ("Ank",)


def test_snapshot_sin_archivo(tmp_path):
    assert snapshot_sqlite(tmp_path / "no-existe.sqlite3") == b""


def test_sync_desactivada_sin_configuracion():
    assert not GitHubStore("", "", "kame_ank.sqlite3").enabled


def test_sync_activa_con_repositorio():
    store = GitHubStore("token", "usuario/GAME-ANK-DATA", "kame_ank.sqlite3")
    assert store.enabled



def make_valid_game_database(path, user_name):
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("CREATE TABLE characters (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("CREATE TABLE character_stats (character_id INTEGER PRIMARY KEY, hp INTEGER)")
        conn.execute("INSERT INTO users(name) VALUES(?)", (user_name,))
        conn.commit()


def test_pull_never_replaces_an_existing_valid_local_database(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    make_valid_game_database(local, "LocalNewer")
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")

    def remote_must_not_be_called(**kwargs):
        pytest.fail("A valid local database must not be overwritten by a remote snapshot")

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", remote_must_not_be_called)

    assert asyncio.run(store.pull(local)) is False
    with sqlite3.connect(local) as conn:
        assert conn.execute("SELECT name FROM users").fetchone() == ("LocalNewer",)


def test_pull_validates_and_atomically_restores_remote_snapshot(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    local.write_bytes(b"corrupt local database")
    invalid_copy = tmp_path / "game.sqlite3.invalid"
    local_wal = tmp_path / "game.sqlite3-wal"
    local_shm = tmp_path / "game.sqlite3-shm"
    local_wal.write_bytes(b"uncommitted old wal")
    local_shm.write_bytes(b"old shared memory")

    remote_db = tmp_path / "remote.sqlite3"
    make_valid_game_database(remote_db, "RestoredFromBackup")
    remote_bytes = remote_db.read_bytes()
    payload = {"content": base64.b64encode(remote_bytes).decode("ascii")}

    class FakeResponse:
        status = 200

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return payload

    class FakeSession:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            return FakeResponse()

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")

    assert asyncio.run(store.pull(local)) is True
    assert invalid_copy.read_bytes() == b"corrupt local database"
    assert (tmp_path / "game.sqlite3.invalid-wal").read_bytes() == b"uncommitted old wal"
    assert (tmp_path / "game.sqlite3.invalid-shm").read_bytes() == b"old shared memory"
    assert not local_wal.exists()
    assert not local_shm.exists()
    with sqlite3.connect(local) as conn:
        assert conn.execute("SELECT name FROM users").fetchone() == ("RestoredFromBackup",)


def test_pull_rejects_invalid_remote_snapshot_without_replacing_local(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    local.write_bytes(b"local file that needs recovery")
    payload = {"content": base64.b64encode(b"not a SQLite file").decode("ascii")}

    class FakeResponse:
        status = 200

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return payload

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            return FakeResponse()

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")

    with pytest.raises(GitHubStoreError):
        asyncio.run(store.pull(local))
    assert local.read_bytes() == b"local file that needs recovery"
