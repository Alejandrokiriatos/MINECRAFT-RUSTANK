"""Auditoría de cobertura de botín y equipo; ya no quedan objetos sin fuente."""
from combat_data import ENEMIES
from item_data import ITEMS, STARTER_ITEMS
from quest_data import QUESTS
from late_game_content import WORLD_BOSS_ENEMIES
from profession_data import PROFESSION_ITEMS, RECIPES


# Los doce objetos que estaban sin fuente se repartieron entre criaturas de Aster
# con botín temático y probabilidades dentro de los rangos ya auditados.
EXPECTED_UNSOURCED_ITEMS = set()


def _current_item_sources():
    combat_sources = {
        item_id
        for enemy in [*ENEMIES.values(), *WORLD_BOSS_ENEMIES.values()]
        for item_id, _chance in enemy.get("drops", [])
    }
    quest_sources = {
        item_id
        for quest in QUESTS.values()
        for item_id in quest.get("items", [])
    }
    starter_sources = set(STARTER_ITEMS)
    return combat_sources, quest_sources, starter_sources


def test_catalog_has_no_unknown_item_references_and_tracks_exact_orphans():
    combat_sources, quest_sources, starter_sources = _current_item_sources()
    all_sources = combat_sources | quest_sources | starter_sources

    assert all_sources <= set(ITEMS)
    # Los objetos de profesiones tienen fuente propia: farmeo y recetas.
    profession_sources = set(PROFESSION_ITEMS)
    assert {r["product_id"] for r in RECIPES.values()} <= profession_sources
    assert len(ITEMS) == 129 + len(profession_sources)
    assert len(combat_sources) == 121
    assert len(quest_sources) == 65
    assert len(all_sources) == 129
    assert set(ITEMS) - all_sources - profession_sources == EXPECTED_UNSOURCED_ITEMS


def test_all_enemy_drop_tables_leave_a_no_drop_window_and_stay_in_rank_ranges():
    expected_ranges = {
        "normal": (0.32, 0.50),
        "elite": (0.36, 0.47),
        "boss": (0.425, 0.475),
    }
    seen = {rank: [] for rank in expected_ranges}

    for enemy in ENEMIES.values():
        rank = enemy.get("rank", "normal")
        total = sum(float(chance) for _item_id, chance in enemy.get("drops", []))
        assert 0 < total < 1
        assert all(0 < float(chance) <= 1 for _item_id, chance in enemy.get("drops", []))
        seen[rank].append(total)

    assert {rank: len(values) for rank, values in seen.items()} == {
        "normal": 61,  # 41 previos + 20 criaturas de niveles 41–60
        "elite": 16,
        "boss": 5,
    }
    for rank, values in seen.items():
        minimum, maximum = expected_ranges[rank]
        assert min(values) >= minimum - 1e-9
        assert max(values) <= maximum + 1e-9


def test_six_regions_keep_documented_equipment_slot_gaps_visible():
    combat_sources, quest_sources, starter_sources = _current_item_sources()
    sourced = combat_sources | quest_sources | starter_sources
    regions = (
        ("aster", 1, 10, set()),
        ("nhalor", 11, 20, {"feet"}),
        ("orveth", 21, 30, {"feet", "offhand"}),
        ("vaelora", 31, 40, set()),
        ("cumbres", 41, 50, set()),
        ("trono", 51, 60, set()),
    )
    expected_counts = {
        "aster": 58, "nhalor": 16, "orveth": 16, "vaelora": 17,
        "cumbres": 11, "trono": 11,
    }

    for zone, minimum, maximum, missing_slots in regions:
        region_items = {
            item_id: item
            for item_id, item in ITEMS.items()
            if item_id in sourced and minimum <= int(item["level"]) <= maximum
        }
        assert len(region_items) == expected_counts[zone]
        actual_slots = {item["slot"] for item in region_items.values()}
        assert {"weapon", "head", "chest", "hands", "legs", "ring", "amulet"} <= actual_slots
        assert {slot for slot in {"feet", "offhand", "cloak"} if slot not in actual_slots} == missing_slots


def test_equipment_defense_audit_proves_full_gear_reduces_but_does_not_nullify_hits():
    """Compara la mejor defensa obtenible con la fórmula de mitigación actual."""
    from combat_data import ENEMIES, available_enemies
    from combat_engine import mitigate_incoming_damage
    from item_data import SLOTS

    checkpoints = (1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60)

    for level in checkpoints:
        reachable_item_ids = set(STARTER_ITEMS)
        for enemy in ENEMIES.values():
            if (
                int(enemy["level"]) <= level
                and level >= int(enemy.get("min_player_level", 1))
            ):
                reachable_item_ids.update(
                    item_id for item_id, _chance in enemy.get("drops", [])
                )
        for quest in QUESTS.values():
            if int(quest.get("level", 0)) <= level:
                reachable_item_ids.update(quest.get("items", []))

        best_defense_by_slot = []
        for slot in SLOTS:
            candidates = [
                ITEMS[item_id]
                for item_id in reachable_item_ids
                if item_id in ITEMS
                and ITEMS[item_id]["slot"] == slot
                and int(ITEMS[item_id]["level"]) <= level
            ]
            if candidates:
                best_defense_by_slot.append(
                    max(int(item["defense"]) for item in candidates)
                )

        base_defense = 3 + (level - 1)
        full_loadout_defense = base_defense + sum(best_defense_by_slot)
        enemy_spikes = [
            int(enemy["attack"])
            + 2
            + int(enemy.get("special_attack_bonus", 0))
            + int(enemy.get("enrage_bonus", 0))
            for _enemy_id, enemy in available_enemies(level)
        ]
        assert enemy_spikes, f"No hay encuentros disponibles en nivel {level}"
        worst_enemy_spike = max(enemy_spikes)

        base_damage = mitigate_incoming_damage(worst_enemy_spike, base_defense)
        geared_damage = mitigate_incoming_damage(
            worst_enemy_spike, full_loadout_defense
        )
        assert 1 < geared_damage < worst_enemy_spike
        assert geared_damage < base_damage
