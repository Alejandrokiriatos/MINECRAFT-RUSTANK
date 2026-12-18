from dungeon_data import (
    DUNGEONS,
    DUNGEON_ENEMIES,
    MAX_DUNGEON_LEVEL,
    activity_enemy,
    available_dungeons,
)


def test_every_active_level_has_its_own_three_stage_dungeon():
    assert MAX_DUNGEON_LEVEL == 40
    assert len(DUNGEONS) == 40
    assert sorted(dungeon["min_level"] for dungeon in DUNGEONS.values()) == list(range(1, 41))

    for level in range(1, 41):
        dungeon = next(row for row in DUNGEONS.values() if row["min_level"] == level)
        assert len(dungeon["encounters"]) == 3
        assert len(set(dungeon["encounters"])) == 3
        normal, elite, boss = [activity_enemy(enemy_id) for enemy_id in dungeon["encounters"]]
        assert normal is not None
        assert elite is not None
        assert boss is not None
        assert normal["rank"] == "normal"
        assert elite["rank"] == "elite"
        assert boss["rank"] == "boss"
        assert normal["dungeon_level"] == level
        assert elite["dungeon_level"] == level
        assert boss["dungeon_level"] == level
        assert dungeon["boss_id"] == dungeon["encounters"][-1]
        assert dungeon["recommended_party"] == 5
        assert normal["name"] and elite["name"] and boss["name"]
        assert normal["description"] and boss["description"]


def test_each_level_has_distinct_boss_identity_and_lore():
    bosses = [
        activity_enemy(dungeon["boss_id"])
        for dungeon in DUNGEONS.values()
    ]
    assert len({boss["name"] for boss in bosses}) == 40
    assert len({boss["description"] for boss in bosses}) == 40


def test_level_five_keeps_the_historical_cartographic_chamber_id():
    assert "camera_cartografica" in DUNGEONS
    assert DUNGEONS["camera_cartografica"]["min_level"] == 5


def test_dungeon_unlocks_are_cumulative_but_never_exceed_level_40():
    assert len(available_dungeons(1)) == 1
    assert len(available_dungeons(5)) == 5
    assert len(available_dungeons(20)) == 20
    assert len(available_dungeons(40)) == 40
    assert len(available_dungeons(60)) == 40
