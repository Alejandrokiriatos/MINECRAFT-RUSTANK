"""Persistencia transaccional para comunidad, grupos y mercado de GAME ANK.

Este módulo no depende de Telegram: toda autorización se valida con los IDs
persistidos y cada transferencia económica se liquida dentro de BEGIN IMMEDIATE.
"""
from __future__ import annotations

import json
import math
import random
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from typing import Any

from admin_system import can_use_reserved_name
from game_data import get_class_group_roles
from item_data import ITEMS, get_item
from progression import apply_experience

MARKET_FEE_PERCENT = 5
MARKET_LISTING_HOURS = 72
REFERRAL_LEVEL_MILESTONE = 5
REFERRAL_GOLD_REWARD = 100
MAX_GROUP_MEMBERS = 5

DAILY_DUNGEON_REWARD_LIMIT = 4


def _record_gold_transaction(conn: sqlite3.Connection, character_id: int,
                             amount: int, category: str, description: str,
                             reference_id: str | None = None) -> None:
    if int(amount) == 0:
        return
    row = conn.execute("SELECT gold FROM characters WHERE id=?", (character_id,)).fetchone()
    if not row:
        return
    conn.execute(
        """INSERT INTO gold_transactions(character_id,amount,balance_after,category,description,reference_id)
           VALUES(?,?,?,?,?,?)""",
        (int(character_id), int(amount), int(row["gold"]), str(category),
         str(description), str(reference_id) if reference_id is not None else None),
    )

# --- Mercado NPC -----------------------------------------------------------
# Cada comerciante compra cualquier objeto vendible de la mochila. Su tasa base
# es el porcentaje del valor de referencia que paga; si el objeto es de su
# rareza favorita, aplica un bonus. Los pedidos diarios pagan aún más.
NPC_DAILY_UNIT_LIMIT = 100
NPC_ORDER_COUNT = 4
NPC_ORDER_MIN_QUANTITY = 2
NPC_ORDER_MAX_QUANTITY = 6
NPC_ORDER_PREMIUM_MIN = 1.10
NPC_ORDER_PREMIUM_MAX = 1.40
RARITY_FALLBACK_VALUE = {
    "common": 5, "uncommon": 15, "rare": 45, "epic": 150, "legendary": 500,
}
MARKET_NPC_MERCHANTS: dict[str, dict[str, Any]] = {
    "armera": {
        "id": "armera", "name": "Herrera Vex", "title": "Armera del Bazar",
        "icon": "⚒️", "rate": 0.62, "specialty": "common", "bonus": 0.18,
        "greeting": "Compro cualquier cosa que sirva para equipar o reparar.",
    },
    "boticario": {
        "id": "boticario", "name": "Maese Ordo", "title": "Boticario errante",
        "icon": "⚗️", "rate": 0.60, "specialty": "uncommon", "bonus": 0.20,
        "greeting": "Todo lo poco común tiene interés para mis alquimias.",
    },
    "joyera": {
        "id": "joyera", "name": "Dama Sable", "title": "Joyera de la ruta",
        "icon": "💎", "rate": 0.60, "specialty": "rare", "bonus": 0.22,
        "greeting": "Pago bien las piezas raras y acepto el resto como chatarra.",
    },
    "anticuario": {
        "id": "anticuario", "name": "El Archivero", "title": "Anticuario de reliquias",
        "icon": "📜", "rate": 0.58, "specialty": "epic", "bonus": 0.26,
        "greeting": "Las reliquias épicas y legendarias cuentan historias que compro.",
    },
}

# --- Gremios ---------------------------------------------------------------
GUILD_LEVEL_XP = (0, 120, 360, 800, 1600, 3000, 5200, 8200, 12000, 17000)
GUILD_MAX_LEVEL = len(GUILD_LEVEL_XP)
MAX_GUILD_MEMBERS = 30
GUILD_MEMBER_LIMIT_CAP = 60
GUILD_EVENT_MAX_ACTIVE = 3
GUILD_EVENT_GOAL_TYPES = ("donation", "dungeon")


def guild_level_for_xp(xp: int) -> int:
    safe = max(0, int(xp))
    level = 1
    for index, threshold in enumerate(GUILD_LEVEL_XP, start=1):
        if safe >= threshold:
            level = index
    return min(level, GUILD_MAX_LEVEL)


def guild_xp_for_next_level(level: int) -> int | None:
    safe = max(1, int(level))
    if safe >= GUILD_MAX_LEVEL:
        return None
    return int(GUILD_LEVEL_XP[safe])


def guild_member_limit(level: int) -> int:
    return min(GUILD_MEMBER_LIMIT_CAP, MAX_GUILD_MEMBERS + (max(1, int(level)) - 1) * 5)


def guild_level_progress(level: int, xp: int) -> dict[str, int | None]:
    safe_level = max(1, min(int(level), GUILD_MAX_LEVEL))
    floor = int(GUILD_LEVEL_XP[safe_level - 1])
    next_xp = guild_xp_for_next_level(safe_level)
    if next_xp is None:
        return {"current_level_xp": floor, "next_level_xp": None, "progress_percent": 100}
    span = max(1, next_xp - floor)
    percent = max(0, min(100, int(round((int(xp) - floor) * 100 / span))))
    return {"current_level_xp": floor, "next_level_xp": next_xp, "progress_percent": percent}


def guild_event_reward_bonus(level: int) -> float:
    return 1.0 + 0.05 * min(max(1, int(level)) - 1, 10)


