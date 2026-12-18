from combat_data import ENEMIES, available_enemies
from dungeon_data import DUNGEONS, available_dungeons, available_world_bosses
from game_data import MAX_CHARACTER_LEVEL
from item_data import get_item
from quest_data import QUESTS


def test_playable_content_has_enemy_and_quest_access_through_level_sixty():
    assert MAX_CHARACTER_LEVEL == 60
    for level in range(1, 61):
        assert available_enemies(level), f"No hay encuentros disponibles en nivel {level}"
        assert any(int(quest.get("level", 0)) == level for quest in QUESTS.values()), (
            f"No hay misión de nivel {level}"
        )


def test_every_level_from_41_to_60_has_its_own_enemy_quest_and_reward():
    for level in range(41, 61):
        enemies = [
            enemy for enemy in ENEMIES.values()
            if int(enemy.get("level", 0)) == level
        ]
        quests = [
            quest for quest in QUESTS.values()
            if int(quest.get("level", 0)) == level
        ]
        assert enemies, f"Falta enemigo de nivel {level}"
        assert len(quests) == 1, f"Debe existir una misión principal de nivel {level}"
        for enemy in enemies:
            for item_id, _chance in enemy.get("drops", []):
                assert get_item(item_id), f"El enemigo de nivel {level} suelta un objeto inexistente: {item_id}"
        assert quests[0].get("enemy_id") in ENEMIES
        assert all(prerequisite in QUESTS for prerequisite in quests[0].get("prerequisites", []))
        for item_id in quests[0].get("items", []):
            assert get_item(item_id), f"La misión de nivel {level} recompensa un objeto inexistente: {item_id}"


def test_dungeon_tier_exists_every_five_levels_and_requires_five_players():
    tiers = sorted(
        int(dungeon["min_level"])
        for dungeon in DUNGEONS.values()
        if dungeon.get("type", "dungeon") == "dungeon"
    )
    assert tiers == list(range(5, 61, 5))
    for dungeon in DUNGEONS.values():
        if dungeon.get("type", "dungeon") != "dungeon":
            continue
        assert dungeon["recommended_party"] == 5
        assert len(dungeon["encounters"]) >= 3
        assert dungeon["boss_id"] in ENEMIES
        assert ENEMIES[dungeon["boss_id"]]["rank"] == "boss"
        assert all(enemy_id in ENEMIES for enemy_id in dungeon["encounters"])
    assert len(available_dungeons(60)) == 12


def test_world_bosses_are_available_from_levels_45_to_60_and_are_raid_bosses():
    bosses = {
        int(boss["min_level"]): boss
        for boss in DUNGEONS.values()
        if boss.get("type") == "world_boss"
    }
    assert sorted(bosses) == [45, 50, 55, 60]
    assert available_world_bosses(44) == []
    assert len(available_world_bosses(60)) == 4
    for level, boss in bosses.items():
        assert boss["recommended_party"] == 5
        assert ENEMIES[boss["boss_id"]]["rank"] == "boss"
        assert level == int(ENEMIES[boss["boss_id"]]["level"])


def test_all_classes_unlock_new_abilities_at_levels_40_50_and_60():
    from ability_data import get_class_abilities, get_locked_class_abilities
    from game_data import CLASSES

    for character_class in CLASSES:
        class_id = character_class["id"]
        assert len(get_class_abilities(class_id, 40)) == 6
        assert len(get_class_abilities(class_id, 50)) == 7
        assert len(get_class_abilities(class_id, 60)) == 8
        assert not get_locked_class_abilities(class_id, 60)


def test_new_midgame_dungeon_bosses_have_valid_loot():
    for enemy_id in ("mist_warden_boss", "saltglass_leviathan", "vaelora_grove_heart"):
        for item_id, _chance in ENEMIES[enemy_id].get("drops", []):
            assert get_item(item_id), f"{enemy_id} suelta un objeto inexistente: {item_id}"


def test_world_bosses_cannot_be_started_with_an_incomplete_party():
    import pytest
    from database import GameDatabase
    from dungeon_engine import simulate_dungeon
    from tests.test_community_systems import make_level_five_hero

    db = GameDatabase(":memory:")
    db.initialize()
    party = [
        make_level_five_hero(db, 9910 + i, f"worldboss_{i}", f"WorldBoss{i}", class_id)
        for i, class_id in enumerate(("bastion", "luminar", "rastreador", "duelista"))
    ]
    with pytest.raises(ValueError, match="exactamente cinco"):
        simulate_dungeon(db, party, "world_fragment_echo", "normal", seed=2)
