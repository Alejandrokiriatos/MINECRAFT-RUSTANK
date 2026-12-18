from concurrent.futures import ThreadPoolExecutor

from database import GameDatabase
from combat_data import ENEMIES, available_enemies
from daily_quest_data import build_daily_contract
from item_data import get_item


def make_character(db, user_id=900, level=1):
    db.upsert_user(user_id, "daily", "Daily")
    cid = db.create_character(user_id, f"DailyHero{user_id}", "pacto", "auralis", "bastion")
    if level != 1:
        with db.connection() as conn:
            conn.execute("UPDATE characters SET level=? WHERE id=?", (level, cid))
    return cid


def test_daily_contract_is_stable_per_character_and_utc_day():
    first = build_daily_contract(5, "2026-12-11", 555)
    repeated = build_daily_contract(5, "2026-12-11", 555)
    next_day = build_daily_contract(5, "2026-12-12", 555)
    assert first == repeated
    assert first["enemy_id"] in dict(
        (enemy_id, enemy) for enemy_id, enemy in available_enemies(5)
        if enemy.get("rank") != "boss"
    )
    assert first["enemy_id"] != next_day["enemy_id"]
    assert first["target_count"] in (1, 2)
    if first["item_reward"]:
        assert get_item(first["item_reward"])


def test_daily_contract_assignment_survives_reopen_and_cannot_be_replaced(tmp_path):
    path = tmp_path / "daily.sqlite3"
    db = GameDatabase(path)
    db.initialize()
    cid = make_character(db, 901, 5)
    first = build_daily_contract(5, "2026-12-11", cid)
    saved = db.assign_daily_quest(
        cid, "2026-12-11", first["quest_id"], first["enemy_id"],
        first["target_count"], first["xp_reward"], first["gold_reward"], first["item_reward"],
    )
    assert saved["enemy_id"] == first["enemy_id"]
    other = build_daily_contract(5, "2026-12-12", cid)
    reopened = GameDatabase(path)
    same_day = reopened.assign_daily_quest(
        cid, "2026-12-11", other["quest_id"], other["enemy_id"],
        other["target_count"], other["xp_reward"], other["gold_reward"], other["item_reward"],
    )
    assert same_day["enemy_id"] == first["enemy_id"]
    next_day = reopened.assign_daily_quest(
        cid, "2026-12-12", other["quest_id"], other["enemy_id"],
        other["target_count"], other["xp_reward"], other["gold_reward"], other["item_reward"],
    )
    assert next_day["day_key"] == "2026-12-12"


def test_only_matching_victory_advances_daily_objective_and_claim_pays_once(tmp_path):
    db = GameDatabase(tmp_path / "daily.sqlite3")
    db.initialize()
    cid = make_character(db, 902)
    db.assign_daily_quest(cid, "2026-12-11", "daily_road_wolf", "road_wolf",
                          1, 50, 10, "wolf_pelt_boots")

    assert db.start_battle(cid, "caravan_thief", 1)
    assert db.resolve_battle_round(cid, 1, 90, 0, "won", 30, 7, None, [], "2026-12-11")
    assert db.get_daily_quest(cid, "2026-12-11")["progress"] == 0

    assert db.start_battle(cid, "road_wolf", 1)
    assert db.resolve_battle_round(cid, 1, 80, 0, "won", 22, 4, None, [], "2026-12-11")
    daily = db.get_daily_quest(cid, "2026-12-11")
    assert daily["progress"] == daily["target_count"] == 1
    claimed = db.claim_daily_quest(cid, "2026-12-11")
    assert claimed["xp_reward"] == 50 and claimed["gold_reward"] == 10
    assert db.claim_daily_quest(cid, "2026-12-11") is None
    hero = db.get_character(cid, 902)
    assert hero["level"] == 2 and hero["xp"] == 2 and hero["gold"] == 21
    stats = db.get_character_stats(cid)
    assert stats["growth_level"] == 2
    assert (stats["max_hp"], stats["attack"], stats["defense"]) == (118, 12, 4)
    assert {"item_id": "wolf_pelt_boots", "quantity": 1} in db.get_items(cid)
    assert db.get_daily_quest(cid, "2026-12-11")["status"] == "completed"


def test_daily_contract_rewards_match_the_selected_enemy_for_all_levels():
    day_key = "2026-12-12"
    for level in range(1, 61):
        contract = build_daily_contract(level, day_key, level * 101)
        assert contract is not None
        enemy = ENEMIES[contract["enemy_id"]]
        expected_count = 2 if enemy["rank"] == "normal" else 1

        # El premio diario añade la mitad de la XP de los objetivos y el oro
        # equivalente a las bajas; las bajas también pagan el combate normal.
        assert contract["target_count"] == expected_count
        assert contract["xp_reward"] == max(
            15, int(enemy["xp"] * expected_count * 0.5)
        )
        assert contract["gold_reward"] == max(
            5, int(enemy["gold"] * expected_count)
        )


def test_daily_contract_pool_covers_each_current_campaign_level():
    for level in range(1, 41):
        contract = build_daily_contract(level, "2026-12-11", 1)
        assert contract is not None
        assert contract["enemy_id"] in ENEMIES
        assert ENEMIES[contract["enemy_id"]]["rank"] != "boss"



