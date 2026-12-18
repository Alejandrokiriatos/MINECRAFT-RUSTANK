from __future__ import annotations

import pytest

from combat_data import ENEMIES
from dungeon_data import (
    DUNGEON_PARTY_SIZE,
    DUNGEONS,
    available_dungeons,
)
from dungeon_engine import _validate_party_roles, simulate_dungeon


def test_dungeon_catalog_covers_every_level_from_five_to_forty():
    covered_levels = {
        int(ENEMIES[enemy_id]["level"])
        for dungeon in DUNGEONS.values()
        for enemy_id in dungeon["encounters"]
    }
    assert set(range(5, 41)).issubset(covered_levels)
    assert [entry["min_level"] for entry in DUNGEONS.values()] == [
        5, 10, 15, 20, 25, 30, 35, 40
    ]


def test_every_dungeon_has_five_player_requirement_and_valid_encounters():
    assert len(DUNGEONS) == 8
    for dungeon in DUNGEONS.values():
        assert dungeon["recommended_party"] == DUNGEON_PARTY_SIZE == 5
        assert dungeon["boss_id"] in dungeon["encounters"]
        assert all(enemy_id in ENEMIES for enemy_id in dungeon["encounters"])


def test_dungeon_unlocks_follow_current_level_cap():
    assert available_dungeons(1) == []
    assert len(available_dungeons(5)) == 1
    assert len(available_dungeons(20)) == 4
    assert len(available_dungeons(40)) == 8
    assert available_dungeons(60) == available_dungeons(40)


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
