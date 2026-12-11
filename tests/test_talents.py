import pytest

from database import GameDatabase
from talent_data import (
    COMBAT_TALENTS, EXPEDITION_TALENTS, calculate_talent_effects,
    get_class_talents, talent_points_for_level,
)
from combat_engine import player_profile, resolve_turn
from ability_data import CLASS_ABILITIES


def make_character(db, user_id=950, class_id="bastion"):
    db.upsert_user(user_id, "talent_tester", "Talent Tester")
    return db.create_character(
        user_id, f"TalentHero{user_id}", "pacto", "auralis", class_id
    )


def set_level(db, character_id, level):
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=?,xp=0 WHERE id=?", (level, character_id))


def test_talent_point_schedule_is_bounded_and_progressive():
    assert talent_points_for_level(1) == 0
    assert talent_points_for_level(9) == 0
    assert talent_points_for_level(10) == 1
    assert talent_points_for_level(11) == 1
    assert talent_points_for_level(12) == 2
    assert talent_points_for_level(40) == 16
    assert talent_points_for_level(60) == 16
    assert talent_points_for_level(99) == 16


def test_every_class_has_six_unique_talent_nodes():
    expected = {
        "bastion", "juramentado", "rastreador", "duelista", "luminar",
        "tempestario", "arcanista", "vinculador", "guardaverde", "sepulcral",
    }
    assert set(COMBAT_TALENTS) == expected
    all_ids = []
    for class_id in expected:
        talents = get_class_talents(class_id)
        assert len(talents) == 6
        assert [node["tier"] for node in talents].count(1) == 2
        assert [node["tier"] for node in talents].count(2) == 2
        assert [node["tier"] for node in talents].count(3) == 2
        assert all(node["max_rank"] == 5 for node in talents)
        all_ids.extend(node["id"] for node in talents)
    assert len(all_ids) == len(set(all_ids))


def test_points_are_persistent_and_cannot_be_spent_early_or_in_other_branch(tmp_path):
    db = GameDatabase(tmp_path / "talents.sqlite3")
    db.initialize()
    cid = make_character(db)
    first = "bastion_vanguard_frame"
    second = "bastion_siege_impact"

    assert not db.invest_talent_point(cid, first)
    set_level(db, cid, 10)
    assert db.invest_talent_point(cid, first)
    assert db.get_character_talents(cid) == [{"talent_id": first, "rank": 1}]
    assert not db.invest_talent_point(cid, second)  # only one point in this branch at level 10
    expedition_first = "bastion_exp_march_guard"
    assert db.invest_talent_point(cid, expedition_first, "expedition")
    assert db.get_character_talents(cid, "expedition") == [
        {"talent_id": expedition_first, "rank": 1}
    ]

    set_level(db, cid, 12)
    assert db.invest_talent_point(cid, second)
    ranks = {row["talent_id"]: row["rank"] for row in db.get_character_talents(cid)}
    assert ranks == {first: 1, second: 1}


def test_tiers_require_five_and_ten_points_in_previous_tiers(tmp_path):
    db = GameDatabase(tmp_path / "talents.sqlite3")
    db.initialize()
    cid = make_character(db, 951)
    set_level(db, cid, 30)

    assert not db.invest_talent_point(cid, "bastion_iron_wall")
    assert not db.invest_talent_point(cid, "bastion_steel_fist")

    for _ in range(5):
        assert db.invest_talent_point(cid, "bastion_vanguard_frame")
    assert not db.invest_talent_point(cid, "bastion_vanguard_frame")  # max rank
    assert db.invest_talent_point(cid, "bastion_iron_wall")

    for _ in range(3):
        assert db.invest_talent_point(cid, "bastion_armor_fracture")
    assert not db.invest_talent_point(cid, "bastion_steel_fist")  # nine points in earlier tiers

    assert db.invest_talent_point(cid, "bastion_armor_fracture")
    assert db.invest_talent_point(cid, "bastion_steel_fist")


