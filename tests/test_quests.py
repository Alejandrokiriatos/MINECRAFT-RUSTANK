from concurrent.futures import ThreadPoolExecutor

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
    assert {"item_id": "wolf_pelt_boots", "quantity": 1} in db.get_items(character_id)

def test_every_current_level_has_a_mission_and_prerequisites_are_defined():
    from combat_data import ENEMIES
    for level in range(1, 41):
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
        conn.execute("UPDATE characters SET level=40, xp=0 WHERE id=?", (character_id,))
    db.start_quest(character_id, "caravana_01")
    db.complete_quest(character_id, "caravana_01", 999999, 5)
    assert db.get_character(character_id, 202)["level"] == 40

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


def test_orveth_campaign_connects_to_nhalor_and_covers_every_level():
    from combat_data import ENEMIES
    chain = [
        "orveth_arrival_25", "saltcrawlers_26", "mirror_jackals_27",
        "brine_acolytes_28", "glass_scorpions_29", "drowned_echoes_30",
        "mirror_knight_31", "tide_watcher_32", "tide_cantor_33",
        "veiled_waykeeper_34", "inverse_archivist_35",
    ]
    assert QUESTS[chain[0]]["prerequisites"] == ["cuenca_chronicler_24"]
    for index, quest_id in enumerate(chain):
        quest = QUESTS[quest_id]
        assert 21 <= quest["level"] <= 30
        if index > 0:
            assert quest["prerequisites"] == [chain[index - 1]]
        if quest["type"] == "hunt":
            enemy = ENEMIES[quest["enemy_id"]]
            assert enemy.get("zone") == "salinas_orveth"
    assert [QUESTS[q]["level"] for q in chain] == [21,22,23,24,25,26,27,28,29,30,30]

def test_orveth_rewards_are_all_in_catalog():
    from item_data import get_item
    for quest_id, quest in QUESTS.items():
        if quest.get("level", 0) >= 21:
            for item_id in quest.get("items", []):
                assert get_item(item_id), (quest_id, item_id)

def test_level_up_from_quest_grows_character_stats(tmp_path):
    db = GameDatabase(tmp_path / "quest-growth.sqlite3")
    db.initialize()
    db.upsert_user(810, "quest", "Quest")
    cid = db.create_character(810, "GrowthQuestHero", "pacto", "auralis", "bastion")
    assert db.start_quest(cid, "caravana_01")
    assert db.complete_quest(cid, "caravana_01", 100, 0)
    stats = db.get_character_stats(cid)
    assert db.get_character(cid, 810)["level"] == 2
    assert stats["max_hp"] == 118 and stats["attack"] == 12 and stats["defense"] == 4


def test_vaelora_campaign_connects_to_orveth_and_covers_levels_31_to_40():
    from combat_data import ENEMIES
    chain = [
        "vaelora_entry_36", "briarlings_37", "runehart_stags_38",
        "bark_wraiths_39", "morrow_leaf_eaters_40", "fractured_grovekeeper_41",
        "root_maws_42", "moss_colossus_43", "sap_centipede_44",
        "ancient_rootkeeper_45", "heart_of_names_46",
    ]
    assert QUESTS[chain[0]]["prerequisites"] == ["inverse_archivist_35"]
    expected_levels = [31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 40]
    assert [QUESTS[quest_id]["level"] for quest_id in chain] == expected_levels
    for index, quest_id in enumerate(chain):
        quest = QUESTS[quest_id]
        if index > 0:
            assert quest["prerequisites"] == [chain[index - 1]]
        if quest["type"] == "hunt":
            enemy = ENEMIES[quest["enemy_id"]]
            assert enemy.get("zone") == "bosque_vaelora"
            assert quest["count"] >= 1


def test_vaelora_quest_rewards_are_all_in_equipment_catalog():
    from item_data import get_item
    for quest_id, quest in QUESTS.items():
        if quest.get("level", 0) >= 31:
            for item_id in quest.get("items", []):
                assert get_item(item_id), (quest_id, item_id)



def test_campaign_has_46_quests_with_valid_acyclic_prerequisites():
    assert len(QUESTS) == 46
    assert {quest["level"] for quest in QUESTS.values()} >= set(range(1, 41))

    for quest_id, quest in QUESTS.items():
        for prerequisite in quest.get("prerequisites", []):
            assert prerequisite in QUESTS, (quest_id, prerequisite)

    visiting = set()
    visited = set()

    def visit(quest_id):
        if quest_id in visiting:
            raise AssertionError(f"Cycle detected in quest prerequisites at {quest_id}")
        if quest_id in visited:
            return
        visiting.add(quest_id)
        for prerequisite in QUESTS[quest_id].get("prerequisites", []):
            visit(prerequisite)
        visiting.remove(quest_id)
        visited.add(quest_id)

    for quest_id in QUESTS:
        visit(quest_id)



def test_concurrent_quest_completion_pays_experience_and_items_once(tmp_path):
    db = GameDatabase(tmp_path / "quest-concurrency.sqlite3")
    db.initialize()
    cid = make_character(db, 9902)
    assert db.start_quest(cid, "wolf_pelts_02")

    def complete():
        return db.complete_quest(
            cid, "wolf_pelts_02", 70, 15, ["wolf_pelt_boots"]
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: complete(), range(8)))

    assert sum(results) == 1
    hero = db.get_character(cid, 9902)
    assert hero["xp"] == 70
    assert hero["gold"] == 15
    assert {"item_id": "wolf_pelt_boots", "quantity": 1} in db.get_items(cid)
    assert db.get_quest(cid, "wolf_pelts_02")["status"] == "completed"



