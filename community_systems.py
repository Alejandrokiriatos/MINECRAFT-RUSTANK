"""Persistencia transaccional para comunidad, grupos y mercado de GAME ANK.

Este módulo no depende de Telegram: toda autorización se valida con los IDs
persistidos y cada transferencia económica se liquida dentro de BEGIN IMMEDIATE.
"""
from __future__ import annotations

import json
import secrets
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from typing import Any

from item_data import get_item
from progression import apply_experience

MARKET_FEE_PERCENT = 5
MARKET_LISTING_HOURS = 72
REFERRAL_LEVEL_MILESTONE = 5
REFERRAL_GOLD_REWARD = 100
MAX_GROUP_MEMBERS = 5
DAILY_DUNGEON_REWARD_LIMIT = 2


def initialize_community_schema(conn: sqlite3.Connection) -> None:
    """Crea las tablas nuevas de forma aditiva; nunca borra datos existentes."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS friendships (
            user_low INTEGER NOT NULL,
            user_high INTEGER NOT NULL,
            requested_by INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','accepted','blocked')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(user_low,user_high),
            CHECK(user_low < user_high),
            CHECK(requested_by IN (user_low,user_high)),
            FOREIGN KEY(user_low) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(user_high) REFERENCES users(telegram_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS referral_codes (
            telegram_id INTEGER PRIMARY KEY,
            code TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS referrals (
            referred_telegram_id INTEGER PRIMARY KEY,
            referrer_telegram_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','rewarded')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            rewarded_at TEXT,
            CHECK(referred_telegram_id <> referrer_telegram_id),
            FOREIGN KEY(referred_telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(referrer_telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            leader_character_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(leader_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_group_members (
            group_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL UNIQUE,
            role TEXT NOT NULL DEFAULT 'damage'
                CHECK(role IN ('tank','healer','damage','support')),
            joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(group_id,character_id),
            FOREIGN KEY(group_id) REFERENCES game_groups(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_group_invites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            invited_telegram_id INTEGER NOT NULL,
            invited_by_character_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','accepted','declined','expired')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id,invited_telegram_id),
            FOREIGN KEY(group_id) REFERENCES game_groups(id) ON DELETE CASCADE,
            FOREIGN KEY(invited_telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(invited_by_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS market_listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_character_id INTEGER NOT NULL,
            item_id TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            price INTEGER NOT NULL CHECK(price > 0),
            status TEXT NOT NULL DEFAULT 'active'
                CHECK(status IN ('active','sold','cancelled','expired')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT NOT NULL DEFAULT (datetime('now','+72 hours')),
            buyer_character_id INTEGER,
            completed_at TEXT,
            FOREIGN KEY(seller_character_id) REFERENCES characters(id) ON DELETE CASCADE,
            FOREIGN KEY(buyer_character_id) REFERENCES characters(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_market_active
            ON market_listings(status,expires_at,id);
        CREATE TABLE IF NOT EXISTS market_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL UNIQUE,
            buyer_character_id INTEGER NOT NULL,
            seller_character_id INTEGER NOT NULL,
            item_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price INTEGER NOT NULL,
            fee INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(listing_id) REFERENCES market_listings(id),
            FOREIGN KEY(buyer_character_id) REFERENCES characters(id),
            FOREIGN KEY(seller_character_id) REFERENCES characters(id)
        );
        CREATE TABLE IF NOT EXISTS game_group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_telegram_id INTEGER NOT NULL,
            sender_character_id INTEGER NOT NULL,
            message TEXT NOT NULL CHECK(length(message) BETWEEN 1 AND 400),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(group_id) REFERENCES game_groups(id) ON DELETE CASCADE,
            FOREIGN KEY(sender_telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(sender_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_group_messages_recent
            ON game_group_messages(group_id,id DESC);
        CREATE TABLE IF NOT EXISTS guild_text_inputs (
            telegram_id INTEGER PRIMARY KEY,
            action TEXT NOT NULL CHECK(action IN ('create','chat','search')),
            character_id INTEGER NOT NULL,
            parent_message_id INTEGER NOT NULL,
            prompt_message_id INTEGER,
            created_at REAL NOT NULL,
            FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_guilds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            leader_character_id INTEGER NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(leader_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_guild_members (
            guild_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL UNIQUE,
            role TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('leader','officer','member')),
            joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(guild_id,character_id),
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_guild_invites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            invited_telegram_id INTEGER NOT NULL,
            invited_by_character_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','accepted','declined','expired')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(guild_id,invited_telegram_id),
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE,
            FOREIGN KEY(invited_telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(invited_by_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_guild_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            sender_telegram_id INTEGER NOT NULL,
            sender_character_id INTEGER NOT NULL,
            message TEXT NOT NULL CHECK(length(message) BETWEEN 1 AND 400),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE,
            FOREIGN KEY(sender_telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(sender_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_guild_members_guild
            ON game_guild_members(guild_id,joined_at);
        CREATE INDEX IF NOT EXISTS idx_guild_invites_user
            ON game_guild_invites(invited_telegram_id,status);
        CREATE INDEX IF NOT EXISTS idx_guild_messages_recent
            ON game_guild_messages(guild_id,id DESC);
        CREATE TABLE IF NOT EXISTS dungeon_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER,
            dungeon_id TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'running'
                CHECK(status IN ('running','completed','failed','abandoned')),
            seed INTEGER NOT NULL,
            report_json TEXT,
            reward_claimed INTEGER NOT NULL DEFAULT 0 CHECK(reward_claimed IN (0,1)),
            started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            finished_at TEXT,
            FOREIGN KEY(group_id) REFERENCES game_groups(id) ON DELETE SET NULL
        );
        CREATE TABLE IF NOT EXISTS dungeon_run_members (
            run_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            result_hp INTEGER NOT NULL DEFAULT 0 CHECK(result_hp >= 0),
            xp_reward INTEGER NOT NULL DEFAULT 0 CHECK(xp_reward >= 0),
            gold_reward INTEGER NOT NULL DEFAULT 0 CHECK(gold_reward >= 0),
            item_reward TEXT,
            claimed INTEGER NOT NULL DEFAULT 0 CHECK(claimed IN (0,1)),
            PRIMARY KEY(run_id,character_id),
            FOREIGN KEY(run_id) REFERENCES dungeon_runs(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_friends_high ON friendships(user_high,status);
        CREATE INDEX IF NOT EXISTS idx_friends_low ON friendships(user_low,status);
        CREATE INDEX IF NOT EXISTS idx_group_invites_user
            ON game_group_invites(invited_telegram_id,status);
        CREATE TABLE IF NOT EXISTS community_text_inputs (
            telegram_id INTEGER PRIMARY KEY,
            action TEXT NOT NULL CHECK(action IN ('friend_add','referral')),
            character_id INTEGER NOT NULL,
            parent_message_id INTEGER NOT NULL,
            prompt_message_id INTEGER,
            created_at REAL NOT NULL,
            FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS community_action_inputs (
            telegram_id INTEGER PRIMARY KEY,
            action TEXT NOT NULL CHECK(action IN ('guild_event','market_sell','group_chat')),
            character_id INTEGER NOT NULL,
            payload TEXT,
            parent_message_id INTEGER NOT NULL,
            prompt_message_id INTEGER,
            created_at REAL NOT NULL,
            FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS community_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            starts_at TEXT NOT NULL,
            min_level INTEGER NOT NULL DEFAULT 1 CHECK(min_level BETWEEN 1 AND 60),
            max_level INTEGER NOT NULL DEFAULT 60 CHECK(max_level BETWEEN 1 AND 60),
            capacity INTEGER NOT NULL DEFAULT 100 CHECK(capacity BETWEEN 1 AND 500),
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed','cancelled')),
            created_by INTEGER NOT NULL,
            guild_id INTEGER,
            reward_xp INTEGER NOT NULL DEFAULT 0 CHECK(reward_xp BETWEEN 0 AND 100000),
            reward_gold INTEGER NOT NULL DEFAULT 0 CHECK(reward_gold BETWEEN 0 AND 1000000),
            rewards_distributed INTEGER NOT NULL DEFAULT 0 CHECK(rewards_distributed IN (0,1)),
            completed_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CHECK(min_level <= max_level),
            FOREIGN KEY(created_by) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS community_event_signups (
            event_id INTEGER NOT NULL,
            telegram_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL,
            joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(event_id,telegram_id),
            FOREIGN KEY(event_id) REFERENCES community_events(id) ON DELETE CASCADE,
            FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_community_events_upcoming
            ON community_events(status,starts_at,id);
        CREATE INDEX IF NOT EXISTS idx_community_event_signups_event
            ON community_event_signups(event_id,joined_at);
        CREATE TABLE IF NOT EXISTS community_event_reminders (
            event_id INTEGER NOT NULL,
            telegram_id INTEGER NOT NULL,
            reminder_minutes INTEGER NOT NULL CHECK(reminder_minutes IN (1440,60,15)),
            due_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','sending','sent','failed')),
            attempts INTEGER NOT NULL DEFAULT 0,
            claimed_at TEXT,
            sent_at TEXT,
            last_error TEXT,
            PRIMARY KEY(event_id,telegram_id,reminder_minutes),
            FOREIGN KEY(event_id) REFERENCES community_events(id) ON DELETE CASCADE,
            FOREIGN KEY(telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_community_event_reminders_due
            ON community_event_reminders(status,due_at);
    """)
    event_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(community_events)").fetchall()
    }
    event_migrations = {
        "guild_id": "ALTER TABLE community_events ADD COLUMN guild_id INTEGER REFERENCES game_guilds(id) ON DELETE CASCADE",
        "reward_xp": "ALTER TABLE community_events ADD COLUMN reward_xp INTEGER NOT NULL DEFAULT 0",
        "reward_gold": "ALTER TABLE community_events ADD COLUMN reward_gold INTEGER NOT NULL DEFAULT 0",
        "rewards_distributed": "ALTER TABLE community_events ADD COLUMN rewards_distributed INTEGER NOT NULL DEFAULT 0",
        "completed_at": "ALTER TABLE community_events ADD COLUMN completed_at TEXT",
    }
    for column, statement in event_migrations.items():
        if column not in event_columns:
            conn.execute(statement)

    member_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(dungeon_run_members)").fetchall()
    }
    if "claimed" not in member_columns:
        conn.execute(
            "ALTER TABLE dungeon_run_members ADD COLUMN claimed INTEGER NOT NULL DEFAULT 0 CHECK(claimed IN (0,1))"
        )


