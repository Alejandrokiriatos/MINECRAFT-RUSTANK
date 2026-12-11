from database import GameDatabase
from quest_data import QUESTS

def make_character(db, user_id=101):
    db.upsert_user(user_id, "tester", "Tester")
    return db.create_character(user_id, f"QuestHero{user_id}", "pacto", "auralis", "bastion")

def test_quest_rewards_are_persistent_and_paid_once(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    character_id = make_character(db)
    assert db.start_quest(character_id, "caravana_01") is True
    assert db.start_quest(character_id, "caravana_01") is False
    assert db.set_quest_stage(character_id, "caravana_01", 1) is True
    assert db.set_quest_stage(character_id, "caravana_01", 2) is True
    assert db.complete_quest(character_id, "caravana_01", 45, 12) is True
    assert db.complete_quest(character_id, "caravana_01", 45, 12) is False
    character = db.get_character(character_id, 101)
    progress = db.get_quest(character_id, "caravana_01")
    assert character["xp"] == 45 and character["gold"] == 12
    assert progress["status"] == "completed" and progress["progress"] == 0

def test_hunt_progress_advances_with_victory_and_is_idempotent(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    character_id = make_character(db, 111)
    assert db.start_quest(character_id, "wolf_pelts_02")
    assert db.start_battle(character_id, "road_wolf", 1)
    assert db.resolve_battle_round(character_id, 1, 90, 0, "won", 22, 4, None,
                                   [("wolf_pelts_02", 2)])
    assert not db.resolve_battle_round(character_id, 1, 90, 0, "won", 22, 4, None,
                                       [("wolf_pelts_02", 2)])
    progress = db.get_quest(character_id, "wolf_pelts_02")
    assert progress["progress"] == 1
    assert db.start_battle(character_id, "road_wolf", 1)
    assert db.resolve_battle_round(character_id, 1, 80, 0, "won", 22, 4, None,
                                   [("wolf_pelts_02", 2)])
    assert db.get_quest(character_id, "wolf_pelts_02")["progress"] == 2

def test_quest_report_awards_item_once(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    character_id = make_character(db, 112)
    assert db.start_quest(character_id, "wolf_pelts_02")
    assert db.complete_quest(character_id, "wolf_pelts_02", 70, 15, ["wolf_pelt_boots"])
    assert not db.complete_quest(character_id, "wolf_pelts_02", 70, 15, ["wolf_pelt_boots"])
    assert db.get_items(character_id) == [{"item_id": "wolf_pelt_boots", "quantity": 1}]

def test_level_1_through_20_each_has_mission_and_prerequisites_are_defined():
    from combat_data import ENEMIES
    for level in range(1, 21):
        assert any(quest["level"] == level for quest in QUESTS.values())
    for quest in QUESTS.values():
        assert quest["type"] in ("investigate", "hunt")
        assert isinstance(quest.get("prerequisites", []), list)
        if quest["type"] == "hunt":
            assert quest["count"] >= 1
            assert quest["enemy_id"] in ENEMIES
            assert quest["count"] >= 1

def test_level_cap_is_never_exceeded(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    character_id = make_character(db, 202)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=60, xp=0 WHERE id=?", (character_id,))
    db.start_quest(character_id, "caravana_01")
    db.complete_quest(character_id, "caravana_01", 999999, 5)
    assert db.get_character(character_id, 202)["level"] == 60

def test_late_campaign_unlocks_elite_and_boss_hunts():
    from combat_data import ENEMIES
    chain = ["chamber_sentinel_08", "shard_burrower_09", "broken_herald_10",
             "amber_wyvern_11", "storm_howler_12", "first_threshold_13"]
    expected_ranks = ["boss", "normal", "elite", "elite", "elite", "boss"]
    for quest_id, expected_rank in zip(chain, expected_ranks):
        quest = QUESTS[quest_id]
        assert ENEMIES[quest["enemy_id"]]["rank"] == expected_rank
        assert quest["prerequisites"]
        assert quest["type"] == "hunt"

def test_late_quest_rewards_are_present_in_item_catalog():
    from item_data import get_item
    for quest in QUESTS.values():
        for item_id in quest.get("items", []):
            assert get_item(item_id), item_id


def test_nhalor_campaign_is_chained_to_the_first_threshold_and_each_level():
    from combat_data import ENEMIES
    chain = [
        "nhalor_entry_14", "rift_leapers_15", "dust_watchers_16",
        "echo_raiders_17", "obsidian_spiders_18", "mist_sentinel_19",
        "faceless_guard_20", "crystal_wolves_21", "bell_warden_22",
        "glass_serpent_23", "cuenca_chronicler_24",
    ]
    for quest_id in chain:
        assert QUESTS[quest_id]["level"] in range(11, 21)
        assert QUESTS[quest_id]["prerequisites"]
    assert QUESTS[chain[0]]["prerequisites"] == ["first_threshold_13"]
    for quest_id in chain[1:]:
        assert len(QUESTS[quest_id]["prerequisites"]) == 1
    for quest_id in chain[1:]:
        quest = QUESTS[quest_id]
        assert quest["enemy_id"] in ENEMIES
        assert ENEMIES[quest["enemy_id"]].get("zone") == "cuenca_nhalor"
        assert quest["type"] == "hunt"

def test_all_nhalor_quest_rewards_exist_in_equipment_catalog():
    from item_data import get_item
    for quest_id, quest in QUESTS.items():
        if quest.get("level", 0) >= 11:
            for item_id in quest.get("items", []):
                assert get_item(item_id), (quest_id, item_id)
