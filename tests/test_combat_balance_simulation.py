from combat_balance_simulation import (
    build_loadouts,
    run_combat_balance_audit,
)


def test_simulation_loadouts_only_include_items_allowed_by_level():
    for level in (1, 5, 10, 20, 30, 40):
        for item_ids in build_loadouts(level).values():
            assert all(
                __import__("item_data").ITEMS[item_id]["level"] <= level
                for item_id in item_ids
            )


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