def request_friend(db: Any, sender_id: int, target_username: str) -> str:
    username = str(target_username or "").strip().lstrip("@").casefold()
    if not username or int(sender_id) <= 0:
        return "invalid"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        target = conn.execute(
            "SELECT telegram_id FROM users WHERE lower(username)=?",
            (username,),
        ).fetchone()
        if not target:
            return "not_found"
        target_id = int(target["telegram_id"])
        sender_id = int(sender_id)
        if target_id == sender_id:
            return "self"
        if not conn.execute("SELECT 1 FROM users WHERE telegram_id=?", (sender_id,)).fetchone():
            return "sender_missing"
        low, high = sorted((sender_id, target_id))
        existing = conn.execute(
            "SELECT requested_by,status FROM friendships WHERE user_low=? AND user_high=?",
            (low, high),
        ).fetchone()
        if existing:
            if existing["status"] == "accepted":
                return "already_friends"
            if existing["status"] == "blocked":
                return "blocked"
            if int(existing["requested_by"]) != sender_id:
                conn.execute(
                    """UPDATE friendships SET status='accepted',updated_at=CURRENT_TIMESTAMP
                       WHERE user_low=? AND user_high=? AND status='pending'""",
                    (low, high),
                )
                return "accepted"
            return "already_pending"
        conn.execute(
            "INSERT INTO friendships(user_low,user_high,requested_by) VALUES(?,?,?)",
            (low, high, sender_id),
        )
        return "sent"


def accept_friend(db: Any, receiver_id: int, requester_id: int) -> bool:
    low, high = sorted((int(receiver_id), int(requester_id)))
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            """UPDATE friendships SET status='accepted',updated_at=CURRENT_TIMESTAMP
               WHERE user_low=? AND user_high=? AND requested_by=?
                 AND status='pending'""",
            (low, high, requester_id),
        )
        return cursor.rowcount == 1


def list_friends(db: Any, telegram_id: int) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT u.telegram_id,u.username,u.first_name
               FROM friendships f
               JOIN users u ON u.telegram_id=CASE
                   WHEN f.user_low=? THEN f.user_high ELSE f.user_low END
               WHERE (f.user_low=? OR f.user_high=?) AND f.status='accepted'
               ORDER BY COALESCE(u.username,u.first_name),u.telegram_id""",
            (telegram_id, telegram_id, telegram_id),
        ).fetchall()
        return [dict(row) for row in rows]


def incoming_friend_requests(db: Any, telegram_id: int) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT u.telegram_id,u.username,u.first_name,f.created_at
               FROM friendships f JOIN users u
                 ON u.telegram_id=CASE WHEN f.user_low=? THEN f.user_high ELSE f.user_low END
               WHERE (f.user_low=? OR f.user_high=?) AND f.status='pending'
                 AND f.requested_by<>?
               ORDER BY f.created_at""",
            (telegram_id, telegram_id, telegram_id, telegram_id),
        ).fetchall()
        return [dict(row) for row in rows]


def get_referral_code(db: Any, telegram_id: int) -> str | None:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM users WHERE telegram_id=?", (telegram_id,)).fetchone():
            return None
        row = conn.execute(
            "SELECT code FROM referral_codes WHERE telegram_id=?", (telegram_id,)
        ).fetchone()
        if row:
            return str(row["code"])
        for _ in range(8):
            code = secrets.token_hex(4).upper()
            try:
                conn.execute(
                    "INSERT INTO referral_codes(telegram_id,code) VALUES(?,?)",
                    (telegram_id, code),
                )
                return code
            except sqlite3.IntegrityError:
                continue
        raise RuntimeError("No se pudo generar un código de referido único")


def register_referral(db: Any, referred_id: int, code: str) -> str:
    normalized = str(code or "").strip().upper()
    if not normalized:
        return "invalid"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        referrer = conn.execute(
            "SELECT telegram_id FROM referral_codes WHERE code=?", (normalized,)
        ).fetchone()
        if not referrer:
            return "not_found"
        referrer_id = int(referrer["telegram_id"])
        if referrer_id == int(referred_id):
            return "self"
        if not conn.execute("SELECT 1 FROM users WHERE telegram_id=?", (referred_id,)).fetchone():
            return "user_missing"
        prior_progress = conn.execute(
            "SELECT MAX(level) AS level FROM characters WHERE telegram_id=?",
            (referred_id,),
        ).fetchone()
        if prior_progress and prior_progress["level"] is not None and int(prior_progress["level"]) >= REFERRAL_LEVEL_MILESTONE:
            return "too_late"
        try:
            conn.execute(
                "INSERT INTO referrals(referred_telegram_id,referrer_telegram_id) VALUES(?,?)",
                (referred_id, referrer_id),
            )
        except sqlite3.IntegrityError:
            return "already_registered"
        return "registered"


def apply_referral_milestone(conn: sqlite3.Connection, character_id: int, new_level: int) -> bool:
    """Paga una sola vez cuando el referido llega al nivel 5 y ambos tienen héroe."""
    if int(new_level) < REFERRAL_LEVEL_MILESTONE:
        return False
    referred = conn.execute(
        "SELECT telegram_id FROM characters WHERE id=?", (character_id,)
    ).fetchone()
    if not referred:
        return False
    referral = conn.execute(
        """SELECT referrer_telegram_id FROM referrals
           WHERE referred_telegram_id=? AND status='pending'""",
        (referred["telegram_id"],),
    ).fetchone()
    if not referral:
        return False
    referrer_character = conn.execute(
        "SELECT id FROM characters WHERE telegram_id=? ORDER BY id LIMIT 1",
        (referral["referrer_telegram_id"],),
    ).fetchone()
    referred_character = conn.execute(
        "SELECT id FROM characters WHERE telegram_id=? ORDER BY id LIMIT 1",
        (referred["telegram_id"],),
    ).fetchone()
    if not referrer_character or not referred_character:
        return False
    cursor = conn.execute(
        """UPDATE referrals SET status='rewarded',rewarded_at=CURRENT_TIMESTAMP
           WHERE referred_telegram_id=? AND status='pending'""",
        (referred["telegram_id"],),
    )
    if cursor.rowcount != 1:
        return False
    conn.execute(
        "UPDATE characters SET gold=gold+? WHERE id IN (?,?)",
        (REFERRAL_GOLD_REWARD, referrer_character["id"], referred_character["id"]),
    )
    conn.execute(
        "INSERT INTO audit_log(event,details) VALUES('referral_rewarded',?)",
        (f"referrer={referral['referrer_telegram_id']};referred={referred['telegram_id']};gold={REFERRAL_GOLD_REWARD}",),
    )
    return True



def set_community_text_input(
    db: Any, telegram_id: int, action: str, character_id: int,
    parent_message_id: int, prompt_message_id: int | None = None,
) -> None:
    if action not in ("friend_add", "referral"):
        raise ValueError("Invalid community input action")
    with db.connection() as conn:
        conn.execute(
            """INSERT INTO community_text_inputs(
                   telegram_id,action,character_id,parent_message_id,prompt_message_id,created_at
               ) VALUES(?,?,?,?,?,?) ON CONFLICT(telegram_id) DO UPDATE SET
               action=excluded.action,character_id=excluded.character_id,
               parent_message_id=excluded.parent_message_id,
               prompt_message_id=excluded.prompt_message_id,created_at=excluded.created_at""",
            (int(telegram_id), action, int(character_id), int(parent_message_id),
             int(prompt_message_id) if prompt_message_id is not None else None, time.time()),
        )


