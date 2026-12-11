import pytest

from progression import (
    ATTACK_PER_LEVEL, DEFENSE_PER_LEVEL, HP_PER_LEVEL, MAX_LEVEL,
    add_experience, growth_for_levels, total_xp_to_reach_level,
    xp_required_for_next_level,
)


def test_experience_required_per_level_increases_and_respects_cap():
    costs = [xp_required_for_next_level(level) for level in range(1, MAX_LEVEL)]
    assert costs[0] == 100
    assert costs[1] == 153
    assert costs[-1] == 29622
    assert costs == sorted(costs)
    assert xp_required_for_next_level(MAX_LEVEL) == 0
    with pytest.raises(ValueError):
        xp_required_for_next_level(0)
    with pytest.raises(ValueError):
        xp_required_for_next_level(MAX_LEVEL + 1)


def test_xp_gain_can_cross_multiple_levels_and_preserves_remainder():
    assert add_experience(1, 0, 99) == (1, 99, 0)
    assert add_experience(1, 0, 100) == (2, 0, 1)
    # Nivel 1→2: 100 XP; nivel 2→3: 153; nivel 3→4: 222.
    assert add_experience(1, 0, 476) == (4, 1, 3)
    assert add_experience(10, 50, 200) == (10, 250, 0)


def test_level_sixty_never_increases_but_keeps_existing_xp_behavior():
    assert add_experience(60, 250, 9999) == (60, 10249, 0)
    with pytest.raises(ValueError):
        add_experience(1, 0, -1)
    with pytest.raises(ValueError):
        add_experience(1, -1, 5)
    with pytest.raises(ValueError):
        add_experience(61, 0, 5)


def test_total_xp_milestones_show_the_current_provisional_curve():
    expected = {
        1: 0,
        5: 782,
        10: 4152,
        15: 12047,
        20: 26467,
        25: 49412,
        30: 82882,
        40: 189397,
        50: 362012,
        60: 616727,
    }
    assert {level: total_xp_to_reach_level(level) for level in expected} == expected
    with pytest.raises(ValueError):
        total_xp_to_reach_level(0)
    with pytest.raises(ValueError):
        total_xp_to_reach_level(61)


def test_character_growth_is_defined_by_one_shared_rule():
    assert HP_PER_LEVEL == 18
    assert ATTACK_PER_LEVEL == 2
    assert DEFENSE_PER_LEVEL == 1
    assert growth_for_levels(3) == {"max_hp": 54, "attack": 6, "defense": 3}
    assert growth_for_levels(0) == {"max_hp": 0, "attack": 0, "defense": 0}
    with pytest.raises(ValueError):
        growth_for_levels(-1)
