"""Profesiones: aprendizaje, farmeo, fabricación, consumibles y límites."""
import random

import pytest

from profession_data import NODES, PROFESSIONS, RECIPES, material_id
from profession_system import (
    ProfessionError, craft, forget_profession, gather, learn_profession,
    professions_view, register_skinning, skin, unlock_rank, use_consumable,
)

def make_hero(db, telegram_id=9101, level=10, gold=5000):
    db.upsert_user(telegram_id, f"prof{telegram_id}", "Prof")
    cid = db.create_character(telegram_id, f"Prof{telegram_id}", "pacto",
                              "auralis", "bastion")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=?, gold=? WHERE id=?",
                     (level, gold, cid))
    return db.get_character(cid, telegram_id)

def test_learn_max_two_and_cooking_free(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db)
    learn_profession(db, hero, "mineria")
    learn_profession(db, hero, "herreria")
    learn_profession(db, hero, "cocina")  # secundaria: no ocupa hueco
    with pytest.raises(ProfessionError):
        learn_profession(db, hero, "alquimia")
    forget_profession(db, hero["id"], "herreria")
    learn_profession(db, hero, "alquimia")

def test_learn_level_requirements(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9102, level=3)
    with pytest.raises(ProfessionError):
        learn_profession(db, hero, "mineria")

def test_gather_yield_cooldown_and_charges(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9103)
    learn_profession(db, hero, "mineria")
    node = next(n for n in NODES.values()
                if n["profession"] == "mineria" and n["tier"] == 0
                and n["skill_required"] == 1)
    result = gather(db, hero, node["id"], rng=random.Random(7))
    assert result["skill"] >= 1
    with pytest.raises(ProfessionError):  # enfriamiento entre intentos
        gather(db, hero, node["id"], rng=random.Random(7))

def test_gather_requires_profession_and_skill(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9104)
    node = next(iter(NODES.values()))
    with pytest.raises(ProfessionError):
        gather(db, hero, node["id"])
    learn_profession(db, hero, "mineria")
    hard = next(n for n in NODES.values()
                if n["profession"] == "mineria" and n["skill_required"] > 1)
    with pytest.raises(ProfessionError):
        gather(db, hero, hard["id"])

def test_craft_consumes_materials_and_gives_product(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9105)
    learn_profession(db, hero, "herreria")
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,10)",
            (hero["id"], material_id("mineria", 0, 0)))
    result = craft(db, hero, "receta_herreria_0_0", quantity=2,
                   rng=random.Random(3))
    assert result["product"]["quantity"] == 2
    items = {r["item_id"]: r["quantity"]
             for r in db.get_items(hero["id"], "inventory")}
    assert items[material_id("mineria", 0, 0)] == 6
    assert items["craft_lingote_0"] == 2

def test_craft_without_materials_fails(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9106)
    learn_profession(db, hero, "alquimia")
    with pytest.raises(ProfessionError):
        craft(db, hero, "receta_alquimia_0_0")

def test_skinning_after_victory(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9107)
    learn_profession(db, hero, "desuello")
    register_skinning(db, hero["id"],
                      {"id": "wolf", "zone": "aster", "rank": "normal"})
    result = skin(db, hero, rng=random.Random(11))
    assert "message" in result
    with pytest.raises(ProfessionError):  # un cadáver, una vez
        skin(db, hero, rng=random.Random(11))

def test_consumable_heals_and_buffs(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9108)
    with db.connection() as conn:
        conn.execute("UPDATE character_stats SET hp=10 WHERE character_id=?",
                     (hero["id"],))
        conn.execute(
            "INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)",
            (hero["id"], "craft_pocion_0"))
        conn.execute(
            "INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)",
            (hero["id"], "craft_elixir_0"))
    use_consumable(db, hero, "craft_pocion_0")
    assert db.get_character_stats(hero["id"])["hp"] > 10
    use_consumable(db, hero, "craft_elixir_0")
    from profession_system import active_buffs
    atk, dfn = active_buffs(db, hero["id"])
    assert atk > 0 and dfn > 0

def test_rank_unlock_costs_and_caps(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9109)
    learn_profession(db, hero, "mineria")
    with pytest.raises(ProfessionError):  # aún no llega a 75
        unlock_rank(db, hero["id"], "mineria")
    with db.connection() as conn:
        conn.execute(
            "UPDATE character_professions SET skill=75 WHERE character_id=?",
            (hero["id"],))
    unlock_rank(db, hero["id"], "mineria")
    view = professions_view(db, hero)
    mineria = next(p for p in view["professions"] if p["id"] == "mineria")
    assert mineria["cap"] == 150 and mineria["rank"] == "Oficial"

def test_catalog_complete():
    assert len(PROFESSIONS) == 8
    assert len(NODES) == 32
    for profession in ("herreria", "peleteria", "alquimia", "joyeria", "cocina"):
        recipes = [r for r in RECIPES.values() if r["profession"] == profession]
        assert len(recipes) == 16
