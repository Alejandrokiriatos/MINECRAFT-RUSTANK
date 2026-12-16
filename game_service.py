"""Capa de servicios del juego, sin Telegram ni HTTP.

Extrae la orquestación que antes vivía solo en ``handlers.py`` (desbloqueo
y entrega de misiones, combate, contrato diario, mercado, inventario) para
que la app web y el bot compartan las mismas reglas y la misma base.

Reglas de esta capa:
- Toda función recibe ``telegram_id`` y comprueba la propiedad del
  personaje con ``db.get_character(id, telegram_id)`` antes de actuar.
- Los valores sensibles (recompensas, ranura/nivel de un objeto, salud del
  enemigo) salen siempre de los catálogos del servidor, nunca del cliente.
- Los errores de dominio se lanzan como ``ServiceError`` con mensaje en
  español listo para mostrar al jugador.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from admin_system import account_admin_state, effective_rank, is_owner
from art_data import dungeon_art, enemy_art, item_art
from combat_data import ENEMIES, available_enemies
from combat_engine import player_profile, resolve_turn, roll_drop, scaled_rewards
from community_systems import (
    buy_market_listing,
    cancel_market_listing,
    create_market_listing,
    get_market_listings,
)
from daily_quest_data import build_daily_contract
from database import health_regeneration_amount
from game_data import CLASSES, FACTIONS, RACES, get_class, get_race
from item_data import RARITIES, SLOTS, get_item
from progression import xp_to_next_level
from quest_data import QUESTS

NAME_PATTERN = re.compile(r"^[\wÀ-ÿ -]{3,20}$", re.UNICODE)


class ServiceError(Exception):
    """Error de dominio con mensaje para el jugador y código HTTP sugerido."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


# --- Serializadores -------------------------------------------------------

def account_state(db: Any, telegram_id: int) -> dict[str, Any]:
    rank = effective_rank(db, telegram_id)
    state = account_admin_state(db, telegram_id)
    return {
        "rank": rank,
        "is_owner": is_owner(db, telegram_id),
        "suspended": bool(state.get("suspended")),
        "characters": [character_summary(db, c, telegram_id)
                       for c in db.list_characters(telegram_id)],
    }


def character_summary(db: Any, character: dict, telegram_id: int) -> dict[str, Any]:
    stats = db.get_character_stats(character["id"]) or {}
    race = get_race(character["faction_id"], character["race_id"]) or {}
    cls = get_class(character["class_id"]) or {}
    owner = is_owner(db, telegram_id)
    return {
        "id": int(character["id"]),
        "name": character["name"],
        "display_name": character["name"] + (" 👑 Owner" if owner else ""),
        "is_owner_character": owner,
        "faction_id": character["faction_id"],
        "faction_name": FACTIONS.get(character["faction_id"], {}).get("name", ""),
        "race_id": character["race_id"],
        "race_name": race.get("name", character["race_id"]),
        "race_icon": race.get("icon", ""),
        "class_id": character["class_id"],
        "class_name": cls.get("name", character["class_id"]),
        "class_icon": cls.get("icon", ""),
        "level": int(character["level"]),
        "xp": int(character["xp"]),
        "xp_next": xp_to_next_level(int(character["level"])),
        "gold": int(character["gold"]),
        "hp": int(stats.get("hp", 0)),
        "max_hp": int(stats.get("max_hp", 0)),
    }


def owned_character(db: Any, telegram_id: int, character_id: int) -> dict:
    character = db.get_character(int(character_id), int(telegram_id))
    if not character:
        raise ServiceError("Ese personaje no te pertenece.", 404)
    return character


