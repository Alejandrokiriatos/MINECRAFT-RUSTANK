"""Ensayo local de staging: migración, respaldo, conflicto y recuperación."""
import pytest

from database import GameDatabase
from github_store import is_valid_sqlite_database, snapshot_sqlite
from local_staging_rehearsal import (
    create_synthetic_database,
    progress_summary,
    run_rehearsal,
)


@pytest.mark.parametrize("version", [1, 2, 3, 4, 5, 6])
def test_synthetic_versions_validate_and_migrate_preserving_progress(tmp_path, version):
    source = tmp_path / f"synthetic-v{version}.sqlite3"
    create_synthetic_database(source, version)
    assert is_valid_sqlite_database(source)
    before = progress_summary(source)
    assert before["schema_version"] == str(version)

    restored = tmp_path / f"restored-v{version}.sqlite3"
    restored.write_bytes(snapshot_sqlite(source))
    assert is_valid_sqlite_database(restored)

    GameDatabase(restored).initialize()
    GameDatabase(restored).initialize()  # idempotente
    after = progress_summary(restored)
    assert after["schema_version"] == "11"
    for key in ("name", "level", "xp", "gold", "inventory_units", "bank_units", "quest_status"):
        assert after[key] == before[key]
    assert after["integrity"] == "ok"
    assert after["foreign_key_violations"] == 0


def test_full_local_rehearsal_covers_conflict_and_corrupt_recovery(tmp_path):
    report = run_rehearsal(tmp_path)
    assert report["result"] == "passed"
    assert report["synthetic_only"] is True
    assert report["network_used"] is False
    assert set(report["versions"]) == {"v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9"}
    assert all(
        all(checks.values()) for checks in report["versions"].values()
    )
    assert report["conflict_and_recovery"] == {
        "newer_writer_published": True,
        "stale_writer_blocked": True,
        "conflict_copy_preserved": True,
        "recovery_restores_newer_remote": True,
    }
    assert report["corrupt_recovery"] == {
        "corrupt_local_rejected": True,
        "corrupt_local_preserved": True,
        "valid_backup_restored": True,
    }