def test_every_campaign_hunt_target_and_item_reward_exists():
    from combat_data import ENEMIES
    from item_data import get_item

    for quest_id, quest in QUESTS.items():
        assert quest["level"] >= 1, quest_id
        assert quest["xp"] >= 0 and quest["gold"] >= 0, quest_id
        for item_id in quest.get("items", []):
            assert get_item(item_id), (quest_id, item_id)

        if quest["type"] == "hunt":
            assert quest.get("enemy_id") in ENEMIES, quest_id
            assert int(quest.get("count", 0)) > 0, quest_id
            enemy = ENEMIES[quest["enemy_id"]]
            expected_zone = (
                "aster" if quest["level"] <= 10 else
                "cuenca_nhalor" if quest["level"] <= 20 else
                "salinas_orveth" if quest["level"] <= 30 else
                "bosque_vaelora"
            )
            assert enemy.get("zone", "aster") == expected_zone, quest_id
        else:
            assert quest["type"] == "investigate", quest_id
            assert quest.get("choices"), quest_id



def test_quest_reward_rejects_unknown_items_and_negative_gold(tmp_path):
    db = GameDatabase(tmp_path / "invalid-quest-reward.sqlite3")
    db.initialize()
    cid = make_character(db, 9921)
    assert db.start_quest(cid, "caravana_01")
    starter_inventory = db.get_items(cid)

    assert not db.complete_quest(
        cid, "caravana_01", 50, 10, ["missing_item_id"]
    )
    assert not db.complete_quest(cid, "caravana_01", 50, -10, [])
    progress = db.get_quest(cid, "caravana_01")
    hero = db.get_character(cid, 9921)
    assert progress["status"] == "active"
    assert hero["xp"] == 0 and hero["gold"] == 0
    assert db.get_items(cid) == starter_inventory


def test_investigation_stage_only_advances_one_step_once(tmp_path):
    db = GameDatabase(tmp_path / "investigation-stage.sqlite3")
    db.initialize()
    cid = make_character(db, 12001)
    assert db.start_quest(cid, "caravana_01")

    assert db.set_quest_stage(cid, "caravana_01", 1, expected_stage=0)
    # Un botón antiguo de investigar no puede volver a escribir el mismo paso.
    assert not db.set_quest_stage(cid, "caravana_01", 1, expected_stage=0)
    # Tampoco se puede saltar directamente a la decisión ni retroceder.
    assert not db.set_quest_stage(cid, "caravana_01", 2, expected_stage=0)
    assert not db.set_quest_stage(cid, "caravana_01", 0, expected_stage=1)
    assert db.get_quest(cid, "caravana_01")["stage"] == 1

    assert db.set_quest_stage(cid, "caravana_01", 2, expected_stage=1)
    assert not db.set_quest_stage(cid, "caravana_01", 2, expected_stage=1)
    assert db.get_quest(cid, "caravana_01")["stage"] == 2


def test_investigation_stage_rejects_invalid_or_skipped_transitions(tmp_path):
    db = GameDatabase(tmp_path / "invalid-investigation-stage.sqlite3")
    db.initialize()
    cid = make_character(db, 12002)
    assert db.start_quest(cid, "caravana_01")

    assert not db.set_quest_stage(cid, "caravana_01", 3)
    assert not db.set_quest_stage(cid, "caravana_01", 2)
    assert db.get_quest(cid, "caravana_01")["stage"] == 0


def test_paid_contract_spends_gold_once_and_keeps_non_gold_rewards(tmp_path):
    db = GameDatabase(tmp_path / "paid-contract.sqlite3")
    db.initialize()
    character_id = make_character(db, 901)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET gold=100 WHERE id=?", (character_id,))
    assert db.start_quest(character_id, "commission_aster_01", 60) is True
    assert db.get_character(character_id, 901)["gold"] == 40
    assert db.start_quest(character_id, "commission_aster_01", 60) is False
    assert db.get_character(character_id, 901)["gold"] == 40
    with db.connection() as conn:
        ledger = conn.execute(
            "SELECT amount,category,reference_id FROM gold_transactions WHERE character_id=?",
            (character_id,),
        ).fetchall()
    assert [tuple(row) for row in ledger] == [(-60, "paid_quest", "commission_aster_01")]


def test_paid_contract_rejects_insufficient_gold_without_starting_or_charging(tmp_path):
    db = GameDatabase(tmp_path / "paid-contract-poor.sqlite3")
    db.initialize()
    character_id = make_character(db, 902)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET gold=20 WHERE id=?", (character_id,))
    assert db.start_quest(character_id, "commission_aster_01", 60) is False
    assert db.get_character(character_id, 902)["gold"] == 20
    assert db.get_quest(character_id, "commission_aster_01") is None


def test_paid_contracts_have_valid_prerequisites_and_non_gold_rewards():
    from combat_data import ENEMIES
    from item_data import get_item
    ids = set(QUESTS)
    paid = [quest for quest in QUESTS.values() if quest.get("cost_gold", 0) > 0]
    assert len(paid) == 4
    for quest in paid:
        assert quest["gold"] == 0
        assert quest["xp"] > 0
        assert quest["enemy_id"] in ENEMIES
        assert all(required in ids for required in quest.get("prerequisites", []))
        assert quest.get("items")
        assert all(get_item(item_id) for item_id in quest["items"])
