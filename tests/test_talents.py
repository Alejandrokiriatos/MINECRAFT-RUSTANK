import pytest
from database import GameDatabase
from talent_data import (
    CLASS_TALENTS, talent_points_earned, talent_points_remaining,
    calculate_talent_effects, get_class_talents,
)
from combat_engine import player_profile, resolve_turn
from combat_data import ENEMIES

def make_character(db, user_id=810, class_id="bastion"):
    db.upsert_user(user_id, "talent", "Talent")
    return db.create_character(user_id, f"TalentHero{user_id}", "pacto", "auralis", class_id)

def test_every_class_has_six_combat_talents_and_unique_node_ids():
    assert len(CLASS_TALENTS) == 10
    all_ids = []
    for class_id, nodes in CLASS_TALENTS.items():
        assert len(nodes) == 6
        all_ids.extend(node["id"] for node in nodes)
        assert len({node["id"] for node in nodes}) == 6
        assert all(node["max_rank"] == 3 for node in nodes)
    assert len(all_ids) == len(set(all_ids))

def test_talent_point_schedule_is_level_gated():
    assert [talent_points_earned(level) for level in (1,9,10,14,15,20,60)] == [0,0,1,1,2,3,11]

def test_talents_persist_and_cannot_be_spent_before_level_or_without_points(tmp_path):
    db=GameDatabase(tmp_path/"game.sqlite3"); db.initialize(); cid=make_character(db)
    node=get_class_talents("bastion")[0]
    assert not db.spend_talent_point(cid,node["id"])
    assert db.get_talents(cid)=={}
    with db.connection() as conn: conn.execute("UPDATE characters SET level=10 WHERE id=?",(cid,))
    assert db.spend_talent_point(cid,node["id"])
    assert db.get_talents(cid)=={node["id"]:1}
    assert not db.spend_talent_point(cid,node["id"])
    assert talent_points_remaining(10,db.get_talents(cid))==0
    reopened=GameDatabase(tmp_path/"game.sqlite3")
    assert reopened.get_talents(cid)=={node["id"]:1}

def test_talent_tiers_require_previous_investment_and_level(tmp_path):
    db=GameDatabase(tmp_path/"game.sqlite3"); db.initialize(); cid=make_character(db,811)
    nodes=get_class_talents("bastion")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=25 WHERE id=?",(cid,))
    assert not db.spend_talent_point(cid,nodes[3]["id"])
    assert db.spend_talent_point(cid,nodes[0]["id"])
    assert db.spend_talent_point(cid,nodes[1]["id"])
    assert db.spend_talent_point(cid,nodes[2]["id"])
    assert db.spend_talent_point(cid,nodes[3]["id"])
    assert db.get_talents(cid)[nodes[3]["id"]]==1

def test_talent_rank_unlock_levels_and_class_ownership(tmp_path):
    db=GameDatabase(tmp_path/"game.sqlite3"); db.initialize()
    cid=make_character(db,812,"arcanista")
    node=get_class_talents("arcanista")[0]
    with db.connection() as conn: conn.execute("UPDATE characters SET level=20 WHERE id=?",(cid,))
    assert db.spend_talent_point(cid,node["id"])
    with db.connection() as conn: conn.execute("UPDATE characters SET level=25 WHERE id=?",(cid,))
    assert db.spend_talent_point(cid,node["id"])
    with db.connection() as conn: conn.execute("UPDATE characters SET level=40 WHERE id=?",(cid,))
    assert db.spend_talent_point(cid,node["id"])
    assert not db.spend_talent_point(cid,get_class_talents("bastion")[0]["id"])
    assert db.get_talents(cid)[node["id"]]==3

def test_talent_effects_increase_combat_profile_and_damage(tmp_path,monkeypatch):
    db=GameDatabase(tmp_path/"game.sqlite3"); db.initialize()
    cid=make_character(db,813,"bastion")
    with db.connection() as conn: conn.execute("UPDATE characters SET level=40 WHERE id=?",(cid,))
    nodes=get_class_talents("bastion")
    # Unlock tier two/three with six points distributed among the first three nodes.
    for node in nodes[:3]:
        assert db.spend_talent_point(cid,node["id"])
        assert db.spend_talent_point(cid,node["id"])
    assert db.spend_talent_point(cid,nodes[3]["id"])
    saved_ranks = db.get_talents(cid)
    assert saved_ranks, "Los rangos comprados no quedaron guardados"
    profile=player_profile(db,db.get_character(cid,813))
    assert profile["talent_ranks"] == saved_ranks
    assert profile["talent_effects"]["damage_bonus"] == pytest.approx(0.04)
    assert profile["attack"] > profile["base_attack"]
    assert profile["defense"] > profile["base_defense"]
    assert profile["talent_effects"]["ability_bonus"] > 0
    monkeypatch.setattr("combat_engine.random.randint",lambda low,high:0)
    base_profile={"attack":10,"defense":0,"max_hp":100,"talent_effects":{}}
    boosted={**base_profile,"talent_effects":{"elite_bonus":0.1}}
    enemy={**ENEMIES["broken_herald"],"hp":500,"defense":0,"attack":0}
    base=resolve_turn({"round":1,"player_hp":100,"enemy_hp":500},enemy,base_profile,"attack")
    enhanced=resolve_turn({"round":1,"player_hp":100,"enemy_hp":500},enemy,boosted,"attack")
    assert enhanced["enemy_hp"] < base["enemy_hp"]

def test_unused_points_remain_available_and_effect_sums_are_clamped():
    nodes=get_class_talents("luminar")
    ranks={nodes[0]["id"]:99}
    effects=calculate_talent_effects("luminar",ranks)
    assert effects["damage_bonus"] == pytest.approx(0.06)
    assert talent_points_remaining(20,{nodes[0]["id"]:1}) == 2
