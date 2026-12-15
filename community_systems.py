"""Persistencia transaccional para comunidad, grupos y mercado de GAME ANK.

Este módulo no depende de Telegram: toda autorización se valida con los IDs
persistidos y cada transferencia económica se liquida dentro de BEGIN IMMEDIATE.
"""
from __future__ import annotations

import secrets
import sqlite3
import time
from typing import Any

from item_data import get_item

MARKET_FEE_PERCENT = 5
MARKET_LISTING_HOURS = 72
REFERRAL_LEVEL_MILESTONE = 5
REFERRAL_GOLD_REWARD = 100
MAX_GROUP_MEMBERS = 5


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
            PRIMARY KEY(run_id,character_id),
            FOREIGN KEY(run_id) REFERENCES dungeon_runs(id) ON DELETE CASCADE,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_friends_high ON friendships(user_high,status);
        CREATE INDEX IF NOT EXISTS idx_friends_low ON friendships(user_low,status);
        CREATE INDEX IF NOT EXISTS idx_group_invites_user
            ON game_group_invites(invited_telegram_id,status);
    """)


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
    conn.execute(
        "UPDATE characters SET gold=gold+? WHERE id IN (?,?)",
        (REFERRAL_GOLD_REWARD, referrer_character["id"], referred_character["id"]),
    )
    cursor = conn.execute(
        """UPDATE referrals SET status='rewarded',rewarded_at=CURRENT_TIMESTAMP
           WHERE referred_telegram_id=? AND status='pending'""",
        (referred["telegram_id"],),
    )
    if cursor.rowcount != 1:
        return False
    conn.execute(
        "INSERT INTO audit_log(event,details) VALUES('referral_rewarded',?)",
        (f"referrer={referral['referrer_telegram_id']};referred={referred['telegram_id']};gold={REFERRAL_GOLD_REWARD}",),
    )
    return True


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
        friendship = conn.execute(
            """SELECT 1 FROM friendships
               WHERE user_low=? AND user_high=? AND status='accepted'""",
            (*sorted((int(friend_telegram_id), int(conn.execute(
                "SELECT telegram_id FROM characters WHERE id=?", (leader_character_id,)
            ).fetchone()["telegram_id"]))),),
        ).fetchone()
        if not friendship:
            return "not_friend"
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
        else:
            conn.execute(
                "DELETE FROM game_group_members WHERE group_id=? AND character_id=?",
                (group["id"], character_id),
            )
        return True
