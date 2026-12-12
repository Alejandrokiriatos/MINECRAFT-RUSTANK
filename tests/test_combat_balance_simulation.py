from combat_balance_simulation import (
    _simulate_battle,
    build_loadouts,
    run_combat_balance_audit,
)
from item_data import get_starter_items_for_class, get_item


def test_simulation_loadouts_only_include_items_allowed_by_level():
    classes = (
        "bastion", "juramentado", "rastreador", "duelista", "luminar",
        "tempestario", "arcanista", "vinculador", "guardaverde", "sepulcral",
    )
    for level in (1, 5, 10, 20, 30, 40):
        for class_id in classes:
            loadouts = build_loadouts(level, class_id)
            assert all(
                get_item(item_id)["level"] <= level
                for item_ids in loadouts.values()
                for item_id in item_ids
            )
            assert set(get_starter_items_for_class(class_id)).issubset(
                set(get_starter_items_for_class(class_id))
            )
            assert loadouts["kit_inicial"] == [
                next(
                    item_id
                    for item_id in get_starter_items_for_class(class_id)
                    if get_item(item_id)["slot"] == slot
                )
                for slot in dict.fromkeys(
                    get_item(item_id)["slot"]
                    for item_id in get_starter_items_for_class(class_id)
                )
            ]


def test_combat_audit_runs_the_real_engine_deterministically():
    options = {
        "trials": 2,
        "levels": (1,),
        "class_ids": ("luminar",),
        "loadout_names": ("sin_equipo",),
        "seed": 12345,
    }
    first = run_combat_balance_audit(**options)
    second = run_combat_balance_audit(**options)

    assert first == second
    assert first["encounter_count"] > 0
    result = first["by_loadout"]["sin_equipo"]
    assert result["battles"] == first["encounter_count"]
    assert result["wins"] + result["defeats"] + result["timeouts"] == result["battles"]
    assert len(first["weakest_scenarios"]) > 0


def test_simulation_accumulates_healing_across_all_turns(monkeypatch):
    ability = {
        "id": "test_heal",
        "name": "Prueba curativa",
        "multiplier": 1.0,
        "heal": 10,
        "shield": 0,
        "pierce": 0,
        "cooldown": 1,
    }
    profile = {
        "attack": 1,
        "defense": 0,
        "max_hp": 100,
        "abilities": [ability],
        "talent_effects": {},
        "racial_effects": {},
    }
    monkeypatch.setattr(
        "combat_balance_simulation.choose_simulation_action",
        lambda battle, enemy, current_profile: "test_heal",
    )
    result = _simulate_battle(
        profile,
        {"hp": 10000, "attack": 1, "defense": 0},
        seed=10,
        max_rounds=3,
        initial_hp=50,
    )
    assert result["outcome"] == "timeout"
    assert result["recovered_health"] == 30
    assert result["incoming_damage"] > 0


def test_combat_audit_includes_all_ten_classes_and_equipment_scenarios():
    report = run_combat_balance_audit(
        trials=1,
        levels=(1,),
        seed=54321,
    )

    assert set(report["by_class"]) == {
        "bastion", "juramentado", "rastreador", "duelista", "luminar",
        "tempestario", "arcanista", "vinculador", "guardaverde", "sepulcral",
    }
    for loadouts in report["by_class"].values():
        assert set(loadouts) == {
            "sin_equipo", "kit_inicial", "mejor_disponible"
        }
    assert any(
        key.endswith(":boss")
        for key in report["by_class_rank"]
    )
