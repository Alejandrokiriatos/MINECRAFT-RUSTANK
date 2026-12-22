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

def test_learn_from_level_one(tmp_path):
    # Orden del propietario: las dos profesiones desde nivel 1, sin oro.
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9102, level=1, gold=0)
    learn_profession(db, hero, "desuello")
    learn_profession(db, hero, "peleteria")
    learn_profession(db, hero, "cocina")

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
                      {"id": "road_wolf", "zone": "aster", "rank": "normal"})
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
    for profession in ("herreria", "alquimia", "joyeria"):
        recipes = [r for r in RECIPES.values() if r["profession"] == profession]
        assert len(recipes) == 16
    # Peletería y Cocina tienen una receta extra por tramo con recurso de bestia.
    for profession in ("peleteria", "cocina"):
        recipes = [r for r in RECIPES.values() if r["profession"] == profession]
        assert len(recipes) == 20


def test_skinning_guide_and_beasts_per_region():
    from combat_data import ENEMIES, available_enemies
    from profession_data import SKINNING_YIELDS, beast_item_id
    from item_data import get_item
    # Toda bestia de la guía existe y su recurso también.
    for enemy_id, spec in SKINNING_YIELDS.items():
        assert enemy_id in ENEMIES, enemy_id
        assert get_item(spec["primary"]), enemy_id
    # Bestias nuevas: 4 por región, repartidas por nivel.
    new_beasts = [e for e in SKINNING_YIELDS
                  if get_item(beast_item_id(e))]
    assert len(new_beasts) == 16
    for tier in range(4):
        in_tier = [e for e in new_beasts
                   if SKINNING_YIELDS[e]["tier"] == tier]
        assert len(in_tier) == 4
    # Desde nivel 1 ya hay bestia despellejable en Explorar.
    level_one = dict(available_enemies(1))
    assert any(e in SKINNING_YIELDS for e in level_one)

def test_skinning_gives_beast_resource_and_rejects_humanoids(tmp_path):
    from database import GameDatabase
    from profession_data import beast_item_id
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9110, level=1, gold=0)
    learn_profession(db, hero, "desuello")
    # Un humanoide no se despelleja.
    register_skinning(db, hero["id"],
                      {"id": "caravan_thief", "zone": "aster", "rank": "normal"})
    view = professions_view(db, hero)
    assert not view["can_skin"] and view["skinning_pending"] is None
    assert len(view["skinning_guide"]) == 4
    assert all(g["beasts"] for g in view["skinning_guide"])
    # El zorro de ribera da su piel propia (con semilla que no sale vacía).
    register_skinning(db, hero["id"],
                      {"id": "river_fox", "zone": "aster", "rank": "normal"})
    view = professions_view(db, hero)
    assert view["can_skin"]
    assert view["skinning_pending"]["resource"] == "Piel de zorro de ribera"
    result = skin(db, hero, rng=random.Random(5))
    assert "Zorro de ribera" in result["message"]
    items = {r["item_id"]: r["quantity"]
             for r in db.get_items(hero["id"], "inventory")}
    assert items.get(beast_item_id("river_fox"), 0) >= 1

