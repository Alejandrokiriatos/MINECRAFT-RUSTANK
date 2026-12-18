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
            self.assertEqual(GameDatabase(path).get_session(12345)["step"], "idle")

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
            self.assertEqual(db.get_session(telegram_id)["step"], "idle")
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

            self.assertEqual(version[0], "11")
            self.assertTrue({
                "users", "characters", "character_stats", "quest_progress",
                "inventory", "bank_storage", "equipment", "active_battles",
                "character_talents", "daily_quest_progress", "friendships", "referral_codes",
                "referrals", "game_groups", "game_group_members", "game_group_invites",
                "market_listings", "market_transactions", "dungeon_runs", "dungeon_run_members",
                "game_group_messages", "game_guilds", "game_guild_members", "game_guild_invites", "game_guild_messages",
                "market_npc_orders", "market_npc_sales", "game_guild_contributions",
                "game_guild_bank_items", "game_guild_bank_log", "game_guild_events",
                "game_guild_event_participants",
            }.issubset(tables))

    def test_legacy_schema_migration_preserves_character_inventory_bank_and_quests(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "legacy-progress.sqlite3"
            db = GameDatabase(path)
            db.initialize()
            telegram_id = 78123
            db.upsert_user(telegram_id, "legacy_player", "Legacy Player")
            character_id = db.create_character(
                telegram_id, "LegacyHero", "pacto", "auralis", "bastion"
            )
            self.assertTrue(db.add_item(character_id, "aster_blade", 1))
            self.assertTrue(db.move_item(character_id, "aster_blade", 1, True))
            self.assertTrue(db.start_quest(character_id, "caravana_01"))
            with db.connection() as conn:
                conn.execute(
                    "UPDATE character_stats SET hp=73 WHERE character_id=?",
                    (character_id,),
                )
                # Simula una versión antigua anterior a contratos diarios,
                # talentos persistentes y al marcador de esquema.
                conn.execute("DROP TABLE daily_quest_progress")
                conn.execute("DROP TABLE character_talents")
                conn.execute("DROP TABLE schema_meta")

            migrated = GameDatabase(path)
            migrated.initialize()

            hero = migrated.get_character(character_id, telegram_id)
            quest = migrated.get_quest(character_id, "caravana_01")
            stats = migrated.get_character_stats(character_id)
            bank_items = migrated.get_items(character_id, "bank_storage")
            with sqlite3.connect(path) as conn:
                version = conn.execute(
                    "SELECT value FROM schema_meta WHERE key='schema_version'"
                ).fetchone()
                tables = {
                    row[0] for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }

            self.assertEqual(hero["name"], "LegacyHero")
            self.assertEqual(stats["hp"], 73)
            self.assertEqual(quest["status"], "active")
            self.assertEqual(bank_items, [{"item_id": "aster_blade", "quantity": 1}])
            self.assertIn(
                {"item_id": "rusty_sword", "quantity": 1},
                migrated.get_items(character_id),
            )
            self.assertEqual(version[0], "11")
            self.assertIn("daily_quest_progress", tables)
            self.assertIn("character_talents", tables)


    def test_account_report_contains_all_character_data_and_activity_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "account-report.sqlite3")
            db.initialize()
            telegram_id = 90123
            db.upsert_user(telegram_id, "reporter", "Report Player")
            character_id = db.create_character(
                telegram_id, "ReportHero", "pacto", "auralis", "bastion"
            )
            db.add_item(character_id, "aster_blade", 2)
            db.start_quest(character_id, "caravana_01")
            db.assign_daily_quest(
                character_id, "2026-12-12", "daily_report", "wolf", 2, 10, 5, None
            )
            report = db.get_accounts_report()

            self.assertEqual(len(report), 1)
            account = report[0]
            self.assertEqual(account["telegram_id"], telegram_id)
            self.assertEqual(account["username"], "reporter")
            self.assertEqual(account["character_count"], 1)
            self.assertEqual(len(account["characters"]), 1)
            hero = account["characters"][0]
            self.assertEqual(hero["name"], "ReportHero")
            self.assertEqual(hero["level"], 1)
            self.assertIsNotNone(hero["stats"])
            self.assertTrue(any(
                item["item_id"] == "aster_blade" and item["quantity"] == 2
                for item in hero["inventory"]
            ))
            self.assertTrue(any(
                event["event_type"] == "character_created"
                for event in hero["activity"]
            ))
            self.assertTrue(any(
                event["event_type"] == "daily_quest_started"
                for event in hero["activity"]
            ))
            self.assertTrue(any(
                event["event_type"] == "account_registered"
                for event in account["activity"]
            ))
            self.assertGreaterEqual(
                len(db.get_account_activity(telegram_id)), 2
            )

    def test_account_seen_activity_is_not_written_for_every_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "account-seen.sqlite3")
            db.initialize()
            telegram_id = 90124
            db.upsert_user(telegram_id, "active_user", "Active User")

            for _ in range(10):
                db.upsert_user(telegram_id, "active_user", "Active User")

            events = db.get_account_activity(telegram_id)
            self.assertEqual(
                sum(event["event_type"] == "account_seen" for event in events), 0
            )

    def test_restarting_battle_is_logged_as_started_not_finished(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "battle-history.sqlite3")
            db.initialize()
            telegram_id = 90125
            db.upsert_user(telegram_id, "fighter", "Fighter")
            character_id = db.create_character(
                telegram_id, "BattleHero", "pacto", "auralis", "bastion"
            )

            self.assertTrue(db.start_battle(character_id, "wolf", 20))
            with db.connection() as conn:
                conn.execute(
                    "UPDATE active_battles SET status='won',finished_at=CURRENT_TIMESTAMP "
                    "WHERE character_id=?",
                    (character_id,),
                )
            self.assertTrue(db.start_battle(character_id, "boar", 25))

            events = db.get_account_activity(telegram_id)
            event_types = [event["event_type"] for event in events]
            self.assertEqual(event_types.count("battle_started"), 2)
            self.assertEqual(event_types.count("battle_finished"), 1)

    def test_cancel_session_preserves_reusable_menu_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "persistent-menu.sqlite3")
            db.initialize()
            telegram_id = 54324
            db.upsert_user(telegram_id, "menu_user", "Menu User")
            db.set_session_menu_message(telegram_id, -100321, 654)
            db.begin_character_creation(telegram_id)
            db.set_session_menu_message(telegram_id, -100321, 654)

            db.cancel_session(telegram_id)

            session = db.get_session(telegram_id)
            self.assertEqual(session["step"], "idle")
            self.assertIsNone(session["faction_id"])
            self.assertEqual(session["menu_chat_id"], -100321)
            self.assertEqual(session["menu_message_id"], 654)

    def test_begin_character_creation_clears_previous_choices_and_menu_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "restart-creation.sqlite3")
            db.initialize()
            telegram_id = 54323
            db.upsert_user(telegram_id, "creator", "Creator")
            db.set_session(telegram_id, "race", faction_id="pacto")
            db.set_session(telegram_id, "class", race_id="auralis")
            db.set_session(telegram_id, "name", class_id="bastion")
            db.set_session_menu_message(telegram_id, -100123, 987)

            db.begin_character_creation(telegram_id)

            session = db.get_session(telegram_id)
            self.assertEqual(session["step"], "faction")
            self.assertIsNone(session["faction_id"])
            self.assertIsNone(session["race_id"])
            self.assertIsNone(session["class_id"])
            self.assertIsNone(session["menu_chat_id"])
            self.assertIsNone(session["menu_message_id"])

    def test_creation_step_can_only_be_advanced_once_under_concurrent_faction_clicks(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = GameDatabase(Path(tmp) / "atomic-creation.sqlite3")
            db.initialize()
            telegram_id = 65432
            db.upsert_user(telegram_id, "creator", "Creator")
            db.begin_character_creation(telegram_id)
            db.set_session_menu_message(telegram_id, -10065432, 432)

            def choose(faction_id):
                return db.advance_creation_session(
                    telegram_id, "faction", "race",
                    faction_id=faction_id, chat_id=-10065432, message_id=432,
                )

            with ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(choose, ("pacto", "legion")))

            self.assertEqual(sum(bool(result) for result in results), 1)
            session = db.get_session(telegram_id)
            self.assertEqual(session["step"], "race")
            self.assertIn(session["faction_id"], {"pacto", "legion"})
            self.assertEqual(session["menu_chat_id"], -10065432)
            self.assertEqual(session["menu_message_id"], 432)


if __name__=="__main__":
    unittest.main()
