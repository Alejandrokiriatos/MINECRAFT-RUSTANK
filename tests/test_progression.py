from game_data import MAX_CHARACTER_LEVEL
from progression import (
    apply_experience,
    base_stats_for_level,
    base_xp_to_next_level,
    growth_for_levels,
    total_xp_to_reach_level,
    xp_multiplier,
    xp_to_next_level,
)


def test_levels_one_to_four_keep_the_existing_fast_curve():
    for level in range(1, 5):
        assert xp_multiplier(level) == 1.0
        assert xp_to_next_level(level) == base_xp_to_next_level(level)


def test_levels_five_to_fifteen_are_slower_than_the_previous_curve():
    for level in range(5, 16):
        assert xp_multiplier(level) == 1.70
        assert xp_to_next_level(level) > base_xp_to_next_level(level)


def test_slowdown_fades_gradually_after_level_fifteen():
    costs = [xp_multiplier(level) for level in range(15, 21)]
    assert costs[0] == 1.70
    assert costs[-1] == 1.0
    assert all(left > right for left, right in zip(costs, costs[1:]))


def test_experience_carries_over_and_can_gain_multiple_levels():
    level, xp = apply_experience(4, 0, xp_to_next_level(4) + xp_to_next_level(5) + 17)
    assert level == 6
    assert xp == 17


def test_experience_never_exceeds_the_current_playable_level_cap():
    level, xp = apply_experience(MAX_CHARACTER_LEVEL, 123, 999999)
    assert level == MAX_CHARACTER_LEVEL
    assert xp == 1000122


def test_negative_experience_is_ignored():
    assert apply_experience(5, 20, -100) == (5, 20)


def test_total_experience_milestones_use_current_curve():
    assert total_xp_to_reach_level(1) == 0
    assert total_xp_to_reach_level(5) == 782
    assert total_xp_to_reach_level(10) == 6512
    assert total_xp_to_reach_level(15) == 19933
    assert total_xp_to_reach_level(20) == 39989
    assert total_xp_to_reach_level(30) == 96404
    assert total_xp_to_reach_level(40) == 202919
    # El dominio público se recorta al límite jugable actual.
    assert total_xp_to_reach_level(60) > total_xp_to_reach_level(40)


def test_level_growth_is_centralized():
    assert growth_for_levels(0) == (0, 0, 0)
    assert growth_for_levels(1) == (18, 2, 1)
    assert base_stats_for_level(1) == {
        "hp": 100,
        "max_hp": 100,
        "attack": 10,
        "defense": 3,
    }
    assert base_stats_for_level(40)["max_hp"] == 802
    assert base_stats_for_level(60)["max_hp"] == 1162


def test_legacy_level_above_cap_is_never_reduced_by_experience():
    assert apply_experience(45, 10, 500) == (45, 510)


def test_level_sixty_is_the_new_hard_cap_and_levels_keep_advancing():
    assert MAX_CHARACTER_LEVEL == 60
    level, xp = apply_experience(59, 0, xp_to_next_level(59))
    assert (level, xp) == (60, 0)