def set_community_action_input(
    db: Any, telegram_id: int, action: str, character_id: int,
    parent_message_id: int, prompt_message_id: int | None = None,
    payload: str | None = None,
) -> None:
    if action not in ("guild_event", "market_sell", "group_chat"):
        raise ValueError("Invalid community action input")
    with db.connection() as conn:
        conn.execute(
            """INSERT INTO community_action_inputs(
                   telegram_id,action,character_id,payload,parent_message_id,prompt_message_id,created_at
               ) VALUES(?,?,?,?,?,?,?) ON CONFLICT(telegram_id) DO UPDATE SET
               action=excluded.action,character_id=excluded.character_id,payload=excluded.payload,
               parent_message_id=excluded.parent_message_id,
               prompt_message_id=excluded.prompt_message_id,created_at=excluded.created_at""",
            (int(telegram_id), action, int(character_id), payload, int(parent_message_id),
             int(prompt_message_id) if prompt_message_id is not None else None, time.time()),
        )


def get_community_action_input(db: Any, telegram_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        row = conn.execute(
            "SELECT action,character_id,payload,parent_message_id,prompt_message_id,created_at FROM community_action_inputs WHERE telegram_id=?",
            (int(telegram_id),),
        ).fetchone()
        if not row:
            return None
        result = dict(row)
        if time.time() - float(result["created_at"]) > 600:
            conn.execute("DELETE FROM community_action_inputs WHERE telegram_id=?", (int(telegram_id),))
            return None
        return result


def clear_community_action_input(db: Any, telegram_id: int) -> None:
    with db.connection() as conn:
        conn.execute("DELETE FROM community_action_inputs WHERE telegram_id=?", (int(telegram_id),))


def get_community_text_input(db: Any, telegram_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        row = conn.execute(
            "SELECT action,character_id,parent_message_id,prompt_message_id,created_at FROM community_text_inputs WHERE telegram_id=?",
            (int(telegram_id),),
        ).fetchone()
        if not row:
            return None
        result = dict(row)
        if time.time() - float(result["created_at"]) > 600:
            conn.execute("DELETE FROM community_text_inputs WHERE telegram_id=?", (int(telegram_id),))
            return None
        return result


def clear_community_text_input(db: Any, telegram_id: int) -> None:
    with db.connection() as conn:
        conn.execute("DELETE FROM community_text_inputs WHERE telegram_id=?", (int(telegram_id),))


def _normalize_event_details(
    title: str, description: str, starts_at: str,
    min_level: int, max_level: int, capacity: int,
    reward_xp: int, reward_gold: int,
) -> tuple[str, str, str, int, int, int, int, int] | None:
    clean_title = " ".join(str(title or "").split())
    clean_description = str(description or "").strip()[:500]
    try:
        low, high, places = int(min_level), int(max_level), int(capacity)
        xp, gold = int(reward_xp), int(reward_gold)
        parsed = datetime.fromisoformat(str(starts_at).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if not 3 <= len(clean_title) <= 60:
        return None
    if not 1 <= low <= high <= 60 or not 1 <= places <= 500:
        return None
    if not 0 <= xp <= 100000 or not 0 <= gold <= 1000000:
        return None
    if parsed.tzinfo is None or parsed <= datetime.now(timezone.utc):
        return None
    normalized_time = parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    return clean_title, clean_description, normalized_time, low, high, places, xp, gold


def list_community_events(
    db: Any, limit: int = 10, *, telegram_id: int | None = None,
    guild_id: int | None = None,
) -> list[dict[str, Any]]:
    filters = ["e.status='open'", "e.starts_at >= datetime('now','-1 day')"]
    params: list[Any] = []
    if guild_id is None:
        filters.append("e.guild_id IS NULL")
    else:
        filters.append("e.guild_id=?")
        params.append(int(guild_id))
    join_signup = ""
    signup_column = "0 AS is_registered"
    if telegram_id is not None:
        join_signup = "LEFT JOIN community_event_signups mine ON mine.event_id=e.id AND mine.telegram_id=?"
        params.insert(0, int(telegram_id))
        signup_column = "CASE WHEN mine.telegram_id IS NULL THEN 0 ELSE 1 END AS is_registered"
    params.append(max(1, min(int(limit), 30)))
    with db.connection() as conn:
        rows = conn.execute(
            f"""SELECT e.*,COUNT(s.telegram_id) AS participant_count,{signup_column}
                FROM community_events e
                LEFT JOIN community_event_signups s ON s.event_id=e.id
                {join_signup}
                WHERE {' AND '.join(filters)}
                GROUP BY e.id ORDER BY e.starts_at,e.id LIMIT ?""",
            tuple(params),
        ).fetchall()
        return [dict(row) for row in rows]


def create_community_event(
    db: Any, created_by: int, title: str, description: str, starts_at: str,
    min_level: int = 1, max_level: int = 60, capacity: int = 100,
    reward_xp: int = 0, reward_gold: int = 0,
) -> int | None:
    clean = _normalize_event_details(
        title, description, starts_at, min_level, max_level,
        capacity, reward_xp, reward_gold,
    )
    if clean is None:
        return None
    clean_title, clean_description, starts, low, high, places, xp, gold = clean
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM users WHERE telegram_id=?", (int(created_by),)).fetchone():
            return None
        cursor = conn.execute(
            """INSERT INTO community_events(
                   title,description,starts_at,min_level,max_level,capacity,
                   created_by,reward_xp,reward_gold
               ) VALUES(?,?,?,?,?,?,?,?,?)""",
            (clean_title, clean_description, starts, low, high, places,
             int(created_by), xp, gold),
        )
        return int(cursor.lastrowid)


def create_guild_community_event(
    db: Any, character_id: int, title: str, description: str, starts_at: str,
    min_level: int = 1, max_level: int = 60, capacity: int = 30,
    reward_xp: int = 0, reward_gold: int = 0,
) -> int | None:
    clean = _normalize_event_details(
        title, description, starts_at, min_level, max_level,
        capacity, reward_xp, reward_gold,
    )
    if clean is None:
        return None
    clean_title, clean_description, starts, low, high, places, xp, gold = clean
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = conn.execute(
            """SELECT g.id,c.telegram_id,gm.role
               FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               JOIN characters c ON c.id=gm.character_id
               WHERE gm.character_id=? AND g.status='active'
                 AND gm.role IN ('leader','officer')""",
            (int(character_id),),
        ).fetchone()
        if not member:
            return None
        cursor = conn.execute(
            """INSERT INTO community_events(
                   title,description,starts_at,min_level,max_level,capacity,
                   created_by,guild_id,reward_xp,reward_gold
               ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (clean_title, clean_description, starts, low, high, places,
             int(member["telegram_id"]), int(member["id"]), xp, gold),
        )
        return int(cursor.lastrowid)


def close_community_event(db: Any, event_id: int, created_by: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            """UPDATE community_events SET status='closed'
               WHERE id=? AND created_by=? AND status='open'""",
            (int(event_id), int(created_by)),
        )
        return cursor.rowcount == 1


def join_community_event(db: Any, telegram_id: int, character_id: int, event_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        character = conn.execute(
            "SELECT telegram_id,level FROM characters WHERE id=?", (int(character_id),)
        ).fetchone()
        if not character or int(character["telegram_id"]) != int(telegram_id):
            return "not_owner"
        event = conn.execute(
            "SELECT * FROM community_events WHERE id=? AND status='open'", (int(event_id),)
        ).fetchone()
        if not event:
            return "not_available"
        if event["guild_id"] is not None and not conn.execute(
            """SELECT 1 FROM game_guild_members gm
               WHERE gm.guild_id=? AND gm.character_id=?""",
            (int(event["guild_id"]), int(character_id)),
        ).fetchone():
            return "not_guild_member"
        if not int(event["min_level"]) <= int(character["level"]) <= int(event["max_level"]):
            return "level"
        if conn.execute(
            "SELECT 1 FROM community_event_signups WHERE event_id=? AND telegram_id=?",
            (int(event_id), int(telegram_id)),
        ).fetchone():
            return "already_joined"
        count = int(conn.execute(
            "SELECT COUNT(*) FROM community_event_signups WHERE event_id=?", (int(event_id),)
        ).fetchone()[0])
        if count >= int(event["capacity"]):
            return "full"
        conn.execute(
            "INSERT INTO community_event_signups(event_id,telegram_id,character_id) VALUES(?,?,?)",
            (int(event_id), int(telegram_id), int(character_id)),
        )
        starts = datetime.strptime(str(event["starts_at"]), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        for minutes in (1440, 60, 15):
            due = starts.timestamp() - minutes * 60
            if due > time.time():
                due_text = datetime.fromtimestamp(due, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                conn.execute(
                    """INSERT OR IGNORE INTO community_event_reminders(
                           event_id,telegram_id,reminder_minutes,due_at
                       ) VALUES(?,?,?,?)""",
                    (int(event_id), int(telegram_id), minutes, due_text),
                )
        return "joined"


def leave_community_event(db: Any, telegram_id: int, event_id: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        event = conn.execute(
            "SELECT starts_at,status FROM community_events WHERE id=?", (int(event_id),)
        ).fetchone()
        if not event or event["status"] != "open":
            return False
        if str(event["starts_at"]) <= datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"):
            return False
        cursor = conn.execute(
            "DELETE FROM community_event_signups WHERE event_id=? AND telegram_id=?",
            (int(event_id), int(telegram_id)),
        )
        if cursor.rowcount:
            conn.execute(
                "DELETE FROM community_event_reminders WHERE event_id=? AND telegram_id=? AND status='pending'",
                (int(event_id), int(telegram_id)),
            )
        return cursor.rowcount == 1


def claim_due_event_reminders(db: Any, limit: int = 100) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    stale = (datetime.now(timezone.utc) - timedelta(minutes=3)).strftime("%Y-%m-%d %H:%M:%S")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """UPDATE community_event_reminders SET status='pending',claimed_at=NULL
               WHERE status='sending' AND claimed_at<?""",
            (stale,),
        )
        rows = conn.execute(
            """SELECT n.event_id,n.telegram_id,n.reminder_minutes,e.title,e.starts_at
               FROM community_event_reminders n
               JOIN community_events e ON e.id=n.event_id
               WHERE n.status='pending' AND n.due_at<=? AND e.status='open'
               ORDER BY n.due_at,n.event_id LIMIT ?""",
            (now, max(1, min(int(limit), 500))),
        ).fetchall()
        claimed = []
        for row in rows:
            cursor = conn.execute(
                """UPDATE community_event_reminders SET status='sending',claimed_at=?,attempts=attempts+1
                   WHERE event_id=? AND telegram_id=? AND reminder_minutes=? AND status='pending'""",
                (now, row["event_id"], row["telegram_id"], row["reminder_minutes"]),
            )
            if cursor.rowcount == 1:
                claimed.append(dict(row))
        return claimed


def finish_event_reminder(
    db: Any, event_id: int, telegram_id: int, reminder_minutes: int,
    *, sent: bool, error: str = "",
) -> None:
    with db.connection() as conn:
        row = conn.execute(
            """SELECT attempts FROM community_event_reminders
               WHERE event_id=? AND telegram_id=? AND reminder_minutes=? AND status='sending'""",
            (int(event_id), int(telegram_id), int(reminder_minutes)),
        ).fetchone()
        if not row:
            return
        status = "sent" if sent else ("failed" if int(row["attempts"]) >= 5 else "pending")
        conn.execute(
            """UPDATE community_event_reminders
               SET status=?,claimed_at=NULL,
                   sent_at=CASE WHEN ?='sent' THEN CURRENT_TIMESTAMP ELSE sent_at END,
                   last_error=?
               WHERE event_id=? AND telegram_id=? AND reminder_minutes=? AND status='sending'""",
            (status, status, str(error)[:250], int(event_id), int(telegram_id), int(reminder_minutes)),
        )


def cancel_community_event(db: Any, event_id: int, actor_id: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            """UPDATE community_events SET status='cancelled'
               WHERE id=? AND created_by=? AND status IN ('open','closed')
                 AND rewards_distributed=0""",
            (int(event_id), int(actor_id)),
        )
        if cursor.rowcount:
            conn.execute(
                """UPDATE community_event_reminders SET status='failed',
                   last_error='Evento cancelado',claimed_at=NULL
                   WHERE event_id=? AND status IN ('pending','sending')""",
                (int(event_id),),
            )
        return cursor.rowcount == 1


def complete_community_event(db: Any, event_id: int, actor_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        event = conn.execute(
            """SELECT * FROM community_events
               WHERE id=? AND created_by=? AND status IN ('open','closed') AND rewards_distributed=0""",
            (int(event_id), int(actor_id)),
        ).fetchone()
        if not event or str(event["starts_at"]) > datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"):
            return None
        participants = conn.execute(
            """SELECT s.character_id,s.telegram_id,c.level,c.xp,c.name
               FROM community_event_signups s
               JOIN characters c ON c.id=s.character_id
               WHERE s.event_id=? ORDER BY s.joined_at,s.telegram_id""",
            (int(event_id),),
        ).fetchall()
        rewards = []
        for participant in participants:
            level, xp = apply_experience(
                int(participant["level"]), int(participant["xp"]), int(event["reward_xp"])
            )
            conn.execute(
                "UPDATE characters SET level=?,xp=?,gold=gold+? WHERE id=?",
                (level, xp, int(event["reward_gold"]), participant["character_id"]),
            )
            db._apply_level_growth(conn, int(participant["character_id"]), level)
            apply_referral_milestone(conn, int(participant["character_id"]), level)
            rewards.append({
                "telegram_id": int(participant["telegram_id"]),
                "character_id": int(participant["character_id"]),
                "name": str(participant["name"]),
            })
        conn.execute(
            """UPDATE community_events SET status='closed',rewards_distributed=1,
               completed_at=CURRENT_TIMESTAMP WHERE id=? AND rewards_distributed=0""",
            (int(event_id),),
        )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('community_event_completed',?)",
            (f"event={event_id};participants={len(rewards)};xp={event['reward_xp']};gold={event['reward_gold']}",),
        )
        return {
            "event_id": int(event_id),
            "title": str(event["title"]),
            "participants": rewards,
            "reward_xp": int(event["reward_xp"]),
            "reward_gold": int(event["reward_gold"]),
        }


def get_player_rankings(db: Any, limit: int = 10) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 50))
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT c.name,c.level,c.xp,c.faction_id,c.class_id,
                      g.name AS guild_name
               FROM characters c
               LEFT JOIN game_guild_members gm ON gm.character_id=c.id
               LEFT JOIN game_guilds g ON g.id=gm.guild_id AND g.status='active'
               ORDER BY c.level DESC,c.xp DESC,c.name COLLATE NOCASE
               LIMIT ?""",
            (safe_limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_guild_rankings(db: Any, limit: int = 10) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 50))
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT g.id,g.name,COUNT(gm.character_id) AS member_count,
                      COALESCE(SUM(c.level),0) AS total_levels,
                      COALESCE(MAX(c.level),0) AS highest_level
               FROM game_guilds g
               JOIN game_guild_members gm ON gm.guild_id=g.id
               JOIN characters c ON c.id=gm.character_id
               WHERE g.status='active'
               GROUP BY g.id
               ORDER BY total_levels DESC,member_count DESC,highest_level DESC,g.name COLLATE NOCASE
               LIMIT ?""",
            (safe_limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def create_market_listing(
    db: Any, seller_character_id: int, item_id: str, quantity: int, total_price: int
) -> int | None:
    quantity, total_price = int(quantity), int(total_price)
    if quantity <= 0 or quantity > 10000 or total_price <= 0 or total_price > 1_000_000_000:
        return None
    if not get_item(item_id):
        return None
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owned = conn.execute(
            "SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
            (seller_character_id, item_id),
        ).fetchone()
        if not owned or int(owned["quantity"]) < quantity:
            return None
        remaining = int(owned["quantity"]) - quantity
        if remaining:
            conn.execute(
                "UPDATE inventory SET quantity=? WHERE character_id=? AND item_id=?",
                (remaining, seller_character_id, item_id),
            )
        else:
            conn.execute(
                "DELETE FROM inventory WHERE character_id=? AND item_id=?",
                (seller_character_id, item_id),
            )
        cursor = conn.execute(
            """INSERT INTO market_listings(seller_character_id,item_id,quantity,price)
               VALUES(?,?,?,?)""",
            (seller_character_id, item_id, quantity, total_price),
        )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('market_listed',?)",
            (f"character_id={seller_character_id};item={item_id};quantity={quantity};price={total_price}",),
        )
        return int(cursor.lastrowid)


def expire_market_listings(db: Any) -> int:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute(
            """SELECT id,seller_character_id,item_id,quantity FROM market_listings
               WHERE status='active' AND expires_at<=CURRENT_TIMESTAMP"""
        ).fetchall()
        for row in rows:
            conn.execute(
                """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,?)
                   ON CONFLICT(character_id,item_id) DO UPDATE
                   SET quantity=quantity+excluded.quantity""",
                (row["seller_character_id"], row["item_id"], row["quantity"]),
            )
            conn.execute(
                """UPDATE market_listings SET status='expired',completed_at=CURRENT_TIMESTAMP
                   WHERE id=? AND status='active'""",
                (row["id"],),
            )
        return len(rows)


def get_market_listings(db: Any, limit: int = 20) -> list[dict[str, Any]]:
    expire_market_listings(db)
    safe_limit = max(1, min(int(limit), 100))
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT l.*,c.name AS seller_name FROM market_listings l
               JOIN characters c ON c.id=l.seller_character_id
               WHERE l.status='active' AND l.expires_at>CURRENT_TIMESTAMP
               ORDER BY l.created_at DESC,l.id DESC LIMIT ?""",
            (safe_limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def buy_market_listing(db: Any, buyer_character_id: int, listing_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        listing = conn.execute(
            """SELECT * FROM market_listings
               WHERE id=? AND status='active' AND expires_at>CURRENT_TIMESTAMP""",
            (listing_id,),
        ).fetchone()
        if not listing or int(listing["seller_character_id"]) == int(buyer_character_id):
            return None
        buyer = conn.execute(
            "SELECT gold FROM characters WHERE id=?", (buyer_character_id,)
        ).fetchone()
        if not buyer or int(buyer["gold"]) < int(listing["price"]):
            return None
        item = get_item(str(listing["item_id"]))
        if not item:
            return None
        fee = max(1, int(listing["price"]) * MARKET_FEE_PERCENT // 100)
        seller_receives = int(listing["price"]) - fee
        if seller_receives < 0:
            return None
        cursor = conn.execute(
            """UPDATE market_listings
               SET status='sold',buyer_character_id=?,completed_at=CURRENT_TIMESTAMP
               WHERE id=? AND status='active' AND expires_at>CURRENT_TIMESTAMP""",
            (buyer_character_id, listing_id),
        )
        if cursor.rowcount != 1:
            return None
        conn.execute(
            "UPDATE characters SET gold=gold-? WHERE id=? AND gold>=?",
            (listing["price"], buyer_character_id, listing["price"]),
        )
        conn.execute(
            "UPDATE characters SET gold=gold+? WHERE id=?",
            (seller_receives, listing["seller_character_id"]),
        )
        conn.execute(
            """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,?)
               ON CONFLICT(character_id,item_id) DO UPDATE
               SET quantity=quantity+excluded.quantity""",
            (buyer_character_id, listing["item_id"], listing["quantity"]),
        )
        conn.execute(
            """INSERT INTO market_transactions(
                listing_id,buyer_character_id,seller_character_id,item_id,
                quantity,price,fee
            ) VALUES(?,?,?,?,?,?,?)""",
            (listing_id, buyer_character_id, listing["seller_character_id"],
             listing["item_id"], listing["quantity"], listing["price"], fee),
        )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('market_sold',?)",
            (f"listing={listing_id};buyer={buyer_character_id};seller={listing['seller_character_id']};price={listing['price']};fee={fee}",),
        )
        return {
            "listing_id": int(listing_id), "item_id": str(listing["item_id"]),
            "quantity": int(listing["quantity"]), "price": int(listing["price"]),
            "fee": fee, "seller_receives": seller_receives,
        }


def cancel_market_listing(db: Any, seller_character_id: int, listing_id: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        listing = conn.execute(
            """SELECT item_id,quantity FROM market_listings
               WHERE id=? AND seller_character_id=? AND status='active'""",
            (listing_id, seller_character_id),
        ).fetchone()
        if not listing:
            return False
        cursor = conn.execute(
            """UPDATE market_listings SET status='cancelled',completed_at=CURRENT_TIMESTAMP
               WHERE id=? AND seller_character_id=? AND status='active'""",
            (listing_id, seller_character_id),
        )
        if cursor.rowcount != 1:
            return False
        conn.execute(
            """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,?)
               ON CONFLICT(character_id,item_id) DO UPDATE
               SET quantity=quantity+excluded.quantity""",
            (seller_character_id, listing["item_id"], listing["quantity"]),
        )
        return True


def create_group(db: Any, leader_character_id: int) -> int | None:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM characters WHERE id=?", (leader_character_id,)).fetchone():
            return None
        occupied = conn.execute(
            """SELECT 1 FROM game_group_members gm JOIN game_groups g ON g.id=gm.group_id
               WHERE gm.character_id=? AND g.status='active'""",
            (leader_character_id,),
        ).fetchone()
        if occupied:
            return None
        cursor = conn.execute(
            "INSERT INTO game_groups(leader_character_id) VALUES(?)", (leader_character_id,)
        )
        group_id = int(cursor.lastrowid)
        conn.execute(
            "INSERT INTO game_group_members(group_id,character_id,role) VALUES(?,?,'damage')",
            (group_id, leader_character_id),
        )
        return group_id


def invite_group_friend(db: Any, leader_character_id: int, friend_telegram_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        group = conn.execute(
            """SELECT g.id FROM game_groups g JOIN game_group_members gm ON gm.group_id=g.id
               WHERE g.leader_character_id=? AND gm.character_id=? AND g.status='active'""",
            (leader_character_id, leader_character_id),
        ).fetchone()
        if not group:
            return "not_leader"
        group_id = int(group["id"])
        leader_owner_row = conn.execute(
            "SELECT telegram_id FROM characters WHERE id=?", (leader_character_id,)
        ).fetchone()
        if not leader_owner_row:
            return "not_leader"
        leader_owner = int(leader_owner_row["telegram_id"])
        low, high = sorted((int(friend_telegram_id), leader_owner))
        friendship = conn.execute(
            """SELECT 1 FROM friendships
               WHERE user_low=? AND user_high=? AND status='accepted'""",
            (low, high),
        ).fetchone()
        if not friendship:
            return "not_friend"
        if conn.execute(
            """SELECT 1 FROM game_group_members gm
               JOIN game_groups g ON g.id=gm.group_id
               JOIN characters c ON c.id=gm.character_id
               WHERE c.telegram_id=? AND g.status='active'""",
            (friend_telegram_id,),
        ).fetchone():
            return "already_grouped"
        count = int(conn.execute(
            "SELECT COUNT(*) AS n FROM game_group_members WHERE group_id=?", (group_id,)
        ).fetchone()["n"])
        if count >= MAX_GROUP_MEMBERS:
            return "full"
        if not conn.execute("SELECT 1 FROM users WHERE telegram_id=?", (friend_telegram_id,)).fetchone():
            return "user_missing"
        existing = conn.execute(
            """SELECT status FROM game_group_invites
               WHERE group_id=? AND invited_telegram_id=?""",
            (group_id, friend_telegram_id),
        ).fetchone()
        if existing and existing["status"] == "pending":
            return "already_invited"
        conn.execute(
            """INSERT INTO game_group_invites(group_id,invited_telegram_id,invited_by_character_id,status)
               VALUES(?,?,?,'pending')
               ON CONFLICT(group_id,invited_telegram_id) DO UPDATE
               SET invited_by_character_id=excluded.invited_by_character_id,
                   status='pending',created_at=CURRENT_TIMESTAMP""",
            (group_id, friend_telegram_id, leader_character_id),
        )
        return "sent"


def accept_group_invite(db: Any, telegram_id: int, character_id: int, group_id: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owner = conn.execute(
            "SELECT telegram_id FROM characters WHERE id=?", (character_id,)
        ).fetchone()
        invite = conn.execute(
            """SELECT id FROM game_group_invites WHERE group_id=?
               AND invited_telegram_id=? AND status='pending'""",
            (group_id, telegram_id),
        ).fetchone()
        group = conn.execute(
            "SELECT status FROM game_groups WHERE id=?", (group_id,)
        ).fetchone()
        if not owner or int(owner["telegram_id"]) != int(telegram_id) or not invite:
            return False
        if not group or group["status"] != "active":
            return False
        if conn.execute(
            """SELECT 1 FROM game_group_members gm JOIN game_groups g ON g.id=gm.group_id
               WHERE gm.character_id=? AND g.status='active'""",
            (character_id,),
        ).fetchone():
            return False
        count = int(conn.execute(
            "SELECT COUNT(*) AS n FROM game_group_members WHERE group_id=?", (group_id,)
        ).fetchone()["n"])
        if count >= MAX_GROUP_MEMBERS:
            return False
        conn.execute(
            "INSERT INTO game_group_members(group_id,character_id) VALUES(?,?)",
            (group_id, character_id),
        )
        conn.execute(
            "UPDATE game_group_invites SET status='accepted' WHERE id=? AND status='pending'",
            (invite["id"],),
        )
        return True



def incoming_group_invites(db: Any, telegram_id: int) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT i.group_id,i.created_at,c.name AS leader_name
               FROM game_group_invites i
               JOIN game_groups g ON g.id=i.group_id
               JOIN characters c ON c.id=g.leader_character_id
               WHERE i.invited_telegram_id=? AND i.status='pending'
                 AND g.status='active'
               ORDER BY i.created_at""",
            (telegram_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_group_for_character(db: Any, character_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        group = conn.execute(
            """SELECT g.* FROM game_groups g JOIN game_group_members gm ON gm.group_id=g.id
               WHERE gm.character_id=? AND g.status='active'""",
            (character_id,),
        ).fetchone()
        if not group:
            return None
        members = conn.execute(
            """SELECT c.id,c.name,c.level,c.class_id,gm.role
               FROM game_group_members gm JOIN characters c ON c.id=gm.character_id
               WHERE gm.group_id=? ORDER BY gm.joined_at,c.id""",
            (group["id"],),
        ).fetchall()
        result = dict(group)
        result["members"] = [dict(row) for row in members]
        return result


def leave_group(db: Any, character_id: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        group = conn.execute(
            """SELECT g.id,g.leader_character_id FROM game_groups g
               JOIN game_group_members gm ON gm.group_id=g.id
               WHERE gm.character_id=? AND g.status='active'""",
            (character_id,),
        ).fetchone()
        if not group:
            return False
        if int(group["leader_character_id"]) == int(character_id):
            conn.execute("UPDATE game_groups SET status='closed' WHERE id=?", (group["id"],))
            conn.execute("DELETE FROM game_group_invites WHERE group_id=?", (group["id"],))
            conn.execute("DELETE FROM game_group_members WHERE group_id=?", (group["id"],))
        else:
            conn.execute(
                "DELETE FROM game_group_members WHERE group_id=? AND character_id=?",
                (group["id"], character_id),
            )
        return True


def save_dungeon_run(
    db: Any, group_id: int, dungeon_id: str, difficulty: str,
    seed: int, result: dict[str, Any],
) -> int | None:
    """Guarda un informe completo y las recompensas pendientes en una sola transacción."""
    from dungeon_data import DUNGEONS, DUNGEON_DIFFICULTIES

    if dungeon_id not in DUNGEONS or difficulty not in DUNGEON_DIFFICULTIES:
        return None
    rewards = result.get("rewards")
    if not isinstance(rewards, list) or not rewards:
        return None
    if any(
        not isinstance(row, dict)
        or int(row.get("character_id", 0)) <= 0
        or min(int(row.get("xp", 0)), int(row.get("gold", 0)), int(row.get("hp_remaining", 0))) < 0
        or (row.get("item_id") is not None and not get_item(str(row["item_id"])))
        for row in rewards
    ):
        return None
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        group = conn.execute(
            "SELECT status FROM game_groups WHERE id=?", (group_id,)
        ).fetchone()
        if not group or group["status"] != "active":
            return None
        member_ids = {
            int(row["character_id"]) for row in conn.execute(
                "SELECT character_id FROM game_group_members WHERE group_id=?",
                (group_id,),
            ).fetchall()
        }
        reward_ids = {int(row["character_id"]) for row in rewards}
        if not reward_ids or reward_ids != member_ids:
            return None
        recent = conn.execute(
            """SELECT 1 FROM dungeon_runs
               WHERE group_id=? AND dungeon_id=?
                 AND started_at>=datetime('now','-5 minutes') LIMIT 1""",
            (group_id, dungeon_id),
        ).fetchone()
        if recent:
            return None
        cursor = conn.execute(
            """INSERT INTO dungeon_runs(
                group_id,dungeon_id,difficulty,status,seed,report_json,finished_at
            ) VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP)""",
            (
                group_id, dungeon_id, difficulty,
                "completed" if bool(result.get("success")) else "failed",
                int(seed), json.dumps(result, ensure_ascii=False, sort_keys=True),
            ),
        )
        run_id = int(cursor.lastrowid)
        for row in rewards:
            daily_rewards = int(conn.execute(
                """SELECT COUNT(*) AS n
                   FROM dungeon_run_members m
                   JOIN dungeon_runs r ON r.id=m.run_id
                   WHERE m.character_id=? AND r.status='completed'
                     AND date(r.started_at)=date('now')""",
                (int(row["character_id"]),),
            ).fetchone()["n"])
            progress_reward_allowed = bool(result.get("success")) and daily_rewards < DAILY_DUNGEON_REWARD_LIMIT
            conn.execute(
                """INSERT INTO dungeon_run_members(
                    run_id,character_id,role,result_hp,xp_reward,gold_reward,item_reward
                ) VALUES(?,?,?,?,?,?,?)""",
                (
                    run_id, int(row["character_id"]), str(row.get("role", "damage")),
                    int(row.get("hp_remaining", 0)),
                    int(row.get("xp", 0)) if progress_reward_allowed else 0,
                    int(row.get("gold", 0)) if progress_reward_allowed else 0,
                    row.get("item_id") if result.get("success") else None,
                ),
            )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('dungeon_completed',?)",
            (f"run={run_id};group={group_id};dungeon={dungeon_id};difficulty={difficulty};success={int(bool(result.get('success')))}",),
        )
        return run_id


def unclaimed_dungeon_rewards(db: Any, character_id: int) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT m.run_id,m.role,m.result_hp,m.xp_reward,m.gold_reward,m.item_reward,
                      r.dungeon_id,r.difficulty,r.status,r.finished_at
               FROM dungeon_run_members m JOIN dungeon_runs r ON r.id=m.run_id
               WHERE m.character_id=? AND m.claimed=0 AND r.status IN ('completed','failed')
               ORDER BY r.id DESC""",
            (character_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def claim_dungeon_rewards(db: Any, run_id: int, character_id: int) -> dict[str, Any] | None:
    """Liquida la recompensa de un miembro una sola vez, dentro de BEGIN IMMEDIATE."""
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            """SELECT m.*,r.status AS run_status,r.dungeon_id
               FROM dungeon_run_members m JOIN dungeon_runs r ON r.id=m.run_id
               WHERE m.run_id=? AND m.character_id=? AND m.claimed=0
                 AND r.status IN ('completed','failed')""",
            (run_id, character_id),
        ).fetchone()
        if not row:
            return None
        character = conn.execute(
            "SELECT level,xp FROM characters WHERE id=?", (character_id,)
        ).fetchone()
        if not character:
            return None
        xp_reward = int(row["xp_reward"])
        gold_reward = int(row["gold_reward"])
        item_reward = row["item_reward"]
        if row["run_status"] != "completed":
            xp_reward = gold_reward = 0
            item_reward = None
        if item_reward is not None and not get_item(str(item_reward)):
            return None
        level, xp = apply_experience(
            int(character["level"]), int(character["xp"]), xp_reward
        )
        conn.execute(
            "UPDATE characters SET level=?,xp=?,gold=gold+? WHERE id=?",
            (level, xp, gold_reward, character_id),
        )
        db._apply_level_growth(conn, character_id, level)
        if xp_reward > 0:
            apply_referral_milestone(conn, character_id, level)
        stats = conn.execute(
            "SELECT max_hp FROM character_stats WHERE character_id=?",
            (character_id,),
        ).fetchone()
        if stats:
            final_hp = min(int(row["result_hp"]), int(stats["max_hp"]))
            conn.execute(
                "UPDATE character_stats SET hp=?,health_regen_at=? WHERE character_id=?",
                (final_hp, time.time(), character_id),
            )
        if item_reward:
            conn.execute(
                """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)
                   ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+1""",
                (character_id, item_reward),
            )
        cursor = conn.execute(
            "UPDATE dungeon_run_members SET claimed=1 WHERE run_id=? AND character_id=? AND claimed=0",
            (run_id, character_id),
        )
        if cursor.rowcount != 1:
            return None
        remaining = int(conn.execute(
            "SELECT COUNT(*) AS n FROM dungeon_run_members WHERE run_id=? AND claimed=0",
            (run_id,),
        ).fetchone()["n"])
        if remaining == 0:
            conn.execute("UPDATE dungeon_runs SET reward_claimed=1 WHERE id=?", (run_id,))
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('dungeon_reward_claimed',?)",
            (f"run={run_id};character={character_id};xp={xp_reward};gold={gold_reward};item={item_reward or ''}",),
        )
        return {
            "run_id": int(run_id), "character_id": int(character_id),
            "xp": xp_reward, "gold": gold_reward, "item_id": item_reward,
            "hp_remaining": int(row["result_hp"]),
        }


MAX_GUILD_MEMBERS = 30
GUILD_CHAT_RATE_LIMIT = 5
GUILD_CHAT_WINDOW_SECONDS = 60


def set_group_role(db: Any, character_id: int, role: str) -> bool:
    if role not in ("tank", "healer", "damage", "support"):
        return False
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            """UPDATE game_group_members SET role=?
               WHERE character_id=? AND group_id IN (
                   SELECT id FROM game_groups WHERE status='active'
               )""",
            (role, character_id),
        )
        return cursor.rowcount == 1


def post_group_message(
    db: Any, character_id: int, telegram_id: int, message: str
) -> dict[str, Any] | None:
    clean = " ".join(str(message or "").split())
    if not clean or len(clean) > 400:
        return None
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = conn.execute(
            """SELECT gm.group_id,c.name FROM game_group_members gm
               JOIN game_groups g ON g.id=gm.group_id
               JOIN characters c ON c.id=gm.character_id
               WHERE gm.character_id=? AND c.telegram_id=? AND g.status='active'""",
            (character_id, telegram_id),
        ).fetchone()
        if not member:
            return None
        recent = int(conn.execute(
            """SELECT COUNT(*) AS n FROM game_group_messages
               WHERE sender_telegram_id=? AND created_at>=datetime('now',?)""",
            (telegram_id, f"-{GUILD_CHAT_WINDOW_SECONDS} seconds"),
        ).fetchone()["n"])
        if recent >= GUILD_CHAT_RATE_LIMIT:
            return {"error": "rate_limited"}
        cursor = conn.execute(
            """INSERT INTO game_group_messages(
                group_id,sender_telegram_id,sender_character_id,message
            ) VALUES(?,?,?,?)""",
            (member["group_id"], telegram_id, character_id, clean),
        )
        conn.execute(
            """DELETE FROM game_group_messages
               WHERE group_id=? AND id NOT IN (
                   SELECT id FROM game_group_messages
                   WHERE group_id=? ORDER BY id DESC LIMIT 200
               )""",
            (member["group_id"], member["group_id"]),
        )
        recipients = conn.execute(
            """SELECT DISTINCT c.telegram_id FROM game_group_members gm
               JOIN characters c ON c.id=gm.character_id
               WHERE gm.group_id=? AND c.telegram_id<>?""",
            (member["group_id"], telegram_id),
        ).fetchall()
        return {
            "message_id": int(cursor.lastrowid),
            "group_id": int(member["group_id"]),
            "sender_name": str(member["name"]),
            "message": clean,
            "recipients": [int(row["telegram_id"]) for row in recipients],
        }


def recent_group_messages(db: Any, character_id: int, limit: int = 10) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 30))
    with db.connection() as conn:
        member = conn.execute(
            """SELECT gm.group_id FROM game_group_members gm
               JOIN game_groups g ON g.id=gm.group_id
               WHERE gm.character_id=? AND g.status='active'""",
            (character_id,),
        ).fetchone()
        if not member:
            return []
        rows = conn.execute(
            """SELECT m.sender_telegram_id,c.name AS sender_name,m.message,m.created_at
               FROM game_group_messages m
               JOIN characters c ON c.id=m.sender_character_id
               WHERE m.group_id=? ORDER BY m.id DESC LIMIT ?""",
            (member["group_id"], safe_limit),
        ).fetchall()
        return [dict(row) for row in reversed(rows)]


def create_guild(db: Any, leader_character_id: int, name: str) -> int | None:
    normalized = " ".join(str(name or "").split())
    if not 3 <= len(normalized) <= 24 or any(ord(ch) < 32 for ch in normalized):
        return None
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owner = conn.execute(
            "SELECT telegram_id FROM characters WHERE id=?", (leader_character_id,)
        ).fetchone()
        if not owner:
            return None
        occupied = conn.execute(
            """SELECT 1 FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               JOIN characters c ON c.id=gm.character_id
               WHERE c.telegram_id=? AND g.status='active'""",
            (owner["telegram_id"],),
        ).fetchone()
        if occupied:
            return None
        try:
            cursor = conn.execute(
                "INSERT INTO game_guilds(name,leader_character_id) VALUES(?,?)",
                (normalized, leader_character_id),
            )
        except sqlite3.IntegrityError:
            return None
        guild_id = int(cursor.lastrowid)
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'leader')",
            (guild_id, leader_character_id),
        )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_created',?)",
            (f"guild={guild_id};leader={leader_character_id}",),
        )
        return guild_id


