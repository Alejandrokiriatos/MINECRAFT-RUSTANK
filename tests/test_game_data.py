import unittest

from game_data import (
    CLASSES,
    FACTIONS,
    RACES,
    get_available_classes,
    get_class,
    get_race,
    is_class_compatible,
)


class GameDataTests(unittest.TestCase):
    def test_exactly_two_factions(self):
        self.assertEqual(set(FACTIONS), {"pacto", "legion"})

    def test_seven_unique_races_per_faction(self):
        for faction_id in FACTIONS:
            races = RACES[faction_id]
            self.assertEqual(len(races), 7)
            self.assertEqual(len({race["id"] for race in races}), 7)
        pacto_ids = {race["id"] for race in RACES["pacto"]}
        legion_ids = {race["id"] for race in RACES["legion"]}
        self.assertFalse(pacto_ids & legion_ids)

    def test_candidate_classes_have_unique_ids(self):
        self.assertGreaterEqual(len(CLASSES), 1)
        self.assertEqual(len(CLASSES), len({item["id"] for item in CLASSES}))

    def test_every_race_has_a_limited_compatible_class_list(self):
        all_class_ids = {item["id"] for item in CLASSES}
        for faction_id, races in RACES.items():
            for race in races:
                allowed = set(race["compatible_classes"])
                self.assertGreaterEqual(len(allowed), 4)
                self.assertLess(len(allowed), len(all_class_ids))
                self.assertTrue(allowed <= all_class_ids)
                self.assertEqual(
                    {item["id"] for item in get_available_classes(faction_id, race["id"])},
                    allowed,
                )

    def test_each_candidate_class_is_available_to_multiple_races(self):
        for item in CLASSES:
            compatible_count = sum(
                is_class_compatible(faction_id, race["id"], item["id"])
                for faction_id, races in RACES.items()
                for race in races
            )
            self.assertGreaterEqual(compatible_count, 2, item["id"])

    def test_compatibility_rejects_wrong_race_and_faction(self):
        self.assertTrue(is_class_compatible("pacto", "auralis", "bastion"))
        self.assertFalse(is_class_compatible("pacto", "auralis", "vinculador"))
        self.assertFalse(is_class_compatible("legion", "auralis", "bastion"))
        self.assertFalse(is_class_compatible("unknown", "unknown", "bastion"))

    def test_lookup_helpers(self):
        self.assertIsNotNone(get_race("pacto", "auralis"))
        self.assertIsNone(get_race("legion", "auralis"))
        self.assertIsNotNone(get_class("bastion"))
        self.assertIsNone(get_class("nonexistent"))


if __name__ == "__main__":
    unittest.main()


def test_every_level_offers_at_least_one_normal_enemy():
    from combat_data import available_enemies

    for level in range(1, 61):
        ranks = [
            enemy.get("rank", "normal")
            for _enemy_id, enemy in available_enemies(level)
        ]
        assert "normal" in ranks, f"nivel {level} sin enemigos normales: {ranks}"
