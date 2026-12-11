from database import GameDatabase

def test_quest_rewards_are_persistent_and_paid_once(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    db.upsert_user(101, "tester", "Tester")
    character_id = db.create_character(101, "QuestHero", "pacto", "auralis", "bastion")

    assert db.start_quest(character_id, "caravana_01") is True
    assert db.start_quest(character_id, "caravana_01") is False
    assert db.set_quest_stage(character_id, "caravana_01", 1) is True
    assert db.set_quest_stage(character_id, "caravana_01", 2) is True

    assert db.complete_quest(character_id, "caravana_01", 45, 12) is True
    assert db.complete_quest(character_id, "caravana_01", 45, 12) is False

    character = db.get_character(character_id, 101)
    progress = db.get_quest(character_id, "caravana_01")
    assert character["xp"] == 45
    assert character["gold"] == 12
    assert progress["status"] == "completed"

def test_level_cap_is_never_exceeded(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    db.upsert_user(202, "tester2", "Tester")
    character_id = db.create_character(202, "LevelHero", "legion", "varkh", "bastion")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=60, xp=0 WHERE id=?", (character_id,))
    db.start_quest(character_id, "caravana_01")
    db.complete_quest(character_id, "caravana_01", 999999, 5)
    character = db.get_character(character_id, 202)
    assert character["level"] == 60
