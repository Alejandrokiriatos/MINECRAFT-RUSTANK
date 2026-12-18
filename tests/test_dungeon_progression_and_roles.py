from __future__ import annotations

import pytest

from combat_data import ENEMIES, available_enemies
from dungeon_data import (
    DUNGEON_PARTY_SIZE,
    DUNGEONS,
    available_dungeons,
)
from dungeon_engine import _dps_composition_penalty, _validate_party_roles, simulate_dungeon


def test_dungeon_catalog_covers_every_level_from_five_to_forty():
    covered_levels = {
        int(ENEMIES[enemy_id]["level"])
        for dungeon in DUNGEONS.values()
        for enemy_id in dungeon["encounters"]
    }
    assert set(range(5, 41)).issubset(covered_levels)
    assert len(DUNGEONS) == 24
    assert all(1 <= entry["min_level"] <= entry["max_level"] <= 40
               for entry in DUNGEONS.values())
    assert all(
        any(entry["min_level"] <= level <= entry["max_level"]
            for entry in DUNGEONS.values())
        for level in range(1, 41)
    )


def test_every_dungeon_has_five_player_requirement_and_valid_encounters():
    assert len(DUNGEONS) == 20
    assert len({dungeon["boss_id"] for dungeon in DUNGEONS.values()}) == 24
    for dungeon in DUNGEONS.values():
        assert dungeon["recommended_party"] == DUNGEON_PARTY_SIZE == 5
        assert dungeon["boss_id"] in dungeon["encounters"]
        assert all(enemy_id in ENEMIES for enemy_id in dungeon["encounters"])


def test_dungeon_unlocks_follow_current_level_cap():
    assert len(available_dungeons(1)) == 1
    assert len(available_dungeons(5)) == 3
    assert len(available_dungeons(20)) == 5
    assert len(available_dungeons(40)) == 2
    assert available_dungeons(60) == []


@pytest.mark.parametrize("party_size", [1, 2, 3, 4])
def test_dungeon_rejects_parties_smaller_than_five_before_database_access(party_size):
    with pytest.raises(ValueError, match="exactamente 5"):
        simulate_dungeon(
            None,
            list(range(1, party_size + 1)),
            "camera_cartografica",
            "normal",
            seed=1,
        )


def test_dungeon_requires_a_tank():
    party = [
        {"role": "damage"}, {"role": "healer"}, {"role": "damage"},
        {"role": "support"}, {"role": "damage"},
    ]
    with pytest.raises(ValueError, match="Falta un Tanque"):
        _validate_party_roles(party)


def test_dungeon_requires_a_healer():
    party = [
        {"role": "tank"}, {"role": "damage"}, {"role": "damage"},
        {"role": "support"}, {"role": "damage"},
    ]
    with pytest.raises(ValueError, match="Falta un Sanador"):
        _validate_party_roles(party)


def test_party_without_dps_is_allowed_but_marked_as_missing_damage_role():
    party = [
        {"role": "tank"}, {"role": "healer"}, {"role": "support"},
        {"role": "support"}, {"role": "support"},
    ]
    counts = _validate_party_roles(party)
    assert counts["tank"] == 1
    assert counts["healer"] == 1
    assert counts["damage"] == 0
    assert _dps_composition_penalty(counts) == (3, 0.58, 1.25)



def test_instance_bosses_are_only_available_inside_their_dungeons():
    instance_bosses = {
        enemy_id
        for enemy_id, enemy in ENEMIES.items()
        if enemy.get("instance_only")
    }
    assert len(instance_bosses) == 16
    world_encounters = {
        enemy_id
        for zone in ("aster", "cuenca_nhalor", "salinas_orveth", "bosque_vaelora")
        for level in range(1, 41)
        for enemy_id, _enemy in available_enemies(zone, level)
    }
    assert instance_bosses.isdisjoint(world_encounters)



@pytest.mark.parametrize(
    ("damage_count", "expected"),
    [
        (3, (0, 1.0, 1.0)),
        (2, (1, 0.88, 1.05)),
        (1, (2, 0.72, 1.15)),
        (0, (3, 0.58, 1.25)),
    ],
)
def test_each_missing_dps_increases_dungeon_difficulty(damage_count, expected):
    counts = {"damage": damage_count}
    assert _dps_composition_penalty(counts) == expected
