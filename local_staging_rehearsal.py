"""Ensayo local de staging con datos sintéticos, sin red ni credenciales.

Simula el ciclo que debe probarse después en un repositorio privado de
staging real: bases v1-v9, validación, snapshot, restauración, migración
aditiva a v8, publicación con control optimista de versión, conflicto entre
dos instancias y recuperación desde una copia válida.

Nunca lee variables de entorno ni toca producción: todos los datos son
ficticios y se crean dentro del directorio de trabajo indicado.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path

from database import GameDatabase
from github_store import is_valid_sqlite_database, snapshot_sqlite

SYNTHETIC_USER_ID = 900_000_001
SYNTHETIC_CHARACTER_NAME = "Ensayo Local"

# Tablas que no existían en cada versión histórica. Se parte de una base v5
# sembrada y se retiran solo estructuras posteriores para reproducir el
# contrato que acepta el validador de respaldos de cada versión.
_TABLES_ABSENT_BY_VERSION: dict[int, tuple[str, ...]] = {
    1: (
        "account_activity", "friendships", "referral_codes", "referrals",
        "game_groups", "game_group_members", "game_group_invites",
        "game_group_messages", "market_listings", "market_transactions",
        "dungeon_runs", "dungeon_run_members", "game_guilds",
        "game_guild_members", "game_guild_invites", "game_guild_messages",
        "community_events", "community_event_registrations",
        "community_text_inputs", "guild_text_inputs",
        "account_admin_state", "admin_audit_log",
        "web_link_codes", "web_sessions",
        "account_credentials", "email_codes",
    ),
    2: (
        "account_activity", "friendships", "referral_codes", "referrals",
        "game_groups", "game_group_members", "game_group_invites",
        "game_group_messages", "market_listings", "market_transactions",
        "dungeon_runs", "dungeon_run_members", "game_guilds",
        "game_guild_members", "game_guild_invites", "game_guild_messages",
        "community_events", "community_event_registrations",
        "community_text_inputs", "guild_text_inputs",
        "account_admin_state", "admin_audit_log",
        "web_link_codes", "web_sessions",
        "account_credentials", "email_codes",
    ),
    3: (
        "friendships", "referral_codes", "referrals", "game_groups",
        "game_group_members", "game_group_invites", "game_group_messages",
        "market_listings", "market_transactions", "dungeon_runs",
        "dungeon_run_members", "game_guilds", "game_guild_members",
        "game_guild_invites", "game_guild_messages", "community_events",
        "community_event_registrations", "community_text_inputs",
        "guild_text_inputs",
        "web_link_codes", "web_sessions",
        "account_credentials", "email_codes",
    ),
    4: (
        "game_group_messages", "game_guilds", "game_guild_members",
        "game_guild_invites", "game_guild_messages",
        "account_admin_state", "admin_audit_log",
        "web_link_codes", "web_sessions",
        "account_credentials", "email_codes",
    ),
    5: ("account_admin_state", "admin_audit_log", "web_link_codes", "web_sessions",
        "account_credentials", "email_codes"),
    6: ("web_link_codes", "web_sessions", "account_credentials", "email_codes"),
    7: ("web_link_codes", "web_sessions", "account_credentials", "email_codes"),
    8: ("account_credentials", "email_codes"),
    9: (),
}


def create_synthetic_database(path: Path, version: int) -> int:
    """Crea una base ficticia con el contrato de esquema ``version`` (1-9)."""
    if version not in _TABLES_ABSENT_BY_VERSION:
        raise ValueError(f"Versión sintética no soportada: {version}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    db = GameDatabase(path)
    db.initialize()
    db.upsert_user(SYNTHETIC_USER_ID, "ensayo_local", "Ensayo Local")
    character_id = db.create_character(
        SYNTHETIC_USER_ID, SYNTHETIC_CHARACTER_NAME, "pacto", "auralis", "bastion"
    )
    if not db.add_item(character_id, "aster_blade", 2):
        raise RuntimeError("No se pudo sembrar el objeto sintético")
    if not db.move_item(character_id, "aster_blade", 1, True):
        raise RuntimeError("No se pudo sembrar el banco sintético")
    if not db.start_quest(character_id, "caravana_01"):
        raise RuntimeError("No se pudo sembrar la misión sintética")
    with db.connection() as conn:
        conn.execute(
            "UPDATE characters SET level=7, xp=1234, gold=567 WHERE id=?",
            (character_id,),
        )
        if "account_activity" in _TABLES_ABSENT_BY_VERSION[version]:
            # v1/v2 no tenían historial: tampoco existían sus disparadores.
            triggers = [
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger' "
                    "AND sql LIKE '%account_activity%'"
                )
            ]
            for trigger in triggers:
                conn.execute(f"DROP TRIGGER IF EXISTS {trigger}")
        for table in _TABLES_ABSENT_BY_VERSION[version]:
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        if version == 1:
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(character_stats)")
            }
            if "health_regen_at" in columns:
                conn.execute(
                    "ALTER TABLE character_stats DROP COLUMN health_regen_at"
                )
        conn.execute(
            "UPDATE schema_meta SET value=? WHERE key='schema_version'",
            (str(version),),
        )
    return character_id


def progress_summary(path: Path) -> dict[str, object]:
    """Resume el progreso sintético que debe sobrevivir a cada operación."""
    with sqlite3.connect(path) as conn:
        conn.row_factory = sqlite3.Row
        character = conn.execute(
            "SELECT id,name,level,xp,gold FROM characters WHERE telegram_id=?",
            (SYNTHETIC_USER_ID,),
        ).fetchone()
        if character is None:
            raise RuntimeError(f"Personaje sintético ausente en {path.name}")
        inventory = conn.execute(
            "SELECT COALESCE(SUM(quantity),0) FROM inventory WHERE character_id=? AND item_id='aster_blade'",
            (character["id"],),
        ).fetchone()[0]
        bank = conn.execute(
            "SELECT COALESCE(SUM(quantity),0) FROM bank_storage WHERE character_id=? AND item_id='aster_blade'",
            (character["id"],),
        ).fetchone()[0]
        quest = conn.execute(
            "SELECT status FROM quest_progress WHERE character_id=? AND quest_id='caravana_01'",
            (character["id"],),
        ).fetchone()
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_keys = conn.execute("PRAGMA foreign_key_check").fetchall()
    return {
        "name": character["name"],
        "level": character["level"],
        "xp": character["xp"],
        "gold": character["gold"],
        "inventory_units": int(inventory),
        "bank_units": int(bank),
        "quest_status": quest[0] if quest else None,
        "schema_version": version[0] if version else None,
        "integrity": integrity,
        "foreign_key_violations": len(foreign_keys),
    }


def _assert_progress(path: Path, *, schema_version: str) -> dict[str, object]:
    summary = progress_summary(path)
    expected = {
        "name": SYNTHETIC_CHARACTER_NAME,
        "level": 7,
        "xp": 1234,
        "gold": 567,
        "inventory_units": 1,
        "bank_units": 1,
        "quest_status": "active",
        "schema_version": schema_version,
        "integrity": "ok",
        "foreign_key_violations": 0,
    }
    if summary != expected:
        raise RuntimeError(
            f"Progreso sintético alterado en {path.name}: {summary} != {expected}"
        )
    return summary


class SimulatedRemote:
    """Remoto en memoria con publicación condicionada a la versión esperada."""

    def __init__(self) -> None:
        self.data: bytes = b""
        self.sha: str | None = None

    def publish(self, expected_sha: str | None, data: bytes) -> bool:
        if expected_sha != self.sha:
            return False
        self.data = data
        self.sha = hashlib.sha256(data).hexdigest()
        return True


def _rehearse_conflict_and_recovery(root: Path) -> dict[str, bool]:
    """Dos instancias parten de la misma copia; la obsoleta no sobrescribe."""
    base = root / "conflict-base.sqlite3"
    create_synthetic_database(base, 6)
    remote = SimulatedRemote()
    if not remote.publish(None, snapshot_sqlite(base)):
        raise RuntimeError("La publicación inicial simulada fue rechazada")
    baseline_sha = remote.sha

    writer_a = root / "writer-a.sqlite3"
    writer_b = root / "writer-b.sqlite3"
    writer_a.write_bytes(remote.data)
    writer_b.write_bytes(remote.data)
    with sqlite3.connect(writer_a) as conn:
        conn.execute(
            "UPDATE users SET username='writer_a' WHERE telegram_id=?",
            (SYNTHETIC_USER_ID,),
        )
    with sqlite3.connect(writer_b) as conn:
        conn.execute(
            "UPDATE users SET first_name='Writer B obsoleto' WHERE telegram_id=?",
            (SYNTHETIC_USER_ID,),
        )

    published_a = remote.publish(baseline_sha, snapshot_sqlite(writer_a))
    published_b = remote.publish(baseline_sha, snapshot_sqlite(writer_b))
    if not published_a or published_b:
        raise RuntimeError("El control de conflicto simulado no protegió el remoto")

    # Recuperación: la copia obsoleta se aparta, nunca se fusiona a ciegas;
    # la instancia B vuelve a partir de la copia remota vigente.
    conflict_copy = writer_b.with_name(writer_b.name + ".sync-conflict-copy")
    writer_b.replace(conflict_copy)
    # El WAL/SHM pertenecen a la copia apartada: si quedaran junto al nombre
    # original, SQLite los aplicaría sobre la base restaurada.
    for suffix in ("-wal", "-shm"):
        sidecar = writer_b.with_name(writer_b.name + suffix)
        if sidecar.exists():
            sidecar.replace(
                conflict_copy.with_name(conflict_copy.name + suffix)
            )
    writer_b.write_bytes(remote.data)
    with sqlite3.connect(writer_b) as conn:
        username = conn.execute(
            "SELECT username FROM users WHERE telegram_id=?",
            (SYNTHETIC_USER_ID,),
        ).fetchone()[0]
    _assert_progress(writer_b, schema_version="6")
    return {
        "newer_writer_published": published_a,
        "stale_writer_blocked": not published_b,
        "conflict_copy_preserved": conflict_copy.exists(),
        "recovery_restores_newer_remote": username == "writer_a",
    }


def _rehearse_corrupt_recovery(root: Path) -> dict[str, bool]:
    """Un archivo local corrupto se aparta y se restaura la copia válida."""
    valid = root / "valid-backup.sqlite3"
    create_synthetic_database(valid, 6)
    backup_bytes = snapshot_sqlite(valid)

    local = root / "corrupt-local.sqlite3"
    local.write_bytes(b"esto no es una base SQLite")
    rejected = not is_valid_sqlite_database(local)
    preserved = local.with_name(local.name + ".invalid")
    local.replace(preserved)

    temporary = local.with_name(local.name + ".restore.tmp")
    temporary.write_bytes(backup_bytes)
    if not is_valid_sqlite_database(temporary):
        raise RuntimeError("La copia válida no superó la validación previa")
    temporary.replace(local)
    GameDatabase(local).initialize()
    _assert_progress(local, schema_version="11")
    return {
        "corrupt_local_rejected": rejected,
        "corrupt_local_preserved": preserved.exists(),
        "valid_backup_restored": True,
    }


def run_rehearsal(root: Path) -> dict[str, object]:
    """Ejecuta el ensayo completo dentro de ``root`` y devuelve el informe."""
    root.mkdir(parents=True, exist_ok=True)
    versions: dict[str, dict[str, bool]] = {}
    for version in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        source = root / f"synthetic-v{version}.sqlite3"
        create_synthetic_database(source, version)
        valid_before = is_valid_sqlite_database(source)
        _assert_progress(source, schema_version=str(version))

        restored = root / f"restored-v{version}.sqlite3"
        restored.write_bytes(snapshot_sqlite(source))
        valid_restored = is_valid_sqlite_database(restored)

        GameDatabase(restored).initialize()
        _assert_progress(restored, schema_version="11")
        # Segunda inicialización: la migración debe ser idempotente.
        GameDatabase(restored).initialize()
        _assert_progress(restored, schema_version="11")
        versions[f"v{version}"] = {
            "valid_before_migration": valid_before,
            "snapshot_restore_valid": valid_restored,
            "migrated_to_current_preserving_progress": True,
            "migration_idempotent": True,
        }
        if not (valid_before and valid_restored):
            raise RuntimeError(f"La base sintética v{version} no validó")

    return {
        "result": "passed",
        "synthetic_only": True,
        "network_used": False,
        "versions": versions,
        "conflict_and_recovery": _rehearse_conflict_and_recovery(root),
        "corrupt_recovery": _rehearse_corrupt_recovery(root),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ensayo local de staging de GAME ANK con datos sintéticos."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Directorio donde crear las bases sintéticas (por defecto, temporal).",
    )
    args = parser.parse_args()
    if args.output_dir is None:
        with tempfile.TemporaryDirectory(prefix="game-ank-local-staging-") as tmp:
            report = run_rehearsal(Path(tmp))
    else:
        report = run_rehearsal(args.output_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["result"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
