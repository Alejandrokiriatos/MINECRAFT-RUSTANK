"""Persistencia SQLite con operaciones pequeñas y transacciones."""
from __future__ import annotations
import sqlite3
import random
import time
from contextlib import contextmanager
from pathlib import Path

from game_data import is_class_compatible
from talent_data import get_talent_definition, talent_points_for_level, get_class_talents
from profession_data import (PROFESSIONS, RESOURCE_NODES, REGIONS,
                              profession_xp_needed)
from typing import Any, Iterator

class GameDatabase:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 30000")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS characters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    faction_id TEXT NOT NULL, race_id TEXT NOT NULL, class_id TEXT NOT NULL,
                    level INTEGER NOT NULL DEFAULT 1 CHECK(level BETWEEN 1 AND 60),
                    xp INTEGER NOT NULL DEFAULT 0 CHECK(xp >= 0),
                    gold INTEGER NOT NULL DEFAULT 0 CHECK(gold >= 0),
                    location_id TEXT NOT NULL DEFAULT 'refugio_inicial',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_characters_owner ON characters(telegram_id);
                CREATE TABLE IF NOT EXISTS creation_sessions (
                    telegram_id INTEGER PRIMARY KEY, faction_id TEXT, race_id TEXT, class_id TEXT,
                    step TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, telegram_id INTEGER,
                    event TEXT NOT NULL, details TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS character_stats (
                    character_id INTEGER PRIMARY KEY,
                    hp INTEGER NOT NULL DEFAULT 100,
                    max_hp INTEGER NOT NULL DEFAULT 100,
                    attack INTEGER NOT NULL DEFAULT 10,
                    defense INTEGER NOT NULL DEFAULT 3,
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS quest_progress (
                    character_id INTEGER NOT NULL,
                    quest_id TEXT NOT NULL,
                    stage INTEGER NOT NULL DEFAULT 0,
                    progress INTEGER NOT NULL DEFAULT 0 CHECK(progress >= 0),
                    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','completed')),
                    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    completed_at TEXT,
                    PRIMARY KEY(character_id, quest_id),
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS inventory (
                    character_id INTEGER NOT NULL, item_id TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity > 0),
                    PRIMARY KEY(character_id, item_id),
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS bank_storage (
                    character_id INTEGER NOT NULL, item_id TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity > 0),
                    PRIMARY KEY(character_id, item_id),
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS equipment (
                    character_id INTEGER NOT NULL, slot TEXT NOT NULL, item_id TEXT NOT NULL,
                    PRIMARY KEY(character_id, slot),
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS active_battles (
                    character_id INTEGER PRIMARY KEY, enemy_id TEXT NOT NULL,
                    enemy_hp INTEGER NOT NULL CHECK(enemy_hp >= 0),
                    player_hp INTEGER NOT NULL CHECK(player_hp >= 0),
                    round INTEGER NOT NULL DEFAULT 1 CHECK(round >= 1),
                    status TEXT NOT NULL CHECK(status IN ('active','won','defeated','fled')),
                    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, finished_at TEXT,
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS character_talents (
                    character_id INTEGER NOT NULL,
                    branch_id TEXT NOT NULL CHECK(branch_id IN ('combat','expedition')),
                    talent_id TEXT NOT NULL,
                    rank INTEGER NOT NULL CHECK(rank BETWEEN 1 AND 5),
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(character_id, branch_id, talent_id),
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS character_professions (
                    character_id INTEGER NOT NULL,
                    profession_id TEXT NOT NULL,
                    skill_level INTEGER NOT NULL DEFAULT 1 CHECK(skill_level BETWEEN 1 AND 300),
                    xp INTEGER NOT NULL DEFAULT 0 CHECK(xp >= 0),
                    learned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(character_id, profession_id),
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS profession_resource_nodes (
                    node_id TEXT PRIMARY KEY,
                    profession_id TEXT NOT NULL,
                    region_id TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    required_skill INTEGER NOT NULL CHECK(required_skill BETWEEN 1 AND 300),
                    profession_xp INTEGER NOT NULL CHECK(profession_xp >= 0),
                    min_yield INTEGER NOT NULL CHECK(min_yield > 0),
                    max_yield INTEGER NOT NULL CHECK(max_yield >= min_yield),
                    respawn_seconds INTEGER NOT NULL CHECK(respawn_seconds > 0),
                    available_at INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS daily_quest_progress (
                    character_id INTEGER NOT NULL,
                    day_key TEXT NOT NULL,
                    quest_id TEXT NOT NULL,
                    enemy_id TEXT NOT NULL,
                    target_count INTEGER NOT NULL CHECK(target_count > 0),
                    progress INTEGER NOT NULL DEFAULT 0 CHECK(progress >= 0),
                    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','completed')),
                    xp_reward INTEGER NOT NULL CHECK(xp_reward >= 0),
                    gold_reward INTEGER NOT NULL CHECK(gold_reward >= 0),
                    item_reward TEXT,
                    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    claimed_at TEXT,
                    PRIMARY KEY(character_id, day_key),
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
                );
            """)
            # Migración segura para bases de datos creadas antes de introducir oro.
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(characters)").fetchall()}
            if "gold" not in columns:
                conn.execute("ALTER TABLE characters ADD COLUMN gold INTEGER NOT NULL DEFAULT 0 CHECK(gold >= 0)")
            quest_columns = {row["name"] for row in conn.execute("PRAGMA table_info(quest_progress)").fetchall()}
            if "progress" not in quest_columns:
                conn.execute("ALTER TABLE quest_progress ADD COLUMN progress INTEGER NOT NULL DEFAULT 0 CHECK(progress >= 0)")

            stats_columns = {row["name"] for row in conn.execute("PRAGMA table_info(character_stats)").fetchall()}
            if "growth_level" not in stats_columns:
                conn.execute("ALTER TABLE character_stats ADD COLUMN growth_level INTEGER NOT NULL DEFAULT 1")
            existing = conn.execute(
                """SELECT cs.character_id, c.level FROM character_stats cs
                   JOIN characters c ON c.id=cs.character_id
                   WHERE cs.growth_level < c.level"""
            ).fetchall()
            for row in existing:
                self._apply_level_growth(conn, int(row["character_id"]), int(row["level"]))
            for node in RESOURCE_NODES:
                conn.execute(
                    """INSERT OR IGNORE INTO profession_resource_nodes(
                        node_id,profession_id,region_id,display_name,item_id,required_skill,
                        profession_xp,min_yield,max_yield,respawn_seconds,available_at
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,0)""",
                    (node["id"], node["profession_id"], node["region_id"], node["name"],
                     node["item_id"], node["required_skill"], node["profession_xp"],
                     node["min_yield"], node["max_yield"], node["respawn_seconds"]),
                )

    @staticmethod
    def _apply_level_growth(conn: sqlite3.Connection, character_id: int, target_level: int) -> None:
        """Aplica una sola vez los atributos ganados al subir de nivel."""
        stats = conn.execute(
            "SELECT hp,max_hp,attack,defense,growth_level FROM character_stats WHERE character_id=?",
            (character_id,),
        ).fetchone()
        if not stats:
            return
        target_level = min(60, max(1, int(target_level)))
        delta = target_level - int(stats["growth_level"])
        if delta <= 0:
            return
        hp_gain = delta * 18
        conn.execute(
            """UPDATE character_stats
               SET max_hp=max_hp+?,
                   hp=MIN(max_hp+?,hp+?),
                   attack=attack+?,
                   defense=defense+?,
                   growth_level=?
               WHERE character_id=?""",
            (hp_gain, hp_gain, hp_gain, delta * 2, delta, target_level, character_id),
        )

    def upsert_user(self, telegram_id: int, username: str | None, first_name: str | None) -> None:
        with self.connection() as conn:
            conn.execute("""INSERT INTO users(telegram_id, username, first_name) VALUES(?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET username=excluded.username,
                first_name=excluded.first_name, last_seen_at=CURRENT_TIMESTAMP""",
                (telegram_id, username, first_name))

    def set_session(self, telegram_id: int, step: str, faction_id: str | None = None,
                    race_id: str | None = None, class_id: str | None = None) -> None:
        with self.connection() as conn:
            conn.execute("""INSERT INTO creation_sessions(telegram_id, faction_id, race_id, class_id, step)
                VALUES(?, ?, ?, ?, ?) ON CONFLICT(telegram_id) DO UPDATE SET
                faction_id=COALESCE(excluded.faction_id, creation_sessions.faction_id),
                race_id=COALESCE(excluded.race_id, creation_sessions.race_id),
                class_id=COALESCE(excluded.class_id, creation_sessions.class_id),
                step=excluded.step, updated_at=CURRENT_TIMESTAMP""",
                (telegram_id, faction_id, race_id, class_id, step))

    def get_session(self, telegram_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM creation_sessions WHERE telegram_id=?", (telegram_id,)).fetchone()
            return dict(row) if row else None

    def cancel_session(self, telegram_id: int) -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM creation_sessions WHERE telegram_id=?", (telegram_id,))

    def create_character(self, telegram_id: int, name: str, faction_id: str, race_id: str, class_id: str) -> int:
        if not is_class_compatible(faction_id, race_id, class_id):
            raise ValueError("La clase no es compatible con la raza y facción seleccionadas")
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.execute("""INSERT INTO characters(telegram_id, name, faction_id, race_id, class_id)
                VALUES(?, ?, ?, ?, ?)""", (telegram_id, name, faction_id, race_id, class_id))
            character_id = int(cursor.lastrowid)
            conn.execute("INSERT INTO character_stats(character_id) VALUES(?)", (character_id,))
            conn.execute("DELETE FROM creation_sessions WHERE telegram_id=?", (telegram_id,))
            conn.execute("INSERT INTO audit_log(telegram_id, event, details) VALUES(?, 'character_created', ?)",
                         (telegram_id, f"character_id={character_id}"))
            return character_id

    def get_character(self, character_id: int, telegram_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM characters WHERE id=? AND telegram_id=?",
                               (character_id, telegram_id)).fetchone()
            return dict(row) if row else None

    def list_characters(self, telegram_id: int) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM characters WHERE telegram_id=? ORDER BY created_at, id",
                                (telegram_id,)).fetchall()
            return [dict(row) for row in rows]

    def get_quest(self, character_id: int, quest_id: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM quest_progress WHERE character_id=? AND quest_id=?",
                               (character_id, quest_id)).fetchone()
            return dict(row) if row else None

    def start_quest(self, character_id: int, quest_id: str) -> bool:
        with self.connection() as conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO quest_progress(character_id, quest_id, stage, status) VALUES(?, ?, 0, 'active')",
                (character_id, quest_id),
            )
            return cursor.rowcount == 1

    def set_quest_stage(self, character_id: int, quest_id: str, stage: int) -> bool:
        with self.connection() as conn:
            cursor = conn.execute(
                "UPDATE quest_progress SET stage=?, started_at=started_at WHERE character_id=? AND quest_id=? AND status='active'",
                (stage, character_id, quest_id),
            )
            return cursor.rowcount == 1

    def complete_quest(
        self, character_id: int, quest_id: str, xp_reward: int, gold_reward: int,
        item_rewards: list[str] | None = None,
    ) -> bool:
        """Marca y paga una misión y sus objetos en una transacción idempotente."""
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.execute(
                "UPDATE quest_progress SET status='completed', completed_at=CURRENT_TIMESTAMP "
                "WHERE character_id=? AND quest_id=? AND status='active'",
                (character_id, quest_id),
            )
            if cursor.rowcount != 1:
                return False
            row = conn.execute("SELECT level, xp FROM characters WHERE id=?", (character_id,)).fetchone()
            if not row:
                raise ValueError("Personaje inexistente")
            level, xp = int(row["level"]), int(row["xp"]) + xp_reward
            # Curva provisional de prueba, no definitiva: se calibrará antes de abrir el juego.
            while level < 60:
                needed = 100 + (level - 1) * 45 + (level - 1) ** 2 * 8
                if xp < needed:
                    break
                xp -= needed
                level += 1
            conn.execute("UPDATE characters SET level=?, xp=?, gold=gold+? WHERE id=?",
                         (level, xp, gold_reward, character_id))
            self._apply_level_growth(conn, character_id, level)
            for item_id in item_rewards or []:
                conn.execute(
                    """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)
                       ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+1""",
                    (character_id, item_id),
                )
            conn.execute("INSERT INTO audit_log(event, details) VALUES('quest_completed', ?)",
                         (f"character_id={character_id};quest_id={quest_id};xp={xp_reward};gold={gold_reward};items={','.join(item_rewards or [])}",))
            return True


    # --- Inventario, banco y equipo ---
    def add_item(self, character_id: int, item_id: str, quantity: int = 1, destination: str = "inventory") -> bool:
        if quantity <= 0 or destination not in ("inventory", "bank_storage"):
            return False
        with self.connection() as conn:
            if not conn.execute("SELECT 1 FROM characters WHERE id=?", (character_id,)).fetchone():
                return False
            table = destination
            conn.execute(
                f"INSERT INTO {table}(character_id,item_id,quantity) VALUES(?,?,?) "
                "ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+excluded.quantity",
                (character_id, item_id, quantity),
            )
            return True

    def get_items(self, character_id: int, location: str = "inventory") -> list[dict[str, Any]]:
        if location not in ("inventory", "bank_storage"):
            raise ValueError("Ubicación de objetos inválida")
        with self.connection() as conn:
            rows = conn.execute(
                f"SELECT item_id, quantity FROM {location} WHERE character_id=? ORDER BY item_id",
                (character_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def move_item(self, character_id: int, item_id: str, quantity: int, to_bank: bool) -> bool:
        if quantity <= 0:
            return False
        source, target = ("inventory", "bank_storage") if to_bank else ("bank_storage", "inventory")
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                f"SELECT quantity FROM {source} WHERE character_id=? AND item_id=?",
                (character_id, item_id),
            ).fetchone()
            if not row or int(row["quantity"]) < quantity:
                return False
            remaining = int(row["quantity"]) - quantity
            if remaining:
                conn.execute(f"UPDATE {source} SET quantity=? WHERE character_id=? AND item_id=?",
                             (remaining, character_id, item_id))
            else:
                conn.execute(f"DELETE FROM {source} WHERE character_id=? AND item_id=?",
                             (character_id, item_id))
            conn.execute(
                f"INSERT INTO {target}(character_id,item_id,quantity) VALUES(?,?,?) "
                "ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+excluded.quantity",
                (character_id, item_id, quantity),
            )
            return True

    def equip_item(self, character_id: int, item_id: str, slot: str, required_level: int = 1) -> bool:
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            character = conn.execute("SELECT level FROM characters WHERE id=?", (character_id,)).fetchone()
            owned = conn.execute("SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
                                 (character_id, item_id)).fetchone()
            if not character or int(character["level"]) < required_level or not owned:
                return False
            if int(owned["quantity"]) == 1:
                conn.execute("DELETE FROM inventory WHERE character_id=? AND item_id=?", (character_id, item_id))
            else:
                conn.execute("UPDATE inventory SET quantity=quantity-1 WHERE character_id=? AND item_id=?",
                             (character_id, item_id))
            previous = conn.execute("SELECT item_id FROM equipment WHERE character_id=? AND slot=?",
                                    (character_id, slot)).fetchone()
            if previous:
                conn.execute(
                    "INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1) "
                    "ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+1",
                    (character_id, previous["item_id"]),
                )
            conn.execute(
                "INSERT INTO equipment(character_id,slot,item_id) VALUES(?,?,?) "
                "ON CONFLICT(character_id,slot) DO UPDATE SET item_id=excluded.item_id",
                (character_id, slot, item_id),
            )
            return True

    def unequip_item(self, character_id: int, slot: str) -> bool:
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT item_id FROM equipment WHERE character_id=? AND slot=?",
                               (character_id, slot)).fetchone()
            if not row:
                return False
            conn.execute(
                "INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1) "
                "ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+1",
                (character_id, row["item_id"]),
            )
            conn.execute("DELETE FROM equipment WHERE character_id=? AND slot=?", (character_id, slot))
            return True

    def get_equipment(self, character_id: int) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT slot,item_id FROM equipment WHERE character_id=? ORDER BY slot",
                                (character_id,)).fetchall()
            return [dict(row) for row in rows]


    # --- Combate persistente ---
    def get_character_stats(self, character_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM character_stats WHERE character_id=?", (character_id,)).fetchone()
            return dict(row) if row else None

    def get_battle(self, character_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM active_battles WHERE character_id=?", (character_id,)).fetchone()
            return dict(row) if row else None

    def start_battle(self, character_id: int, enemy_id: str, enemy_hp: int) -> bool:
        if enemy_hp <= 0:
            return False
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            active = conn.execute("SELECT status FROM active_battles WHERE character_id=?", (character_id,)).fetchone()
            if active and active["status"] == "active":
                return False
            stats = conn.execute("SELECT hp,max_hp FROM character_stats WHERE character_id=?", (character_id,)).fetchone()
            if not stats:
                return False
            player_hp = int(stats["hp"])
            if player_hp <= 0:
                player_hp = int(stats["max_hp"])
                conn.execute("UPDATE character_stats SET hp=? WHERE character_id=?", (player_hp, character_id))
            conn.execute(
                """INSERT INTO active_battles(character_id,enemy_id,enemy_hp,player_hp,round,status,started_at,finished_at)
                   VALUES(?,?,?,?,1,'active',CURRENT_TIMESTAMP,NULL)
                   ON CONFLICT(character_id) DO UPDATE SET enemy_id=excluded.enemy_id,
                   enemy_hp=excluded.enemy_hp,player_hp=excluded.player_hp,round=1,status='active',
                   started_at=CURRENT_TIMESTAMP,finished_at=NULL""",
                (character_id, enemy_id, enemy_hp, player_hp),
            )
            return True

    def resolve_battle_round(
        self, character_id: int, expected_round: int, player_hp: int, enemy_hp: int,
        outcome: str = "active", xp_reward: int = 0, gold_reward: int = 0,
        item_drop: str | None = None,
        quest_progress_updates: list[tuple[str, int]] | None = None,
        daily_quest_day: str | None = None,
    ) -> bool:
        """Guarda el turno y liquida una victoria en una sola transacción idempotente."""
        if outcome not in ("active", "won", "defeated") or min(player_hp, enemy_hp, xp_reward, gold_reward) < 0:
            return False
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            battle = conn.execute("SELECT round,status,enemy_id FROM active_battles WHERE character_id=?", (character_id,)).fetchone()
            if not battle or battle["status"] != "active" or int(battle["round"]) != expected_round:
                return False
            if outcome == "active":
                conn.execute(
                    "UPDATE active_battles SET player_hp=?,enemy_hp=?,round=round+1 WHERE character_id=?",
                    (player_hp, enemy_hp, character_id),
                )
                conn.execute("UPDATE character_stats SET hp=? WHERE character_id=?", (player_hp, character_id))
                return True
            conn.execute(
                "UPDATE active_battles SET player_hp=?,enemy_hp=?,status=?,finished_at=CURRENT_TIMESTAMP WHERE character_id=?",
                (player_hp, enemy_hp, outcome, character_id),
            )
            stats = conn.execute("SELECT max_hp FROM character_stats WHERE character_id=?", (character_id,)).fetchone()
            if not stats:
                raise ValueError("No existen estadísticas para el personaje")
            if outcome == "defeated":
                conn.execute("UPDATE character_stats SET hp=max_hp WHERE character_id=?", (character_id,))
                conn.execute("INSERT INTO audit_log(event,details) VALUES('combat_defeat',?)",
                             (f"character_id={character_id}",))
                return True
            conn.execute("UPDATE character_stats SET hp=? WHERE character_id=?", (player_hp, character_id))
            row = conn.execute("SELECT level,xp FROM characters WHERE id=?", (character_id,)).fetchone()
            if not row:
                raise ValueError("Personaje inexistente")
            level, xp = int(row["level"]), int(row["xp"]) + xp_reward
            while level < 60:
                needed = 100 + (level - 1) * 45 + (level - 1) ** 2 * 8
                if xp < needed:
                    break
                xp -= needed
                level += 1
            conn.execute("UPDATE characters SET level=?,xp=?,gold=gold+? WHERE id=?",
                         (level, xp, gold_reward, character_id))
            self._apply_level_growth(conn, character_id, level)
            if item_drop:
                conn.execute(
                    """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)
                       ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+1""",
                    (character_id, item_drop),
                )
            for quest_id, maximum in quest_progress_updates or []:
                if maximum > 0:
                    conn.execute(
                        """UPDATE quest_progress SET progress=MIN(?,progress+1)
                           WHERE character_id=? AND quest_id=? AND status='active'""",
                        (maximum, character_id, quest_id),
                    )
            if daily_quest_day:
                conn.execute(
                    """UPDATE daily_quest_progress
                       SET progress=MIN(target_count,progress+1)
                       WHERE character_id=? AND day_key=? AND enemy_id=? AND status='active'""",
                    (character_id, daily_quest_day, battle["enemy_id"]),
                )
            conn.execute("INSERT INTO audit_log(event,details) VALUES('combat_victory',?)",
                         (f"character_id={character_id};xp={xp_reward};gold={gold_reward};drop={item_drop or ''}",))
            return True

    def flee_battle(self, character_id: int, expected_round: int) -> bool:
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            battle = conn.execute(
                "SELECT round,player_hp,status FROM active_battles WHERE character_id=?", (character_id,)
            ).fetchone()
            if not battle or battle["status"] != "active" or int(battle["round"]) != expected_round:
                return False
            conn.execute("UPDATE active_battles SET status='fled',finished_at=CURRENT_TIMESTAMP WHERE character_id=?",
                         (character_id,))
            conn.execute("UPDATE character_stats SET hp=? WHERE character_id=?",
                         (int(battle["player_hp"]), character_id))
            return True


    # --- Encargos diarios ---
    def get_daily_quest(self, character_id: int, day_key: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM daily_quest_progress WHERE character_id=? AND day_key=?",
                (character_id, day_key),
            ).fetchone()
            return dict(row) if row else None

    def assign_daily_quest(
        self, character_id: int, day_key: str, quest_id: str, enemy_id: str,
        target_count: int, xp_reward: int, gold_reward: int, item_reward: str | None,
    ) -> dict[str, Any] | None:
        if target_count <= 0 or min(xp_reward, gold_reward) < 0:
            return None
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if not conn.execute("SELECT 1 FROM characters WHERE id=?", (character_id,)).fetchone():
                return None
            conn.execute(
                """INSERT OR IGNORE INTO daily_quest_progress(
                    character_id,day_key,quest_id,enemy_id,target_count,progress,status,
                    xp_reward,gold_reward,item_reward
                ) VALUES(?,?,?,?,?,0,'active',?,?,?)""",
                (character_id, day_key, quest_id, enemy_id, target_count,
                 xp_reward, gold_reward, item_reward),
            )
            row = conn.execute(
                "SELECT * FROM daily_quest_progress WHERE character_id=? AND day_key=?",
                (character_id, day_key),
            ).fetchone()
            return dict(row) if row else None

    def claim_daily_quest(self, character_id: int, day_key: str) -> dict[str, Any] | None:
        """Entrega la recompensa diaria una sola vez y guarda el cambio de nivel/objeto."""
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                """SELECT * FROM daily_quest_progress
                   WHERE character_id=? AND day_key=? AND status='active'
                   AND progress>=target_count""",
                (character_id, day_key),
            ).fetchone()
            if not row:
                return None
            cursor = conn.execute(
                """UPDATE daily_quest_progress SET status='completed',claimed_at=CURRENT_TIMESTAMP
                   WHERE character_id=? AND day_key=? AND status='active'
                   AND progress>=target_count""",
                (character_id, day_key),
            )
            if cursor.rowcount != 1:
                return None
            character = conn.execute(
                "SELECT level,xp FROM characters WHERE id=?", (character_id,)
            ).fetchone()
            if not character:
                raise ValueError("Personaje inexistente")
            level = int(character["level"])
            xp = int(character["xp"]) + int(row["xp_reward"])
            while level < 60:
                needed = 100 + (level - 1) * 45 + (level - 1) ** 2 * 8
                if xp < needed:
                    break
                xp -= needed
                level += 1
            conn.execute(
                "UPDATE characters SET level=?,xp=?,gold=gold+? WHERE id=?",
                (level, xp, int(row["gold_reward"]), character_id),
            )
            self._apply_level_growth(conn, character_id, level)
            item_reward = row["item_reward"]
            if item_reward:
                conn.execute(
                    """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)
                       ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+1""",
                    (character_id, item_reward),
                )
            conn.execute(
                "INSERT INTO audit_log(event,details) VALUES('daily_quest_claimed',?)",
                (f"character_id={character_id};day={day_key};quest={row['quest_id']}",),
            )
            return dict(row)


    # --- Talentos de combate (la rama de expediciones conserva su espacio independiente) ---
    def get_character_talents(self, character_id: int, branch_id: str = "combat") -> list[dict[str, Any]]:
        if branch_id not in ("combat", "expedition"):
            raise ValueError("Rama de talentos inválida")
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT talent_id,rank FROM character_talents WHERE character_id=? AND branch_id=? ORDER BY talent_id",
                (character_id, branch_id),
            ).fetchall()
            return [dict(row) for row in rows]

    def invest_talent_point(self, character_id: int, talent_id: str, branch_id: str = "combat") -> bool:
        """Invierte un punto después de validar nivel, rama, clase, rango y umbral de tier."""
        if branch_id != "combat":
            return False
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            character = conn.execute(
                "SELECT class_id,level FROM characters WHERE id=?", (character_id,)
            ).fetchone()
            if not character:
                return False
            class_id, level = character["class_id"], int(character["level"])
            node = get_talent_definition(class_id, talent_id)
            if not node or level < int(node["unlock_level"]):
                return False
            rows = conn.execute(
                "SELECT talent_id,rank FROM character_talents WHERE character_id=? AND branch_id='combat'",
                (character_id,),
            ).fetchall()
            ranks = {row["talent_id"]: int(row["rank"]) for row in rows}
            spent = sum(ranks.values())
            if spent >= talent_points_for_level(level) or ranks.get(talent_id, 0) >= int(node["max_rank"]):
                return False
            prior_spent = sum(
                ranks.get(other["id"], 0)
                for other in get_class_talents(class_id)
                if int(other["tier"]) < int(node["tier"])
            )
            if prior_spent < int(node["required_prior_points"]):
                return False
            new_rank = ranks.get(talent_id, 0) + 1
            conn.execute(
                """INSERT INTO character_talents(character_id,branch_id,talent_id,rank)
                   VALUES(?,'combat',?,?)
                   ON CONFLICT(character_id,branch_id,talent_id)
                   DO UPDATE SET rank=excluded.rank,updated_at=CURRENT_TIMESTAMP""",
                (character_id, talent_id, new_rank),
            )
            conn.execute(
                "INSERT INTO audit_log(event,details) VALUES('talent_point_spent',?)",
                (f"character_id={character_id};branch=combat;talent={talent_id};rank={new_rank}",),
            )
            return True


    # --- Profesiones y recolección compartida ---
    def get_character_professions(self, character_id: int) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT profession_id,skill_level,xp
                   FROM character_professions WHERE character_id=?
                   ORDER BY profession_id""",
                (character_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def learn_profession(self, character_id: int, profession_id: str) -> bool:
        """Permite aprender cualquier combinación de hasta dos profesiones."""
        if profession_id not in PROFESSIONS:
            return False
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if not conn.execute("SELECT 1 FROM characters WHERE id=?", (character_id,)).fetchone():
                return False
            existing = conn.execute(
                "SELECT 1 FROM character_professions WHERE character_id=? AND profession_id=?",
                (character_id, profession_id),
            ).fetchone()
            if existing:
                return False
            count = conn.execute(
                "SELECT COUNT(*) AS n FROM character_professions WHERE character_id=?",
                (character_id,),
            ).fetchone()
            if int(count["n"]) >= 2:
                return False
            conn.execute(
                "INSERT INTO character_professions(character_id,profession_id) VALUES(?,?)",
                (character_id, profession_id),
            )
            conn.execute(
                "INSERT INTO audit_log(event,details) VALUES('profession_learned',?)",
                (f"character_id={character_id};profession={profession_id}",),
            )
            return True

    def get_profession_nodes(
        self, character_level: int, profession_id: str | None = None
    ) -> list[dict[str, Any]]:
        if profession_id is not None and profession_id not in PROFESSIONS:
            return []
        with self.connection() as conn:
            query = (
                """SELECT n.* FROM profession_resource_nodes n
                   JOIN characters c ON c.level>=?
                   WHERE n.region_id IN (%s)
                """ % ",".join("?" for _ in [
                    region_id for region_id, region in REGIONS.items()
                    if character_level >= int(region["min_player_level"])
                ])
            )
            params: list[Any] = [0]
            params.extend(
                region_id for region_id, region in REGIONS.items()
                if character_level >= int(region["min_player_level"])
            )
            if profession_id:
                query += " AND n.profession_id=?"
                params.append(profession_id)
            query += " ORDER BY n.region_id,n.required_skill,n.node_id"
            rows = conn.execute(query, params).fetchall() if len(params) > 1 else []
            return [dict(row) for row in rows]

    def gather_resource(
        self, character_id: int, node_id: str, now_ts: int | None = None
    ) -> dict[str, Any]:
        """Recolecta un nodo del mundo compartido y paga solo XP profesional."""
        now_value = int(time.time() if now_ts is None else now_ts)
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            node = conn.execute(
                "SELECT * FROM profession_resource_nodes WHERE node_id=?",
                (node_id,),
            ).fetchone()
            if not node:
                return {"status": "not_found"}
            character = conn.execute(
                "SELECT level FROM characters WHERE id=?",
                (character_id,),
            ).fetchone()
            if not character:
                return {"status": "character_not_found"}
            profession = conn.execute(
                """SELECT skill_level,xp FROM character_professions
                   WHERE character_id=? AND profession_id=?""",
                (character_id, node["profession_id"]),
            ).fetchone()
            if not profession:
                return {"status": "profession_not_learned",
                        "profession_id": node["profession_id"]}
            region = REGIONS.get(node["region_id"])
            if not region or int(character["level"]) < int(region["min_player_level"]):
                return {"status": "region_locked",
                        "required_level": int(region["min_player_level"]) if region else 999}
            skill_level = int(profession["skill_level"])
            if skill_level < int(node["required_skill"]):
                return {"status": "skill_too_low",
                        "required_skill": int(node["required_skill"]),
                        "skill_level": skill_level}
            available_at = int(node["available_at"])
            if available_at > now_value:
                return {"status": "cooldown", "seconds_left": available_at - now_value}
            quantity = random.randint(int(node["min_yield"]), int(node["max_yield"]))
            conn.execute(
                "UPDATE profession_resource_nodes SET available_at=? WHERE node_id=?",
                (now_value + int(node["respawn_seconds"]), node_id),
            )
            conn.execute(
                """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,?)
                   ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+excluded.quantity""",
                (character_id, node["item_id"], quantity),
            )
            region_cap = int(region["skill_cap"])
            skill_xp = int(profession["xp"])
            xp_gained = 0
            old_level = skill_level
            if skill_level < region_cap:
                xp_gained = int(node["profession_xp"])
                skill_xp += xp_gained
                while skill_level < region_cap:
                    needed = profession_xp_needed(skill_level)
                    if skill_xp < needed:
                        break
                    skill_xp -= needed
                    skill_level += 1
            else:
                skill_xp = 0
            conn.execute(
                """UPDATE character_professions
                   SET skill_level=?,xp=?,updated_at=CURRENT_TIMESTAMP
                   WHERE character_id=? AND profession_id=?""",
                (skill_level, skill_xp, character_id, node["profession_id"]),
            )
            conn.execute(
                "INSERT INTO audit_log(event,details) VALUES('resource_gathered',?)",
                (f"character_id={character_id};profession={node['profession_id']};node={node_id};item={node['item_id']};quantity={quantity};skill={skill_level}",),
            )
            return {
                "status": "ok",
                "profession_id": node["profession_id"],
                "region_id": node["region_id"],
                "node_id": node_id,
                "node_name": node["display_name"],
                "item_id": node["item_id"],
                "quantity": quantity,
                "skill_level": skill_level,
                "skill_xp": skill_xp,
                "xp_gained": xp_gained,
                "leveled": skill_level > old_level,
                "region_cap": region_cap,
            }