def get_guild_for_character(db: Any, character_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        guild = conn.execute(
            """SELECT g.*,gm.role AS member_role
               FROM game_guilds g JOIN game_guild_members gm ON gm.guild_id=g.id
               WHERE gm.character_id=? AND g.status='active'""",
            (character_id,),
        ).fetchone()
        if not guild:
            return None
        members = conn.execute(
            """SELECT c.id,c.telegram_id,c.name,c.level,c.class_id,gm.role,gm.joined_at
               FROM game_guild_members gm JOIN characters c ON c.id=gm.character_id
               WHERE gm.guild_id=? ORDER BY
                 CASE gm.role WHEN 'leader' THEN 0 WHEN 'officer' THEN 1 ELSE 2 END,
                 gm.joined_at,c.id""",
            (guild["id"],),
        ).fetchall()
        result = dict(guild)
        result["members"] = [dict(row) for row in members]
        return result


def list_public_guilds(
    db: Any, query: str = "", limit: int = 8, offset: int = 0
) -> list[dict[str, Any]]:
    """Devuelve gremios activos con plazas libres para descubrirlos desde Telegram."""
    normalized = " ".join(str(query or "").split())[:24]
    pattern = f"%{normalized}%"
    safe_limit = max(1, min(int(limit), 30))
    safe_offset = max(0, int(offset))
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT g.id,g.name,leader.name AS leader_name,
                      COUNT(gm.character_id) AS member_count
               FROM game_guilds g
               JOIN characters leader ON leader.id=g.leader_character_id
               LEFT JOIN game_guild_members gm ON gm.guild_id=g.id
               WHERE g.status='active' AND g.name LIKE ? COLLATE NOCASE
               GROUP BY g.id,g.name,leader.name,g.created_at
               HAVING COUNT(gm.character_id) < ?
               ORDER BY g.created_at DESC,g.id DESC
               LIMIT ? OFFSET ?""",
            (pattern, MAX_GUILD_MEMBERS, safe_limit, safe_offset),
        ).fetchall()
        return [dict(row) for row in rows]


def join_public_guild(db: Any, telegram_id: int, character_id: int, guild_id: int) -> str:
    """Une una cuenta a un gremio público, validando propiedad, capacidad y membresía."""
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owner = conn.execute(
            "SELECT telegram_id FROM characters WHERE id=?", (character_id,)
        ).fetchone()
        if not owner:
            return "character_missing"
        if int(owner["telegram_id"]) != int(telegram_id):
            return "not_owner"
        if conn.execute(
            """SELECT 1 FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               JOIN characters c ON c.id=gm.character_id
               WHERE c.telegram_id=? AND g.status='active'""",
            (telegram_id,),
        ).fetchone():
            return "already_in_guild"
        guild = conn.execute(
            "SELECT name,status FROM game_guilds WHERE id=?", (guild_id,)
        ).fetchone()
        if not guild or guild["status"] != "active":
            return "not_available"
        count = int(conn.execute(
            "SELECT COUNT(*) AS n FROM game_guild_members WHERE guild_id=?",
            (guild_id,),
        ).fetchone()["n"])
        if count >= MAX_GUILD_MEMBERS:
            return "full"
        try:
            conn.execute(
                "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
                (guild_id, character_id),
            )
        except sqlite3.IntegrityError:
            return "already_in_guild"
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_member_joined',?)",
            (f"guild={guild_id};character={character_id}",),
        )
        return "joined"


def invite_guild_friend(db: Any, inviter_character_id: int, friend_telegram_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        membership = conn.execute(
            """SELECT gm.guild_id,gm.role,c.telegram_id
               FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               JOIN characters c ON c.id=gm.character_id
               WHERE gm.character_id=? AND g.status='active'""",
            (inviter_character_id,),
        ).fetchone()
        if not membership or membership["role"] not in ("leader", "officer"):
            return "not_officer"
        owner_id = int(membership["telegram_id"])
        low, high = sorted((owner_id, int(friend_telegram_id)))
        if not conn.execute(
            """SELECT 1 FROM friendships WHERE user_low=? AND user_high=?
               AND status='accepted'""",
            (low, high),
        ).fetchone():
            return "not_friend"
        if not conn.execute(
            "SELECT 1 FROM users WHERE telegram_id=?", (friend_telegram_id,)
        ).fetchone():
            return "user_missing"
        already_member = conn.execute(
            """SELECT 1 FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               JOIN characters c ON c.id=gm.character_id
               WHERE c.telegram_id=? AND g.status='active'""",
            (friend_telegram_id,),
        ).fetchone()
        if already_member:
            return "already_in_guild"
        guild_id = int(membership["guild_id"])
        count = int(conn.execute(
            "SELECT COUNT(*) AS n FROM game_guild_members WHERE guild_id=?",
            (guild_id,),
        ).fetchone()["n"])
        if count >= MAX_GUILD_MEMBERS:
            return "full"
        existing = conn.execute(
            """SELECT status FROM game_guild_invites
               WHERE guild_id=? AND invited_telegram_id=?""",
            (guild_id, friend_telegram_id),
        ).fetchone()
        if existing and existing["status"] == "pending":
            return "already_invited"
        conn.execute(
            """INSERT INTO game_guild_invites(
                guild_id,invited_telegram_id,invited_by_character_id,status
            ) VALUES(?,?,?,'pending')
            ON CONFLICT(guild_id,invited_telegram_id) DO UPDATE SET
                invited_by_character_id=excluded.invited_by_character_id,
                status='pending',created_at=CURRENT_TIMESTAMP""",
            (guild_id, friend_telegram_id, inviter_character_id),
        )
        return "sent"


def incoming_guild_invites(db: Any, telegram_id: int) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT i.guild_id,g.name AS guild_name,c.name AS inviter_name,i.created_at
               FROM game_guild_invites i
               JOIN game_guilds g ON g.id=i.guild_id
               JOIN characters c ON c.id=i.invited_by_character_id
               WHERE i.invited_telegram_id=? AND i.status='pending'
                 AND g.status='active'
               ORDER BY i.created_at""",
            (telegram_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def accept_guild_invite(db: Any, telegram_id: int, character_id: int, guild_id: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owner = conn.execute(
            "SELECT telegram_id FROM characters WHERE id=?", (character_id,)
        ).fetchone()
        invite = conn.execute(
            """SELECT id FROM game_guild_invites WHERE guild_id=?
               AND invited_telegram_id=? AND status='pending'""",
            (guild_id, telegram_id),
        ).fetchone()
        guild = conn.execute(
            "SELECT status FROM game_guilds WHERE id=?", (guild_id,)
        ).fetchone()
        if not owner or int(owner["telegram_id"]) != int(telegram_id) or not invite:
            return False
        if not guild or guild["status"] != "active":
            return False
        if conn.execute(
            """SELECT 1 FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               JOIN characters c ON c.id=gm.character_id
               WHERE c.telegram_id=? AND g.status='active'""",
            (telegram_id,),
        ).fetchone():
            return False
        count = int(conn.execute(
            "SELECT COUNT(*) AS n FROM game_guild_members WHERE guild_id=?",
            (guild_id,),
        ).fetchone()["n"])
        if count >= MAX_GUILD_MEMBERS:
            return False
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, character_id),
        )
        conn.execute(
            "UPDATE game_guild_invites SET status='accepted' WHERE id=? AND status='pending'",
            (invite["id"],),
        )
        return True


def leave_guild(db: Any, character_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        membership = conn.execute(
            """SELECT gm.guild_id,gm.role FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               WHERE gm.character_id=? AND g.status='active'""",
            (character_id,),
        ).fetchone()
        if not membership:
            return "not_member"
        guild_id = int(membership["guild_id"])
        conn.execute(
            "DELETE FROM game_guild_members WHERE guild_id=? AND character_id=?",
            (guild_id, character_id),
        )
        remaining = conn.execute(
            """SELECT character_id FROM game_guild_members
               WHERE guild_id=? ORDER BY joined_at,character_id LIMIT 1""",
            (guild_id,),
        ).fetchone()
        if not remaining:
            conn.execute(
                "UPDATE game_guilds SET status='closed' WHERE id=?", (guild_id,)
            )
            conn.execute(
                "UPDATE game_guild_invites SET status='expired' WHERE guild_id=? AND status='pending'",
                (guild_id,),
            )
            return "disbanded"
        if membership["role"] == "leader":
            successor = int(remaining["character_id"])
            conn.execute(
                "UPDATE game_guild_members SET role='member' WHERE guild_id=? AND role='leader'",
                (guild_id,),
            )
            conn.execute(
                "UPDATE game_guild_members SET role='leader' WHERE guild_id=? AND character_id=?",
                (guild_id, successor),
            )
            conn.execute(
                "UPDATE game_guilds SET leader_character_id=? WHERE id=?",
                (successor, guild_id),
            )
            return "leadership_transferred"
        return "left"


def set_guild_member_role(
    db: Any, actor_character_id: int, target_character_id: int, role: str
) -> str:
    if role not in ("officer", "member"):
        return "invalid_role"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        actor = conn.execute(
            """SELECT guild_id,role FROM game_guild_members
               WHERE character_id=?""",
            (actor_character_id,),
        ).fetchone()
        target = conn.execute(
            """SELECT guild_id,role FROM game_guild_members
               WHERE character_id=?""",
            (target_character_id,),
        ).fetchone()
        if not actor or not target or int(actor["guild_id"]) != int(target["guild_id"]):
            return "not_same_guild"
        if actor["role"] != "leader":
            return "not_leader"
        if int(actor_character_id) == int(target_character_id):
            return "self"
        if target["role"] == "leader":
            return "leader"
        conn.execute(
            "UPDATE game_guild_members SET role=? WHERE guild_id=? AND character_id=?",
            (role, actor["guild_id"], target_character_id),
        )
        return "updated"


def kick_guild_member(db: Any, actor_character_id: int, target_character_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        actor = conn.execute(
            """SELECT guild_id,role FROM game_guild_members
               WHERE character_id=?""",
            (actor_character_id,),
        ).fetchone()
        target = conn.execute(
            """SELECT guild_id,role FROM game_guild_members
               WHERE character_id=?""",
            (target_character_id,),
        ).fetchone()
        if not actor or not target or int(actor["guild_id"]) != int(target["guild_id"]):
            return "not_same_guild"
        if actor["role"] not in ("leader", "officer"):
            return "no_permission"
        if int(actor_character_id) == int(target_character_id):
            return "self"
        if target["role"] == "leader":
            return "leader"
        if actor["role"] == "officer" and target["role"] == "officer":
            return "no_permission"
        conn.execute(
            "DELETE FROM game_guild_members WHERE guild_id=? AND character_id=?",
            (actor["guild_id"], target_character_id),
        )
        return "removed"


def post_guild_message(db: Any, character_id: int, telegram_id: int, message: str) -> dict[str, Any] | None:
    clean = " ".join(str(message or "").split())
    if not clean or len(clean) > 400:
        return None
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        membership = conn.execute(
            """SELECT gm.guild_id,c.name FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               JOIN characters c ON c.id=gm.character_id
               WHERE gm.character_id=? AND c.telegram_id=? AND g.status='active'""",
            (character_id, telegram_id),
        ).fetchone()
        if not membership:
            return None
        recent = int(conn.execute(
            """SELECT COUNT(*) AS n FROM game_guild_messages
               WHERE sender_telegram_id=? AND created_at>=datetime('now',?)""",
            (telegram_id, f"-{GUILD_CHAT_WINDOW_SECONDS} seconds"),
        ).fetchone()["n"])
        if recent >= GUILD_CHAT_RATE_LIMIT:
            return {"error": "rate_limited"}
        cursor = conn.execute(
            """INSERT INTO game_guild_messages(
                guild_id,sender_telegram_id,sender_character_id,message
            ) VALUES(?,?,?,?)""",
            (membership["guild_id"], telegram_id, character_id, clean),
        )
        # Mantener un historial acotado para que SQLite no crezca indefinidamente.
        conn.execute(
            """DELETE FROM game_guild_messages
               WHERE guild_id=? AND id NOT IN (
                   SELECT id FROM game_guild_messages
                   WHERE guild_id=? ORDER BY id DESC LIMIT 500
               )""",
            (membership["guild_id"], membership["guild_id"]),
        )
        recipients = conn.execute(
            """SELECT DISTINCT c.telegram_id FROM game_guild_members gm
               JOIN characters c ON c.id=gm.character_id
               WHERE gm.guild_id=? AND c.telegram_id<>?""",
            (membership["guild_id"], telegram_id),
        ).fetchall()
        return {
            "message_id": int(cursor.lastrowid),
            "guild_id": int(membership["guild_id"]),
            "guild_name": str(conn.execute(
                "SELECT name FROM game_guilds WHERE id=?", (membership["guild_id"],)
            ).fetchone()["name"]),
            "sender_name": str(membership["name"]),
            "message": clean,
            "recipients": [int(row["telegram_id"]) for row in recipients],
        }


def recent_guild_messages(db: Any, character_id: int, limit: int = 10) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 30))
    with db.connection() as conn:
        member = conn.execute(
            """SELECT gm.guild_id FROM game_guild_members gm
               JOIN game_guilds g ON g.id=gm.guild_id
               WHERE gm.character_id=? AND g.status='active'""",
            (character_id,),
        ).fetchone()
        if not member:
            return []
        rows = conn.execute(
            """SELECT m.sender_telegram_id,c.name AS sender_name,m.message,m.created_at
               FROM game_guild_messages m
               JOIN characters c ON c.id=m.sender_character_id
               WHERE m.guild_id=? ORDER BY m.id DESC LIMIT ?""",
            (member["guild_id"], safe_limit),
        ).fetchall()
        return [dict(row) for row in reversed(rows)]


def set_guild_text_input(
    db: Any, telegram_id: int, action: str, character_id: int,
    parent_message_id: int, prompt_message_id: int | None = None,
) -> None:
    if action not in ("create", "chat", "search"):
        raise ValueError("Invalid guild text input action")
    with db.connection() as conn:
        conn.execute(
            """INSERT INTO guild_text_inputs(
                   telegram_id,action,character_id,parent_message_id,prompt_message_id,created_at
               ) VALUES(?,?,?,?,?,?)
               ON CONFLICT(telegram_id) DO UPDATE SET
                   action=excluded.action,character_id=excluded.character_id,
                   parent_message_id=excluded.parent_message_id,
                   prompt_message_id=excluded.prompt_message_id,created_at=excluded.created_at""",
            (int(telegram_id), action, int(character_id), int(parent_message_id),
             int(prompt_message_id) if prompt_message_id is not None else None, time.time()),
        )


def get_guild_text_input(db: Any, telegram_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        row = conn.execute(
            """SELECT action,character_id,parent_message_id,prompt_message_id,created_at
               FROM guild_text_inputs WHERE telegram_id=?""",
            (int(telegram_id),),
        ).fetchone()
        if not row:
            return None
        result = dict(row)
        if time.time() - float(result["created_at"]) > 600:
            conn.execute("DELETE FROM guild_text_inputs WHERE telegram_id=?", (int(telegram_id),))
            return None
        return result


def clear_guild_text_input(db: Any, telegram_id: int) -> None:
    with db.connection() as conn:
        conn.execute("DELETE FROM guild_text_inputs WHERE telegram_id=?", (int(telegram_id),))
