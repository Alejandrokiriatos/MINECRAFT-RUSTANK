import tempfile
import sqlite3
from concurrent.futures import ThreadPoolExecutor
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

    def test_character_creation_session_can_only_be_consumed_once_concurrently(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "single-create.sqlite3")
            db.initialize()
            telegram_id = 54321
            db.upsert_user(telegram_id, "creator", "Creator")
            db.set_session(telegram_id, "race", faction_id="pacto")
            db.set_session(telegram_id, "class", race_id="auralis")
            db.set_session(telegram_id, "name", class_id="bastion")

            def create():
                return db.create_character_from_session(
                    telegram_id, "Aurelio", "pacto", "auralis", "bastion"
                )

            with ThreadPoolExecutor(max_workers=8) as executor:
                results = list(executor.map(lambda _: create(), range(8)))

            created_ids = [character_id for character_id in results if character_id is not None]
            self.assertEqual(len(created_ids), 1)
            self.assertEqual(len(db.list_characters(telegram_id)), 1)
            self.assertIsNone(db.get_session(telegram_id))
            # El héroe ganador conserva su kit completo; las peticiones repetidas
            # no crean otros personajes ni duplican el inventario.
            self.assertEqual(len(db.get_items(created_ids[0])), 9)

    def test_character_creation_refuses_stale_or_mismatched_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "stale-create.sqlite3")
            db.initialize()
            telegram_id = 54322
            db.upsert_user(telegram_id, "creator", "Creator")
            db.set_session(telegram_id, "race", faction_id="pacto")
            db.set_session(telegram_id, "class", race_id="auralis")
            db.set_session(telegram_id, "name", class_id="bastion")

            result = db.create_character_from_session(
                telegram_id, "OtherFaction", "legion", "varkh", "bastion"
            )

            self.assertIsNone(result)
            self.assertEqual(db.list_characters(telegram_id), [])
            # Una solicitud incorrecta no consume la sesión válida del jugador.
            session = db.get_session(telegram_id)
            self.assertEqual(session["step"], "name")


    def test_initialize_writes_schema_version_after_creating_all_progress_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "versioned.sqlite3"
            db = GameDatabase(path)
            db.initialize()
            with sqlite3.connect(path) as conn:
                version = conn.execute(
                    "SELECT value FROM schema_meta WHERE key='schema_version'"
                ).fetchone()
                tables = {
                    row[0] for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }

            self.assertEqual(version[0], "1")
            self.assertTrue({
                "users", "characters", "character_stats", "quest_progress",
                "inventory", "bank_storage", "equipment", "active_battles",
                "character_talents", "daily_quest_progress",
            }.issubset(tables))

if __name__=="__main__":
    unittest.main()
