import pytest
from concurrent.futures import ThreadPoolExecutor
from database import GameDatabase
from combat_data import CLASS_SKILLS, ENEMIES, ZONE_NAMES, available_enemies, zone_for_level
from combat_engine import player_profile, resolve_turn, scaled_rewards, roll_drop
from item_data import ITEMS, RARITIES, get_item
from ability_data import CLASS_ABILITIES

def make_character(db, user_id=700, class_id="bastion"):
    db.upsert_user(user_id, "fighter", "Fighter")
    return db.create_character(user_id, f"Fighter{user_id}", "pacto", "auralis", class_id)

def test_battle_state_is_persistent_and_only_one_battle_can_be_active(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3"); db.initialize(); cid = make_character(db)
    assert db.start_battle(cid, "road_wolf", ENEMIES["road_wolf"]["hp"])
    assert not db.start_battle(cid, "caravan_thief", ENEMIES["caravan_thief"]["hp"])
    battle = GameDatabase(tmp_path / "game.sqlite3").get_battle(cid)
    assert battle["enemy_id"] == "road_wolf" and battle["status"] == "active" and battle["round"] == 1

def test_victory_pays_once_and_adds_loot_atomically(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3"); db.initialize(); cid = make_character(db, 701)
    assert db.start_battle(cid, "road_wolf", 1)
    assert db.resolve_battle_round(cid, 1, 80, 0, "won", 22, 4, "wolf_pelt_boots")
    assert not db.resolve_battle_round(cid, 1, 80, 0, "won", 22, 4, "wolf_pelt_boots")
    hero = db.get_character(cid, 701)
    assert hero["xp"] == 22 and hero["gold"] == 4
    assert {"item_id":"wolf_pelt_boots","quantity":1} in db.get_items(cid)
    assert db.get_battle(cid)["status"] == "won"

def test_defeat_leaves_zero_health_and_regenerates_gradually_without_rewards(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3"); db.initialize(); cid = make_character(db, 702)
    assert db.start_battle(cid, "hollow_warden", 92)
    assert db.resolve_battle_round(cid, 1, 0, 60, "defeated", 82, 23, None)
    hero, stats = db.get_character(cid, 702), db.get_character_stats(cid)
    assert hero["xp"] == 0 and hero["gold"] == 0
    assert stats["hp"] == 0 and db.get_battle(cid)["status"] == "defeated"
    regen_at = float(stats["health_regen_at"])
    assert db.regenerate_health(cid, now=regen_at + 59) == 0
    assert db.regenerate_health(cid, now=regen_at + 60) == 5
    recovered = db.get_character_stats(cid)
    assert recovered["hp"] == 5

def test_flee_keeps_remaining_health_and_closes_encounter(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3"); db.initialize(); cid = make_character(db, 703)
    assert db.start_battle(cid, "road_wolf", 34)
    assert db.resolve_battle_round(cid, 1, 65, 25, "active")
    assert db.flee_battle(cid, 2) and not db.flee_battle(cid, 2)
    assert db.get_battle(cid)["status"] == "fled"
    assert db.get_character_stats(cid)["hp"] == 65

def test_equipment_changes_combat_profile_and_each_class_has_skill(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3"); db.initialize(); cid = make_character(db, 704, "arcanista")
    with db.connection() as conn: conn.execute("UPDATE characters SET level=8 WHERE id=?", (cid,))
    base = player_profile(db, db.get_character(cid, 704))
    db.add_item(cid, "aster_blade"); assert db.equip_item(cid, "aster_blade", "weapon", 8)
    stronger = player_profile(db, db.get_character(cid, 704))
    assert stronger["attack"] == base["attack"] + 9
    assert stronger["defense"] == base["defense"] + 1
    assert stronger["equipment_attack_bonus"] == base["equipment_attack_bonus"] + 9
    assert stronger["equipment_defense_bonus"] == base["equipment_defense_bonus"] + 1
    assert stronger["base_attack"] == base["base_attack"]
    assert stronger["base_defense"] == base["base_defense"]
    assert set(CLASS_SKILLS) == {"bastion","juramentado","rastreador","duelista","luminar","tempestario","arcanista","vinculador","guardaverde","sepulcral"}
    assert scaled_rewards(5, ENEMIES["road_wolf"]) == (11, 2)

def test_class_skill_has_cooldown_and_restores_health(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    battle = {"round":1,"player_hp":75,"enemy_hp":80}
    profile = {"attack":10,"defense":0,"max_hp":100,"skill":CLASS_SKILLS["luminar"]}
    result = resolve_turn(battle, ENEMIES["road_wolf"], profile, "skill")
    assert result["player_hp"] == 87 and result["enemy_hp"] < 80
    with pytest.raises(ValueError):
        resolve_turn({"round":2,"player_hp":87,"enemy_hp":50}, ENEMIES["road_wolf"], profile, "skill")

def test_enemy_catalog_is_levelled_and_every_loot_entry_exists():
    assert len(ENEMIES) >= 22
    assert any(enemy.get("rank") == "elite" for enemy in ENEMIES.values())
    assert any(enemy.get("rank") == "boss" for enemy in ENEMIES.values())
    for enemy_id, enemy in ENEMIES.items():
        assert 0 < sum(chance for _, chance in enemy["drops"]) <= 1
        for item_id, chance in enemy["drops"]:
            assert get_item(item_id), (enemy_id, item_id)
            assert 0 < chance <= 1

def test_boss_is_locked_until_level_five_and_unlocked_after(monkeypatch):
    assert "chamber_sentinel" not in dict(available_enemies(4))
    assert "chamber_sentinel" in dict(available_enemies(5))

def test_elite_special_attack_and_boss_enrage_are_logged(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    enemy = {"hp":100,"attack":10,"defense":0,"special_attack_every":3,"special_attack_bonus":5}
    profile = {"attack":1,"defense":0,"max_hp":100,"skill":CLASS_SKILLS["bastion"]}
    result = resolve_turn({"round":3,"player_hp":100,"enemy_hp":100},enemy,profile,"attack")
    assert "ataque especial" in result["log"].lower()
    boss = {"hp":100,"attack":10,"defense":0,"enrage_below":0.5,"enrage_bonus":7}
    result = resolve_turn({"round":2,"player_hp":100,"enemy_hp":30},boss,profile,"attack")
    assert "furia" in result["log"].lower()

def test_drop_tables_have_a_no_drop_window(monkeypatch):
    monkeypatch.setattr("combat_engine.random.random",lambda:0.99)
    assert roll_drop(ENEMIES["road_wolf"]) is None


def test_each_class_has_five_powers_with_progressive_unlocks():
    expected_unlocks = [1, 5, 10, 20, 30]
    assert set(CLASS_ABILITIES) == set(CLASS_SKILLS)
    for class_id, abilities in CLASS_ABILITIES.items():
        assert len(abilities) == 5
        assert [ability["unlock_level"] for ability in abilities] == expected_unlocks
        assert len({ability["id"] for ability in abilities}) == 5
        assert all(ability["cooldown"] >= 2 for ability in abilities)

def test_every_ability_that_restores_health_says_so_in_its_description():
    healing_abilities = [
        ability
        for abilities in CLASS_ABILITIES.values()
        for ability in abilities
        if int(ability.get("heal", 0)) > 0
    ]

    assert len(healing_abilities) == 20
    assert all("salud" in ability["description"].lower() for ability in healing_abilities)


def test_character_only_sees_abilities_unlocked_by_level(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    cid = make_character(db, 705, "bastion")
    character = db.get_character(cid, 705)
    profile = player_profile(db, character)
    assert [ability["id"] for ability in profile["abilities"]] == ["bastion_wallbreak"]
    assert profile["locked_abilities"][0]["unlock_level"] == 5
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=10 WHERE id=?", (cid,))
    profile = player_profile(db, db.get_character(cid, 705))
    assert [ability["unlock_level"] for ability in profile["abilities"]] == [1, 5, 10]
    assert profile["locked_abilities"][0]["unlock_level"] == 20

def test_selected_class_ability_deals_damage_uses_shield_and_has_cooldown(tmp_path, monkeypatch):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    cid = make_character(db, 706, "bastion")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=5 WHERE id=?", (cid,))
    profile = player_profile(db, db.get_character(cid, 706))
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    enemy = {"hp":100,"attack":13,"defense":0}
    battle = {"round":1,"player_hp":100,"enemy_hp":100}
    result = resolve_turn(battle, enemy, profile, "bastion_iron_guard")
    assert result["enemy_hp"] == 88
    assert result["player_hp"] == 94
    assert "escudo de 7" in result["log"]
    with pytest.raises(ValueError):
        resolve_turn({"round":2,"player_hp":97,"enemy_hp":88}, enemy, profile, "bastion_iron_guard")

def test_locked_ability_cannot_be_called_directly(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    cid = make_character(db, 707, "arcanista")
    profile = player_profile(db, db.get_character(cid, 707))
    with pytest.raises(ValueError):
        resolve_turn({"round":1,"player_hp":100,"enemy_hp":100},
                     ENEMIES["road_wolf"], profile, "arcanista_prism_guard")


def test_character_levels_are_separated_between_aster_and_nhalor():
    level_10 = dict(available_enemies(10))
    level_11 = dict(available_enemies(11))
    level_20 = dict(available_enemies(20))
    assert "ancient_cartographer" in level_10
    assert "rift_leaper" not in level_10
    assert "ancient_cartographer" not in level_11
    assert "rift_leaper" in level_11
    assert all(enemy.get("zone") == "cuenca_nhalor" for enemy in level_11.values())
    assert "cuenca_chronicler" in level_20
    assert all(enemy.get("zone") == "cuenca_nhalor" for enemy in level_20.values())
    assert "saltcrawler" in dict(available_enemies(21))

def test_second_region_has_three_elites_and_one_new_boss():
    from combat_data import ENEMIES
    second_region = {enemy_id: enemy for enemy_id, enemy in ENEMIES.items()
                     if enemy.get("zone") == "cuenca_nhalor"}
    assert len(second_region) == 14
    assert sum(enemy["rank"] == "elite" for enemy in second_region.values()) == 3
    assert sum(enemy["rank"] == "boss" for enemy in second_region.values()) == 1
    for enemy_id, enemy in second_region.items():
        assert 0 < sum(chance for _, chance in enemy["drops"]) <= 1
        for item_id, chance in enemy["drops"]:
            assert get_item(item_id), (enemy_id, item_id)
            assert 0 < chance <= 1


def test_three_regions_are_separated_and_orveth_opens_at_level_21():
    level_20 = dict(available_enemies(20))
    level_21 = dict(available_enemies(21))
    level_30 = dict(available_enemies(30))
    assert "cuenca_chronicler" in level_20
    assert all(enemy.get("zone") == "cuenca_nhalor" for enemy in level_20.values())
    assert "saltcrawler" in level_21
    assert "inverse_archivist" not in level_21
    assert all(enemy.get("zone") == "salinas_orveth" for enemy in level_21.values())
    assert "inverse_archivist" in level_30
    assert "briarling" in dict(available_enemies(31))

def test_orveth_has_fourteen_creatures_three_elites_one_boss_and_valid_drops():
    from combat_data import ENEMIES
    zone = {enemy_id: enemy for enemy_id, enemy in ENEMIES.items()
            if enemy.get("zone") == "salinas_orveth"}
    assert len(zone) == 14
    assert sum(enemy["rank"] == "elite" for enemy in zone.values()) == 3
    assert sum(enemy["rank"] == "boss" for enemy in zone.values()) == 1
    for enemy_id, enemy in zone.items():
        assert 0 < sum(chance for _, chance in enemy["drops"]) <= 1
        for item_id, chance in enemy["drops"]:
            assert get_item(item_id), (enemy_id, item_id)
            assert 0 < chance <= 1

def test_level_up_grows_health_attack_and_defense_from_combat(tmp_path):
    db = GameDatabase(tmp_path / "growth.sqlite3")
    db.initialize()
    cid = make_character(db, 808)
    initial = db.get_character_stats(cid)
    assert initial["max_hp"] == 100 and initial["attack"] == 10 and initial["defense"] == 3
    assert db.start_battle(cid, "road_wolf", 1)
    assert db.resolve_battle_round(cid, 1, 100, 0, "won", 100, 0)
    grown = db.get_character_stats(cid)
    hero = db.get_character(cid, 808)
    assert hero["level"] == 2
    assert grown["growth_level"] == 2
    assert grown["max_hp"] == 118 and grown["hp"] == 118
    assert grown["attack"] == 12 and grown["defense"] == 4

def test_old_character_stats_are_migrated_to_current_level(tmp_path):
    path = tmp_path / "legacy-growth.sqlite3"
    db = GameDatabase(path)
    db.initialize()
    cid = make_character(db, 809)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=5 WHERE id=?", (cid,))
        conn.execute("ALTER TABLE character_stats DROP COLUMN growth_level")
    migrated = GameDatabase(path)
    migrated.initialize()
    stats = migrated.get_character_stats(cid)
    assert stats["growth_level"] == 5
    assert stats["max_hp"] == 172
    assert stats["hp"] == 172
    assert stats["attack"] == 18 and stats["defense"] == 7


def test_playable_world_encounters_stop_at_level_forty():
    level_40 = dict(available_enemies(40))
    assert "heart_of_names" in level_40
    assert all(enemy.get("zone") == "bosque_vaelora" for enemy in level_40.values())
    for legacy_level in (41, 50, 51, 60):
        assert dict(available_enemies(legacy_level)) == level_40


def test_vaelora_has_fourteen_creatures_three_elites_one_boss_and_valid_drops():
    from combat_data import ENEMIES
    zone = {enemy_id: enemy for enemy_id, enemy in ENEMIES.items()
            if enemy.get("zone") == "bosque_vaelora"}
    assert len(zone) == 14
    assert sum(enemy["rank"] == "elite" for enemy in zone.values()) == 3
    assert sum(enemy["rank"] == "boss" for enemy in zone.values()) == 1
    for enemy_id, enemy in zone.items():
        assert 0 < sum(chance for _, chance in enemy["drops"]) <= 1
        for item_id, chance in enemy["drops"]:
            assert get_item(item_id), (enemy_id, item_id)
            assert 0 < chance <= 1



@pytest.mark.parametrize(
    ("faction_id", "race_id", "class_id", "effect_key", "effect_value"),
    [
        ("pacto", "auralis", "bastion", "healing_bonus_pct", 0.01),
        ("pacto", "brumarios", "rastreador", "evasion_chance", 0.01),
        ("pacto", "keldran", "bastion", "physical_damage_reduction_pct", 0.01),
        ("legion", "varkh", "bastion", "low_health_damage_bonus_pct", 0.01),
        ("legion", "umbrios", "duelista", "critical_chance", 0.01),
        ("legion", "kharvek", "bastion", "lifesteal_pct", 0.005),
    ],
)
def test_player_profile_loads_supported_racial_passives(
    tmp_path, faction_id, race_id, class_id, effect_key, effect_value
):
    db = GameDatabase(tmp_path / f"race-{race_id}.sqlite3")
    db.initialize()
    user_id = 900 + len(race_id)
    db.upsert_user(user_id, "racial_test", "Racial Test")
    cid = db.create_character(
        user_id, f"Race{race_id}", faction_id, race_id, class_id
    )

    profile = player_profile(db, db.get_character(cid, user_id))

    assert profile["racial_effects"][effect_key] == effect_value


def test_auralis_receives_fractional_healing_bonus(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    monkeypatch.setattr("combat_engine.random.random", lambda: 0.05)
    profile = {
        "attack": 10, "defense": 0, "max_hp": 100,
        "skill": {"name": "Luz serena", "multiplier": 1, "heal": 10,
                  "shield": 0, "pierce": 0},
        "racial_effects": {"healing_bonus_pct": 0.01},
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 50, "enemy_hp": 100},
        {"hp": 100, "attack": 0, "defense": 0},
        profile, "skill"
    )
    assert "recuperas 11 de salud" in result["log"]
    assert result["player_hp"] == 60


def test_brumarios_can_evade_the_enemy_counterattack(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    monkeypatch.setattr("combat_engine.random.random", lambda: 0.005)
    profile = {
        "attack": 10, "defense": 0, "max_hp": 100,
        "racial_effects": {"evasion_chance": 0.01},
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 100, "enemy_hp": 100},
        {"hp": 100, "attack": 10, "defense": 0},
        profile, "attack"
    )
    assert result["player_hp"] == 100
    assert "esquivas el contraataque" in result["log"]


def test_keldran_physical_resistance_is_applied_probabilistically(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    monkeypatch.setattr("combat_engine.random.random", lambda: 0.95)
    profile = {
        "attack": 10, "defense": 0, "max_hp": 100,
        "racial_effects": {"physical_damage_reduction_pct": 0.01},
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 100, "enemy_hp": 100},
        {"hp": 100, "attack": 10, "defense": 0},
        profile, "attack"
    )
    assert result["player_hp"] == 91


def test_varkh_gains_low_health_damage_bonus(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    monkeypatch.setattr("combat_engine.random.random", lambda: 0.0)
    profile = {
        "attack": 10, "defense": 0, "max_hp": 100,
        "racial_effects": {"low_health_damage_bonus_pct": 0.01},
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 20, "enemy_hp": 100},
        {"hp": 100, "attack": 0, "defense": 0},
        profile, "attack"
    )
    assert result["enemy_hp"] == 89
    assert "causas 11 de daño" in result["log"]


def test_umbrios_have_a_one_percent_critical_chance(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    monkeypatch.setattr("combat_engine.random.random", lambda: 0.005)
    profile = {
        "attack": 10, "defense": 0, "max_hp": 100,
        "racial_effects": {"critical_chance": 0.01},
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 100, "enemy_hp": 100},
        {"hp": 100, "attack": 0, "defense": 0},
        profile, "attack"
    )
    assert result["enemy_hp"] == 85
    assert "golpe crítico" in result["log"].lower()


def test_kharvek_lifesteal_uses_fractional_rounding(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    monkeypatch.setattr("combat_engine.random.random", lambda: 0.05)
    profile = {
        "attack": 20, "defense": 0, "max_hp": 100,
        "racial_effects": {"lifesteal_pct": 0.005},
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 90, "enemy_hp": 100},
        {"hp": 100, "attack": 0, "defense": 0},
        profile, "attack"
    )
    assert "recuperas 1 de salud por hambre de hierro" in result["log"].lower()



def test_concurrent_duplicate_battle_victories_pay_and_drop_only_once(tmp_path):
    db = GameDatabase(tmp_path / "combat-concurrency.sqlite3")
    db.initialize()
    cid = make_character(db, 9901)
    assert db.start_battle(cid, "road_wolf", 1)

    def settle():
        return db.resolve_battle_round(
            cid, 1, 80, 0, "won", 22, 4, "wolf_pelt_boots"
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: settle(), range(8)))

    assert sum(results) == 1
    hero = db.get_character(cid, 9901)
    assert hero["xp"] == 22
    assert hero["gold"] == 4
    assert {"item_id": "wolf_pelt_boots", "quantity": 1} in db.get_items(cid)
    assert db.get_battle(cid)["status"] == "won"



def test_battle_reward_rejects_unknown_drop_without_finishing_battle(tmp_path):
    db = GameDatabase(tmp_path / "invalid-battle-drop.sqlite3")
    db.initialize()
    cid = make_character(db, 9920)
    assert db.start_battle(cid, "road_wolf", 1)

    assert not db.resolve_battle_round(
        cid, 1, 80, 0, "won", 22, 4, "missing_item_id"
    )
    battle = db.get_battle(cid)
    hero = db.get_character(cid, 9920)
    assert battle["status"] == "active"
    assert battle["round"] == 1
    assert hero["xp"] == 0 and hero["gold"] == 0

@pytest.mark.parametrize(
    ("outcome", "player_hp", "enemy_hp"),
    [
        ("won", 80, 20),
        ("defeated", 50, 25),
        ("active", 0, 30),
        ("active", 80, 0),
        ("active", 101, 30),
        ("active", 80, 35),
    ],
)
def test_database_rejects_impossible_combat_states_without_rewards(
    tmp_path, outcome, player_hp, enemy_hp
):
    db = GameDatabase(tmp_path / f"invalid-state-{outcome}-{player_hp}-{enemy_hp}.sqlite3")
    db.initialize()
    cid = make_character(db, 9910)
    assert db.start_battle(cid, "road_wolf", 34)

    assert not db.resolve_battle_round(
        cid, 1, player_hp, enemy_hp, outcome, 50, 100, "wolf_pelt_boots"
    )

    battle = db.get_battle(cid)
    hero = db.get_character(cid, 9910)
    stats = db.get_character_stats(cid)
    assert battle["status"] == "active"
    assert battle["round"] == 1
    assert battle["player_hp"] == 100
    assert battle["enemy_hp"] == 34
    assert hero["xp"] == 0 and hero["gold"] == 0
    assert stats["hp"] == 100
    assert not any(item["item_id"] == "wolf_pelt_boots" for item in db.get_items(cid))


def test_kharvek_lifesteal_uses_damage_actually_dealt_when_overkilling(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    monkeypatch.setattr("combat_engine.random.random", lambda: 0.05)
    profile = {
        "attack": 100,
        "defense": 0,
        "max_hp": 100,
        "racial_effects": {"lifesteal_pct": 0.005},
    }

    result = resolve_turn(
        {"round": 1, "player_hp": 90, "enemy_hp": 1},
        {"hp": 1, "attack": 0, "defense": 0},
        profile,
        "attack",
    )

    assert result["outcome"] == "won"
    assert result["enemy_hp"] == 0
    # Solo se infligió 1 punto efectivo; 0,5% de 1 no debe curar 1 HP.
    assert result["player_hp"] == 90
    assert "Hambre de hierro" not in result["log"]

@pytest.mark.parametrize(
    ("class_id", "ability_id", "expected_heal"),
    [
        (class_id, ability["id"], int(ability["heal"]))
        for class_id, abilities in CLASS_ABILITIES.items()
        for ability in abilities
        if int(ability.get("heal", 0)) > 0
    ],
)
def test_healing_abilities_restore_health_and_still_damage(
    class_id, ability_id, expected_heal, monkeypatch
):
    """Las técnicas híbridas deben herir al enemigo y curar al héroe que las usa."""
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    ability = next(
        ability for ability in CLASS_ABILITIES[class_id]
        if ability["id"] == ability_id
    )
    profile = {
        "attack": 20,
        "defense": 0,
        "max_hp": 100,
        "abilities": [ability],
        "talent_effects": {},
        "racial_effects": {},
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 50, "enemy_hp": 100},
        {"hp": 100, "attack": 0, "defense": 0},
        profile,
        ability_id,
    )
    assert result["player_hp"] == min(100, 50 + expected_heal - 1)
    assert result["enemy_hp"] < 100
    assert f"recuperas {expected_heal} de salud" in result["log"].lower()



def test_diminishing_defense_keeps_gear_relevant_without_nullifying_enemy_hits(monkeypatch):
    from combat_engine import mitigate_incoming_damage

    assert mitigate_incoming_damage(100, 0) == 100
    assert mitigate_incoming_damage(100, 100) == 67
    assert mitigate_incoming_damage(192, 380) == 66
    assert mitigate_incoming_damage(192, 42) == 159
    assert mitigate_incoming_damage(192, 380) > 1

    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    profile = {
        "attack": 1,
        "defense": 380,
        "max_hp": 802,
        "skill": CLASS_SKILLS["bastion"],
    }
    result = resolve_turn(
        {"round": 1, "player_hp": 802, "enemy_hp": 1000},
        {"hp": 1000, "attack": 192, "defense": 0},
        profile,
        "attack",
    )
    assert result["player_hp"] == 736
    assert "66 de daño" in result["log"]


def test_equipment_replacement_and_unequip_never_stack_old_stats(tmp_path):
    db = GameDatabase(tmp_path / "equipment-no-stacking.sqlite3")
    db.initialize()
    cid = make_character(db, 7041, "arcanista")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=8 WHERE id=?", (cid,))
    character = db.get_character(cid, 7041)
    base = player_profile(db, character)

    assert db.add_item(cid, "aster_blade")
    assert db.add_item(cid, "storm_staff")
    assert db.equip_item(cid, "aster_blade", "weapon", 8)
    first = player_profile(db, character)
    assert first["equipment_attack_bonus"] == 9
    assert first["equipment_defense_bonus"] == 1

    assert db.equip_item(cid, "storm_staff", "weapon", 8)
    replaced = player_profile(db, character)
    assert replaced["equipment_attack_bonus"] == 8
    assert replaced["equipment_defense_bonus"] == 2
    assert replaced["attack"] == base["attack"] + 8
    assert replaced["defense"] == base["defense"] + 2
    assert {"item_id": "aster_blade", "quantity": 1} in db.get_items(cid)

    assert db.unequip_item(cid, "weapon")
    unequipped = player_profile(db, character)
    assert unequipped["equipment_attack_bonus"] == 0
    assert unequipped["equipment_defense_bonus"] == 0
    assert unequipped["attack"] == base["attack"]
    assert unequipped["defense"] == base["defense"]


def test_region_lookup_clamps_legacy_levels_to_vaelora():
    assert zone_for_level(1) == "aster"
    assert zone_for_level(10) == "aster"
    assert zone_for_level(11) == "cuenca_nhalor"
    assert zone_for_level(21) == "salinas_orveth"
    assert zone_for_level(31) == "bosque_vaelora"
    assert zone_for_level(40) == "bosque_vaelora"
    assert zone_for_level(41) == "bosque_vaelora"
    assert zone_for_level(50) == "bosque_vaelora"
    assert zone_for_level(51) == "bosque_vaelora"
    assert zone_for_level(60) == "bosque_vaelora"
    assert ZONE_NAMES["cumbres_ceniza"] == "Cumbres de Ceniza"
    assert ZONE_NAMES["trono_eclipse"] == "Trono del Eclipse"


def test_late_game_regions_have_valid_enemy_drops_and_world_bosses():
    from combat_data import ENEMIES
    from dungeon_data import WORLD_BOSSES, activity_enemy, available_world_bosses

    for zone_id, expected_count in (("cumbres_ceniza", 12), ("trono_eclipse", 12)):
        enemies = {enemy_id: enemy for enemy_id, enemy in ENEMIES.items()
                   if enemy.get("zone") == zone_id}
        assert len(enemies) == expected_count
        assert sum(enemy.get("rank") == "elite" for enemy in enemies.values()) == 2
        for enemy_id, enemy in enemies.items():
            assert 0 < sum(chance for _, chance in enemy["drops"]) <= 1
            for item_id, chance in enemy["drops"]:
                assert get_item(item_id), (enemy_id, item_id)
                assert 0 < chance <= 1
    assert len(WORLD_BOSSES) == 4
    orveth = activity_enemy("world_boss_orveth")
    vaelora = activity_enemy("world_boss_vaelora")
    crucible = activity_enemy("world_boss_crucible")
    eclipse = activity_enemy("world_boss_eclipse")
    assert orveth["level"] == 30
    assert vaelora["level"] == 40
    assert {boss["id"] for boss in available_world_bosses(40)} == {"world_boss_orveth", "world_boss_vaelora"}
    assert crucible["level"] == 50
    assert eclipse["level"] == 60
    assert crucible["drops"] == [("heart_of_the_crucible", 0.18)]
    assert eclipse["drops"] == [("crown_of_the_last_eclipse", 0.18)]
    assert orveth["drops"] == [("heart_of_the_salt", 0.18)]
    assert vaelora["drops"] == [("seed_of_vaelora", 0.18)]
    assert get_item("heart_of_the_crucible")["price"] > 0
    assert get_item("crown_of_the_last_eclipse")["price"] > 0
    assert get_item("heart_of_the_salt")["price"] > 0
    assert get_item("seed_of_vaelora")["price"] > 0



def test_defend_reduces_enemy_response_without_dealing_damage(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    enemy = {"hp":100,"attack":20,"defense":0}
    profile = {"attack":20,"defense":0,"max_hp":100,"skill":CLASS_SKILLS["bastion"]}
    battle = {"round":1,"player_hp":100,"enemy_hp":100}
    normal = resolve_turn(battle, enemy, profile, "attack")
    guarded = resolve_turn(battle, enemy, profile, "defend")
    assert guarded["enemy_hp"] == 100
    assert guarded["player_hp"] > normal["player_hp"]
    assert "guardia firme" in guarded["log"].lower()


def test_defend_reduces_enraged_special_response(monkeypatch):
    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    enemy = {"hp":100,"attack":20,"defense":0,"special_attack_every":1,"special_attack_bonus":10,"enrage_below":0.5,"enrage_bonus":10}
    profile = {"attack":10,"defense":0,"max_hp":100,"skill":CLASS_SKILLS["bastion"]}
    battle = {"round":1,"player_hp":100,"enemy_hp":40}
    normal = resolve_turn(battle, enemy, profile, "attack")
    guarded = resolve_turn(battle, enemy, profile, "defend")
    assert guarded["player_hp"] > normal["player_hp"]
    assert "ataque especial" in guarded["log"].lower()
    assert "furia" in guarded["log"].lower()