def test_daily_contracts_follow_the_region_for_levels_11_through_20():
    from combat_data import available_enemies
    for level in range(11, 21):
        contract = build_daily_contract(level, "2026-12-11", level * 19)
        assert contract is not None
        enemy = ENEMIES[contract["enemy_id"]]
        assert enemy.get("zone") == "cuenca_nhalor"
        assert enemy["rank"] != "boss"
        assert contract["target_count"] in (1, 2)


def test_daily_contracts_cover_salinas_orveth_levels_21_to_30():
    for level in range(21, 31):
        contract = build_daily_contract(level, "2026-12-11", level * 31)
        assert contract is not None
        enemy = ENEMIES[contract["enemy_id"]]
        assert enemy.get("zone") == "salinas_orveth"
        assert enemy["rank"] != "boss"
        assert contract["target_count"] in (1, 2)



def test_daily_contracts_cover_bosque_vaelora_levels_31_to_40():
    for level in range(31, 41):
        contract = build_daily_contract(level, "2026-12-11", level * 41)
        assert contract is not None
        enemy = ENEMIES[contract["enemy_id"]]
        assert enemy.get("zone") == "bosque_vaelora"
        assert enemy["rank"] != "boss"
        assert contract["target_count"] in (1, 2)



def test_daily_contracts_cover_cumbres_and_trono_levels_41_to_60():
    for level in range(41, 61):
        contract = build_daily_contract(level, "2026-12-18", level * 53)
        assert contract is not None
        enemy = ENEMIES[contract["enemy_id"]]
        expected_zone = "cumbres_ceniza" if level <= 50 else "trono_eclipse"
        assert enemy.get("zone") == expected_zone
        assert enemy["rank"] != "boss"
        assert contract["target_count"] in (1, 2)


def test_concurrent_daily_claims_pay_and_grant_item_once(tmp_path):
    db = GameDatabase(tmp_path / "daily-concurrency.sqlite3")
    db.initialize()
    cid = make_character(db, 9903)
    db.assign_daily_quest(
        cid, "2026-12-11", "daily_road_wolf", "road_wolf",
        1, 50, 10, "wolf_pelt_boots"
    )
    assert db.start_battle(cid, "road_wolf", 1)
    assert db.resolve_battle_round(
        cid, 1, 80, 0, "won", 22, 4, None, [], "2026-12-11"
    )

    def claim():
        return db.claim_daily_quest(cid, "2026-12-11")

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: claim(), range(8)))

    successful = [result for result in results if result is not None]
    assert len(successful) == 1
    hero = db.get_character(cid, 9903)
    assert hero["xp"] == 72
    assert hero["gold"] == 14
    assert {"item_id": "wolf_pelt_boots", "quantity": 1} in db.get_items(cid)
    assert db.get_daily_quest(cid, "2026-12-11")["status"] == "completed"



def test_daily_assignment_and_claim_reject_invalid_rewards(tmp_path):
    db = GameDatabase(tmp_path / "invalid-daily-reward.sqlite3")
    db.initialize()
    cid = make_character(db, 9922)
    starter_inventory = db.get_items(cid)

    assert db.assign_daily_quest(
        cid, "2026-12-11", "daily_invalid", "road_wolf",
        1, 50, 10, "missing_item_id"
    ) is None

    assigned = db.assign_daily_quest(
        cid, "2026-12-11", "daily_valid", "road_wolf",
        1, 50, 10, "wolf_pelt_boots"
    )
    assert assigned
    with db.connection() as conn:
        conn.execute(
            """UPDATE daily_quest_progress
               SET progress=target_count,item_reward='missing_item_id'
               WHERE character_id=? AND day_key=?""",
            (cid, "2026-12-11"),
        )

    assert db.claim_daily_quest(cid, "2026-12-11") is None
    row = db.get_daily_quest(cid, "2026-12-11")
    hero = db.get_character(cid, 9922)
    assert row["status"] == "active"
    assert hero["xp"] == 0 and hero["gold"] == 0
    assert db.get_items(cid) == starter_inventory


def test_daily_claim_does_not_pay_negative_reward_values(tmp_path):
    db = GameDatabase(tmp_path / "negative-daily-reward.sqlite3")
    db.initialize()
    cid = make_character(db, 9923)
    assert db.assign_daily_quest(
        cid, "2026-12-11", "daily_negative", "road_wolf",
        1, 50, 10, None
    )
    with db.connection() as conn:
        # Solo en esta prueba: fuerza un registro corrupto pese al CHECK de producción.
        conn.execute("PRAGMA ignore_check_constraints=ON")
        conn.execute(
            """UPDATE daily_quest_progress SET progress=target_count,gold_reward=-10
               WHERE character_id=? AND day_key=?""",
            (cid, "2026-12-11"),
        )

    assert db.claim_daily_quest(cid, "2026-12-11") is None
    row = db.get_daily_quest(cid, "2026-12-11")
    hero = db.get_character(cid, 9923)
    assert row["status"] == "active"
    assert hero["xp"] == 0 and hero["gold"] == 0