def character_detail(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    db.regenerate_health(character["id"])
    character = owned_character(db, telegram_id, character_id)
    profile = player_profile(db, character)
    detail = character_summary(db, character, telegram_id)
    detail.update({
        "attack": profile["attack"],
        "defense": profile["defense"],
        "base_attack": profile["base_attack"],
        "base_defense": profile["base_defense"],
        "equipment_attack_bonus": profile["equipment_attack_bonus"],
        "equipment_defense_bonus": profile["equipment_defense_bonus"],
        "equipment_piece_count": profile["equipment_piece_count"],
        "regen_per_minute": health_regeneration_amount(profile["max_hp"]),
        "skill": _ability_view(profile["skill"]),
        "abilities": [_ability_view(a) for a in profile["abilities"]],
        "locked_abilities": [_ability_view(a) for a in profile["locked_abilities"]],
        "equipment": equipment_view(db, character["id"]),
        "battle": battle_view(db, character),
    })
    return detail


def _ability_view(ability: dict) -> dict[str, Any]:
    return {
        "id": ability.get("id"),
        "name": ability.get("name"),
        "description": ability.get("description"),
        "cooldown": ability.get("cooldown"),
        "heal": int(ability.get("heal", 0) or 0),
        "unlock_level": ability.get("unlock_level"),
    }


def item_view(item_id: str, quantity: int = 1,
              equipped_by_slot: dict[str, str] | None = None) -> dict[str, Any]:
    item = get_item(item_id)
    if not item:
        return {"item_id": item_id, "name": f"Objeto desconocido ({item_id})",
                "quantity": quantity}
    rarity_name, rarity_icon = RARITIES[item["rarity"]]
    view = {
        "item_id": item_id,
        "name": item["name"],
        "quantity": int(quantity),
        "slot": item["slot"],
        "slot_name": SLOTS[item["slot"]],
        "rarity": item["rarity"],
        "rarity_name": rarity_name,
        "rarity_icon": rarity_icon,
        "level": int(item["level"]),
        "attack": int(item["attack"]),
        "defense": int(item["defense"]),
        "price": int(item["price"]),
        "kind": item.get("kind"),
        "art": item_art(item_id),
    }
    current_id = (equipped_by_slot or {}).get(item["slot"])
    current = get_item(current_id) if current_id else None
    if current:
        view["equipped_name"] = current["name"]
        view["attack_change"] = int(item["attack"]) - int(current["attack"])
        view["defense_change"] = int(item["defense"]) - int(current["defense"])
    return view


def equipment_view(db: Any, character_id: int) -> list[dict[str, Any]]:
    equipped = {row["slot"]: row["item_id"] for row in db.get_equipment(character_id)}
    result = []
    for slot, slot_name in SLOTS.items():
        item_id = equipped.get(slot)
        result.append({
            "slot": slot,
            "slot_name": slot_name,
            "item": item_view(item_id) if item_id else None,
        })
    return result


def inventory_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    equipped = {row["slot"]: row["item_id"] for row in db.get_equipment(character["id"])}
    return {
        "character": character_summary(db, character, telegram_id),
        "items": [item_view(row["item_id"], row["quantity"], equipped)
                  for row in db.get_items(character["id"], "inventory")],
        "bank": [item_view(row["item_id"], row["quantity"], equipped)
                 for row in db.get_items(character["id"], "bank_storage")],
        "equipment": equipment_view(db, character["id"]),
    }


def equip(db: Any, telegram_id: int, character_id: int, item_id: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    item = get_item(item_id)
    if not item:
        raise ServiceError("Ese objeto no existe.")
    if int(character["level"]) < int(item["level"]):
        raise ServiceError(f"Necesitas nivel {item['level']} para equipar {item['name']}.")
    if not db.equip_item(character["id"], item_id, item["slot"], int(item["level"])):
        raise ServiceError("No tienes ese objeto en la mochila.")
    return inventory_view(db, telegram_id, character_id)


def unequip(db: Any, telegram_id: int, character_id: int, slot: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if slot not in SLOTS:
        raise ServiceError("Ranura inválida.")
    if not db.unequip_item(character["id"], slot):
        raise ServiceError("Esa ranura ya está vacía.")
    return inventory_view(db, telegram_id, character_id)


def move_to_bank(db: Any, telegram_id: int, character_id: int,
                 item_id: str, quantity: int, to_bank: bool) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not get_item(item_id):
        raise ServiceError("Ese objeto no existe.")
    quantity = max(1, min(int(quantity), 10000))
    if not db.move_item(character["id"], item_id, quantity, to_bank):
        raise ServiceError("No tienes esa cantidad para mover.")
    return inventory_view(db, telegram_id, character_id)


# --- Creación de personaje ------------------------------------------------

def creation_catalog() -> dict[str, Any]:
    return {
        "factions": [{"id": fid, **data} for fid, data in FACTIONS.items()],
        "races": RACES,
        "classes": CLASSES,
    }


def create_character(db: Any, telegram_id: int, name: str, faction_id: str,
                     race_id: str, class_id: str) -> dict[str, Any]:
    name = (name or "").strip()
    if not NAME_PATTERN.fullmatch(name):
        raise ServiceError(
            "El nombre debe tener entre 3 y 20 caracteres: letras, números, "
            "espacios, guiones o guiones bajos.")
    try:
        character_id = db.create_character(telegram_id, name, faction_id, race_id, class_id)
    except ValueError as exc:
        if str(exc) == "reserved_name":
            raise ServiceError(
                "La palabra ANK es un nombre reservado del propietario; elige otro nombre.")
        raise ServiceError(str(exc))
    except Exception as exc:  # nombre duplicado (UNIQUE NOCASE)
        if "UNIQUE" in str(exc).upper():
            raise ServiceError("Ya existe un personaje con ese nombre.")
        raise
    character = owned_character(db, telegram_id, character_id)
    return character_summary(db, character, telegram_id)


# --- Combate --------------------------------------------------------------

def enemy_view(enemy_id: str, enemy: dict) -> dict[str, Any]:
    return {
        "enemy_id": enemy_id,
        "name": enemy["name"],
        "icon": enemy.get("icon", ""),
        "level": int(enemy["level"]),
        "rank": enemy.get("rank", "normal"),
        "description": enemy.get("description", ""),
        "hp": int(enemy["hp"]),
        "art": enemy_art(enemy_id),
    }


def explore_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    db.regenerate_health(character["id"])
    character = owned_character(db, telegram_id, character_id)
    stats = db.get_character_stats(character["id"]) or {}
    return {
        "character": character_summary(db, character, telegram_id),
        "hp": int(stats.get("hp", 0)),
        "max_hp": int(stats.get("max_hp", 0)),
        "regen_per_minute": health_regeneration_amount(int(stats.get("max_hp", 1))),
        "enemies": [enemy_view(eid, e)
                    for eid, e in available_enemies(int(character["level"]))],
        "battle": battle_view(db, character),
    }


def battle_view(db: Any, character: dict) -> dict[str, Any] | None:
    battle = db.get_battle(character["id"])
    if not battle or battle["status"] != "active":
        return None
    enemy = ENEMIES.get(battle["enemy_id"])
    profile = player_profile(db, character)
    return {
        "enemy": enemy_view(battle["enemy_id"], enemy) if enemy else
                 {"enemy_id": battle["enemy_id"], "name": "Enemigo retirado"},
        "enemy_hp": int(battle["enemy_hp"]),
        "enemy_max_hp": int(enemy["hp"]) if enemy else int(battle["enemy_hp"]),
        "player_hp": int(battle["player_hp"]),
        "player_max_hp": profile["max_hp"],
        "round": int(battle["round"]),
        "skill": _ability_view(profile["skill"]),
        "abilities": [_ability_view(a) for a in profile["abilities"]],
        "enemy_gone": enemy is None,
    }


def _has_active_enemy_objective(db: Any, character_id: int, enemy_id: str) -> bool:
    for quest_id, quest in QUESTS.items():
        if quest.get("type") != "hunt" or quest.get("enemy_id") != enemy_id:
            continue
        progress = db.get_quest(character_id, quest_id)
        if (progress and progress["status"] == "active"
                and int(progress["progress"]) < int(quest["count"])):
            return True
    day_key = datetime.now(timezone.utc).date().isoformat()
    daily = db.get_daily_quest(character_id, day_key)
    return bool(
        daily and daily.get("status") == "active"
        and daily.get("enemy_id") == enemy_id
        and int(daily.get("progress", 0)) < int(daily.get("target_count", 0))
    )


def start_fight(db: Any, telegram_id: int, character_id: int,
                enemy_id: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    enemy = ENEMIES.get(enemy_id)
    if not enemy:
        raise ServiceError("Ese enemigo no existe.")
    current_ids = {eid for eid, _ in available_enemies(int(character["level"]))}
    if enemy_id not in current_ids and not _has_active_enemy_objective(
            db, character["id"], enemy_id):
        raise ServiceError(
            "Ese enemigo no pertenece a tu región o rango actual y no tienes "
            "un objetivo activo que lo requiera.")
    if not db.start_battle(character["id"], enemy_id, int(enemy["hp"])):
        stats = db.get_character_stats(character["id"]) or {}
        if int(stats.get("hp", 0)) <= 0:
            amount = health_regeneration_amount(int(stats.get("max_hp", 1)))
            raise ServiceError(
                f"No tienes salud para combatir todavía. Recuperas +{amount} "
                "de salud por minuto completo fuera de combate.")
        raise ServiceError("Ya tienes un combate activo.")
    return {"battle": battle_view(db, character),
            "message": f"⚔️ ¡{enemy['name']} te corta el paso!"}


def battle_action(db: Any, telegram_id: int, character_id: int,
                  action: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    battle = db.get_battle(character["id"])
    if not battle or battle["status"] != "active":
        raise ServiceError("No tienes un combate activo.")
    enemy = ENEMIES.get(battle["enemy_id"])
    if not enemy:
        raise ServiceError(
            "El enemigo ya no está disponible. Huye para cerrar el encuentro antiguo.")
    profile = player_profile(db, character)
    try:
        turn = resolve_turn(battle, enemy, profile, action)
    except ValueError as exc:
        raise ServiceError(str(exc))
    xp_reward = gold_reward = 0
    drop = None
    quest_updates: list[tuple[str, int]] = []
    if turn["outcome"] == "won":
        xp_reward, gold_reward = scaled_rewards(character["level"], enemy)
        drop = roll_drop(enemy)
        for quest_id, quest in QUESTS.items():
            progress = db.get_quest(character["id"], quest_id)
            if (quest.get("type") == "hunt"
                    and quest.get("enemy_id") == battle["enemy_id"]
                    and progress and progress["status"] == "active"
                    and int(progress["progress"]) < int(quest["count"])):
                quest_updates.append((quest_id, int(quest["count"])))
    saved = db.resolve_battle_round(
        character["id"], int(battle["round"]), turn["player_hp"],
        turn["enemy_hp"], turn["outcome"], xp_reward, gold_reward, drop,
        quest_updates,
        datetime.now(timezone.utc).date().isoformat()
        if turn["outcome"] == "won" else None,
    )
    if not saved:
        raise ServiceError(
            "Ese turno ya se procesó. Actualiza el combate para ver el estado actual.",
            409)
    updated = owned_character(db, telegram_id, character_id)
    result: dict[str, Any] = {
        "outcome": turn["outcome"],
        "log": turn["log"],
        "battle": battle_view(db, updated),
        "character": character_summary(db, updated, telegram_id),
    }
    if turn["outcome"] == "won":
        result.update({
            "xp_reward": xp_reward,
            "gold_reward": gold_reward,
            "drop": item_view(drop) if drop else None,
            "level_up": int(updated["level"]) > int(character["level"]),
            "quest_updates": [
                {"quest_id": qid, "title": QUESTS[qid]["title"],
                 "progress": int((db.get_quest(character["id"], qid) or {})
                                 .get("progress", 0)),
                 "count": int(QUESTS[qid]["count"])}
                for qid, _ in quest_updates
            ],
        })
    return result


def flee_fight(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    battle = db.get_battle(character["id"])
    if not battle or battle["status"] != "active":
        raise ServiceError("No tienes un combate activo.")
    if not db.flee_battle(character["id"], int(battle["round"])):
        raise ServiceError("Ese turno ya se procesó. Actualiza el combate.", 409)
    return {"message": "Has huido del combate. Tu salud se conserva y se regenera fuera de combate.",
            "character": character_summary(db, character, telegram_id)}


# --- Misiones -------------------------------------------------------------

def quest_is_unlocked(db: Any, character: dict, quest: dict) -> bool:
    if int(character["level"]) < int(quest["level"]):
        return False
    for required_id in quest.get("prerequisites", []):
        required = db.get_quest(character["id"], required_id)
        if not required or required["status"] != "completed":
            return False
    return True


def quest_view(db: Any, character: dict, quest_id: str, quest: dict) -> dict[str, Any]:
    progress = db.get_quest(character["id"], quest_id)
    status = progress["status"] if progress else None
    view: dict[str, Any] = {
        "quest_id": quest_id,
        "title": quest["title"],
        "level": int(quest["level"]),
        "type": quest["type"],
        "summary": quest.get("summary", ""),
        "objective": quest.get("objective", ""),
        "xp": int(quest["xp"]),
        "gold": int(quest["gold"]),
        "items": [item_view(i) for i in quest.get("items", [])],
        "status": status,
        "progress": int(progress["progress"]) if progress else 0,
        "stage": int(progress["stage"]) if progress else 0,
        "count": int(quest.get("count", 0)),
        "enemy_id": quest.get("enemy_id"),
        "unlocked": quest_is_unlocked(db, character, quest),
        "ready": False,
    }
    if status == "active":
        if quest["type"] == "investigate":
            view["ready"] = view["stage"] >= 2
            if view["stage"] == 1:
                view["investigate"] = quest.get("investigate", "")
                view["choices"] = [
                    {"id": cid, "label": label}
                    for cid, label in quest.get("choice_labels", {}).items()
                ]
        else:
            view["ready"] = view["progress"] >= view["count"]
    return view


def quest_board(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    quests = [quest_view(db, character, qid, q) for qid, q in QUESTS.items()]
    return {
        "character": character_summary(db, character, telegram_id),
        "quests": quests,
        "daily": daily_view(db, character),
    }


def _quest_or_error(quest_id: str) -> dict:
    quest = QUESTS.get(quest_id)
    if not quest:
        raise ServiceError("Esa misión no existe.")
    return quest


def accept_quest(db: Any, telegram_id: int, character_id: int,
                 quest_id: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    quest = _quest_or_error(quest_id)
    if not quest_is_unlocked(db, character, quest):
        raise ServiceError("Esta misión todavía está bloqueada.")
    if not db.start_quest(character["id"], quest_id):
        raise ServiceError("Esta misión ya está iniciada o completada.")
    return {"quest": quest_view(db, character, quest_id, quest),
            "message": quest.get("accept", "Misión aceptada.")}


def investigate_quest(db: Any, telegram_id: int, character_id: int,
                      quest_id: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    quest = _quest_or_error(quest_id)
    progress = db.get_quest(character["id"], quest_id)
    if (quest["type"] != "investigate" or not progress
            or progress["status"] != "active" or int(progress["stage"]) != 0):
        raise ServiceError("No puedes avanzar esa investigación ahora.")
    if not db.set_quest_stage(character["id"], quest_id, 1, expected_stage=0):
        raise ServiceError("La investigación ya avanzó. Vuelve al tablón.", 409)
    return {"quest": quest_view(db, character, quest_id, quest),
            "message": quest.get("investigate", "")}


def choose_quest(db: Any, telegram_id: int, character_id: int,
                 quest_id: str, choice_id: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    quest = _quest_or_error(quest_id)
    progress = db.get_quest(character["id"], quest_id)
    if (quest["type"] != "investigate"
            or choice_id not in quest.get("choices", {})
            or not progress or progress["status"] != "active"
            or int(progress["stage"]) != 1):
        raise ServiceError("Esa elección ya no está disponible.")
    if not db.set_quest_stage(character["id"], quest_id, 2, expected_stage=1):
        raise ServiceError("Esa decisión ya fue registrada.", 409)
    return {"quest": quest_view(db, character, quest_id, quest),
            "message": quest["choices"][choice_id]
                       + "\n\nHas reunido las pruebas. Vuelve al refugio para informar."}


def report_quest(db: Any, telegram_id: int, character_id: int,
                 quest_id: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    quest = _quest_or_error(quest_id)
    progress = db.get_quest(character["id"], quest_id)
    if not progress or progress["status"] != "active":
        raise ServiceError("No tienes esa misión activa.")
    if quest["type"] == "investigate" and int(progress["stage"]) != 2:
        raise ServiceError("Todavía no has reunido las pruebas.")
    if quest["type"] == "hunt" and int(progress["progress"]) < int(quest["count"]):
        raise ServiceError("Aún te faltan enemigos por derrotar.")
    paid = db.complete_quest(character["id"], quest_id, int(quest["xp"]),
                             int(quest["gold"]), quest.get("items", []))
    if not paid:
        raise ServiceError("La recompensa ya fue entregada.", 409)
    updated = owned_character(db, telegram_id, character_id)
    return {
        "message": quest.get("report", "Misión completada."),
        "xp_reward": int(quest["xp"]),
        "gold_reward": int(quest["gold"]),
        "items": [item_view(i) for i in quest.get("items", [])],
        "level_up": int(updated["level"]) > int(character["level"]),
        "character": character_summary(db, updated, telegram_id),
    }


def daily_view(db: Any, character: dict) -> dict[str, Any] | None:
    day_key = datetime.now(timezone.utc).date().isoformat()
    daily = db.get_daily_quest(character["id"], day_key)
    if not daily:
        contract = build_daily_contract(character["level"], day_key, character["id"])
        if not contract:
            return None
        daily = db.assign_daily_quest(
            character["id"], day_key, contract["quest_id"], contract["enemy_id"],
            contract["target_count"], contract["xp_reward"], contract["gold_reward"],
            contract["item_reward"],
        )
    if not daily:
        return None
    enemy = ENEMIES.get(daily["enemy_id"])
    return {
        "day": day_key,
        "enemy": enemy_view(daily["enemy_id"], enemy) if enemy else None,
        "progress": int(daily["progress"]),
        "target_count": int(daily["target_count"]),
        "xp_reward": int(daily["xp_reward"]),
        "gold_reward": int(daily["gold_reward"]),
        "item_reward": item_view(daily["item_reward"]) if daily.get("item_reward") else None,
        "status": daily["status"],
        "ready": daily["status"] == "active"
                 and int(daily["progress"]) >= int(daily["target_count"]),
    }


def claim_daily(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    day_key = datetime.now(timezone.utc).date().isoformat()
    claimed = db.claim_daily_quest(character["id"], day_key)
    if not claimed:
        raise ServiceError("El objetivo todavía no está completo o ya cobraste hoy.")
    updated = owned_character(db, telegram_id, character_id)
    return {
        "xp_reward": int(claimed["xp_reward"]),
        "gold_reward": int(claimed["gold_reward"]),
        "item_reward": item_view(claimed["item_reward"])
                       if claimed.get("item_reward") else None,
        "level_up": int(updated["level"]) > int(character["level"]),
        "character": character_summary(db, updated, telegram_id),
    }


# --- Mercado --------------------------------------------------------------

def market_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    listings = []
    for row in get_market_listings(db, 50):
        listings.append({
            "listing_id": int(row["id"]),
            "seller_name": row["seller_name"],
            "mine": int(row["seller_character_id"]) == int(character["id"]),
            "item": item_view(row["item_id"], int(row["quantity"])),
            "quantity": int(row["quantity"]),
            "price": int(row["price"]),
            "expires_at": row.get("expires_at"),
        })
    return {
        "character": character_summary(db, character, telegram_id),
        "listings": listings,
        "inventory": [item_view(r["item_id"], r["quantity"])
                      for r in db.get_items(character["id"], "inventory")],
    }


def market_sell(db: Any, telegram_id: int, character_id: int, item_id: str,
                quantity: int, price: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not get_item(item_id):
        raise ServiceError("Ese objeto no existe.")
    listing_id = create_market_listing(
        db, character["id"], item_id, int(quantity), int(price))
    if not listing_id:
        raise ServiceError(
            "No se pudo publicar: revisa cantidad, precio y que tengas el objeto.")
    return {"listing_id": listing_id,
            "message": "Oferta publicada por 72 horas. Comisión de venta: 5%."}


def market_buy(db: Any, telegram_id: int, character_id: int,
               listing_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = buy_market_listing(db, character["id"], int(listing_id))
    if not result:
        raise ServiceError(
            "No se pudo comprar: la oferta ya no está, es tuya o no tienes oro suficiente.")
    return {"purchase": result,
            "item": item_view(result["item_id"], result["quantity"]),
            "character": character_summary(
                db, owned_character(db, telegram_id, character_id), telegram_id)}


def market_cancel(db: Any, telegram_id: int, character_id: int,
                  listing_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not cancel_market_listing(db, character["id"], int(listing_id)):
        raise ServiceError("Esa oferta no es tuya o ya no está activa.")
    return {"message": "Oferta retirada; los objetos volvieron a tu mochila."}
