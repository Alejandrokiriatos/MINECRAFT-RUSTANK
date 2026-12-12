"""Auditoría de cobertura de botín y equipo; no altera recompensas del juego."""
from combat_data import ENEMIES
from item_data import ITEMS, STARTER_ITEMS
from quest_data import QUESTS


EXPECTED_UNSOURCED_ITEMS = {
    "iron_axe",
    "blue_wand",
    "scout_hood",
    "reinforced_coat",
    "warden_leggings",
    "iron_buckler",
    "herald_amulet",
    "storm_staff",
    "deepwood_bow",
    "sentinel_helm",
    "stoneguard_legs",
    "rune_buckler",
}


def _current_item_sources():
    combat_sources = {
        item_id
        for enemy in ENEMIES.values()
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
    assert len(ITEMS) == 107
    assert len(combat_sources) == 87
    assert len(quest_sources) == 45
    assert len(all_sources) == 95
    assert set(ITEMS) - all_sources == EXPECTED_UNSOURCED_ITEMS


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
        "normal": 25,
        "elite": 12,
        "boss": 5,
    }
    for rank, values in seen.items():
        minimum, maximum = expected_ranges[rank]
        assert min(values) >= minimum - 1e-9
        assert max(values) <= maximum + 1e-9


def test_current_regions_keep_documented_equipment_slot_gaps_visible():
    combat_sources, quest_sources, starter_sources = _current_item_sources()
    sourced = combat_sources | quest_sources | starter_sources
    regions = (
        ("aster", 1, 10, set()),
        ("nhalor", 11, 20, {"feet"}),
        ("orveth", 21, 30, {"feet", "offhand"}),
        ("vaelora", 31, 40, set()),
    )
    expected_counts = {"aster": 46, "nhalor": 16, "orveth": 16, "vaelora": 17}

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
