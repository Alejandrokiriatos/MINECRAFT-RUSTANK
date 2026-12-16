from game_data import MAX_CHARACTER_LEVEL
from progression import (
    apply_experience,
    base_xp_to_next_level,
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