def test_talent_points_are_class_specific(tmp_path):
    db = GameDatabase(tmp_path / "talents.sqlite3")
    db.initialize()
    cid = make_character(db, 952, "arcanista")
    set_level(db, cid, 10)
    assert not db.invest_talent_point(cid, "bastion_vanguard_frame")
    assert db.invest_talent_point(cid, "arcanista_arcane_study")


def test_talents_change_real_combat_profile_and_damage(tmp_path, monkeypatch):
    db = GameDatabase(tmp_path / "talents.sqlite3")
    db.initialize()
    cid = make_character(db, 953)
    set_level(db, cid, 18)  # five points
    character = db.get_character(cid, 953)
    base = player_profile(db, character)

    for _ in range(5):
        assert db.invest_talent_point(cid, "bastion_siege_impact")
    improved = player_profile(db, character)
    assert improved["talent_effects"]["ability_damage_pct"] == pytest.approx(0.10)

    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    enemy = {"hp": 100, "attack": 1, "defense": 0}
    battle = {"round": 1, "player_hp": 100, "enemy_hp": 100}
    skill_id = CLASS_ABILITIES["bastion"][0]["id"]
    base_turn = resolve_turn(battle, enemy, base, skill_id)
    improved_turn = resolve_turn(battle, enemy, improved, skill_id)
    assert improved_turn["enemy_hp"] < base_turn["enemy_hp"]


def test_talent_effects_sum_rank_by_rank():
    effects = calculate_talent_effects(
        "luminar",
        {"luminar_restoring_pulse": 3, "luminar_focused_radiance": 2},
    )
    assert effects["healing_pct"] == pytest.approx(0.12)
    assert effects["ability_damage_pct"] == pytest.approx(0.04)



def test_combat_victory_cannot_level_past_current_content_cap(tmp_path):
    db = GameDatabase(tmp_path / "level-cap.sqlite3")
    db.initialize()
    cid = make_character(db, 954)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=39,xp=0 WHERE id=?", (cid,))
    assert db.start_battle(cid, "road_wolf", 1)
    assert db.resolve_battle_round(cid, 1, 100, 0, "won", 10_000_000, 0)
    character = db.get_character(cid, 954)
    assert character["level"] == 40



def test_every_class_has_a_separate_six_node_expedition_tree():
    assert set(EXPEDITION_TALENTS) == set(COMBAT_TALENTS)
    all_ids = []
    for class_id in COMBAT_TALENTS:
        talents = get_class_talents(class_id, "expedition")
        assert len(talents) == 6
        assert [node["tier"] for node in talents].count(1) == 2
        assert [node["tier"] for node in talents].count(2) == 2
        assert [node["tier"] for node in talents].count(3) == 2
        assert all(node["max_rank"] == 5 for node in talents)
        all_ids.extend(node["id"] for node in talents)
    assert len(all_ids) == len(set(all_ids))


def test_expedition_and_combat_points_are_independent_and_persist(tmp_path):
    db = GameDatabase(tmp_path / "expedition-talents.sqlite3")
    db.initialize()
    cid = make_character(db, 955)
    set_level(db, cid, 10)

    combat_id = "bastion_vanguard_frame"
    expedition_id = "bastion_exp_march_guard"
    assert db.invest_talent_point(cid, combat_id, "combat")
    assert db.invest_talent_point(cid, expedition_id, "expedition")
    assert db.get_character_talents(cid, "combat") == [
        {"talent_id": combat_id, "rank": 1}
    ]
    assert db.get_character_talents(cid, "expedition") == [
        {"talent_id": expedition_id, "rank": 1}
    ]


def test_expedition_effect_values_are_available_to_the_future_simulator():
    effects = calculate_talent_effects(
        "bastion", {"bastion_exp_march_guard": 3}, "expedition"
    )
    assert effects["expedition_survival_pct"] == pytest.approx(0.06)
    assert effects["expedition_damage_pct"] == 0.0
