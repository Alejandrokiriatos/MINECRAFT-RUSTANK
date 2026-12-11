import pytest

from progression import (
    MAX_LEVEL, apply_xp, candidate_curve_total,
    total_xp_to_level, xp_required_for_next_level,
)
from progression_simulation import (
    build_progression_report, campaign_xp_breakdown, daily_contract_xp_sample,
)


def test_active_curve_preserves_current_values_and_level_cap():
    assert MAX_LEVEL == 60
    assert xp_required_for_next_level(1) == 100
    assert xp_required_for_next_level(10) == 1153
    assert xp_required_for_next_level(30) == 8133
    assert xp_required_for_next_level(60) == 0
    assert total_xp_to_level(30) == 91015
    assert total_xp_to_level(60) == 616727


def test_apply_xp_handles_partial_multiple_levels_and_cap():
    assert apply_xp(1, 0, 99) == (1, 99)
    assert apply_xp(1, 0, 100) == (2, 0)
    assert apply_xp(1, 0, 253) == (3, 0)
    assert apply_xp(60, 20, 5000) == (60, 5020)


def test_apply_xp_rejects_invalid_values():
    with pytest.raises(ValueError):
        apply_xp(0, 0, 20)
    with pytest.raises(ValueError):
        apply_xp(1, -1, 20)
    with pytest.raises(ValueError):
        apply_xp(1, 0, -20)


def test_candidate_curve_is_analysis_only_and_calculates_totals():
    assert candidate_curve_total(30, 150, 90, 16) == 180530
    assert candidate_curve_total(60, 180, 130, 25) == 1901275


def test_campaign_xp_counts_missions_and_required_hunt_kills():
    report = campaign_xp_breakdown()
    assert report["mission_xp"] == 24325
    assert report["required_kill_xp"] == 27585
    assert report["total_campaign_xp"] == 51910
    assert [row["total_xp"] for row in report["bands"]] == [4330, 13150, 34430]


def test_daily_contract_simulation_exposes_content_gap_after_level_32():
    at_30 = daily_contract_xp_sample(30, days=30)
    at_33 = daily_contract_xp_sample(33, days=30)
    assert at_30["available_days"] == 30
    assert at_30["average_xp_per_available_day"] > 0
    assert at_33["available_days"] == 0
    assert at_33["unavailable_days"] == 30


def test_progression_report_flags_content_ceiling_and_not_approved_curves():
    report = build_progression_report()
    assert report["active_total_xp_to_60"] == 616727
    assert report["highest_enemy_level_in_content"] == 30
    assert len(report["candidate_curves_not_enabled"]) == 2
    assert len(report["limitations"]) >= 3
