from combat_balance_simulation import (
    _simulate_battle,
    _earliest_enemy_level,
    _quest_reward_item_ids,
    _quest_unlock_level,
    _reachable_item_ids,
    build_loadouts,
    run_combat_balance_audit,
)
from item_data import get_starter_items_for_class, get_item
from combat_data import available_enemies


def test_simulation_loadouts_only_include_items_allowed_by_level():
    classes = (
        "bastion", "juramentado", "rastreador", "duelista", "luminar",
        "tempestario", "arcanista", "vinculador", "guardaverde", "sepulcral",
    )
    for level in (1, 5, 10, 20, 30, 40, 45, 50, 55, 60):
        for class_id in classes:
            loadouts = build_loadouts(level, class_id)
            assert all(
                get_item(item_id)["level"] <= level
                for item_ids in loadouts.values()
                for item_id in item_ids
            )
            assert set(loadouts["kit_inicial"]) == set(
                get_starter_items_for_class(class_id)
            )
            guaranteed_sources = (
                set(get_starter_items_for_class(class_id))
                | _quest_reward_item_ids(level)
            )
            assert set(loadouts["recompensas_mision"]).issubset(
                guaranteed_sources
            )
            assert len(loadouts["mejor_parcial_3"]) == min(
                3, len(loadouts["mejor_disponible"])
            )
            assert len(loadouts["mejor_parcial_6"]) == min(
                6, len(loadouts["mejor_disponible"])
            )
            assert set(loadouts["mejor_parcial_3"]).issubset(
                set(loadouts["mejor_disponible"])
            )
            assert set(loadouts["mejor_parcial_6"]).issubset(
                set(loadouts["mejor_disponible"])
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
        levels=(5,),
        seed=54321,
    )

    assert set(report["by_class"]) == {
        "bastion", "juramentado", "rastreador", "duelista", "luminar",
        "tempestario", "arcanista", "vinculador", "guardaverde", "sepulcral",
    }
    for loadouts in report["by_class"].values():
        assert set(loadouts) == {
            "sin_equipo",
            "kit_inicial",
            "recompensas_mision",
            "mejor_parcial_3",
            "mejor_parcial_6",
            "mejor_disponible",
        }
    assert any(
        key.endswith(":boss")
        for key in report["by_class_rank"]
    )
    assert "kit_inicial:nivel_5" in report["by_level"]
    assert "recompensas_mision:nivel_5" in report["by_level"]



def test_combat_audit_reports_duration_for_every_class_and_enemy_rank():
    report = run_combat_balance_audit(
        trials=2,
        levels=(1, 10),
        seed=24680,
    )

    for class_id, loadouts in report["by_class"].items():
        for loadout_name, result in loadouts.items():
            assert result["avg_turns"] is not None
            assert result["avg_turns"] > 0
            assert result["avg_turns"] >= (
                result["avg_turns_on_wins"] or 0
            )
            for rank in ("normal", "elite", "boss"):
                key = f"{class_id}:{loadout_name}:{rank}"
                rank_result = report["by_class_rank"].get(key)
                if rank_result is None:
                    continue
                assert rank_result["avg_turns"] > 0
                assert rank_result["battles"] > 0


def test_quest_item_rewards_respect_prerequisites_and_enemy_availability():
    assert _earliest_enemy_level("saltcrawler") == 21
    assert _quest_unlock_level("saltcrawlers_26") >= 22

    # Al empezar un nivel solo cuentan recompensas de niveles anteriores:
    # incluir las del mismo nivel equiparía antes del combate el objeto que
    # entrega ese propio tramo.
    level_one = _quest_reward_item_ids(1)
    assert "wolf_pelt_boots" not in level_one
    assert "bandit_sabre" not in level_one
    assert "beetle_shell_vest" not in level_one

    level_two = _quest_reward_item_ids(2)
    assert "wolf_pelt_boots" in level_two
    assert "bandit_sabre" in level_two
    assert "beetle_shell_vest" not in level_two

    assert "beetle_shell_vest" in _quest_reward_item_ids(3)
    # La coraza del Centinela no puede estar equipada contra el propio
    # Centinela en nivel 5; entra en el perfil desde el nivel siguiente.
    assert "treaty_sentinel_plate" not in _quest_reward_item_ids(5)
    assert "treaty_sentinel_plate" in _quest_reward_item_ids(6)
    assert "gem_of_first_route" not in _quest_reward_item_ids(10)
    assert "gem_of_first_route" in _quest_reward_item_ids(11)

def test_simulation_does_not_assume_old_region_drops_are_farmable():
    for level in (11, 21, 31):
        accessible_drops = {
            item_id
            for _enemy_id, enemy in available_enemies(level)
            for item_id, _chance in enemy.get("drops", [])
        }
        for class_id in ("bastion", "luminar", "arcanista"):
            expected = (
                set(get_starter_items_for_class(class_id))
                | _quest_reward_item_ids(level)
                | accessible_drops
            )
            assert _reachable_item_ids(level, class_id) == expected

def test_juramentado_initial_kit_keeps_healing_and_boss_damage_viable():
    report = run_combat_balance_audit(
        trials=32,
        class_ids=("juramentado",),
        loadout_names=("kit_inicial",),
        seed=20261212,
    )
    boss = report["by_class_rank"]["juramentado:kit_inicial:boss"]
    overall = report["by_class"]["juramentado"]["kit_inicial"]

    assert boss["win_rate_pct"] >= 35.0
    assert overall["avg_healing_per_battle"] >= 30.0


def test_print_report_includes_mission_rewards_and_turn_headers(capsys):
    from combat_balance_simulation import print_report

    report = run_combat_balance_audit(
        trials=1,
        levels=(1,),
        class_ids=("bastion",),
        loadout_names=("recompensas_mision",),
        seed=7,
    )
    print_report(report)
    output = capsys.readouterr().out
    assert "bastion | recompensas_mision" in output
    assert "TURNOS-VIC.-NORMALES" in output
    assert "VICTORIA-NORMALES" not in output
