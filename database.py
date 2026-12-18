"""Persistencia SQLite con operaciones pequeñas y transacciones."""
from __future__ import annotations
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from game_data import MAX_CHARACTER_LEVEL, is_class_compatible
from item_data import get_item, get_starter_items_for_class
from talent_data import get_talent_definition, talent_points_for_level, get_class_talents
from progression import apply_experience, growth_for_levels
from community_systems import initialize_community_schema, apply_referral_milestone
from admin_system import can_use_reserved_name, initialize_admin_schema
from web_auth import initialize_web_schema
from email_auth import initialize_email_schema
from profession_system import initialize_profession_schema
from typing import Any, Iterator

SCHEMA_VERSION = 12
HEALTH_REGEN_INTERVAL_SECONDS = 60
HEALTH_REGEN_PERCENT_PER_INTERVAL = 5


def health_regeneration_amount(max_hp: int) -> int:
    """Salud restaurada por cada intervalo completo de descanso."""
    return max(1, (max(0, int(max_hp)) * HEALTH_REGEN_PERCENT_PER_INTERVAL + 99) // 100)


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
                    step TEXT NOT NULL, menu_chat_id INTEGER, menu_message_id INTEGER,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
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
                    health_regen_at REAL NOT NULL DEFAULT 0,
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
            # Registro histórico de cuentas y cambios de progreso.
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS account_activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    character_id INTEGER,
                    event_type TEXT NOT NULL,
                    entity TEXT NOT NULL,
                    details TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
                    FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_account_activity_user_time
                    ON account_activity(telegram_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_account_activity_character_time
                    ON account_activity(character_id, created_at DESC);

                CREATE TRIGGER IF NOT EXISTS trg_account_registered
                AFTER INSERT ON users BEGIN
                    INSERT INTO account_activity(telegram_id,event_type,entity,details)
                    VALUES(NEW.telegram_id,'account_registered','account',
                           'username='||COALESCE(NEW.username,'')||';first_name='||COALESCE(NEW.first_name,''));
                END;
                CREATE TRIGGER IF NOT EXISTS trg_account_seen
                AFTER UPDATE OF last_seen_at ON users
                WHEN NEW.last_seen_at <> OLD.last_seen_at
                  AND date(NEW.last_seen_at) <> date(OLD.last_seen_at) BEGIN
                    INSERT INTO account_activity(telegram_id,event_type,entity,details)
                    VALUES(NEW.telegram_id,'account_seen','account',
                           'username='||COALESCE(NEW.username,'')||';first_name='||COALESCE(NEW.first_name,''));
                END;

                CREATE TRIGGER IF NOT EXISTS trg_character_created_activity
                AFTER INSERT ON characters BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    VALUES(NEW.telegram_id,NEW.id,'character_created','character',
                           'name='||NEW.name||';level='||NEW.level||';class='||NEW.class_id);
                END;
                CREATE TRIGGER IF NOT EXISTS trg_character_updated_activity
                AFTER UPDATE OF level,xp,gold,location_id ON characters
                WHEN NEW.level<>OLD.level OR NEW.xp<>OLD.xp OR NEW.gold<>OLD.gold
                     OR NEW.location_id<>OLD.location_id BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    VALUES(NEW.telegram_id,NEW.id,'character_progressed','character',
                           'level='||NEW.level||';xp='||NEW.xp||';gold='||NEW.gold||';location='||NEW.location_id);
                END;
                CREATE TRIGGER IF NOT EXISTS trg_character_stats_activity
                AFTER UPDATE OF hp,max_hp,attack,defense ON character_stats
                WHEN NEW.hp<>OLD.hp OR NEW.max_hp<>OLD.max_hp OR NEW.attack<>OLD.attack OR NEW.defense<>OLD.defense BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'character_stats_changed','stats',
                           'hp='||NEW.hp||';max_hp='||NEW.max_hp||';attack='||NEW.attack||';defense='||NEW.defense
                    FROM characters c WHERE c.id=NEW.character_id;
                END;

                CREATE TRIGGER IF NOT EXISTS trg_inventory_insert_activity AFTER INSERT ON inventory BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'inventory_added','inventory',
                           'item='||NEW.item_id||';quantity='||NEW.quantity FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_inventory_update_activity AFTER UPDATE ON inventory BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'inventory_changed','inventory',
                           'item='||NEW.item_id||';quantity='||NEW.quantity FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_inventory_delete_activity AFTER DELETE ON inventory BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,OLD.character_id,'inventory_removed','inventory',
                           'item='||OLD.item_id||';quantity='||OLD.quantity FROM characters c WHERE c.id=OLD.character_id;
                END;

                CREATE TRIGGER IF NOT EXISTS trg_bank_insert_activity AFTER INSERT ON bank_storage BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'bank_item_added','bank',
                           'item='||NEW.item_id||';quantity='||NEW.quantity FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_bank_update_activity AFTER UPDATE ON bank_storage BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'bank_item_changed','bank',
                           'item='||NEW.item_id||';quantity='||NEW.quantity FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_bank_delete_activity AFTER DELETE ON bank_storage BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,OLD.character_id,'bank_item_removed','bank',
                           'item='||OLD.item_id||';quantity='||OLD.quantity FROM characters c WHERE c.id=OLD.character_id;
                END;

                CREATE TRIGGER IF NOT EXISTS trg_equipment_insert_activity AFTER INSERT ON equipment BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'equipment_changed','equipment',
                           'slot='||NEW.slot||';item='||NEW.item_id FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_equipment_update_activity AFTER UPDATE ON equipment BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'equipment_changed','equipment',
                           'slot='||NEW.slot||';item='||NEW.item_id FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_equipment_delete_activity AFTER DELETE ON equipment BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,OLD.character_id,'equipment_removed','equipment',
                           'slot='||OLD.slot||';item='||OLD.item_id FROM characters c WHERE c.id=OLD.character_id;
                END;

                CREATE TRIGGER IF NOT EXISTS trg_quest_insert_activity AFTER INSERT ON quest_progress BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'quest_started','quest',
                           'quest='||NEW.quest_id||';status='||NEW.status FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_quest_update_activity AFTER UPDATE ON quest_progress BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'quest_progressed','quest',
                           'quest='||NEW.quest_id||';progress='||NEW.progress||';status='||NEW.status FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_daily_quest_update_activity AFTER UPDATE ON daily_quest_progress BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'daily_quest_progressed','daily_quest',
                           'day='||NEW.day_key||';progress='||NEW.progress||';status='||NEW.status FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_daily_quest_insert_activity AFTER INSERT ON daily_quest_progress BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'daily_quest_started','daily_quest',
                           'day='||NEW.day_key||';quest='||NEW.quest_id||';target='||NEW.target_count FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_talent_insert_activity AFTER INSERT ON character_talents BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'talent_improved','talent',
                           'branch='||NEW.branch_id||';talent='||NEW.talent_id||';rank='||NEW.rank FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_talent_update_activity AFTER UPDATE ON character_talents BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'talent_improved','talent',
                           'branch='||NEW.branch_id||';talent='||NEW.talent_id||';rank='||NEW.rank FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_battle_insert_activity AFTER INSERT ON active_battles BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,'battle_started','battle',
                           'enemy='||NEW.enemy_id FROM characters c WHERE c.id=NEW.character_id;
                END;
                CREATE TRIGGER IF NOT EXISTS trg_battle_update_activity AFTER UPDATE OF status ON active_battles
                WHEN NEW.status<>OLD.status BEGIN
                    INSERT INTO account_activity(telegram_id,character_id,event_type,entity,details)
                    SELECT c.telegram_id,NEW.character_id,
                           CASE WHEN NEW.status='active' THEN 'battle_started' ELSE 'battle_finished' END,
                           'battle','enemy='||NEW.enemy_id||';status='||NEW.status
                    FROM characters c WHERE c.id=NEW.character_id;
                END;
            """);

            # Punto de partida para cuentas/personajes que ya existían antes de v3.
            # NOT EXISTS hace que la migración sea idempotente: no duplica eventos al reiniciar.
            conn.execute("""
                INSERT INTO account_activity(
                    telegram_id,event_type,entity,details,created_at
                )
                SELECT u.telegram_id,'account_registered','account',
                       'username='||COALESCE(u.username,'')||';first_name='||COALESCE(u.first_name,''),
                       u.created_at
                FROM users u
                WHERE NOT EXISTS (
                    SELECT 1 FROM account_activity a
                    WHERE a.telegram_id=u.telegram_id
                      AND a.event_type='account_registered'
                )
            """)
            conn.execute("""
                INSERT INTO account_activity(
                    telegram_id,character_id,event_type,entity,details,created_at
                )
                SELECT c.telegram_id,c.id,'character_created','character',
                       'name='||c.name||';level='||c.level||';class='||c.class_id,
                       c.created_at
                FROM characters c
                WHERE NOT EXISTS (
                    SELECT 1 FROM account_activity a
                    WHERE a.character_id=c.id
                      AND a.event_type='character_created'
                )
            """)

            # Migración segura para sesiones de creación antiguas.
            session_columns = {row["name"] for row in conn.execute("PRAGMA table_info(creation_sessions)").fetchall()}
            if "menu_chat_id" not in session_columns:
                conn.execute("ALTER TABLE creation_sessions ADD COLUMN menu_chat_id INTEGER")
            if "menu_message_id" not in session_columns:
                conn.execute("ALTER TABLE creation_sessions ADD COLUMN menu_message_id INTEGER")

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
            if "health_regen_at" not in stats_columns:
                conn.execute("ALTER TABLE character_stats ADD COLUMN health_regen_at REAL NOT NULL DEFAULT 0")
            # Los personajes existentes comienzan a acumular regeneración desde
            # la migración; no reciben salud retroactiva por tiempo anterior.
            conn.execute(
                "UPDATE character_stats SET health_regen_at=? WHERE health_regen_at IS NULL OR health_regen_at<=0",
                (time.time(),),
            )
            existing = conn.execute(
                """SELECT cs.character_id, c.level FROM character_stats cs
                   JOIN characters c ON c.id=cs.character_id
                   WHERE cs.growth_level < c.level"""
            ).fetchall()
            for row in existing:
                self._apply_level_growth(conn, int(row["character_id"]), int(row["level"]))

            # Tablas nuevas de comunidad, grupos, mazmorras y mercado; migración aditiva.
            initialize_community_schema(conn)
            # v6: administración/rangos/auditoría; v7: rango owner (CHECK ampliado).
            initialize_admin_schema(conn)
            # v8: identidad de la app web (códigos de enlace y sesiones).
            initialize_web_schema(conn)
            # v9: cuentas con Gmail verificado y gestión de cuenta.
            initialize_email_schema(conn)
            # v10: profesiones (aditivo; personajes existentes sin profesiones).
            initialize_profession_schema(conn)
            # v11: mercado NPC y gremios ampliados (nivel, banco y eventos).

            # Marca el esquema después de aplicar todas las tablas y migraciones.
            # Las bases antiguas sin este marcador se migran una sola vez.
            conn.execute(
                """CREATE TABLE IF NOT EXISTS schema_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )"""
            )
            conn.execute(
                """INSERT INTO schema_meta(key,value)
                   VALUES('schema_version',?)
                   ON CONFLICT(key) DO UPDATE SET value=excluded.value""",
                (str(SCHEMA_VERSION),),
            )

    def get_accounts_report(self, activity_limit: int = 50) -> list[dict[str, Any]]:
        """Devuelve un informe completo de cuentas y todos sus personajes."""
        limit = max(0, min(int(activity_limit), 500))
        with self.connection() as conn:
            users = conn.execute(
                """SELECT u.telegram_id,u.username,u.first_name,u.created_at,
                          MAX(
                              u.last_seen_at,
                              COALESCE(
                                  (SELECT MAX(a.created_at) FROM account_activity a
                                   WHERE a.telegram_id=u.telegram_id),
                                  u.last_seen_at
                              )
                          ) AS last_seen_at,
                          COUNT(DISTINCT c.id) AS character_count
                   FROM users u LEFT JOIN characters c ON c.telegram_id=u.telegram_id
                   GROUP BY u.telegram_id ORDER BY u.created_at"""
            ).fetchall()
            report: list[dict[str, Any]] = []
            for user in users:
                account = dict(user)
                account["characters"] = []
                character_rows = conn.execute(
                    "SELECT * FROM characters WHERE telegram_id=? ORDER BY created_at,id",
                    (user["telegram_id"],),
                ).fetchall()
                for row in character_rows:
                    character = dict(row)
                    cid = int(row["id"])
                    stats = conn.execute(
                        "SELECT * FROM character_stats WHERE character_id=?", (cid,)
                    ).fetchone()
                    character["stats"] = dict(stats) if stats else None
                    for key, query in {
                        "inventory": "SELECT item_id,quantity FROM inventory WHERE character_id=? ORDER BY item_id",
                        "bank": "SELECT item_id,quantity FROM bank_storage WHERE character_id=? ORDER BY item_id",
                        "equipment": "SELECT slot,item_id FROM equipment WHERE character_id=? ORDER BY slot",
                        "quests": "SELECT quest_id,stage,progress,status,started_at,completed_at FROM quest_progress WHERE character_id=? ORDER BY started_at",
                        "daily_quests": "SELECT day_key,quest_id,enemy_id,target_count,progress,status,xp_reward,gold_reward,item_reward,started_at,claimed_at FROM daily_quest_progress WHERE character_id=? ORDER BY day_key DESC",
                        "talents": "SELECT branch_id,talent_id,rank,updated_at FROM character_talents WHERE character_id=? ORDER BY branch_id,talent_id",
                        "battles": "SELECT enemy_id,enemy_hp,player_hp,round,status,started_at,finished_at FROM active_battles WHERE character_id=?",
                    }.items():
                        character[key] = [dict(item) for item in conn.execute(query, (cid,)).fetchall()]
                    character["activity"] = [
                        dict(item) for item in conn.execute(
                            """SELECT event_type,entity,details,created_at FROM account_activity
                               WHERE character_id=? ORDER BY id DESC LIMIT ?""",
                            (cid, limit),
                        ).fetchall()
                    ]
                    account["characters"].append(character)
                account["activity"] = [
                    dict(item) for item in conn.execute(
                        """SELECT event_type,entity,details,created_at FROM account_activity
                           WHERE telegram_id=? AND character_id IS NULL
                           ORDER BY id DESC LIMIT ?""",
                        (user["telegram_id"], limit),
                    ).fetchall()
                ]
                report.append(account)
            return report

    def get_account_activity(self, telegram_id: int, limit: int = 100) -> list[dict[str, Any]]:
        """Consulta el historial cronológico reciente de una cuenta."""
        safe_limit = max(1, min(int(limit), 1000))
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT id,character_id,event_type,entity,details,created_at
                   FROM account_activity WHERE telegram_id=? ORDER BY id DESC LIMIT ?""",
                (telegram_id, safe_limit),
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def _apply_level_growth(conn: sqlite3.Connection, character_id: int, target_level: int) -> None:
        """Aplica una sola vez los atributos ganados al subir de nivel."""
        stats = conn.execute(
            "SELECT hp,max_hp,attack,defense,growth_level FROM character_stats WHERE character_id=?",
            (character_id,),
        ).fetchone()
        if not stats:
            return
        target_level = min(MAX_CHARACTER_LEVEL, max(1, int(target_level)))
        delta = target_level - int(stats["growth_level"])
        if delta <= 0:
            return
        hp_gain, attack_gain, defense_gain = growth_for_levels(delta)
        conn.execute(
            """UPDATE character_stats
               SET max_hp=max_hp+?,
                   hp=MIN(max_hp+?,hp+?),
                   attack=attack+?,
                   defense=defense+?,
                   growth_level=?,
                   health_regen_at=?
               WHERE character_id=?""",
            (hp_gain, hp_gain, hp_gain, attack_gain, defense_gain, target_level, time.time(), character_id),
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

    def advance_creation_session(
        self,
        telegram_id: int,
        expected_step: str,
        next_step: str,
        *,
        faction_id: str | None = None,
        race_id: str | None = None,
        class_id: str | None = None,
        chat_id: int | None = None,
        message_id: int | None = None,
    ) -> bool:
        """Avanza una sola vez el asistente desde el paso y menú esperados."""
        valid_transitions = {
            ("faction", "race"),
            ("race", "class"),
            ("class", "name"),
        }
        if (expected_step, next_step) not in valid_transitions:
            return False
        with self.connection() as conn:
            cursor = conn.execute(
                """UPDATE creation_sessions
                   SET faction_id=COALESCE(?,faction_id),
                       race_id=COALESCE(?,race_id),
                       class_id=COALESCE(?,class_id),
                       menu_chat_id=COALESCE(?,menu_chat_id),
                       menu_message_id=COALESCE(?,menu_message_id),
                       step=?,
                       updated_at=CURRENT_TIMESTAMP
                   WHERE telegram_id=? AND step=?
                     AND (
                         (menu_chat_id IS NULL AND menu_message_id IS NULL)
                         OR (menu_chat_id=? AND menu_message_id=?)
                     )""",
                (
                    faction_id, race_id, class_id, chat_id, message_id,
                    next_step, telegram_id, expected_step, chat_id, message_id,
                ),
            )
            return cursor.rowcount == 1

    def set_session_menu_message(self, telegram_id: int, chat_id: int, message_id: int) -> None:
        """Guarda el mensaje reutilizable del menú, incluso fuera de una creación."""
        with self.connection() as conn:
            conn.execute(
                """INSERT INTO creation_sessions(
                       telegram_id,faction_id,race_id,class_id,step,menu_chat_id,menu_message_id
                   ) VALUES(?,NULL,NULL,NULL,'idle',?,?)
                   ON CONFLICT(telegram_id) DO UPDATE SET
                       menu_chat_id=excluded.menu_chat_id,
                       menu_message_id=excluded.menu_message_id,
                       updated_at=CURRENT_TIMESTAMP""",
                (telegram_id, chat_id, message_id),
            )

    def get_session(self, telegram_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM creation_sessions WHERE telegram_id=?", (telegram_id,)).fetchone()
            return dict(row) if row else None

    def cancel_session(self, telegram_id: int) -> None:
        """Abandona la creación, pero conserva la referencia del menú principal."""
        with self.connection() as conn:
            conn.execute(
                """UPDATE creation_sessions
                   SET faction_id=NULL,race_id=NULL,class_id=NULL,step='idle',
                       updated_at=CURRENT_TIMESTAMP
                   WHERE telegram_id=?""",
                (telegram_id,),
            )


    def begin_character_creation(self, telegram_id: int) -> None:
        """Inicia una creación nueva limpiando cualquier selección anterior."""
        with self.connection() as conn:
            conn.execute(
                """INSERT INTO creation_sessions(
                       telegram_id,faction_id,race_id,class_id,step,
                       menu_chat_id,menu_message_id
                   ) VALUES(?,NULL,NULL,NULL,'faction',NULL,NULL)
                   ON CONFLICT(telegram_id) DO UPDATE SET
                       faction_id=NULL,
                       race_id=NULL,
                       class_id=NULL,
                       step='faction',
                       menu_chat_id=NULL,
                       menu_message_id=NULL,
                       updated_at=CURRENT_TIMESTAMP""",
                (telegram_id,),
            )

    def create_character_from_session(
        self, telegram_id: int, name: str, faction_id: str, race_id: str, class_id: str,
    ) -> int | None:
        """Consume la sesión de creación una sola vez, junto con el nuevo personaje.

        El bloqueo BEGIN IMMEDIATE y la comprobación de sesión dentro de la
        misma transacción impiden que dos mensajes de nombre creen duplicados.
        """
        if not is_class_compatible(faction_id, race_id, class_id):
            raise ValueError("La clase no es compatible con la raza y facción seleccionadas")
        if not can_use_reserved_name(self, telegram_id, name):
            raise ValueError("reserved_name")
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            session = conn.execute(
                """SELECT step,faction_id,race_id,class_id
                   FROM creation_sessions WHERE telegram_id=?""",
                (telegram_id,),
            ).fetchone()
            if (
                not session
                or session["step"] != "name"
                or session["faction_id"] != faction_id
                or session["race_id"] != race_id
                or session["class_id"] != class_id
            ):
                return None

            cursor = conn.execute(
                """INSERT INTO characters(telegram_id,name,faction_id,race_id,class_id)
                   VALUES(?,?,?,?,?)""",
                (telegram_id, name, faction_id, race_id, class_id),
            )
            character_id = int(cursor.lastrowid)
            conn.execute(
                "INSERT INTO character_stats(character_id,health_regen_at) VALUES(?,?)",
                (character_id, time.time()),
            )
            for item_id in get_starter_items_for_class(class_id):
                conn.execute(
                    "INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)",
                    (character_id, item_id),
                )
            conn.execute(
                """UPDATE creation_sessions
                   SET faction_id=NULL,race_id=NULL,class_id=NULL,step='idle',
                       updated_at=CURRENT_TIMESTAMP
                   WHERE telegram_id=? AND step='name'""",
                (telegram_id,),
            )
            conn.execute(
                "INSERT INTO audit_log(telegram_id,event,details) "
                "VALUES(?, 'character_created', ?)",
                (telegram_id, f"character_id={character_id}"),
            )
            return character_id


    def create_character(self, telegram_id: int, name: str, faction_id: str, race_id: str, class_id: str) -> int:
        if not is_class_compatible(faction_id, race_id, class_id):
            raise ValueError("La clase no es compatible con la raza y facción seleccionadas")
        if not can_use_reserved_name(self, telegram_id, name):
            raise ValueError("reserved_name")
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.execute("""INSERT INTO characters(telegram_id, name, faction_id, race_id, class_id)
                VALUES(?, ?, ?, ?, ?)""", (telegram_id, name, faction_id, race_id, class_id))
            character_id = int(cursor.lastrowid)
            conn.execute(
                "INSERT INTO character_stats(character_id,health_regen_at) VALUES(?,?)",
                (character_id, time.time()),
            )
            # El equipo se entrega en la misma transacción que el personaje: o se
            # guarda todo el kit inicial, o no se crea el personaje parcialmente.
            for item_id in get_starter_items_for_class(class_id):
                conn.execute(
                    "INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)",
                    (character_id, item_id),
                )
            conn.execute(
                """UPDATE creation_sessions
                   SET faction_id=NULL,race_id=NULL,class_id=NULL,step='idle',
                       updated_at=CURRENT_TIMESTAMP
                   WHERE telegram_id=?""",
                (telegram_id,),
            )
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

    def start_quest(self, character_id: int, quest_id: str, gold_cost: int = 0) -> bool:
        """Inicia una misión y cobra su coste en una única transacción."""
        try:
            cost = int(gold_cost)
        except (TypeError, ValueError):
            return False
        if cost < 0:
            return False
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            exists = conn.execute(
                "SELECT 1 FROM quest_progress WHERE character_id=? AND quest_id=?",
                (character_id, quest_id),
            ).fetchone()
            if exists:
                return False
            if cost:
                paid = conn.execute(
                    "UPDATE characters SET gold=gold-? WHERE id=? AND gold>=?",
                    (cost, character_id, cost),
                )
                if paid.rowcount != 1:
                    return False
                conn.execute(
                    "INSERT INTO audit_log(event,details) VALUES('paid_quest_accepted',?)",
                    (f"character_id={character_id};quest_id={quest_id};gold_spent={cost}",),
                )
                balance = conn.execute("SELECT gold FROM characters WHERE id=?", (character_id,)).fetchone()
                conn.execute(
                    """INSERT INTO gold_transactions(character_id,amount,balance_after,category,description,reference_id)
                       VALUES(?,?,?,?,?,?)""",
                    (character_id, -cost, int(balance["gold"]), "paid_quest",
                     "Aceptación de contrato", quest_id),
                )
            cursor = conn.execute(
                "INSERT INTO quest_progress(character_id, quest_id, stage, status) VALUES(?, ?, 0, 'active')",
                (character_id, quest_id),
            )
            return cursor.rowcount == 1

    def set_quest_stage(
        self, character_id: int, quest_id: str, stage: int,
        expected_stage: int | None = None,
    ) -> bool:
        """Avanza una investigación un solo paso y rechaza callbacks antiguos."""
        if stage not in (1, 2):
            return False
        if expected_stage is None:
            expected_stage = stage - 1
        if expected_stage != stage - 1:
            return False
        with self.connection() as conn:
            cursor = conn.execute(
                "UPDATE quest_progress SET stage=?, started_at=started_at "
                "WHERE character_id=? AND quest_id=? AND status='active' AND stage=?",
                (stage, character_id, quest_id, expected_stage),
            )
            return cursor.rowcount == 1

    def complete_quest(
        self, character_id: int, quest_id: str, xp_reward: int, gold_reward: int,
        item_rewards: list[str] | None = None,
    ) -> bool:
        """Marca y paga una misión y sus objetos en una transacción idempotente."""
        if min(xp_reward, gold_reward) < 0:
            return False
        if any(not get_item(item_id) for item_id in (item_rewards or [])):
            return False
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
            level, xp = apply_experience(int(row["level"]), int(row["xp"]), xp_reward)
            conn.execute("UPDATE characters SET level=?, xp=?, gold=gold+? WHERE id=?",
                         (level, xp, gold_reward, character_id))
            if gold_reward:
                balance = conn.execute("SELECT gold FROM characters WHERE id=?", (character_id,)).fetchone()
                conn.execute(
                    """INSERT INTO gold_transactions(character_id,amount,balance_after,category,description,reference_id)
                       VALUES(?,?,?,?,?,?)""",
                    (character_id, int(gold_reward), int(balance["gold"]), "quest_reward",
                     "Recompensa de misión", quest_id),
                )
            self._apply_level_growth(conn, character_id, level)
            apply_referral_milestone(conn, character_id, level)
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
        if not get_item(item_id):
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
        # El nivel y la ranura se obtienen del catálogo, nunca del callback.
        # Así no se puede equipar una espada como casco ni omitir su nivel requerido.
        item = get_item(item_id)
        if not item or item["slot"] != slot:
            return False
        actual_required_level = int(item["level"])
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            character = conn.execute("SELECT level FROM characters WHERE id=?", (character_id,)).fetchone()
            owned = conn.execute("SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
                                 (character_id, item_id)).fetchone()
            if (
                not character
                or int(character["level"]) < actual_required_level
                or not owned
            ):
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
    @staticmethod
    def _regenerate_health_in_connection(
        conn: sqlite3.Connection, character_id: int, now: float
    ) -> int:
        stats = conn.execute(
            "SELECT hp,max_hp,health_regen_at FROM character_stats WHERE character_id=?",
            (character_id,),
        ).fetchone()
        if not stats:
            return 0
        active_battle = conn.execute(
            "SELECT 1 FROM active_battles WHERE character_id=? AND status='active'",
            (character_id,),
        ).fetchone()
        if active_battle:
            return 0

        hp, max_hp = max(0, int(stats["hp"])), max(1, int(stats["max_hp"]))
        try:
            last_regen = float(stats["health_regen_at"])
        except (TypeError, ValueError):
            last_regen = 0.0
        if last_regen <= 0:
            conn.execute(
                "UPDATE character_stats SET health_regen_at=? WHERE character_id=?",
                (now, character_id),
            )
            return 0
        if now < last_regen:
            # El reloj del servidor retrocedió: nunca regalamos salud por ello.
            return 0
        if hp >= max_hp:
            conn.execute(
                "UPDATE character_stats SET health_regen_at=? WHERE character_id=?",
                (now, character_id),
            )
            return 0

        elapsed_intervals = int(
            (now - last_regen) // HEALTH_REGEN_INTERVAL_SECONDS
        )
        if elapsed_intervals <= 0:
            return 0

        restore_per_interval = health_regeneration_amount(max_hp)
        restored = min(
            max_hp - hp,
            elapsed_intervals * restore_per_interval,
        )
        new_hp = hp + restored
        next_regen_at = (
            now
            if new_hp >= max_hp
            else last_regen + elapsed_intervals * HEALTH_REGEN_INTERVAL_SECONDS
        )
        conn.execute(
            "UPDATE character_stats SET hp=?,health_regen_at=? WHERE character_id=?",
            (new_hp, next_regen_at, character_id),
        )
        return restored

    def regenerate_health(self, character_id: int, now: float | None = None) -> int:
        """Aplica intervalos completos de descanso fuera de combate, una sola vez."""
        current_time = float(time.time() if now is None else now)
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            return self._regenerate_health_in_connection(
                conn, character_id, current_time
            )

    def get_character_stats(self, character_id: int) -> dict[str, Any] | None:
        # La recuperación se calcula al consultar la ficha/perfil. No requiere
        # mantener un temporizador ni que el jugador permanezca conectado.
        self.regenerate_health(character_id)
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
            self._regenerate_health_in_connection(conn, character_id, time.time())
            stats = conn.execute("SELECT hp,max_hp FROM character_stats WHERE character_id=?", (character_id,)).fetchone()
            if not stats:
                return False
            player_hp = int(stats["hp"])
            # La regeneración periódica también debe aplicarse desde 0 HP.
            # No se concede una curación completa gratuita al iniciar un combate.
            if player_hp <= 0:
                return False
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
        if item_drop is not None and not get_item(item_drop):
            return False
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            battle = conn.execute(
                "SELECT round,status,enemy_id,enemy_hp FROM active_battles WHERE character_id=?",
                (character_id,),
            ).fetchone()
            if not battle or battle["status"] != "active" or int(battle["round"]) != expected_round:
                return False

            stats = conn.execute(
                "SELECT max_hp FROM character_stats WHERE character_id=?",
                (character_id,),
            ).fetchone()
            if not stats:
                raise ValueError("No existen estadísticas para el personaje")
            max_hp = int(stats["max_hp"])

            # La base aplica las mismas invariantes que el motor de combate:
            # salud acotada, el enemigo no se cura por una respuesta vieja y
            # cada resultado debe corresponder a una condición terminal real.
            if player_hp > max_hp or enemy_hp > int(battle["enemy_hp"]):
                return False
            if outcome == "active" and (player_hp <= 0 or enemy_hp <= 0):
                return False
            if outcome == "won" and (enemy_hp != 0 or player_hp <= 0):
                return False
            if outcome == "defeated" and (player_hp != 0 or enemy_hp <= 0):
                return False

            if outcome == "active":
                conn.execute(
                    "UPDATE active_battles SET player_hp=?,enemy_hp=?,round=round+1 WHERE character_id=?",
                    (player_hp, enemy_hp, character_id),
                )
                conn.execute("UPDATE character_stats SET hp=?,health_regen_at=? WHERE character_id=?", (player_hp, time.time(), character_id))
                return True

            conn.execute(
                "UPDATE active_battles SET player_hp=?,enemy_hp=?,status=?,finished_at=CURRENT_TIMESTAMP WHERE character_id=?",
                (player_hp, enemy_hp, outcome, character_id),
            )
            if outcome == "defeated":
                # La derrota deja al personaje a 0 HP. La regeneración periódica
                # comienza desde este instante; no se concede una curación completa.
                conn.execute("UPDATE character_stats SET hp=0,health_regen_at=? WHERE character_id=?", (time.time(), character_id))
                conn.execute("INSERT INTO audit_log(event,details) VALUES('combat_defeat',?)",
                             (f"character_id={character_id}",))
                return True
            conn.execute("UPDATE character_stats SET hp=?,health_regen_at=? WHERE character_id=?", (player_hp, time.time(), character_id))
            row = conn.execute("SELECT level,xp FROM characters WHERE id=?", (character_id,)).fetchone()
            if not row:
                raise ValueError("Personaje inexistente")
            level, xp = apply_experience(int(row["level"]), int(row["xp"]), xp_reward)
            conn.execute("UPDATE characters SET level=?,xp=?,gold=gold+? WHERE id=?",
                         (level, xp, gold_reward, character_id))
            if gold_reward:
                balance = conn.execute("SELECT gold FROM characters WHERE id=?", (character_id,)).fetchone()
                conn.execute(
                    """INSERT INTO gold_transactions(character_id,amount,balance_after,category,description,reference_id)
                       VALUES(?,?,?,?,?,?)""",
                    (character_id, int(gold_reward), int(balance["gold"]), "combat_reward",
                     "Recompensa de combate", str(battle["enemy_id"])),
                )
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
            conn.execute("UPDATE character_stats SET hp=?,health_regen_at=? WHERE character_id=?",
                         (int(battle["player_hp"]), time.time(), character_id))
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
        if item_reward is not None and not get_item(item_reward):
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
            if min(int(row["xp_reward"]), int(row["gold_reward"])) < 0:
                return None
            if row["item_reward"] is not None and not get_item(row["item_reward"]):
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
            level, xp = apply_experience(int(character["level"]), int(character["xp"]), int(row["xp_reward"]))
            conn.execute(
                "UPDATE characters SET level=?,xp=?,gold=gold+? WHERE id=?",
                (level, xp, int(row["gold_reward"]), character_id),
            )
            if int(row["gold_reward"]):
                balance = conn.execute("SELECT gold FROM characters WHERE id=?", (character_id,)).fetchone()
                conn.execute(
                    """INSERT INTO gold_transactions(character_id,amount,balance_after,category,description,reference_id)
                       VALUES(?,?,?,?,?,?)""",
                    (character_id, int(row["gold_reward"]), int(balance["gold"]), "daily_reward",
                     "Recompensa de contrato diario", str(row["quest_id"])),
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
        """Invierte un punto en la rama elegida tras validar clase, nivel y requisitos."""
        if branch_id not in ("combat", "expedition"):
            return False
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            character = conn.execute(
                "SELECT class_id,level FROM characters WHERE id=?", (character_id,)
            ).fetchone()
            if not character:
                return False
            class_id, level = character["class_id"], int(character["level"])
            node = get_talent_definition(class_id, talent_id, branch_id)
            if not node or level < int(node["unlock_level"]):
                return False
            rows = conn.execute(
                "SELECT talent_id,rank FROM character_talents WHERE character_id=? AND branch_id=?",
                (character_id, branch_id),
            ).fetchall()
            ranks = {row["talent_id"]: int(row["rank"]) for row in rows}
            spent = sum(ranks.values())
            if spent >= talent_points_for_level(level) or ranks.get(talent_id, 0) >= int(node["max_rank"]):
                return False
            prior_spent = sum(
                ranks.get(other["id"], 0)
                for other in get_class_talents(class_id, branch_id)
                if int(other["tier"]) < int(node["tier"])
            )
            if prior_spent < int(node["required_prior_points"]):
                return False
            new_rank = ranks.get(talent_id, 0) + 1
            conn.execute(
                """INSERT INTO character_talents(character_id,branch_id,talent_id,rank)
                   VALUES(?,?,?,?)
                   ON CONFLICT(character_id,branch_id,talent_id)
                   DO UPDATE SET rank=excluded.rank,updated_at=CURRENT_TIMESTAMP""",
                (character_id, branch_id, talent_id, new_rank),
            )
            conn.execute(
                "INSERT INTO audit_log(event,details) VALUES('talent_point_spent',?)",
                (f"character_id={character_id};branch={branch_id};talent={talent_id};rank={new_rank}",),
            )
            return True
