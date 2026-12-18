"""Pruebas de la copia consistente y del interruptor de sincronización."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import sqlite3

import pytest

from database import GameDatabase
import github_store
from github_store import GitHubStore, GitHubStoreError, is_valid_sqlite_database, snapshot_sqlite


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
    db = GameDatabase(path)
    db.initialize()
    db.upsert_user(1234567, user_name, user_name)


def test_pull_keeps_valid_local_when_remote_snapshot_matches(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    make_valid_game_database(local, "LocalCurrent")
    remote_bytes = snapshot_sqlite(local)
    payload = {
        "sha": "remote-sha",
        "content": base64.b64encode(remote_bytes).decode("ascii"),
    }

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

    assert asyncio.run(store.pull(local)) is False
    with sqlite3.connect(local) as conn:
        assert conn.execute("SELECT username FROM users").fetchone() == ("LocalCurrent",)
    assert store._base_remote_sha == "remote-sha"
    assert store._baseline_ready is True
    assert store._last_hash == hashlib.sha256(remote_bytes).hexdigest()


def test_snapshot_digest_is_stable_after_restore(tmp_path):
    original = tmp_path / "original.sqlite3"
    restored = tmp_path / "restored.sqlite3"
    make_valid_game_database(original, "StableSnapshot")
    snapshot = snapshot_sqlite(original)
    restored.write_bytes(snapshot)

    assert hashlib.sha256(snapshot_sqlite(restored)).digest() == hashlib.sha256(snapshot).digest()


def test_pull_does_not_overwrite_divergent_valid_local_and_blocks_publication(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    remote_db = tmp_path / "remote.sqlite3"
    make_valid_game_database(local, "LocalCopy")
    make_valid_game_database(remote_db, "RemoteCopy")
    payload = {
        "sha": "remote-newer-sha",
        "content": base64.b64encode(snapshot_sqlite(remote_db)).decode("ascii"),
    }
    counts = {"get": 0, "put": 0}

    class FakeResponse:
        status = 200

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return payload

        async def text(self):
            return "should not publish a divergent local copy"

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            counts["get"] += 1
            return FakeResponse()

        def put(self, url, json=None):
            counts["put"] += 1
            return FakeResponse()

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")

    assert asyncio.run(store.pull(local)) is False
    with sqlite3.connect(local) as conn:
        assert conn.execute("SELECT username FROM users").fetchone() == ("LocalCopy",)
    marker = tmp_path / "game.sqlite3.sync-conflict"
    assert marker.exists()
    assert marker.read_text(encoding="utf-8").splitlines()[2] == "manual"
    assert store._baseline_ready is False

    assert asyncio.run(store.push(local)) is False
    assert counts == {"get": 2, "put": 0}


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
    payload = {
        "sha": "restored-sha",
        "content": base64.b64encode(remote_bytes).decode("ascii"),
    }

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
    assert not (tmp_path / "game.sqlite3.invalid-shm").exists()
    assert not local_wal.exists()
    assert not local_shm.exists()
    with sqlite3.connect(local) as conn:
        assert conn.execute("SELECT username FROM users").fetchone() == ("RestoredFromBackup",)
    assert store._base_remote_sha == "restored-sha"
    assert store._baseline_ready is True


def test_pull_rejects_invalid_remote_snapshot_without_replacing_local(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    local.write_bytes(b"local file that needs recovery")
    payload = {
        "sha": "invalid-remote-sha",
        "content": base64.b64encode(b"not a SQLite file").decode("ascii"),
    }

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



def test_push_conflict_blocks_same_snapshot_until_local_database_changes(tmp_path, monkeypatch):
    source = tmp_path / "game.sqlite3"
    make_valid_game_database(source, "Original")
    marker = tmp_path / "game.sqlite3.sync-conflict"
    request_counts = {"get": 0, "put": 0}
    put_statuses = [409, 500, 201]

    class FakeResponse:
        def __init__(self, status, payload=None):
            self.status = status
            self.payload = payload or {}

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return self.payload

        async def text(self):
            return "remote file changed"

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            request_counts["get"] += 1
            return FakeResponse(200, {"sha": "remote-sha"})

        def put(self, url, json=None):
            request_counts["put"] += 1
            status = put_statuses.pop(0)
            payload = {"content": {"sha": "updated-remote-sha"}} if status in (200, 201) else None
            return FakeResponse(status, payload)

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")
    store._base_remote_sha = "remote-sha"
    store._baseline_ready = True

    # El primer conflicto se registra y no se reintenta con el nuevo SHA.
    assert asyncio.run(store.push(source)) is False
    assert marker.exists()
    assert len(marker.read_text(encoding="utf-8").splitlines()) == 2
    assert request_counts == {"get": 1, "put": 1}

    # La misma fotografía local no vuelve a intentar sobrescribir el respaldo remoto.
    assert asyncio.run(store.push(source)) is False
    assert request_counts == {"get": 1, "put": 1}

    # Si la base local cambia, se permite una nueva sincronización.
    with sqlite3.connect(source) as conn:
        conn.execute("UPDATE users SET username='Changed' WHERE telegram_id=1234567")
        conn.commit()

    # Un fallo HTTP temporal no debe borrar el marcador de protección.
    assert asyncio.run(store.push(source)) is False
    assert marker.exists()
    assert request_counts == {"get": 2, "put": 2}

    # Solo se elimina el marcador cuando el respaldo actualizado se publica.
    assert asyncio.run(store.push(source)) is True
    assert request_counts == {"get": 3, "put": 3}
    assert store._base_remote_sha == "updated-remote-sha"
    assert not marker.exists()

def test_push_refuses_a_valid_sqlite_file_missing_game_tables_without_calling_github(tmp_path, monkeypatch):
    source = tmp_path / "incomplete.sqlite3"
    with sqlite3.connect(source) as conn:
        # Parece una base del juego por tener las tres tablas históricamente
        # mínimas, pero perdió inventario, banco, misiones y demás progreso.
        conn.execute("CREATE TABLE users (telegram_id INTEGER PRIMARY KEY)")
        conn.execute("""CREATE TABLE characters (
            id INTEGER PRIMARY KEY, telegram_id INTEGER, name TEXT, faction_id TEXT,
            race_id TEXT, class_id TEXT, level INTEGER, xp INTEGER
        )""")
        conn.execute("""CREATE TABLE character_stats (
            character_id INTEGER PRIMARY KEY, hp INTEGER, max_hp INTEGER,
            attack INTEGER, defense INTEGER
        )""")
        conn.execute("CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("INSERT INTO schema_meta(key,value) VALUES('schema_version','1')")

    def github_must_not_be_called(**kwargs):
        pytest.fail("An incomplete database snapshot must never reach GitHub")

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", github_must_not_be_called)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "incomplete.sqlite3")

    assert asyncio.run(store.push(source)) is False


def test_conflict_marker_blocks_push_when_remote_sha_changed_even_if_local_changed(tmp_path, monkeypatch):
    source = tmp_path / "game.sqlite3"
    make_valid_game_database(source, "Original")
    marker = tmp_path / "game.sqlite3.sync-conflict"
    request_counts = {"get": 0, "put": 0}
    remote_shas = ["sha-before-conflict", "sha-newer-remote"]

    class FakeResponse:
        def __init__(self, status, payload=None):
            self.status = status
            self.payload = payload or {}

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return self.payload

        async def text(self):
            return "remote changed during push"

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            request_counts["get"] += 1
            return FakeResponse(200, {"sha": remote_shas.pop(0)})

        def put(self, url, json=None):
            request_counts["put"] += 1
            return FakeResponse(409)

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")
    store._base_remote_sha = "sha-before-conflict"
    store._baseline_ready = True

    assert asyncio.run(store.push(source)) is False
    assert marker.exists()
    assert request_counts == {"get": 1, "put": 1}

    with sqlite3.connect(source) as conn:
        conn.execute("UPDATE users SET username='LocalProgress' WHERE telegram_id=1234567")
        conn.commit()

    # Aunque la base local haya cambiado, el SHA remoto también cambió tras
    # el conflicto: no se autoriza sobrescribirlo automáticamente.
    assert asyncio.run(store.push(source)) is False
    assert request_counts == {"get": 2, "put": 1}
    assert marker.exists()
    assert marker.read_text(encoding="utf-8").splitlines() == [
        hashlib.sha256(snapshot_sqlite(source)).hexdigest(),
        "sha-newer-remote",
        "manual",
    ]

def test_two_instances_cannot_overwrite_each_others_newer_backup(tmp_path, monkeypatch):
    source_a = tmp_path / "instance-a.sqlite3"
    source_b = tmp_path / "instance-b.sqlite3"
    base = tmp_path / "base.sqlite3"
    make_valid_game_database(base, "Original")
    source_a.write_bytes(base.read_bytes())
    source_b.write_bytes(base.read_bytes())

    with sqlite3.connect(source_a) as conn:
        conn.execute("UPDATE users SET username='InstanceA' WHERE telegram_id=1234567")
    with sqlite3.connect(source_b) as conn:
        conn.execute("UPDATE users SET username='InstanceB' WHERE telegram_id=1234567")

    remote = {"sha": "base-sha"}
    counts = {"get": 0, "put": 0}

    class FakeResponse:
        def __init__(self, status, payload=None):
            self.status = status
            self.payload = payload or {}

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return self.payload

        async def text(self):
            return "remote SHA mismatch"

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            counts["get"] += 1
            return FakeResponse(200, {"sha": remote["sha"]})

        def put(self, url, json=None):
            counts["put"] += 1
            assert json["sha"] == remote["sha"]
            remote["sha"] = "sha-after-instance-a"
            return FakeResponse(
                200, {"content": {"sha": "sha-after-instance-a"}}
            )

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    instance_a = GitHubStore("token", "user/GAME-ANK-DATA", "kame_ank.sqlite3")
    instance_b = GitHubStore("token", "user/GAME-ANK-DATA", "kame_ank.sqlite3")
    for instance in (instance_a, instance_b):
        instance._base_remote_sha = "base-sha"
        instance._baseline_ready = True

    assert asyncio.run(instance_a.push(source_a)) is True
    assert remote["sha"] == "sha-after-instance-a"

    # B sigue teniendo el SHA inicial; debe bloquearse antes de hacer otro PUT.
    assert asyncio.run(instance_b.push(source_b)) is False
    assert remote["sha"] == "sha-after-instance-a"
    assert counts == {"get": 2, "put": 1}
    marker = tmp_path / "instance-b.sqlite3.sync-conflict"
    assert marker.exists()
    assert marker.read_text(encoding="utf-8").splitlines()[2] == "manual"

def test_push_blocks_after_server_commits_but_response_is_lost(tmp_path, monkeypatch):
    source = tmp_path / "interrupted.sqlite3"
    make_valid_game_database(source, "LocalProgress")
    remote = {"sha": "base-sha"}
    counts = {"get": 0, "put": 0}

    class FakeResponse:
        status = 200

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return {"sha": remote["sha"]}

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            counts["get"] += 1
            return FakeResponse()

        def put(self, url, json=None):
            counts["put"] += 1
            # Simula que GitHub guardó la copia, pero la conexión se perdió
            # antes de que el bot recibiera la respuesta HTTP.
            remote["sha"] = "sha-committed-with-lost-response"
            raise OSError("connection lost after remote commit")

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "interrupted.sqlite3")
    store._base_remote_sha = "base-sha"
    store._baseline_ready = True

    with pytest.raises(OSError, match="connection lost"):
        asyncio.run(store.push(source))

    assert remote["sha"] == "sha-committed-with-lost-response"
    assert counts == {"get": 1, "put": 1}

    # El siguiente intento detecta que el remoto ya avanzó y no lo pisa.
    assert asyncio.run(store.push(source)) is False
    assert remote["sha"] == "sha-committed-with-lost-response"
    assert counts == {"get": 2, "put": 1}
    marker = tmp_path / "interrupted.sqlite3.sync-conflict"
    assert marker.exists()
    assert marker.read_text(encoding="utf-8").splitlines()[2] == "manual"

def test_legacy_core_database_remains_eligible_for_schema_migration(tmp_path):
    legacy = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(legacy) as conn:
        conn.execute("""CREATE TABLE users (
            telegram_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
            created_at TEXT, last_seen_at TEXT
        )""")
        conn.execute("""CREATE TABLE characters (
            id INTEGER PRIMARY KEY, telegram_id INTEGER, name TEXT, faction_id TEXT,
            race_id TEXT, class_id TEXT, level INTEGER, xp INTEGER,
            location_id TEXT, created_at TEXT
        )""")
        conn.execute("""CREATE TABLE character_stats (
            character_id INTEGER PRIMARY KEY, hp INTEGER, max_hp INTEGER,
            attack INTEGER, defense INTEGER
        )""")

    # Sin marcador, las tres tablas históricas completas permiten que
    # initialize() cree tablas posteriores y añada columnas migrables.
    assert is_valid_sqlite_database(legacy)


def test_legacy_backup_restore_migrate_and_publish_preserves_player_progress(tmp_path, monkeypatch):
    from database import GameDatabase

    remote_path = tmp_path / "remote-legacy.sqlite3"
    local_path = tmp_path / "local-render.sqlite3"
    legacy_db = GameDatabase(remote_path)
    legacy_db.initialize()
    telegram_id = 7654321
    legacy_db.upsert_user(telegram_id, "migration_player", "Migration Player")
    character_id = legacy_db.create_character(
        telegram_id, "MigrationHero", "pacto", "auralis", "bastion"
    )
    assert legacy_db.add_item(character_id, "aster_blade", 1)
    assert legacy_db.move_item(character_id, "aster_blade", 1, True)
    assert legacy_db.start_quest(character_id, "caravana_01")

    with legacy_db.connection() as conn:
        conn.execute(
            "UPDATE character_stats SET hp=73 WHERE character_id=?",
            (character_id,),
        )
        # Simula una copia antigua previa al marcador y a dos tablas posteriores.
        conn.execute("DROP TABLE daily_quest_progress")
        conn.execute("DROP TABLE character_talents")
        conn.execute("DROP TABLE schema_meta")

    original_remote_data = snapshot_sqlite(remote_path)
    remote = {
        "sha": "legacy-backup-sha",
        "data": original_remote_data,
    }
    requests = {"get": 0, "put": 0}
    uploaded_body = {}

    class FakeResponse:
        def __init__(self, status, payload=None):
            self.status = status
            self.payload = payload or {}

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return self.payload

        async def text(self):
            return "fake response"

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            requests["get"] += 1
            return FakeResponse(200, {
                "sha": remote["sha"],
                "content": base64.b64encode(remote["data"]).decode("ascii"),
            })

        def put(self, url, json=None):
            requests["put"] += 1
            uploaded_body.update(json or {})
            assert uploaded_body.get("sha") == "legacy-backup-sha"
            remote["data"] = base64.b64decode(uploaded_body["content"])
            remote["sha"] = "migrated-backup-sha"
            return FakeResponse(200, {"content": {"sha": remote["sha"]}})

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "kame_ank.sqlite3")

    # Render restaura el respaldo antiguo desde la copia aislada.
    assert asyncio.run(store.pull(local_path)) is True
    assert is_valid_sqlite_database(local_path)  # Legacy schema remains migratable.

    # La inicialización aplica CREATE TABLE/migraciones sin borrar progreso.
    migrated_db = GameDatabase(local_path)
    migrated_db.initialize()
    hero = migrated_db.get_character(character_id, telegram_id)
    stats = migrated_db.get_character_stats(character_id)
    active_quest = migrated_db.get_quest(character_id, "caravana_01")
    bank_items = migrated_db.get_items(character_id, "bank_storage")
    assert hero["name"] == "MigrationHero"
    assert stats["hp"] == 73
    assert active_quest["status"] == "active"
    assert bank_items == [{"item_id": "aster_blade", "quantity": 1}]
    assert is_valid_sqlite_database(local_path)

    # La copia migrada se publica como actualización del SHA descargado,
    # no como reemplazo de una versión remota desconocida.
    assert asyncio.run(store.push(local_path)) is True
    assert uploaded_body.get("sha") == "legacy-backup-sha"
    assert remote["sha"] == "migrated-backup-sha"
    assert requests == {"get": 2, "put": 1}
    uploaded_copy = tmp_path / "published-schema.sqlite3"
    uploaded_copy.write_bytes(remote["data"])
    assert is_valid_sqlite_database(uploaded_copy)

def test_push_rejects_current_schema_when_required_inventory_column_is_missing(tmp_path, monkeypatch):
    source = tmp_path / "missing-inventory-column.sqlite3"
    make_valid_game_database(source, "InventoryColumnLost")
    with sqlite3.connect(source) as conn:
        conn.execute("DROP TABLE inventory")
        conn.execute(
            "CREATE TABLE inventory (character_id INTEGER, item_id TEXT)"
        )

    def github_must_not_be_called(**kwargs):
        pytest.fail("A current backup missing inventory.quantity must not be published")

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", github_must_not_be_called)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "missing-inventory-column.sqlite3")

    assert asyncio.run(store.push(source)) is False
    assert not (tmp_path / "missing-inventory-column.sqlite3.sync-conflict").exists()

def test_push_rejects_current_schema_without_health_regen_timestamp(tmp_path, monkeypatch):
    source = tmp_path / "missing-health-regeneration-column.sqlite3"
    make_valid_game_database(source, "HealthColumnLost")
    with sqlite3.connect(source) as conn:
        conn.execute("ALTER TABLE character_stats DROP COLUMN health_regen_at")

    def github_must_not_be_called(**kwargs):
        pytest.fail("Current schema without health_regen_at must not be published")

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", github_must_not_be_called)
    store = GitHubStore(
        "token",
        "user/GAME-ANK-DATA",
        "missing-health-regeneration-column.sqlite3",
    )

    assert asyncio.run(store.push(source)) is False
    assert not (
        tmp_path
        / "missing-health-regeneration-column.sqlite3.sync-conflict"
    ).exists()


def test_v3_backup_without_account_activity_is_rejected(tmp_path, monkeypatch):
    source = tmp_path / "missing-account-activity.sqlite3"
    make_valid_game_database(source, "MissingActivity")
    with sqlite3.connect(source) as conn:
        conn.execute("DROP TABLE account_activity")

    assert is_valid_sqlite_database(source) is False

    def github_must_not_be_called(**kwargs):
        pytest.fail("A v3 backup missing account_activity must not be published")

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", github_must_not_be_called)
    store = GitHubStore("token", "user/GAME-ANK-DATA", source.name)
    assert asyncio.run(store.push(source)) is False


def test_v2_backup_without_account_activity_remains_migratable(tmp_path):
    source = tmp_path / "schema-v2.sqlite3"
    make_valid_game_database(source, "LegacyV2")
    with sqlite3.connect(source) as conn:
        conn.execute("DROP TABLE account_activity")
        conn.execute(
            "UPDATE schema_meta SET value='2' WHERE key='schema_version'"
        )

    assert is_valid_sqlite_database(source) is True

    migrated = GameDatabase(source)
    migrated.initialize()
    with sqlite3.connect(source) as conn:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()[0]
        tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
    assert version == "11"
    assert "account_activity" in tables
    assert is_valid_sqlite_database(source) is True


def test_pull_preserves_manual_conflict_marker_when_remote_backup_is_missing(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    make_valid_game_database(local, "LocalAfterConflict")
    marker = tmp_path / "game.sqlite3.sync-conflict"
    marker_contents = "local-digest\\nprevious-remote-sha\\nmanual\\n"
    marker.write_text(marker_contents, encoding="utf-8")
    requests = {"get": 0, "put": 0}

    class MissingResponse:
        status = 404

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            requests["get"] += 1
            return MissingResponse()

        def put(self, url, json=None):
            requests["put"] += 1
            pytest.fail("A missing remote backup must not clear an unresolved manual conflict")

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")

    assert asyncio.run(store.pull(local)) is False
    assert marker.read_text(encoding="utf-8") == marker_contents
    assert store._baseline_ready is False

    # push vuelve a consultar el remoto, pero no puede borrar el marcador ni
    # intentar crear un respaldo hasta que el conflicto sea reconciliado.
    assert asyncio.run(store.push(local)) is False
    assert marker.read_text(encoding="utf-8") == marker_contents
    assert store._baseline_ready is False
    assert requests == {"get": 2, "put": 0}
    assert is_valid_sqlite_database(local)



def test_v3_backup_migrates_additively_to_v4_without_losing_characters(tmp_path):
    source = tmp_path / "schema-v3.sqlite3"
    make_valid_game_database(source, "LegacyV3")
    new_tables = [
        "dungeon_run_members", "dungeon_runs", "market_transactions",
        "market_listings", "game_group_invites", "game_group_members",
        "game_groups", "referrals", "referral_codes", "friendships",
    ]
    with sqlite3.connect(source) as conn:
        for table in new_tables:
            conn.execute(f"DROP TABLE {table}")
        conn.execute(
            "UPDATE schema_meta SET value='3' WHERE key='schema_version'"
        )
    assert is_valid_sqlite_database(source) is True

    migrated = GameDatabase(source)
    migrated.initialize()
    with sqlite3.connect(source) as conn:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()[0]
        tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        account = conn.execute(
            "SELECT username FROM users WHERE telegram_id=1234567"
        ).fetchone()
    assert version == "11"
    assert "market_listings" in tables
    assert "dungeon_run_members" in tables
    assert "game_guilds" in tables
    assert "game_guild_messages" in tables
    assert account == ("LegacyV3",)
    assert is_valid_sqlite_database(source) is True


def test_v4_backup_migrates_additively_to_v5_guild_schema(tmp_path):
    source = tmp_path / "schema-v4.sqlite3"
    make_valid_game_database(source, "LegacyV4")
    with sqlite3.connect(source) as conn:
        for table in (
            "game_group_messages", "game_guild_messages", "game_guild_invites",
            "game_guild_members", "game_guilds",
        ):
            conn.execute(f"DROP TABLE {table}")
        conn.execute(
            "UPDATE schema_meta SET value='4' WHERE key='schema_version'"
        )
    assert is_valid_sqlite_database(source) is True

    migrated = GameDatabase(source)
    migrated.initialize()
    with sqlite3.connect(source) as conn:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()[0]
        tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        account = conn.execute(
            "SELECT username FROM users WHERE telegram_id=1234567"
        ).fetchone()
    assert version == "11"
    assert {"game_group_messages", "game_guilds", "game_guild_members", "game_guild_invites", "game_guild_messages"} <= tables
    assert account == ("LegacyV4",)
    assert is_valid_sqlite_database(source) is True


def test_pull_descarga_blob_cuando_el_archivo_supera_un_megabyte(tmp_path, monkeypatch):
    """La Contents API entrega content vacío para archivos > 1 MB; se usa el blob."""
    local = tmp_path / "game.sqlite3"
    source = tmp_path / "source.sqlite3"
    make_valid_game_database(source, "LargeBackup")
    remote_bytes = snapshot_sqlite(source)
    remote_sha = "large-blob-sha"
    calls = []

    class FakeResponse:
        def __init__(self, status, payload):
            self.status = status
            self._payload = payload

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return self._payload

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            calls.append(url)
            if url.endswith(f"/git/blobs/{remote_sha}"):
                return FakeResponse(200, {
                    "sha": remote_sha,
                    "encoding": "base64",
                    "content": base64.b64encode(remote_bytes).decode("ascii"),
                })
            return FakeResponse(200, {
                "sha": remote_sha,
                "size": 1_400_000,
                "encoding": "none",
                "content": "",
            })

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")

    assert asyncio.run(store.pull(local)) is True
    assert any(url.endswith(f"/git/blobs/{remote_sha}") for url in calls)
    assert local.read_bytes() == remote_bytes
    assert store._base_remote_sha == remote_sha
    assert store._baseline_ready is True


def test_pull_rechaza_blob_invalido_sin_crear_base_local(tmp_path, monkeypatch):
    local = tmp_path / "game.sqlite3"
    remote_sha = "bad-blob-sha"

    class FakeResponse:
        def __init__(self, payload):
            self.status = 200
            self._payload = payload

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def json(self):
            return self._payload

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def get(self, url, params=None):
            if url.endswith(f"/git/blobs/{remote_sha}"):
                return FakeResponse({
                    "sha": remote_sha,
                    "encoding": "base64",
                    "content": base64.b64encode(b"no es sqlite").decode("ascii"),
                })
            return FakeResponse({
                "sha": remote_sha,
                "size": 1_400_000,
                "encoding": "none",
                "content": "",
            })

    monkeypatch.setattr(github_store.aiohttp, "ClientSession", FakeSession)
    store = GitHubStore("token", "user/GAME-ANK-DATA", "game.sqlite3")

    with pytest.raises(GitHubStoreError):
        asyncio.run(store.pull(local))
    assert not local.exists()