def guild_perks(level: int) -> list[str]:
    safe = max(1, int(level))
    perks = [f"Hasta {guild_member_limit(safe)} miembros en el gremio"]
    if safe >= 2:
        perks.append(f"+{int(round((guild_event_reward_bonus(safe) - 1) * 100))}% oro en recompensas de eventos de gremio")
    if safe >= 4:
        perks.append("Los pedidos del mercado NPC pagan +5% a los miembros")
    return perks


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
            notice TEXT NOT NULL DEFAULT '',
            level INTEGER NOT NULL DEFAULT 1,
            xp INTEGER NOT NULL DEFAULT 0,
            bank_gold INTEGER NOT NULL DEFAULT 0 CHECK(bank_gold >= 0),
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
        CREATE TABLE IF NOT EXISTS gold_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character_id INTEGER NOT NULL,
            amount INTEGER NOT NULL CHECK(amount <> 0),
            balance_after INTEGER NOT NULL CHECK(balance_after >= 0),
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            reference_id TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_gold_transactions_character
            ON gold_transactions(character_id,id DESC);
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
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CHECK(min_level <= max_level),
            FOREIGN KEY(created_by) REFERENCES users(telegram_id) ON DELETE CASCADE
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
        CREATE TABLE IF NOT EXISTS market_npc_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            npc_id TEXT NOT NULL,
            item_id TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            quantity_sold INTEGER NOT NULL DEFAULT 0 CHECK(quantity_sold >= 0),
            unit_price INTEGER NOT NULL CHECK(unit_price > 0),
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_npc_orders_active
            ON market_npc_orders(expires_at,id);
        CREATE TABLE IF NOT EXISTS market_npc_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character_id INTEGER NOT NULL,
            npc_id TEXT NOT NULL,
            order_id INTEGER,
            item_id TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price INTEGER NOT NULL CHECK(unit_price > 0),
            total INTEGER NOT NULL CHECK(total > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE,
            FOREIGN KEY(order_id) REFERENCES market_npc_orders(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_npc_sales_character_day
            ON market_npc_sales(character_id,created_at);
        CREATE TABLE IF NOT EXISTS game_guild_contributions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL,
            kind TEXT NOT NULL CHECK(kind IN ('gold','item')),
            amount INTEGER NOT NULL DEFAULT 0 CHECK(amount >= 0),
            item_id TEXT,
            xp_gained INTEGER NOT NULL DEFAULT 0 CHECK(xp_gained >= 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_guild_contrib_guild
            ON game_guild_contributions(guild_id,character_id);
        CREATE TABLE IF NOT EXISTS game_guild_bank_items (
            guild_id INTEGER NOT NULL,
            item_id TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            PRIMARY KEY(guild_id,item_id),
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_guild_bank_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL,
            action TEXT NOT NULL CHECK(action IN ('deposit','withdraw')),
            kind TEXT NOT NULL CHECK(kind IN ('gold','item')),
            item_id TEXT,
            amount INTEGER NOT NULL CHECK(amount > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_guild_bank_log_recent
            ON game_guild_bank_log(guild_id,id DESC);
        CREATE TABLE IF NOT EXISTS game_raid_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            leader_character_id INTEGER NOT NULL,
            raid_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'forming' CHECK(status IN ('forming','ready','closed')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(leader_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_raid_members (
            raid_group_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL UNIQUE,
            role TEXT NOT NULL DEFAULT 'damage' CHECK(role IN ('tank','healer','damage','support')),
            healing_assignment TEXT CHECK(healing_assignment IN ('tank','raid')),
            tank_assignment TEXT CHECK(tank_assignment IN ('main','off')),
            joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(raid_group_id,character_id),
            FOREIGN KEY(raid_group_id) REFERENCES game_raid_groups(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_raid_invites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            raid_group_id INTEGER NOT NULL,
            invited_telegram_id INTEGER NOT NULL,
            invited_by_character_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','accepted','declined','expired')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(raid_group_id,invited_telegram_id),
            FOREIGN KEY(raid_group_id) REFERENCES game_raid_groups(id) ON DELETE CASCADE,
            FOREIGN KEY(invited_telegram_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY(invited_by_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_raid_invites_user
            ON game_raid_invites(invited_telegram_id,status);
        CREATE TABLE IF NOT EXISTS game_raid_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            raid_group_id INTEGER NOT NULL,
            raid_id TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('completed','failed')),
            seed INTEGER NOT NULL,
            report_json TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(raid_group_id) REFERENCES game_raid_groups(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_raid_run_members (
            run_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            result_hp INTEGER NOT NULL DEFAULT 0 CHECK(result_hp >= 0),
            xp_reward INTEGER NOT NULL DEFAULT 0 CHECK(xp_reward >= 0),
            gold_reward INTEGER NOT NULL DEFAULT 0 CHECK(gold_reward >= 0),
            item_reward TEXT,
            claimed INTEGER NOT NULL DEFAULT 0 CHECK(claimed IN (0,1)),
            PRIMARY KEY(run_id,character_id),
            FOREIGN KEY(run_id) REFERENCES game_raid_runs(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS game_guild_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            created_by_character_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            goal_type TEXT NOT NULL CHECK(goal_type IN ('donation','dungeon')),
            goal_target INTEGER NOT NULL CHECK(goal_target > 0),
            goal_progress INTEGER NOT NULL DEFAULT 0 CHECK(goal_progress >= 0),
            reward_gold INTEGER NOT NULL DEFAULT 0 CHECK(reward_gold >= 0),
            reward_guild_xp INTEGER NOT NULL DEFAULT 0 CHECK(reward_guild_xp >= 0),
            status TEXT NOT NULL DEFAULT 'active'
                CHECK(status IN ('active','completed','cancelled')),
            ends_at TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT,
            FOREIGN KEY(guild_id) REFERENCES game_guilds(id) ON DELETE CASCADE,
            FOREIGN KEY(created_by_character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_guild_events_guild
            ON game_guild_events(guild_id,status,ends_at);
        CREATE TABLE IF NOT EXISTS game_guild_event_participants (
            event_id INTEGER NOT NULL,
            character_id INTEGER NOT NULL,
            joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            rewarded INTEGER NOT NULL DEFAULT 0 CHECK(rewarded IN (0,1)),
            PRIMARY KEY(event_id,character_id),
            FOREIGN KEY(event_id) REFERENCES game_guild_events(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_guild_event_participants_event
            ON game_guild_event_participants(event_id,joined_at);
    """)
    guild_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(game_guilds)").fetchall()
    }
    for column, ddl in (
        ("notice", "TEXT NOT NULL DEFAULT ''"),
        ("level", "INTEGER NOT NULL DEFAULT 1"),
        ("xp", "INTEGER NOT NULL DEFAULT 0"),
        ("bank_gold", "INTEGER NOT NULL DEFAULT 0 CHECK(bank_gold >= 0)"),
    ):
        if column not in guild_columns:
            conn.execute(f"ALTER TABLE game_guilds ADD COLUMN {column} {ddl}")
    member_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(dungeon_run_members)").fetchall()
    }
    if "claimed" not in member_columns:
        conn.execute(
            "ALTER TABLE dungeon_run_members ADD COLUMN claimed INTEGER NOT NULL DEFAULT 0 CHECK(claimed IN (0,1))"
        )


def request_friend(db: Any, sender_id: int, target_username: str) -> str:
    username = str(target_username or "").strip().lstrip("@").casefold()
    if not username or int(sender_id) == 0:
        return "invalid"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        target = conn.execute(
            """SELECT u.telegram_id FROM users u
               WHERE lower(COALESCE(u.username,''))=?
                  OR EXISTS (
                      SELECT 1 FROM characters c
                      WHERE c.telegram_id=u.telegram_id
                        AND lower(c.name)=?
                  )
               ORDER BY CASE WHEN lower(COALESCE(u.username,''))=? THEN 0 ELSE 1 END
               LIMIT 1""",
            (username, username, username),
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
            """SELECT u.telegram_id,u.username,u.first_name,
                      (SELECT c.name FROM characters c
                       WHERE c.telegram_id=u.telegram_id ORDER BY c.id LIMIT 1)
                       AS character_name
               FROM friendships f
               JOIN users u ON u.telegram_id=CASE
                   WHEN f.user_low=? THEN f.user_high ELSE f.user_low END
               WHERE (f.user_low=? OR f.user_high=?) AND f.status='accepted'
               ORDER BY COALESCE(u.username,u.first_name,
                        (SELECT c.name FROM characters c
                         WHERE c.telegram_id=u.telegram_id ORDER BY c.id LIMIT 1)),
                        u.telegram_id""",
            (telegram_id, telegram_id, telegram_id),
        ).fetchall()
        return [dict(row) for row in rows]


def incoming_friend_requests(db: Any, telegram_id: int) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT u.telegram_id,u.username,u.first_name,f.created_at,
                      (SELECT c.name FROM characters c
                       WHERE c.telegram_id=u.telegram_id ORDER BY c.id LIMIT 1)
                       AS character_name
               FROM friendships f JOIN users u
                 ON u.telegram_id=CASE WHEN f.user_low=? THEN f.user_high ELSE f.user_low END
               WHERE (f.user_low=? OR f.user_high=?) AND f.status='pending'
                 AND f.requested_by<>?
               ORDER BY f.created_at""",
            (telegram_id, telegram_id, telegram_id, telegram_id),
        ).fetchall()
        return [dict(row) for row in rows]


def search_players(db: Any, telegram_id: int, query: str,
                  limit: int = 20) -> list[dict[str, Any]]:
    """Busca jugadores por username público o nombre de personaje, nunca por correo."""
    needle = str(query or "").strip().lstrip("@").casefold()
    if len(needle) < 2 or len(needle) > 40:
        return []
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT u.telegram_id,u.username,u.first_name,
                      (SELECT c.name FROM characters c
                       WHERE c.telegram_id=u.telegram_id ORDER BY c.id LIMIT 1)
                       AS character_name
               FROM users u
               WHERE u.telegram_id<>?
                 AND (instr(lower(COALESCE(u.username,'')),?)>0
                      OR EXISTS (SELECT 1 FROM characters c
                                 WHERE c.telegram_id=u.telegram_id
                                   AND instr(lower(c.name),?)>0))
               ORDER BY CASE WHEN lower(COALESCE(u.username,''))=? THEN 0 ELSE 1 END,
                        COALESCE(u.username,u.first_name,
                            (SELECT c.name FROM characters c
                             WHERE c.telegram_id=u.telegram_id ORDER BY c.id LIMIT 1))
               LIMIT ?""",
            (int(telegram_id), needle, needle, needle,
             max(1, min(30, int(limit)))),
        ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            low, high = sorted((int(telegram_id), int(item["telegram_id"])))
            relation = conn.execute(
                "SELECT requested_by,status FROM friendships WHERE user_low=? AND user_high=?",
                (low, high)).fetchone()
            status = None
            if relation:
                if relation["status"] == "accepted":
                    status = "friends"
                elif relation["status"] == "blocked":
                    status = "unavailable"
                elif int(relation["requested_by"]) == int(telegram_id):
                    status = "pending_sent"
                else:
                    status = "pending_received"
            results.append({
                "identifier": item.get("username") or item.get("character_name") or "",
                "username": item.get("username"),
                "character_name": item.get("character_name"),
                "display_name": item.get("first_name") or item.get("character_name") or item.get("username") or "Jugador",
                "status": status,
            })
        return results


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
    _record_gold_transaction(conn, int(referrer_character["id"]), REFERRAL_GOLD_REWARD,
                             "referral_reward", "Recompensa por referido", str(referred["telegram_id"]))
    _record_gold_transaction(conn, int(referred_character["id"]), REFERRAL_GOLD_REWARD,
                             "referral_reward", "Bono por alcanzar nivel 5", str(referral["referrer_telegram_id"]))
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


def list_community_events(db: Any, limit: int = 10) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT e.*,COUNT(s.telegram_id) AS participant_count
               FROM community_events e LEFT JOIN community_event_signups s ON s.event_id=e.id
               WHERE e.status='open' AND e.starts_at >= datetime('now','-1 day')
               GROUP BY e.id ORDER BY e.starts_at,e.id LIMIT ?""",
            (max(1, min(int(limit), 30)),),
        ).fetchall()
        return [dict(row) for row in rows]


def create_community_event(
    db: Any, created_by: int, title: str, description: str, starts_at: str,
    min_level: int = 1, max_level: int = 60, capacity: int = 100,
) -> int | None:
    title = " ".join(str(title or "").split())
    description = str(description or "").strip()[:500]
    if not 3 <= len(title) <= 60:
        return None
    if not 1 <= int(min_level) <= int(max_level) <= 60:
        return None
    if not 1 <= int(capacity) <= 500:
        return None
    try:
        parsed = datetime.fromisoformat(str(starts_at).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        starts_at = parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return None
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM users WHERE telegram_id=?", (int(created_by),)).fetchone():
            return None
        cursor = conn.execute(
            """INSERT INTO community_events(title,description,starts_at,min_level,max_level,capacity,created_by)
               VALUES(?,?,?,?,?,?,?)""",
            (title, description, starts_at, int(min_level), int(max_level), int(capacity), int(created_by)),
        )
        return int(cursor.lastrowid)


def close_community_event(db: Any, event_id: int, created_by: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            "UPDATE community_events SET status='closed' WHERE id=? AND created_by=? AND status='open'",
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
        return "joined"


def create_market_listing(
    db: Any, seller_character_id: int, item_id: str, quantity: int, total_price: int
) -> int | None:
    quantity, total_price = int(quantity), int(total_price)
    if quantity <= 0 or quantity > 10000 or total_price <= 0 or total_price > 1_000_000_000:
        return None
    item = get_item(item_id)
    if not item or item.get("bound_to_crafter"):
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
        _record_gold_transaction(conn, buyer_character_id, -int(listing["price"]),
                                 "market_purchase", "Compra en mercado", str(listing_id))
        _record_gold_transaction(conn, int(listing["seller_character_id"]), seller_receives,
                                 "market_sale", "Venta en mercado", str(listing_id))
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


# --- Mercado NPC: comerciantes que compran cualquier objeto vendible --------

def item_reference_value(item: dict[str, Any]) -> int:
    price = item.get("price")
    if isinstance(price, (int, float)) and price > 0:
        return int(price)
    return RARITY_FALLBACK_VALUE.get(str(item.get("rarity") or "common"), 5)


def is_sellable_item(item_id: str) -> bool:
    item = get_item(item_id)
    return bool(item) and not bool(item.get("bound_to_crafter"))


def npc_unit_price(item_id: str, npc_id: str) -> int:
    item = get_item(item_id)
    merchant = MARKET_NPC_MERCHANTS.get(npc_id)
    if not item or not merchant or item.get("bound_to_crafter"):
        return 0
    rate = float(merchant["rate"])
    if item.get("rarity") == merchant.get("specialty"):
        rate += float(merchant.get("bonus", 0.0))
    return max(1, int(round(item_reference_value(item) * rate)))


def npc_base_quote(item_id: str) -> dict[str, Any] | None:
    """Mejor precio base entre los comerciantes NPC para un objeto."""
    item = get_item(item_id)
    if not item or item.get("bound_to_crafter"):
        return None
    best_id, best_price = "", 0
    for npc_id in MARKET_NPC_MERCHANTS:
        price = npc_unit_price(item_id, npc_id)
        if price > best_price:
            best_id, best_price = npc_id, price
    merchant = MARKET_NPC_MERCHANTS[best_id]
    return {
        "npc_id": best_id, "npc_name": merchant["name"],
        "icon": merchant["icon"], "unit_price": best_price,
    }


def _npc_orders_day_expiry(day) -> str:
    expiry = datetime.combine(day + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
    return expiry.strftime("%Y-%m-%d %H:%M:%S")


def ensure_npc_orders(db: Any, limit: int | None = None) -> None:
    """Genera los pedidos diarios de los NPC de forma determinista por día UTC."""
    safe_count = max(1, min(int(limit or NPC_ORDER_COUNT), 12))
    day = datetime.now(timezone.utc).date()
    day_int = int(day.strftime("%Y%m%d"))
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        existing = conn.execute(
            """SELECT 1 FROM market_npc_orders
               WHERE date(created_at)=? LIMIT 1""",
            (day.isoformat(),),
        ).fetchone()
        if existing:
            return
        conn.execute(
            "DELETE FROM market_npc_orders WHERE expires_at<=CURRENT_TIMESTAMP"
        )
        rng = random.Random(day_int)
        candidates = sorted(
            item_id for item_id, item in ITEMS.items()
            if not item.get("bound_to_crafter")
        )
        premium_items = [i for i in candidates if item_reference_value(ITEMS[i]) >= 15]
        pool = premium_items if len(premium_items) >= safe_count else candidates
        if not pool:
            return
        chosen = rng.sample(pool, min(safe_count, len(pool)))
        npc_ids = list(MARKET_NPC_MERCHANTS)
        rng.shuffle(npc_ids)
        expires_at = _npc_orders_day_expiry(day)
        for index, item_id in enumerate(chosen):
            npc_id = npc_ids[index % len(npc_ids)]
            item = ITEMS[item_id]
            value = item_reference_value(item)
            quantity = rng.randint(NPC_ORDER_MIN_QUANTITY, NPC_ORDER_MAX_QUANTITY)
            premium = rng.uniform(NPC_ORDER_PREMIUM_MIN, NPC_ORDER_PREMIUM_MAX)
            unit_price = max(1, int(math.ceil(value * premium)))
            conn.execute(
                """INSERT INTO market_npc_orders(
                       npc_id,item_id,quantity,unit_price,expires_at
                   ) VALUES(?,?,?,?,?)""",
                (npc_id, item_id, quantity, unit_price, expires_at),
            )


def get_npc_orders(db: Any, limit: int = 12) -> list[dict[str, Any]]:
    ensure_npc_orders(db)
    safe_limit = max(1, min(int(limit), 30))
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT * FROM market_npc_orders
               WHERE expires_at>CURRENT_TIMESTAMP AND quantity_sold<quantity
               ORDER BY id LIMIT ?""",
            (safe_limit,),
        ).fetchall()
        result = []
        for row in rows:
            item = get_item(row["item_id"]) or {}
            merchant = MARKET_NPC_MERCHANTS.get(row["npc_id"], {})
            result.append({
                "order_id": int(row["id"]),
                "npc_id": row["npc_id"],
                "npc_name": merchant.get("name", row["npc_id"]),
                "npc_icon": merchant.get("icon", "🧙"),
                "item_id": row["item_id"],
                "item_name": item.get("name", row["item_id"]),
                "rarity": item.get("rarity", "common"),
                "quantity": int(row["quantity"]),
                "quantity_sold": int(row["quantity_sold"]),
                "remaining": int(row["quantity"]) - int(row["quantity_sold"]),
                "unit_price": int(row["unit_price"]),
                "total_price": int(row["unit_price"]) * int(row["quantity"]),
                "expires_at": row["expires_at"],
            })
        return result


def npc_sales_today(db: Any, character_id: int) -> dict[str, int]:
    with db.connection() as conn:
        row = conn.execute(
            """SELECT COALESCE(SUM(quantity),0) AS units,COALESCE(SUM(total),0) AS gold
               FROM market_npc_sales
               WHERE character_id=? AND date(created_at)=date('now')""",
            (int(character_id),),
        ).fetchone()
        return {"units": int(row["units"]), "gold": int(row["gold"])}


def _character_guild_level(conn: sqlite3.Connection, character_id: int) -> int:
    row = conn.execute(
        """SELECT g.level FROM game_guild_members gm
           JOIN game_guilds g ON g.id=gm.guild_id AND g.status='active'
           WHERE gm.character_id=?""",
        (int(character_id),),
    ).fetchone()
    return int(row["level"]) if row else 0


def sell_to_npc(
    db: Any, character_id: int, item_id: str, quantity: int, npc_id: str,
    order_id: int | None = None,
) -> dict[str, Any] | str:
    """Venta directa a un NPC. Devuelve el resumen o un código de error."""
    item = get_item(item_id)
    merchant = MARKET_NPC_MERCHANTS.get(npc_id)
    if not item or not merchant:
        return "invalid_item"
    if item.get("bound_to_crafter"):
        return "bound_item"
    try:
        quantity = int(quantity)
        order_id = int(order_id) if order_id not in (None, "", 0, "0") else None
    except (TypeError, ValueError):
        return "invalid_quantity"
    if quantity <= 0 or quantity > 10000:
        return "invalid_quantity"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owner = conn.execute(
            "SELECT id,gold FROM characters WHERE id=?", (int(character_id),)
        ).fetchone()
        if not owner:
            return "character_missing"
        owned = conn.execute(
            "SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
            (int(character_id), item_id),
        ).fetchone()
        if not owned or int(owned["quantity"]) < quantity:
            return "not_enough_items"
        sold_today = int(conn.execute(
            """SELECT COALESCE(SUM(quantity),0) FROM market_npc_sales
               WHERE character_id=? AND date(created_at)=date('now')""",
            (int(character_id),),
        ).fetchone()[0])
        if sold_today + quantity > NPC_DAILY_UNIT_LIMIT:
            return "daily_limit"
        unit_price = npc_unit_price(item_id, npc_id)
        order = None
        if order_id is not None:
            order = conn.execute(
                """SELECT * FROM market_npc_orders
                   WHERE id=? AND npc_id=? AND item_id=?
                     AND expires_at>CURRENT_TIMESTAMP""",
                (order_id, npc_id, item_id),
            ).fetchone()
            if not order:
                return "order_unavailable"
            remaining = int(order["quantity"]) - int(order["quantity_sold"])
            if quantity > remaining:
                return "order_remaining"
            unit_price = int(order["unit_price"])
            if _character_guild_level(conn, int(character_id)) >= 4:
                unit_price = int(math.ceil(unit_price * 1.05))
        total = unit_price * quantity
        remaining_owned = int(owned["quantity"]) - quantity
        if remaining_owned:
            conn.execute(
                "UPDATE inventory SET quantity=? WHERE character_id=? AND item_id=?",
                (remaining_owned, int(character_id), item_id),
            )
        else:
            conn.execute(
                "DELETE FROM inventory WHERE character_id=? AND item_id=?",
                (int(character_id), item_id),
            )
        conn.execute(
            "UPDATE characters SET gold=gold+? WHERE id=?", (total, int(character_id))
        )
        _record_gold_transaction(conn, int(character_id), total,
                                 "npc_sale", f"Venta a {merchant['name']}", item_id)
        conn.execute(
            """INSERT INTO market_npc_sales(
                   character_id,npc_id,order_id,item_id,quantity,unit_price,total
               ) VALUES(?,?,?,?,?,?,?)""",
            (int(character_id), npc_id, order_id, item_id, quantity, unit_price, total),
        )
        if order is not None:
            conn.execute(
                """UPDATE market_npc_orders
                   SET quantity_sold=quantity_sold+?
                   WHERE id=? AND quantity_sold+?<=quantity""",
                (quantity, order_id, quantity),
            )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('market_npc_sale',?)",
            (f"character={character_id};npc={npc_id};item={item_id};quantity={quantity};total={total}",),
        )
        return {
            "character_id": int(character_id), "npc_id": npc_id,
            "npc_name": merchant["name"], "item_id": item_id,
            "quantity": quantity, "unit_price": unit_price, "total": total,
            "order_id": order_id, "sold_today": sold_today + quantity,
            "daily_limit": NPC_DAILY_UNIT_LIMIT,
        }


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
    from dungeon_data import (DUNGEONS, DUNGEON_DIFFICULTIES, DUNGEON_PARTY_SIZE,
                              DUNGEON_REQUIRED_ROLES)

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
        if len(member_ids) != DUNGEON_PARTY_SIZE:
            return None
        party_roles = result.get("party_roles")
        if not isinstance(party_roles, dict) or any(
            int(party_roles.get(role, 0)) < minimum
            for role, minimum in DUNGEON_REQUIRED_ROLES.items()
        ):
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
            # Primeras 4 victorias del día: recompensa completa.
            # Después: mitad de experiencia y oro (orden del propietario).
            if not result.get("success"):
                reward_multiplier = 0.0
            elif daily_rewards < DAILY_DUNGEON_REWARD_LIMIT:
                reward_multiplier = 1.0
            else:
                reward_multiplier = 0.5
            conn.execute(
                """INSERT INTO dungeon_run_members(
                    run_id,character_id,role,result_hp,xp_reward,gold_reward,item_reward
                ) VALUES(?,?,?,?,?,?,?)""",
                (
                    run_id, int(row["character_id"]), str(row.get("role", "damage")),
                    int(row.get("hp_remaining", 0)),
                    max(1, int(int(row.get("xp", 0)) * reward_multiplier))
                    if reward_multiplier else 0,
                    max(1, int(int(row.get("gold", 0)) * reward_multiplier))
                    if reward_multiplier else 0,
                    row.get("item_id") if result.get("success") else None,
                ),
            )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('dungeon_completed',?)",
            (f"run={run_id};group={group_id};dungeon={dungeon_id};difficulty={difficulty};success={int(bool(result.get('success')))}",),
        )
        if result.get("success"):
            # Los eventos de gremio de tipo 'dungeon' avanzan con cada miembro
            # del gremio que completa la expedición.
            placeholders = ",".join("?" for _ in reward_ids)
            guild_rows = conn.execute(
                f"""SELECT DISTINCT gm.guild_id,gm.character_id
                    FROM game_guild_members gm
                    JOIN game_guilds g ON g.id=gm.guild_id AND g.status='active'
                    WHERE gm.character_id IN ({placeholders})""",
                tuple(sorted(reward_ids)),
            ).fetchall()
            per_guild: dict[int, int] = {}
            for row in guild_rows:
                gid = int(row["guild_id"])
                per_guild[gid] = per_guild.get(gid, 0) + 1
            for gid, count in per_guild.items():
                _advance_guild_events(conn, gid, "dungeon", count)
        return run_id


def dungeon_rewards_today(db: Any, character_id: int) -> int:
    """Victorias de mazmorra de hoy que ya consumieron recompensa de progreso."""
    with db.connection() as conn:
        return int(conn.execute(
            """SELECT COUNT(*) AS n
               FROM dungeon_run_members m
               JOIN dungeon_runs r ON r.id=m.run_id
               WHERE m.character_id=? AND r.status='completed'
                 AND date(r.started_at)=date('now')
                 AND (m.xp_reward>0 OR m.gold_reward>0)""",
            (character_id,),
        ).fetchone()["n"])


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
        _record_gold_transaction(conn, character_id, gold_reward,
                                 "dungeon_reward", "Recompensa de mazmorra", str(run_id))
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
        character = conn.execute(
            """SELECT c.class_id FROM characters c
               JOIN game_group_members gm ON gm.character_id=c.id
               JOIN game_groups g ON g.id=gm.group_id
               WHERE c.id=? AND g.status='active'""",
            (character_id,),
        ).fetchone()
        if not character or role not in get_class_group_roles(str(character["class_id"])):
            return False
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
        # ANK es nombre reservado: solo la cuenta owner puede usarlo.
        if not can_use_reserved_name(db, int(owner["telegram_id"]), normalized):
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
            """SELECT c.id,c.telegram_id,c.name,c.level,c.class_id,gm.role,gm.joined_at,
                      COALESCE(cs.xp_gained,0) AS contribution_xp,
                      COALESCE(cs.donated_gold,0) AS donated_gold,
                      COALESCE(cs.donated_items,0) AS donated_items
               FROM game_guild_members gm JOIN characters c ON c.id=gm.character_id
               LEFT JOIN (
                   SELECT character_id,SUM(xp_gained) AS xp_gained,
                          SUM(CASE WHEN kind='gold' THEN amount ELSE 0 END) AS donated_gold,
                          SUM(CASE WHEN kind='item' THEN amount ELSE 0 END) AS donated_items
                   FROM game_guild_contributions WHERE guild_id=?
                   GROUP BY character_id
               ) cs ON cs.character_id=gm.character_id
               WHERE gm.guild_id=? ORDER BY
                 CASE gm.role WHEN 'leader' THEN 0 WHEN 'officer' THEN 1 ELSE 2 END,
                 gm.joined_at,c.id""",
            (guild["id"], guild["id"]),
        ).fetchall()
        bank_rows = conn.execute(
            """SELECT item_id,quantity FROM game_guild_bank_items
               WHERE guild_id=? ORDER BY item_id""",
            (guild["id"],),
        ).fetchall()
        result = dict(guild)
        result["members"] = [dict(row) for row in members]
        result["bank_items"] = [dict(row) for row in bank_rows]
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
            """SELECT g.id,g.name,g.level,g.xp,g.bank_gold,leader.name AS leader_name,
                      COUNT(gm.character_id) AS member_count
               FROM game_guilds g
               JOIN characters leader ON leader.id=g.leader_character_id
               LEFT JOIN game_guild_members gm ON gm.guild_id=g.id
               WHERE g.status='active' AND g.name LIKE ? COLLATE NOCASE
               GROUP BY g.id,g.name,g.level,g.xp,g.bank_gold,leader.name,g.created_at
               HAVING COUNT(gm.character_id) <
                   (CASE WHEN 30 + (g.level - 1) * 5 > 60 THEN 60
                         ELSE 30 + (g.level - 1) * 5 END)
               ORDER BY g.created_at DESC,g.id DESC
               LIMIT ? OFFSET ?""",
            (pattern, safe_limit, safe_offset),
        ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["member_limit"] = guild_member_limit(item.get("level", 1))
            result.append(item)
        return result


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
            "SELECT name,status,level FROM game_guilds WHERE id=?", (guild_id,)
        ).fetchone()
        if not guild or guild["status"] != "active":
            return "not_available"
        count = int(conn.execute(
            "SELECT COUNT(*) AS n FROM game_guild_members WHERE guild_id=?",
            (guild_id,),
        ).fetchone()["n"])
        if count >= guild_member_limit(guild["level"]):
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
            """SELECT gm.guild_id,gm.role,c.telegram_id,g.level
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
        if count >= guild_member_limit(membership["level"]):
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
            "SELECT status,level FROM game_guilds WHERE id=?", (guild_id,)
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
        if count >= guild_member_limit(guild["level"]):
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


# --- Gremios: nivel, banco, contribuciones y eventos ------------------------

def _guild_membership(conn: sqlite3.Connection, character_id: int) -> sqlite3.Row | None:
    return conn.execute(
        """SELECT gm.guild_id,gm.role,g.level,g.status,g.xp,g.bank_gold,
                  c.name AS character_name,c.gold AS character_gold
           FROM game_guild_members gm
           JOIN game_guilds g ON g.id=gm.guild_id
           JOIN characters c ON c.id=gm.character_id
           WHERE gm.character_id=? AND g.status='active'""",
        (int(character_id),),
    ).fetchone()


def _apply_guild_xp(conn: sqlite3.Connection, guild_id: int, xp_gain: int) -> dict[str, Any]:
    row = conn.execute(
        "SELECT xp,level FROM game_guilds WHERE id=?", (int(guild_id),)
    ).fetchone()
    if not row:
        return {"xp_gained": 0, "xp_total": 0, "level": 1, "level_up": False}
    gain = max(0, int(xp_gain))
    total = int(row["xp"]) + gain
    new_level = guild_level_for_xp(total)
    old_level = int(row["level"])
    conn.execute(
        "UPDATE game_guilds SET xp=?,level=? WHERE id=?",
        (total, max(new_level, old_level), int(guild_id)),
    )
    return {
        "xp_gained": gain, "xp_total": total,
        "level": max(new_level, old_level),
        "level_up": new_level > old_level,
        "next_level_xp": guild_xp_for_next_level(max(new_level, old_level)),
    }


def _guild_event_rewards(goal_type: str, target: int) -> tuple[int, int]:
    """(oro por participante, xp de gremio) según el tipo y objetivo."""
    target = max(1, int(target))
    if goal_type == "donation":
        gold = max(25, min(500, target // 10))
        xp = max(20, min(5000, target // 2))
    else:
        gold = max(25, min(500, 25 * target))
        xp = max(20, min(5000, 30 * target))
    return int(gold), int(xp)


def _expire_guild_events(conn: sqlite3.Connection, guild_id: int | None = None) -> None:
    if guild_id is None:
        conn.execute(
            """UPDATE game_guild_events SET status='cancelled'
               WHERE status='active' AND ends_at<=CURRENT_TIMESTAMP"""
        )
    else:
        conn.execute(
            """UPDATE game_guild_events SET status='cancelled'
               WHERE guild_id=? AND status='active' AND ends_at<=CURRENT_TIMESTAMP""",
            (int(guild_id),),
        )


def _advance_guild_events(
    conn: sqlite3.Connection, guild_id: int, goal_type: str, amount: int
) -> list[dict[str, Any]]:
    """Suma progreso a los eventos activos del gremio y reparte recompensas."""
    if amount <= 0:
        return []
    _expire_guild_events(conn, guild_id)
    rows = conn.execute(
        """SELECT * FROM game_guild_events
           WHERE guild_id=? AND status='active' AND goal_type=?
           ORDER BY id""",
        (int(guild_id), goal_type),
    ).fetchall()
    completed: list[dict[str, Any]] = []
    for event in rows:
        progress = min(int(event["goal_target"]), int(event["goal_progress"]) + int(amount))
        conn.execute(
            "UPDATE game_guild_events SET goal_progress=? WHERE id=?",
            (progress, int(event["id"])),
        )
        if progress < int(event["goal_target"]):
            continue
        conn.execute(
            """UPDATE game_guild_events
               SET status='completed',completed_at=CURRENT_TIMESTAMP
               WHERE id=? AND status='active'""",
            (int(event["id"]),),
        )
        guild = conn.execute(
            "SELECT level FROM game_guilds WHERE id=?", (int(guild_id),)
        ).fetchone()
        bonus = guild_event_reward_bonus(guild["level"] if guild else 1)
        gold_each = int(round(int(event["reward_gold"]) * bonus))
        participants = conn.execute(
            """SELECT character_id FROM game_guild_event_participants
               WHERE event_id=? AND rewarded=0""",
            (int(event["id"]),),
        ).fetchall()
        for participant in participants:
            conn.execute(
                "UPDATE characters SET gold=gold+? WHERE id=?",
                (gold_each, int(participant["character_id"])),
            )
            _record_gold_transaction(conn, int(participant["character_id"]), gold_each,
                                     "guild_event_reward", "Recompensa de evento de gremio", str(event["id"]))
            conn.execute(
                """UPDATE game_guild_event_participants SET rewarded=1
                   WHERE event_id=? AND character_id=?""",
                (int(event["id"]), int(participant["character_id"])),
            )
        xp_result = _apply_guild_xp(conn, int(guild_id), int(event["reward_guild_xp"]))
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_event_completed',?)",
            (f"event={event['id']};guild={guild_id};participants={len(participants)};gold_each={gold_each}",),
        )
        completed.append({
            "event_id": int(event["id"]), "title": event["title"],
            "participants": len(participants),
            "reward_gold_each": gold_each if participants else 0,
            "reward_guild_xp": int(event["reward_guild_xp"]),
            "guild_level_up": bool(xp_result.get("level_up")),
            "guild_level": int(xp_result.get("level", 1)),
        })
    return completed


def guild_contribute_gold(db: Any, character_id: int, amount: int) -> dict[str, Any] | str:
    try:
        amount = int(amount)
    except (TypeError, ValueError):
        return "invalid_amount"
    if amount < 10 or amount > 100_000_000:
        return "invalid_amount"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        if int(member["character_gold"]) < amount:
            return "insufficient_gold"
        guild_id = int(member["guild_id"])
        conn.execute(
            "UPDATE characters SET gold=gold-? WHERE id=? AND gold>=?",
            (amount, int(character_id), amount),
        )
        _record_gold_transaction(conn, int(character_id), -amount,
                                 "guild_donation", "Donación al banco del gremio", str(guild_id))
        conn.execute(
            "UPDATE game_guilds SET bank_gold=bank_gold+? WHERE id=?", (amount, guild_id)
        )
        xp_gain = max(1, amount // 10)
        conn.execute(
            """INSERT INTO game_guild_contributions(
                   guild_id,character_id,kind,amount,item_id,xp_gained
               ) VALUES(?,?, 'gold',?,NULL,?)""",
            (guild_id, int(character_id), amount, xp_gain),
        )
        conn.execute(
            """INSERT INTO game_guild_bank_log(
                   guild_id,character_id,action,kind,item_id,amount
               ) VALUES(?,?,'deposit','gold',NULL,?)""",
            (guild_id, int(character_id), amount),
        )
        xp_result = _apply_guild_xp(conn, guild_id, xp_gain)
        completed = _advance_guild_events(conn, guild_id, "donation", amount)
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_donation_gold',?)",
            (f"guild={guild_id};character={character_id};amount={amount};xp={xp_gain}",),
        )
        return {
            "guild_id": guild_id, "amount": amount, "xp_gained": xp_gain,
            "character_gold": int(member["character_gold"]) - amount,
            "bank_gold": int(member["bank_gold"]) + amount,
            "guild": xp_result, "completed_events": completed,
        }


def guild_contribute_item(
    db: Any, character_id: int, item_id: str, quantity: int
) -> dict[str, Any] | str:
    item = get_item(item_id)
    if not item:
        return "unknown_item"
    if item.get("bound_to_crafter"):
        return "bound_item"
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return "invalid_quantity"
    if quantity <= 0 or quantity > 10000:
        return "invalid_quantity"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        owned = conn.execute(
            "SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
            (int(character_id), item_id),
        ).fetchone()
        if not owned or int(owned["quantity"]) < quantity:
            return "not_enough_items"
        guild_id = int(member["guild_id"])
        remaining = int(owned["quantity"]) - quantity
        if remaining:
            conn.execute(
                "UPDATE inventory SET quantity=? WHERE character_id=? AND item_id=?",
                (remaining, int(character_id), item_id),
            )
        else:
            conn.execute(
                "DELETE FROM inventory WHERE character_id=? AND item_id=?",
                (int(character_id), item_id),
            )
        conn.execute(
            """INSERT INTO game_guild_bank_items(guild_id,item_id,quantity)
               VALUES(?,?,?)
               ON CONFLICT(guild_id,item_id) DO UPDATE
               SET quantity=quantity+excluded.quantity""",
            (guild_id, item_id, quantity),
        )
        xp_gain = max(1, item_reference_value(item) * quantity // 10)
        conn.execute(
            """INSERT INTO game_guild_contributions(
                   guild_id,character_id,kind,amount,item_id,xp_gained
               ) VALUES(?,?,'item',?,?,?)""",
            (guild_id, int(character_id), quantity, item_id, xp_gain),
        )
        conn.execute(
            """INSERT INTO game_guild_bank_log(
                   guild_id,character_id,action,kind,item_id,amount
               ) VALUES(?,?,'deposit','item',?,?)""",
            (guild_id, int(character_id), item_id, quantity),
        )
        xp_result = _apply_guild_xp(conn, guild_id, xp_gain)
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_donation_item',?)",
            (f"guild={guild_id};character={character_id};item={item_id};quantity={quantity};xp={xp_gain}",),
        )
        return {
            "guild_id": guild_id, "item_id": item_id, "item_name": item["name"],
            "quantity": quantity, "xp_gained": xp_gain, "guild": xp_result,
        }


def guild_withdraw_gold(db: Any, character_id: int, amount: int) -> dict[str, Any] | str:
    try:
        amount = int(amount)
    except (TypeError, ValueError):
        return "invalid_amount"
    if amount <= 0 or amount > 100_000_000:
        return "invalid_amount"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        if member["role"] not in ("leader", "officer"):
            return "no_permission"
        if int(member["bank_gold"]) < amount:
            return "insufficient_bank"
        guild_id = int(member["guild_id"])
        conn.execute(
            "UPDATE game_guilds SET bank_gold=bank_gold-? WHERE id=? AND bank_gold>=?",
            (amount, guild_id, amount),
        )
        conn.execute(
            "UPDATE characters SET gold=gold+? WHERE id=?", (amount, int(character_id))
        )
        _record_gold_transaction(conn, int(character_id), amount,
                                 "guild_withdrawal", "Retiro del banco del gremio", str(guild_id))
        conn.execute(
            """INSERT INTO game_guild_bank_log(
                   guild_id,character_id,action,kind,item_id,amount
               ) VALUES(?,?,'withdraw','gold',NULL,?)""",
            (guild_id, int(character_id), amount),
        )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_withdraw_gold',?)",
            (f"guild={guild_id};character={character_id};amount={amount}",),
        )
        return {
            "guild_id": guild_id, "amount": amount,
            "character_gold": int(member["character_gold"]) + amount,
            "bank_gold": int(member["bank_gold"]) - amount,
        }


def guild_withdraw_item(
    db: Any, character_id: int, item_id: str, quantity: int
) -> dict[str, Any] | str:
    item = get_item(item_id)
    if not item:
        return "unknown_item"
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return "invalid_quantity"
    if quantity <= 0 or quantity > 10000:
        return "invalid_quantity"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        if member["role"] not in ("leader", "officer"):
            return "no_permission"
        guild_id = int(member["guild_id"])
        stored = conn.execute(
            "SELECT quantity FROM game_guild_bank_items WHERE guild_id=? AND item_id=?",
            (guild_id, item_id),
        ).fetchone()
        if not stored or int(stored["quantity"]) < quantity:
            return "insufficient_bank"
        remaining = int(stored["quantity"]) - quantity
        if remaining:
            conn.execute(
                "UPDATE game_guild_bank_items SET quantity=? WHERE guild_id=? AND item_id=?",
                (remaining, guild_id, item_id),
            )
        else:
            conn.execute(
                "DELETE FROM game_guild_bank_items WHERE guild_id=? AND item_id=?",
                (guild_id, item_id),
            )
        conn.execute(
            """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,?)
               ON CONFLICT(character_id,item_id) DO UPDATE
               SET quantity=quantity+excluded.quantity""",
            (int(character_id), item_id, quantity),
        )
        conn.execute(
            """INSERT INTO game_guild_bank_log(
                   guild_id,character_id,action,kind,item_id,amount
               ) VALUES(?,?,'withdraw','item',?,?)""",
            (guild_id, int(character_id), item_id, quantity),
        )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_withdraw_item',?)",
            (f"guild={guild_id};character={character_id};item={item_id};quantity={quantity}",),
        )
        return {
            "guild_id": guild_id, "item_id": item_id,
            "item_name": item["name"], "quantity": quantity,
        }


def set_guild_notice(db: Any, character_id: int, notice: str) -> str:
    clean = " ".join(str(notice or "").split())[:200]
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        if member["role"] not in ("leader", "officer"):
            return "no_permission"
        conn.execute(
            "UPDATE game_guilds SET notice=? WHERE id=?",
            (clean, int(member["guild_id"])),
        )
        return "updated"


def get_guild_bank(db: Any, guild_id: int) -> dict[str, Any]:
    with db.connection() as conn:
        guild = conn.execute(
            "SELECT bank_gold FROM game_guilds WHERE id=?", (int(guild_id),)
        ).fetchone()
        items = conn.execute(
            """SELECT item_id,quantity FROM game_guild_bank_items
               WHERE guild_id=? ORDER BY item_id""",
            (int(guild_id),),
        ).fetchall()
        log = conn.execute(
            """SELECT l.action,l.kind,l.item_id,l.amount,l.created_at,c.name AS character_name
               FROM game_guild_bank_log l
               JOIN characters c ON c.id=l.character_id
               WHERE l.guild_id=? ORDER BY l.id DESC LIMIT 12""",
            (int(guild_id),),
        ).fetchall()
        return {
            "gold": int(guild["bank_gold"]) if guild else 0,
            "items": [dict(row) for row in items],
            "log": [dict(row) for row in log],
        }


def create_guild_event(
    db: Any, character_id: int, title: str, description: str,
    goal_type: str, goal_target: int, duration_hours: int = 72,
) -> int | str:
    clean_title = " ".join(str(title or "").split())
    clean_desc = str(description or "").strip()[:500]
    if not 3 <= len(clean_title) <= 60:
        return "invalid_title"
    if goal_type not in GUILD_EVENT_GOAL_TYPES:
        return "invalid_goal_type"
    try:
        goal_target = int(goal_target)
        duration_hours = int(duration_hours)
    except (TypeError, ValueError):
        return "invalid_goal"
    if goal_type == "donation":
        if not 100 <= goal_target <= 1_000_000:
            return "invalid_goal"
    elif not 1 <= goal_target <= 50:
        return "invalid_goal"
    if not 1 <= duration_hours <= 168:
        return "invalid_duration"
    reward_gold, reward_xp = _guild_event_rewards(goal_type, goal_target)
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        if member["role"] not in ("leader", "officer"):
            return "no_permission"
        guild_id = int(member["guild_id"])
        _expire_guild_events(conn, guild_id)
        active = int(conn.execute(
            "SELECT COUNT(*) FROM game_guild_events WHERE guild_id=? AND status='active'",
            (guild_id,),
        ).fetchone()[0])
        if active >= GUILD_EVENT_MAX_ACTIVE:
            return "too_many_active"
        cursor = conn.execute(
            """INSERT INTO game_guild_events(
                   guild_id,created_by_character_id,title,description,goal_type,
                   goal_target,reward_gold,reward_guild_xp,ends_at
               ) VALUES(?,?,?,?,?,?,?,?,datetime('now',?))""",
            (
                guild_id, int(character_id), clean_title, clean_desc, goal_type,
                goal_target, reward_gold, reward_xp, f"+{duration_hours} hours",
            ),
        )
        event_id = int(cursor.lastrowid)
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('guild_event_created',?)",
            (f"event={event_id};guild={guild_id};type={goal_type};target={goal_target}",),
        )
        return event_id


def join_guild_event(db: Any, character_id: int, event_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        event = conn.execute(
            "SELECT * FROM game_guild_events WHERE id=?", (int(event_id),)
        ).fetchone()
        if not event or int(event["guild_id"]) != int(member["guild_id"]):
            return "not_available"
        if event["status"] != "active":
            return "not_available"
        if event["ends_at"] <= datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"):
            return "expired"
        existing = conn.execute(
            """SELECT 1 FROM game_guild_event_participants
               WHERE event_id=? AND character_id=?""",
            (int(event_id), int(character_id)),
        ).fetchone()
        if existing:
            return "already_joined"
        conn.execute(
            """INSERT INTO game_guild_event_participants(event_id,character_id)
               VALUES(?,?)""",
            (int(event_id), int(character_id)),
        )
        return "joined"


def cancel_guild_event(db: Any, character_id: int, event_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = _guild_membership(conn, character_id)
        if not member:
            return "not_member"
        if member["role"] not in ("leader", "officer"):
            return "no_permission"
        cursor = conn.execute(
            """UPDATE game_guild_events SET status='cancelled'
               WHERE id=? AND guild_id=? AND status='active'""",
            (int(event_id), int(member["guild_id"])),
        )
        return "cancelled" if cursor.rowcount == 1 else "not_available"


def list_guild_events(
    db: Any, guild_id: int, viewer_character_id: int | None = None, limit: int = 12
) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 30))
    with db.connection() as conn:
        expired = conn.execute(
            """SELECT 1 FROM game_guild_events
               WHERE guild_id=? AND status='active' AND ends_at<=CURRENT_TIMESTAMP LIMIT 1""",
            (int(guild_id),),
        ).fetchone()
        if expired:
            conn.execute("BEGIN IMMEDIATE")
            _expire_guild_events(conn, int(guild_id))
        rows = conn.execute(
            """SELECT e.*,
                      (SELECT COUNT(*) FROM game_guild_event_participants p
                       WHERE p.event_id=e.id) AS participant_count,
                      (SELECT COUNT(*) FROM game_guild_event_participants p
                       WHERE p.event_id=e.id AND p.rewarded=1) AS rewarded_count,
                      EXISTS(SELECT 1 FROM game_guild_event_participants v
                             WHERE v.event_id=e.id AND v.character_id=?) AS joined
               FROM game_guild_events e
               WHERE e.guild_id=?
               ORDER BY CASE e.status WHEN 'active' THEN 0 WHEN 'completed' THEN 1 ELSE 2 END,
                        e.id DESC LIMIT ?""",
            (int(viewer_character_id or 0), int(guild_id), safe_limit),
        ).fetchall()
        return [dict(row) for row in rows]


def guild_leaderboard(db: Any, limit: int = 10) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 50))
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT g.id,g.name,g.level,g.xp,g.bank_gold,
                      leader.name AS leader_name,
                      COUNT(gm.character_id) AS member_count
               FROM game_guilds g
               JOIN characters leader ON leader.id=g.leader_character_id
               LEFT JOIN game_guild_members gm ON gm.guild_id=g.id
               WHERE g.status='active'
               GROUP BY g.id,g.name,g.level,g.xp,g.bank_gold,leader.name
               ORDER BY g.level DESC,g.xp DESC,COUNT(gm.character_id) DESC,g.id ASC
               LIMIT ?""",
            (safe_limit,),
        ).fetchall()
        result = []
        for index, row in enumerate(rows, start=1):
            item = dict(row)
            item["rank"] = index
            item["member_limit"] = guild_member_limit(item.get("level", 1))
            result.append(item)
        return result


# --- Bandas de diez jugadores (abiertas a personajes con o sin gremio) ------

def _default_raid_role(class_id: str) -> str:
    allowed = get_class_group_roles(class_id)
    for role in ("damage", "support", "tank", "healer"):
        if role in allowed:
            return role
    return "damage"


def create_raid_group(db: Any, character_id: int, raid_id: str) -> int | str:
    from raid_data import RAIDS, RAID_PARTY_SIZE
    if raid_id not in RAIDS:
        return "invalid_raid"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        active = conn.execute(
            """SELECT 1 FROM game_raid_members m JOIN game_raid_groups g ON g.id=m.raid_group_id
               JOIN characters c ON c.id=m.character_id
               WHERE c.telegram_id=? AND g.status IN ('forming','ready')""",
            (_character_owner_id(conn, character_id),),
        ).fetchone()
        if active:
            return "already_in_raid"
        leader = conn.execute("SELECT class_id FROM characters WHERE id=?", (character_id,)).fetchone()
        if not leader:
            return "invalid_character"
        default_role = _default_raid_role(str(leader["class_id"]))
        cursor = conn.execute(
            "INSERT INTO game_raid_groups(leader_character_id,raid_id,status) VALUES(?,?,'forming')",
            (character_id, raid_id),
        )
        group_id = int(cursor.lastrowid)
        conn.execute(
            "INSERT INTO game_raid_members(raid_group_id,character_id,role) VALUES(?,?,?)",
            (group_id, character_id, default_role),
        )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('raid_group_created',?)",
            (f"group={group_id};character={character_id};raid={raid_id}",),
        )
        return group_id


def invite_raid_member(db: Any, leader_character_id: int, target_username: str) -> str:
    clean = str(target_username or "").strip().lstrip("@").casefold()
    if not clean:
        return "invalid"
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        group = conn.execute(
            """SELECT g.id,g.raid_id,g.status FROM game_raid_groups g
               JOIN game_raid_members m ON m.raid_group_id=g.id
               WHERE m.character_id=? AND g.leader_character_id=?
                 AND g.status IN ('forming','ready')""",
            (leader_character_id, leader_character_id),
        ).fetchone()
        if not group:
            return "not_leader"
        target = conn.execute(
            """SELECT u.telegram_id FROM users u
               WHERE lower(COALESCE(u.username,''))=?
                  OR EXISTS (SELECT 1 FROM characters c WHERE c.telegram_id=u.telegram_id
                             AND lower(c.name)=?)
               ORDER BY CASE WHEN lower(COALESCE(u.username,''))=? THEN 0 ELSE 1 END
               LIMIT 1""",
            (clean, clean, clean),
        ).fetchone()
        if not target:
            return "not_found"
        target_id = int(target["telegram_id"])
        if target_id == _character_owner_id(conn, leader_character_id):
            return "self"
        active = conn.execute(
            """SELECT 1 FROM game_raid_members m JOIN characters c ON c.id=m.character_id
               JOIN game_raid_groups g ON g.id=m.raid_group_id
               WHERE c.telegram_id=? AND g.status IN ('forming','ready')""",
            (target_id,),
        ).fetchone()
        if active:
            return "already_in_raid"
        if group["status"] != "forming":
            return "full"
        count = int(conn.execute(
            "SELECT COUNT(*) FROM game_raid_members WHERE raid_group_id=?", (group["id"],)
        ).fetchone()[0])
        if count >= 10:
            return "full"
        conn.execute(
            """INSERT INTO game_raid_invites(raid_group_id,invited_telegram_id,invited_by_character_id,status)
               VALUES(?,?,?,'pending')
               ON CONFLICT(raid_group_id,invited_telegram_id)
               DO UPDATE SET invited_by_character_id=excluded.invited_by_character_id,
                             status='pending',created_at=CURRENT_TIMESTAMP""",
            (group["id"], target_id, leader_character_id),
        )
        return "sent"


def _character_owner_id(conn: sqlite3.Connection, character_id: int) -> int:
    row = conn.execute("SELECT telegram_id FROM characters WHERE id=?", (character_id,)).fetchone()
    return int(row["telegram_id"]) if row else 0


def accept_raid_invite(db: Any, telegram_id: int, character_id: int) -> str:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        character = conn.execute(
            "SELECT telegram_id,class_id FROM characters WHERE id=?", (character_id,)
        ).fetchone()
        if not character or int(character["telegram_id"]) != int(telegram_id):
            return "not_owner"
        active = conn.execute(
            """SELECT 1 FROM game_raid_members m JOIN game_raid_groups g ON g.id=m.raid_group_id
               JOIN characters c ON c.id=m.character_id
               WHERE c.telegram_id=? AND g.status IN ('forming','ready')""",
            (telegram_id,),
        ).fetchone()
        if active:
            return "already_in_raid"
        invite = conn.execute(
            """SELECT i.id,i.raid_group_id FROM game_raid_invites i
               JOIN game_raid_groups g ON g.id=i.raid_group_id
               WHERE i.invited_telegram_id=? AND i.status='pending' AND g.status='forming'
               ORDER BY i.id DESC LIMIT 1""",
            (telegram_id,),
        ).fetchone()
        if not invite:
            return "no_invite"
        count = int(conn.execute(
            "SELECT COUNT(*) FROM game_raid_members WHERE raid_group_id=?",
            (invite["raid_group_id"],),
        ).fetchone()[0])
        if count >= 10:
            return "full"
        default_role = _default_raid_role(str(character["class_id"]))
        conn.execute(
            "INSERT INTO game_raid_members(raid_group_id,character_id,role) VALUES(?,?,?)",
            (invite["raid_group_id"], character_id, default_role),
        )
        conn.execute("UPDATE game_raid_invites SET status='accepted' WHERE id=?", (invite["id"],))
        if count + 1 == 10:
            conn.execute("UPDATE game_raid_groups SET status='ready' WHERE id=?",
                         (invite["raid_group_id"],))
            conn.execute(
                "UPDATE game_raid_invites SET status='expired' WHERE raid_group_id=? AND status='pending'",
                (invite["raid_group_id"],),
            )
        return "joined"


def get_raid_group_for_character(db: Any, character_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        group = conn.execute(
            """SELECT g.* FROM game_raid_groups g JOIN game_raid_members m ON m.raid_group_id=g.id
               WHERE m.character_id=? AND g.status IN ('forming','ready')""",
            (character_id,),
        ).fetchone()
        if not group:
            return None
        members = conn.execute(
            """SELECT c.id,c.name,c.level,c.class_id,m.role,
                      m.healing_assignment,m.tank_assignment
               FROM game_raid_members m JOIN characters c ON c.id=m.character_id
               WHERE m.raid_group_id=? ORDER BY m.joined_at,c.id""",
            (group["id"],),
        ).fetchall()
        result = dict(group)
        result["members"] = [dict(row) for row in members]
        return result


def raid_invites_for_user(db: Any, telegram_id: int) -> list[dict[str, Any]]:
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT i.id,i.raid_group_id,g.raid_id,c.name AS leader_name
               FROM game_raid_invites i
               JOIN game_raid_groups g ON g.id=i.raid_group_id
               JOIN characters c ON c.id=g.leader_character_id
               WHERE i.invited_telegram_id=? AND i.status='pending' AND g.status='forming'
               ORDER BY i.id DESC""",
            (telegram_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def set_raid_member_role(db: Any, character_id: int, role: str,
                         healing_assignment: str = "", tank_assignment: str = "") -> bool:
    if role not in ("tank", "healer", "damage", "support"):
        return False
    if role == "healer" and healing_assignment not in ("tank", "raid"):
        return False
    if role == "tank" and tank_assignment not in ("main", "off"):
        return False
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            """SELECT c.class_id FROM characters c JOIN game_raid_members m ON m.character_id=c.id
               JOIN game_raid_groups g ON g.id=m.raid_group_id
               WHERE c.id=? AND g.status IN ('forming','ready')""",
            (character_id,),
        ).fetchone()
        if not row or role not in get_class_group_roles(str(row["class_id"])):
            return False
        cursor = conn.execute(
            """UPDATE game_raid_members SET role=?,healing_assignment=?,tank_assignment=?
               WHERE character_id=?""",
            (role, healing_assignment if role == "healer" else None,
             tank_assignment if role == "tank" else None, character_id),
        )
        return cursor.rowcount == 1


def leave_raid_group(db: Any, character_id: int) -> bool:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        group = conn.execute(
            """SELECT g.id,g.leader_character_id FROM game_raid_groups g
               JOIN game_raid_members m ON m.raid_group_id=g.id
               WHERE m.character_id=? AND g.status IN ('forming','ready')""",
            (character_id,),
        ).fetchone()
        if not group:
            return False
        if int(group["leader_character_id"]) == int(character_id):
            conn.execute("UPDATE game_raid_groups SET status='closed' WHERE id=?", (group["id"],))
            conn.execute("DELETE FROM game_raid_invites WHERE raid_group_id=?", (group["id"],))
            conn.execute("DELETE FROM game_raid_members WHERE raid_group_id=?", (group["id"],))
        else:
            conn.execute("DELETE FROM game_raid_members WHERE raid_group_id=? AND character_id=?",
                         (group["id"], character_id))
            conn.execute("UPDATE game_raid_groups SET status='forming' WHERE id=?", (group["id"],))
        return True


def save_raid_run(db: Any, raid_group_id: int, raid_id: str,
                  seed: int, result: dict[str, Any]) -> int | None:
    from raid_data import RAIDS, RAID_PARTY_SIZE
    if raid_id not in RAIDS or not isinstance(result.get("rewards"), list):
        return None
    rewards = result["rewards"]
    if len(rewards) != RAID_PARTY_SIZE:
        return None
    if any(not isinstance(r, dict) or int(r.get("character_id", 0)) <= 0
           or min(int(r.get("xp", 0)), int(r.get("gold", 0)),
                  int(r.get("hp_remaining", 0))) < 0
           or (r.get("item_id") and not get_item(str(r["item_id"])))
           for r in rewards):
        return None
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        group = conn.execute(
            "SELECT status,raid_id FROM game_raid_groups WHERE id=?", (raid_group_id,)
        ).fetchone()
        if not group or group["status"] != "ready" or group["raid_id"] != raid_id:
            return None
        members = conn.execute(
            """SELECT m.character_id,m.role,m.healing_assignment,m.tank_assignment,c.telegram_id
               FROM game_raid_members m JOIN characters c ON c.id=m.character_id
               WHERE m.raid_group_id=?""", (raid_group_id,)
        ).fetchall()
        if len(members) != RAID_PARTY_SIZE or len({int(r["telegram_id"]) for r in members}) != RAID_PARTY_SIZE:
            return None
        ids = {int(r["character_id"]) for r in members}
        if ids != {int(r["character_id"]) for r in rewards}:
            return None
        roles = {"tank":0,"healer":0,"damage":0,"support":0}
        for row in members:
            roles[str(row["role"])] += 1
        heal_assign = {str(r["healing_assignment"]) for r in members if r["role"]=="healer"}
        tank_assign = {str(r["tank_assignment"]) for r in members if r["role"]=="tank"}
        if roles["tank"] < 2 or roles["healer"] < 2 or roles["damage"] < 4:
            return None
        if not {"tank","raid"}.issubset(heal_assign) or not {"main","off"}.issubset(tank_assign):
            return None
        recent = conn.execute(
            """SELECT 1 FROM game_raid_runs WHERE raid_group_id=?
               AND created_at>=datetime('now','-5 minutes') LIMIT 1""", (raid_group_id,)
        ).fetchone()
        if recent:
            return None
        cursor = conn.execute(
            """INSERT INTO game_raid_runs(raid_group_id,raid_id,status,seed,report_json)
               VALUES(?,?,?,?,?)""",
            (raid_group_id,raid_id,"completed" if result.get("success") else "failed",
             int(seed),json.dumps(result,ensure_ascii=False,sort_keys=True)),
        )
        run_id = int(cursor.lastrowid)
        for reward in rewards:
            conn.execute(
                """INSERT INTO game_raid_run_members(
                       run_id,character_id,role,result_hp,xp_reward,gold_reward,item_reward
                   ) VALUES(?,?,?,?,?,?,?)""",
                (run_id,int(reward["character_id"]),str(reward.get("role","damage")),
                 int(reward["hp_remaining"]),int(reward["xp"]) if result.get("success") else 0,
                 int(reward["gold"]) if result.get("success") else 0,
                 reward.get("item_id") if result.get("success") else None),
            )
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('raid_completed',?)",
            (f"run={run_id};group={raid_group_id};raid={raid_id};success={int(bool(result.get('success')))}",),
        )
        return run_id


def claim_raid_rewards(db: Any, run_id: int, character_id: int) -> dict[str, Any] | None:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            """SELECT m.*,r.status FROM game_raid_run_members m
               JOIN game_raid_runs r ON r.id=m.run_id
               WHERE m.run_id=? AND m.character_id=? AND m.claimed=0""",
            (run_id,character_id),
        ).fetchone()
        if not row:
            return None
        xp = int(row["xp_reward"]) if row["status"]=="completed" else 0
        gold = int(row["gold_reward"]) if row["status"]=="completed" else 0
        item_id = row["item_reward"] if row["status"]=="completed" else None
        if item_id and not get_item(str(item_id)):
            return None
        char = conn.execute("SELECT level,xp FROM characters WHERE id=?", (character_id,)).fetchone()
        if not char:
            return None
        level,new_xp = apply_experience(int(char["level"]),int(char["xp"]),xp)
        conn.execute("UPDATE characters SET level=?,xp=?,gold=gold+? WHERE id=?",
                     (level,new_xp,gold,character_id))
        db._apply_level_growth(conn,character_id,level)
        stats = conn.execute("SELECT max_hp FROM character_stats WHERE character_id=?",
                             (character_id,)).fetchone()
        if stats:
            conn.execute("UPDATE character_stats SET hp=?,health_regen_at=? WHERE character_id=?",
                         (min(int(row["result_hp"]),int(stats["max_hp"])),time.time(),character_id))
        if item_id:
            conn.execute(
                """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,1)
                   ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+1""",
                (character_id,item_id),
            )
        changed = conn.execute(
            "UPDATE game_raid_run_members SET claimed=1 WHERE run_id=? AND character_id=? AND claimed=0",
            (run_id,character_id),
        )
        if changed.rowcount != 1:
            return None
        conn.execute(
            "INSERT INTO audit_log(event,details) VALUES('raid_reward_claimed',?)",
            (f"run={run_id};character={character_id};xp={xp};gold={gold};item={item_id or ''}",),
        )
        return {"run_id":run_id,"xp":xp,"gold":gold,"item_id":item_id,
                "hp_remaining":int(row["result_hp"])}
