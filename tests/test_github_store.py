"""Pruebas de la copia consistente y del interruptor de sincronización."""
from __future__ import annotations

import sqlite3

from github_store import GitHubStore, snapshot_sqlite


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
