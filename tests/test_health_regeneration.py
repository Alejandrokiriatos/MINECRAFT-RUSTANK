import time
from concurrent.futures import ThreadPoolExecutor
import sqlite3

from combat_data import ENEMIES
from database import (
    GameDatabase,
    HEALTH_REGEN_INTERVAL_SECONDS,
    health_regeneration_amount,
)


def make_character(tmp_path, telegram_id=7300):
    db = GameDatabase(tmp_path / "health-regeneration.sqlite3")
    db.initialize()
    db.upsert_user(telegram_id, "regen_test", "Regen Test")
    character_id = db.create_character(
        telegram_id, f"RegenHero{telegram_id}", "pacto", "auralis", "bastion"
    )
    return db, character_id


def set_health(db, character_id, *, hp, max_hp=100, last_regen=1000):
    with db.connection() as conn:
        conn.execute(
            """UPDATE character_stats
               SET hp=?,max_hp=?,health_regen_at=?
               WHERE character_id=?""",
            (hp, max_hp, last_regen, character_id),
        )


def read_stats(db, character_id):
    with db.connection() as conn:
        row = conn.execute(
            "SELECT hp,max_hp,health_regen_at FROM character_stats WHERE character_id=?",
            (character_id,),
        ).fetchone()
        return dict(row) if row else None


def test_health_regeneration_amount_rounds_up_five_percent():
    assert health_regeneration_amount(100) == 5
    assert health_regeneration_amount(101) == 6
    assert health_regeneration_amount(1) == 1


def test_health_regeneration_applies_elapsed_minutes_and_preserves_remainder(tmp_path):
    db, character_id = make_character(tmp_path)
    set_health(db, character_id, hp=40, last_regen=1000)

    assert db.regenerate_health(character_id, now=1120) == 10
    stats = read_stats(db, character_id)
    assert stats["hp"] == 50
    assert stats["health_regen_at"] == 1120

    assert db.regenerate_health(character_id, now=1179) == 0
    assert db.regenerate_health(character_id, now=1180) == 5
    stats = read_stats(db, character_id)
    assert stats["hp"] == 55
    assert stats["health_regen_at"] == 1180


def test_health_regeneration_is_capped_at_maximum(tmp_path):
    db, character_id = make_character(tmp_path)
    set_health(db, character_id, hp=95, last_regen=1000)

    assert db.regenerate_health(character_id, now=1300) == 5
    stats = read_stats(db, character_id)
    assert stats["hp"] == stats["max_hp"] == 100
    assert stats["health_regen_at"] == 1300


def test_health_regeneration_can_restore_from_zero(tmp_path):
    db, character_id = make_character(tmp_path)
    set_health(db, character_id, hp=0, last_regen=1000)

    assert db.regenerate_health(character_id, now=1060) == 5
    assert read_stats(db, character_id)["hp"] == 5


def test_health_regeneration_is_paused_in_battle_and_restarts_after_flee(tmp_path):
    db, character_id = make_character(tmp_path)
    enemy = ENEMIES["road_wolf"]
    assert db.start_battle(character_id, "road_wolf", enemy["hp"])

    now = time.time()
    with db.connection() as conn:
        conn.execute(
            """UPDATE character_stats SET hp=40,health_regen_at=?
               WHERE character_id=?""",
            (now - 3600, character_id),
        )
        conn.execute(
            "UPDATE active_battles SET player_hp=40 WHERE character_id=?",
            (character_id,),
        )

    assert db.regenerate_health(character_id, now=now) == 0
    assert read_stats(db, character_id)["hp"] == 40

    assert db.flee_battle(character_id, expected_round=1)
    after_flee = read_stats(db, character_id)["health_regen_at"]
    assert db.regenerate_health(
        character_id, now=after_flee + HEALTH_REGEN_INTERVAL_SECONDS
    ) == 5
    assert read_stats(db, character_id)["hp"] == 45


def test_zero_health_must_regenerate_before_a_battle_can_start(tmp_path, monkeypatch):
    db, character_id = make_character(tmp_path)
    set_health(db, character_id, hp=0, last_regen=5000)
    enemy = ENEMIES["road_wolf"]

    monkeypatch.setattr("database.time.time", lambda: 5000)
    assert not db.start_battle(character_id, "road_wolf", enemy["hp"])
    assert db.get_battle(character_id) is None
    assert read_stats(db, character_id)["hp"] == 0

    monkeypatch.setattr(
        "database.time.time",
        lambda: 5000 + HEALTH_REGEN_INTERVAL_SECONDS,
    )
    assert db.start_battle(character_id, "road_wolf", enemy["hp"])
    battle = db.get_battle(character_id)
    assert battle["player_hp"] == health_regeneration_amount(100)
    assert read_stats(db, character_id)["hp"] == health_regeneration_amount(100)


def test_simultaneous_health_regeneration_cannot_pay_same_interval_twice(tmp_path):
    db, character_id = make_character(tmp_path)
    set_health(db, character_id, hp=40, last_regen=1000)

    with ThreadPoolExecutor(max_workers=8) as pool:
        restored = list(
            pool.map(
                lambda _: db.regenerate_health(character_id, now=1060),
                range(8),
            )
        )

    assert sum(restored) == 5
    assert read_stats(db, character_id)["hp"] == 45


def test_existing_schema_v1_migrates_health_regeneration_without_losing_progress(tmp_path):
    from github_store import is_valid_sqlite_database

    db, character_id = make_character(tmp_path)
    assert db.add_item(character_id, "aster_blade", 2)
    with db.connection() as conn:
        conn.execute(
            "UPDATE character_stats SET hp=66 WHERE character_id=?",
            (character_id,),
        )
        conn.execute("ALTER TABLE character_stats DROP COLUMN health_regen_at")
        conn.execute(
            "UPDATE schema_meta SET value='1' WHERE key='schema_version'"
        )

    assert is_valid_sqlite_database(db.path)
    db.initialize()

    stats = read_stats(db, character_id)
    assert stats["hp"] == 66
    assert stats["health_regen_at"] > 0
    assert db.get_items(character_id)[0] == {
        "item_id": "aster_blade",
        "quantity": 2,
    }
    with db.connection() as conn:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()["value"]
    assert version == "10"
    assert is_valid_sqlite_database(db.path)