def test_skinning_skill_required_grows_with_beast(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    hero = make_hero(db, 9111, level=9, gold=0)
    learn_profession(db, hero, "desuello")
    register_skinning(db, hero["id"],
                      {"id": "quarry_bear", "zone": "aster", "rank": "normal"})
    with pytest.raises(ProfessionError):  # oso de fin de región: pide 57
        skin(db, hero, rng=random.Random(5))


def test_view_clara_para_jugador_con_recetas_nodos_y_bonos(tmp_path):
    import time
    from database import GameDatabase
    from profession_data import effect_summary
    from profession_system import active_buff_summary
    db = GameDatabase(tmp_path / "view.sqlite3"); db.initialize()
    hero = make_hero(db, 9111)
    learn_profession(db, hero, "mineria")
    learn_profession(db, hero, "herreria")
    view = professions_view(db, hero)
    mineria = next(p for p in view["professions"] if p["id"] == "mineria")
    herreria = next(p for p in view["professions"] if p["id"] == "herreria")
    assert mineria["tool_name"] == "Manos vacías" and mineria["tool_tier"] == 0
    assert mineria["tool_cost"]
    assert mineria["rank"] == "Aprendiz" and mineria["next_rank_cost"] == 50
    recipe = next(r for r in herreria["recipes"] if r["name"] == "Lingote cobrizo")
    assert recipe["product"]["name"] == "Lingote cobrizo"
    assert recipe["product"]["kind"] == "material"
    # Nodo disponible con color de subida y sin espera.
    node = next(n for n in view["nodes"]
                if n["profession"] == "mineria" and n["skill_required"] == 1)
    assert node["available"] and node["color"] == "naranja"
    assert node["color_icon"] == "🟠" and node["seconds_to_respawn"] == 0
    # Nodo agotado para este personaje: indica minutos restantes.
    # El estado global antiguo se conserva, pero ya no controla la vista.
    with db.connection() as conn:
        conn.execute(
            """INSERT INTO character_profession_node_state(
                   character_id,node_id,charges,respawn_at) VALUES(?,?,?,?)""",
            (hero["id"], node["id"], 0, time.time() + 125))
    view = professions_view(db, hero)
    node = next(n for n in view["nodes"] if n["id"] == node["id"])
    assert not node["available"]
    assert 1 <= node["seconds_to_respawn"] <= 126
    assert node["respawn_minutes"] == 3
    # Sin Desuello, el cadáver se muestra igual para invitar a aprenderlo.
    register_skinning(db, hero["id"],
                      {"id": "river_fox", "zone": "aster", "rank": "normal"})
    view = professions_view(db, hero)
    assert view["skinning_learned"] is False and view["can_skin"] is False
    assert view["skinning_pending"]["resource"] == "Piel de zorro de ribera"
    # Textos de consumibles y bonos activos visibles.
    assert effect_summary({"heal": 60}) == "cura 60 de salud"
    assert "+5 ataque" in effect_summary(
        {"buff_attack": 5, "buff_defense": 4, "minutes": 30})
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO character_buffs(character_id,buff_key,attack_bonus,"
            "defense_bonus,expires_at) VALUES(?,?,?,?,?)",
            (hero["id"], "elixir", 5, 4, time.time() + 600))
    buffs = active_buff_summary(db, hero["id"])
    assert buffs["attack_bonus"] == 5 and buffs["defense_bonus"] == 4
    view = professions_view(db, hero)
    assert view["active_buffs"]["attack_bonus"] == 5
    assert view["active_buffs"]["defense_bonus"] == 4
    assert view["active_buffs"]["minutes_left"] >= 1


def test_resumen_telegram_de_profesiones_explica_donde_jugar(tmp_path):
    import handlers
    from database import GameDatabase
    db = GameDatabase(tmp_path / "tg-prof.sqlite3"); db.initialize()
    hero = make_hero(db, 9112)
    learn_profession(db, hero, "alquimia")
    text = handlers._professions_text(db, hero)
    assert "Profesiones" in text and "Cocina" in text
    assert "Alquimia" in text and "Aprendiz" in text
    assert "Más → Profesiones" in text

def test_gather_nodes_are_individual_and_always_give_basic_material(tmp_path):
    from database import GameDatabase
    db = GameDatabase(tmp_path / "p.sqlite3"); db.initialize()
    first = make_hero(db, 9191)
    second = make_hero(db, 9192)
    learn_profession(db, first, "mineria")
    learn_profession(db, second, "mineria")
    node = next(n for n in NODES.values()
                if n["profession"] == "mineria" and n["tier"] == 0
                and n["skill_required"] == 1)

    # El mismo nodo no debe agotarse globalmente para el segundo jugador.
    first_result = gather(db, first, node["id"], rng=random.Random(7))
    second_result = gather(db, second, node["id"], rng=random.Random(7))
    assert first_result["items"]
    assert second_result["items"]

    item_id = material_id("mineria", 0, 0)
    first_inventory = {r["item_id"]: r["quantity"]
                       for r in db.get_items(first["id"], "inventory")}
    second_inventory = {r["item_id"]: r["quantity"]
                        for r in db.get_items(second["id"], "inventory")}
    assert first_inventory.get(item_id, 0) > 0
    assert second_inventory.get(item_id, 0) > 0

def test_inn_rest_heals_for_gold_and_refuses_free_heal_at_full_hp(tmp_path):
    from database import GameDatabase
    from game_service import rest_at_inn, ServiceError
    db = GameDatabase(tmp_path / "inn.sqlite3"); db.initialize()
    hero = make_hero(db, 9193, level=10, gold=1000)
    stats = db.get_character_stats(hero["id"])
    with db.connection() as conn:
        conn.execute("UPDATE character_stats SET hp=1 WHERE character_id=?",
                     (hero["id"],))
    result = rest_at_inn(db, 9193, hero["id"])
    assert result["hp"] == stats["max_hp"]
    assert result["cost"] == 50
    assert db.get_character( hero["id"], 9193)["gold"] == 950
    with pytest.raises(ServiceError):
        rest_at_inn(db, 9193, hero["id"])



def test_legacy_shared_node_state_is_preserved_when_migrating_to_personal_charges(tmp_path):
    import time
    from database import GameDatabase
    from profession_system import initialize_profession_schema
    db = GameDatabase(tmp_path / "legacy-nodes.sqlite3"); db.initialize()
    hero = make_hero(db, 9194)
    learn_profession(db, hero, "mineria")
    node = next(n for n in NODES.values() if n["profession"] == "mineria" and n["skill_required"] == 1)
    deadline = time.time() + 180
    with db.connection() as conn:
        conn.execute("INSERT INTO profession_node_state(node_id,charges,respawn_at) VALUES(?,?,?)", (node["id"], 0, deadline))
        initialize_profession_schema(conn)
    view = professions_view(db, hero)
    saved = next(n for n in view["nodes"] if n["id"] == node["id"])
    assert not saved["available"]
    assert saved["seconds_to_respawn"] > 0


def test_inn_does_not_heal_for_free_when_player_cannot_pay(tmp_path):
    from database import GameDatabase
    from game_service import rest_at_inn, ServiceError
    db = GameDatabase(tmp_path / "inn-poor.sqlite3"); db.initialize()
    hero = make_hero(db, 9195, level=10, gold=0)
    with db.connection() as conn:
        conn.execute("UPDATE character_stats SET hp=1 WHERE character_id=?", (hero["id"],))
    with pytest.raises(ServiceError, match="Necesitas 50 de oro"):
        rest_at_inn(db, 9195, hero["id"])
    updated = db.get_character(hero["id"], 9195)
    stats = db.get_character_stats(hero["id"])
    assert updated["gold"] == 0
    assert stats["hp"] < stats["max_hp"]


def test_professions_view_exposes_gather_and_skin_cooldowns(tmp_path):
    import time
    from database import GameDatabase
    from profession_data import GATHER_COOLDOWN_SECONDS
    db = GameDatabase(tmp_path / "cooldowns.sqlite3"); db.initialize()
    hero = make_hero(db, 9196)
    learn_profession(db, hero, "mineria")
    learn_profession(db, hero, "desuello")
    view = professions_view(db, hero)
    assert view["gather_cooldown"] == GATHER_COOLDOWN_SECONDS
    assert view["skin_cooldown_left"] == 0
    node = next(n for n in view["nodes"]
                if n["profession"] == "mineria" and n["skill_required"] == 1)
    assert node["ready"] is True and node["cooldown_left"] == 0
    gather(db, hero, node["id"], rng=random.Random(3))
    view = professions_view(db, hero)
    cooled = next(n for n in view["nodes"] if n["id"] == node["id"])
    # Aún quedan cargas, pero el siguiente intento debe esperar el enfriamiento.
    assert cooled["available"] is True and cooled["ready"] is False
    assert 1 <= cooled["cooldown_left"] <= GATHER_COOLDOWN_SECONDS
    assert cooled["charges_left"] == node["charges"] - 1
    with db.connection() as conn:
        conn.execute(
            "UPDATE character_professions SET last_gather_at=? "
            "WHERE character_id=? AND profession_id='mineria'",
            (time.time() - GATHER_COOLDOWN_SECONDS - 1, hero["id"]))
    view = professions_view(db, hero)
    cooled = next(n for n in view["nodes"] if n["id"] == node["id"])
    assert cooled["cooldown_left"] == 0 and cooled["ready"] is True
    # Desuello comparte el mecanismo y muestra su propia espera.
    register_skinning(db, hero["id"],
                      {"id": "road_wolf", "zone": "aster", "rank": "normal"})
    skin(db, hero, rng=random.Random(11))
    view = professions_view(db, hero)
    assert 1 <= view["skin_cooldown_left"] <= GATHER_COOLDOWN_SECONDS
