import unittest
from game_data import CLASSES, FACTIONS, RACES, get_class, get_race

class GameDataTests(unittest.TestCase):
    def test_exactly_two_factions(self):
        self.assertEqual(set(FACTIONS),{"pacto","legion"})

    def test_seven_unique_races_per_faction(self):
        for faction_id in FACTIONS:
            races=RACES[faction_id]
            self.assertEqual(len(races),7)
            self.assertEqual(len({race["id"] for race in races}),7)
        pacto_ids={race["id"] for race in RACES["pacto"]}
        legion_ids={race["id"] for race in RACES["legion"]}
        self.assertFalse(pacto_ids & legion_ids)

    def test_candidate_classes_have_unique_ids(self):
        self.assertGreaterEqual(len(CLASSES),1)
        self.assertEqual(len(CLASSES),len({item["id"] for item in CLASSES}))

    def test_lookup_helpers(self):
        self.assertIsNotNone(get_race("pacto","auralis"))
        self.assertIsNone(get_race("legion","auralis"))
        self.assertIsNotNone(get_class("bastion"))
        self.assertIsNone(get_class("nonexistent"))

if __name__=="__main__":
    unittest.main()
