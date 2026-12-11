import pytest
from database import GameDatabase
from combat_data import CLASS_SKILLS, ENEMIES, available_enemies
from combat_engine import player_profile, resolve_turn, scaled_rewards, roll_drop
from item_data import ITEMS, RARITIES, get_item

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
    assert db.get_items(cid)[0] == {"item_id":"wolf_pelt_boots","quantity":1}
    assert db.get_battle(cid)["status"] == "won"

def test_defeat_restores_health_without_rewards(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3"); db.initialize(); cid = make_character(db, 702)
    assert db.start_battle(cid, "hollow_warden", 92)
    assert db.resolve_battle_round(cid, 1, 0, 60, "defeated", 82, 23, None)
    hero, stats = db.get_character(cid, 702), db.get_character_stats(cid)
    assert hero["xp"] == 0 and hero["gold"] == 0
    assert stats["hp"] == stats["max_hp"] and db.get_battle(cid)["status"] == "defeated"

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
    assert len(ENEMIES) >= 12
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
