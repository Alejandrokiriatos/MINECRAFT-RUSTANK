import tempfile
import unittest
from pathlib import Path
from database import GameDatabase

class DatabaseTests(unittest.TestCase):
    def test_creation_session_and_character_survive_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"game.sqlite3"
            db=GameDatabase(path); db.initialize()
            db.upsert_user(12345,"tester","Test")
            db.set_session(12345,"race",faction_id="pacto")
            db.set_session(12345,"class",race_id="auralis")
            db.set_session(12345,"name",class_id="bastion")
            session=db.get_session(12345)
            self.assertEqual(session["step"],"name")
            self.assertEqual(session["faction_id"],"pacto")
            self.assertEqual(session["race_id"],"auralis")
            self.assertEqual(session["class_id"],"bastion")
            character_id=db.create_character(12345,"Aurelio","pacto","auralis","bastion")
            character=GameDatabase(path).get_character(character_id,12345)
            self.assertEqual(character["name"],"Aurelio")
            self.assertEqual(character["level"],1)
            self.assertIsNone(GameDatabase(path).get_session(12345))

    def test_character_name_is_unique_case_insensitive(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=GameDatabase(Path(tmp)/"game.sqlite3"); db.initialize()
            db.upsert_user(1,None,"One"); db.upsert_user(2,None,"Two")
            db.create_character(1,"Aurelio","pacto","auralis","bastion")
            with self.assertRaises(Exception):
                db.create_character(2, "aurelio", "legion", "varkh", "bastion")

    def test_database_rejects_incompatible_race_and_class(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "game.sqlite3")
            db.initialize()
            db.upsert_user(77, "tester", "Tester")
            with self.assertRaises(ValueError):
                db.create_character(77, "WrongPath", "pacto", "auralis", "vinculador")

if __name__=="__main__":
    unittest.main()
