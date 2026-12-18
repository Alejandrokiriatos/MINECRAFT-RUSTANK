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

import time
import re
from datetime import datetime, timezone
from typing import Any

from admin_system import (
    PERMISSIONS, RANKS, account_admin_state, adjust_gold, adjust_item,
    effective_rank, grant_xp, has_permission, is_owner, list_admin_audit,
    set_rank, set_suspension,
)
from art_data import class_art, dungeon_art, enemy_art, item_art
from creation_content import CLASS_EXPLANATIONS, FACTION_STORIES, RACE_HISTORIES
from combat_data import ENEMIES, available_enemies
from combat_engine import player_profile, resolve_turn, roll_drop, scaled_rewards
from community_systems import (
    accept_friend, accept_group_invite, accept_guild_invite,
    buy_market_listing, cancel_market_listing, claim_dungeon_rewards,
    close_community_event, create_community_event, create_group,
    create_guild, create_market_listing, get_group_for_character,
    get_guild_for_character, get_market_listings, get_referral_code,
    incoming_friend_requests, incoming_group_invites,
    incoming_guild_invites, invite_group_friend, invite_guild_friend,
    join_community_event, join_public_guild, kick_guild_member,
    leave_group, leave_guild, list_community_events, list_friends,
    list_public_guilds, post_group_message, post_guild_message,
    recent_group_messages, recent_guild_messages, register_referral,
    request_friend, search_players, save_dungeon_run, set_group_role,
    set_guild_member_role, dungeon_rewards_today, unclaimed_dungeon_rewards,
    create_raid_group, invite_raid_member, accept_raid_invite,
    get_raid_group_for_character, raid_invites_for_user,
    set_raid_member_role, leave_raid_group, save_raid_run, claim_raid_rewards,
    GUILD_EVENT_GOAL_TYPES, GUILD_EVENT_MAX_ACTIVE, MARKET_NPC_MERCHANTS,
    NPC_DAILY_UNIT_LIMIT, cancel_guild_event, create_guild_event,
    get_guild_bank, get_npc_orders, guild_contribute_gold, guild_contribute_item,
    guild_event_reward_bonus, guild_leaderboard, guild_level_for_xp,
    guild_level_progress, guild_member_limit, guild_perks, guild_withdraw_gold,
    guild_withdraw_item, guild_xp_for_next_level, join_guild_event,
    list_guild_events, npc_base_quote,
    npc_sales_today, npc_unit_price, sell_to_npc, set_guild_notice,
)
from dungeon_data import (DUNGEONS, DUNGEON_DIFFICULTIES, DUNGEON_PARTY_SIZE,
                          DUNGEON_REQUIRED_ROLES, DUNGEON_RECOMMENDED_DAMAGE)
from daily_quest_data import build_daily_contract
from database import health_regeneration_amount
from game_data import (CLASSES, FACTIONS, RACES, get_class, get_race,
                       get_class_group_roles)
from item_data import RARITIES, SLOTS, get_item
from progression import xp_to_next_level
from quest_data import QUESTS
from raid_data import RAIDS, RAID_PARTY_SIZE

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
        "class_art": class_art(character["class_id"]),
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


KIND_NAMES = {"weapon": "Arma", "armor": "Armadura", "accessory": "Accesorio",
              "material": "Material", "consumable": "Consumible"}

_FLAVOR = {
    "weapon": "Forjada para las rutas de Alderyn; su filo guarda el eco de "
              "quienes la empuñaron antes.",
    "armor": "Pieza de viaje y de guerra, remendada por manos que conocían "
             "el camino de vuelta.",
    "accessory": "Un objeto pequeño con una historia más grande que su tamaño; "
                 "los cronistas lo reconocen al tacto.",
}


def _item_flavor(item: dict) -> str:
    return _FLAVOR.get(item.get("kind"), "Un objeto de Alderyn.")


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
        "slot_name": SLOTS.get(item["slot"], KIND_NAMES.get(item.get("kind"), "Objeto")),
        "rarity": item["rarity"],
        "rarity_name": rarity_name,
        "rarity_icon": rarity_icon,
        "level": int(item["level"]),
        "attack": int(item["attack"]),
        "defense": int(item["defense"]),
        "price": int(item["price"]),
        "kind": item.get("kind"),
        "kind_name": KIND_NAMES.get(item.get("kind"), "Objeto"),
        "description": item.get("description") or _item_flavor(item),
        "art": item_art(item_id),
        "bound_to_crafter": bool(item.get("bound_to_crafter")),
        "effect": item.get("effect"),
    }
    current_id = (equipped_by_slot or {}).get(item["slot"]) if item["slot"] else None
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
    if not item["slot"]:
        raise ServiceError("Ese objeto no se equipa: es material o consumible.")
    if int(character["level"]) < int(item["level"]):
        raise ServiceError(f"Necesitas nivel {item['level']} para equipar {item['name']}.")
    if item.get("bound_to_crafter"):
        from profession_system import has_crafter_skill_for_item
        if not has_crafter_skill_for_item(db, character["id"], item_id):
            raise ServiceError("Esa pieza solo la puede usar quien la fabricó.")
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
    """Catálogo de creación con la información larga de cada página.

    La app crea el personaje por páginas (facción → raza → clase →
    nombre) y necesita la historia de cada raza y la explicación de
    cada clase; el bot puede ignorar esos campos. No se mutan los
    catálogos originales de ``game_data``.
    """
    factions = [
        {"id": fid, **data, **FACTION_STORIES.get(fid, {})}
        for fid, data in FACTIONS.items()
    ]
    races = {
        fid: [
            {**race, "history": RACE_HISTORIES.get(race["id"], race["description"])}
            for race in race_list
        ]
        for fid, race_list in RACES.items()
    }
    classes = [
        {**cls, **CLASS_EXPLANATIONS.get(cls["id"], {}),
         "art": class_art(cls["id"])} for cls in CLASSES
    ]
    return {"factions": factions, "races": races, "classes": classes}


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
    from profession_data import SKINNING_YIELDS, skinning_required
    spec = SKINNING_YIELDS.get(enemy_id)
    skinning = None
    if spec:
        from item_data import get_item
        primary = get_item(spec["primary"])
        skinning = {"resource": primary["name"], "rarity": primary["rarity"],
                    "skill_required": skinning_required(
                        int(enemy["level"]), spec["tier"])}
    return {
        "enemy_id": enemy_id,
        "name": enemy["name"],
        "icon": enemy.get("icon", ""),
        "level": int(enemy["level"]),
        "rank": enemy.get("rank", "normal"),
        "description": enemy.get("description", ""),
        "hp": int(enemy["hp"]),
        "xp_reward": int(enemy.get("xp", 0)),
        "gold_reward": int(enemy.get("gold", 0)),
        "art": enemy_art(enemy_id),
        "skinning": skinning,
    }


def explore_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    db.regenerate_health(character["id"])
    character = owned_character(db, telegram_id, character_id)
    stats = db.get_character_stats(character["id"]) or {}
    from profession_system import active_buff_summary
    return {
        "character": character_summary(db, character, telegram_id),
        "hp": int(stats.get("hp", 0)),
        "max_hp": int(stats.get("max_hp", 0)),
        "regen_per_minute": health_regeneration_amount(int(stats.get("max_hp", 1))),
        "active_buffs": active_buff_summary(db, character["id"]),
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
        from profession_system import register_skinning
        register_skinning(db, character["id"], {**enemy, "id": battle["enemy_id"]})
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
        "cost_gold": int(quest.get("cost_gold", 0)),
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
    cost = int(quest.get("cost_gold", 0))
    if int(character["gold"]) < cost:
        raise ServiceError(f"Necesitas {cost} monedas para aceptar este contrato.")
    if not db.start_quest(character["id"], quest_id, cost):
        raise ServiceError("No se pudo aceptar: ya está iniciada/completada o no tienes oro suficiente.")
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
        "gold_spent": int(quest.get("cost_gold", 0)),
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
    inventory = []
    for row in db.get_items(character["id"], "inventory"):
        view = item_view(row["item_id"], row["quantity"])
        if not view.get("bound_to_crafter"):
            prices = {npc_id: npc_unit_price(row["item_id"], npc_id)
                      for npc_id in MARKET_NPC_MERCHANTS}
            best = npc_base_quote(row["item_id"]) or {}
            view["npc_prices"] = prices
            view["npc_best"] = best
        inventory.append(view)
    sales = npc_sales_today(db, character["id"])
    orders = []
    for order in get_npc_orders(db, 12):
        entry = dict(order)
        entry["item"] = item_view(order["item_id"], 1)
        orders.append(entry)
    merchants = [
        {
            "id": merchant["id"], "name": merchant["name"],
            "title": merchant["title"], "icon": merchant["icon"],
            "greeting": merchant["greeting"],
            "rate_percent": int(round(float(merchant["rate"]) * 100)),
            "specialty": merchant["specialty"],
            "bonus_percent": int(round(float(merchant["bonus"]) * 100)),
        }
        for merchant in MARKET_NPC_MERCHANTS.values()
    ]
    return {
        "character": character_summary(db, character, telegram_id),
        "listings": listings,
        "inventory": inventory,
        "npc_merchants": merchants,
        "npc_orders": orders,
        "npc_sales_today": int(sales["units"]),
        "npc_gold_today": int(sales["gold"]),
        "npc_daily_limit": NPC_DAILY_UNIT_LIMIT,
    }


def market_npc_sell(db: Any, telegram_id: int, character_id: int, item_id: str,
                    quantity: int, npc_id: str,
                    order_id: int | None = None) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = sell_to_npc(
        db, character["id"], str(item_id), int(quantity), str(npc_id), order_id)
    errors = {
        "invalid_item": "Ese objeto no existe.",
        "bound_item": "Ese objeto está ligado a su creador y no se puede vender.",
        "invalid_quantity": "Cantidad no válida.",
        "not_enough_items": "No tienes esa cantidad en la mochila.",
        "daily_limit": f"Ya vendiste el máximo de {NPC_DAILY_UNIT_LIMIT} objetos a los NPC hoy.",
        "order_unavailable": "Ese pedido ya no está disponible.",
        "order_remaining": "El pedido no admite más unidades; reduce la cantidad o véndelo sin pedido.",
    }
    if isinstance(result, str):
        raise ServiceError(errors.get(result, "No se pudo vender al NPC."))
    fresh = owned_character(db, telegram_id, character_id)
    return {
        "sale": result,
        "item": item_view(result["item_id"], result["quantity"]),
        "message": (
            f"Vendiste {result['quantity']} × {get_item(result['item_id'])['name']} "
            f"a {result['npc_name']} por {result['total']} de oro."
        ),
        "character": character_summary(db, fresh, telegram_id),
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


# --- Mazmorra ---------------------------------------------------------------

ROLE_NAMES = {"tank": "Tanque", "healer": "Sanador", "damage": "Daño",
              "support": "Apoyo"}
GUILD_ROLE_NAMES = {"leader": "Líder", "officer": "Oficial", "member": "Miembro"}


def _member_view(member: dict) -> dict[str, Any]:
    cls = get_class(member.get("class_id", "")) or {}
    return {
        "id": int(member["id"]), "name": member["name"],
        "level": int(member["level"]),
        "class_name": cls.get("name", member.get("class_id", "")),
        "class_id": member.get("class_id", ""),
        "role": member.get("role"),
        "role_name": ROLE_NAMES.get(member.get("role"), member.get("role")),
        "available_roles": list(get_class_group_roles(member.get("class_id", ""))),
    }


def dungeon_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    group = get_group_for_character(db, character["id"])
    dungeons = []
    for dungeon_id, dungeon in DUNGEONS.items():
        boss = ENEMIES.get(dungeon.get("boss_id", ""), {})
        dungeons.append({
            "id": dungeon_id, "name": dungeon["name"],
            "icon": dungeon.get("icon", "🏰"),
            "description": dungeon.get("description", ""),
            "min_level": int(dungeon["min_level"]),
            "max_level": int(dungeon["max_level"]),
            "recommended_party": int(dungeon.get("recommended_party", DUNGEON_PARTY_SIZE)),
            "required_roles": dict(DUNGEON_REQUIRED_ROLES),
            "recommended_damage": DUNGEON_RECOMMENDED_DAMAGE,
            "boss_name": boss.get("name", ""),
            "art": dungeon_art(dungeon_id) or enemy_art(dungeon.get("boss_id", "")),
            "difficulties": [
                {"id": mode_id, "name": mode["name"],
                 "min_level": int(mode["min_level"]),
                 "unlocked": (int(dungeon["min_level"]) <= int(character["level"]) <= int(dungeon["max_level"])
                             and int(character["level"]) >= int(mode["min_level"]))}
                for mode_id, mode in DUNGEON_DIFFICULTIES.items()
            ],
        })
    dungeons.sort(key=lambda dungeon: (dungeon["min_level"], dungeon["max_level"], dungeon["name"]))
    pending = []
    for row in unclaimed_dungeon_rewards(db, character["id"]):
        pending.append({
            "run_id": int(row["run_id"]), "dungeon_id": row["dungeon_id"],
            "dungeon_name": DUNGEONS.get(row["dungeon_id"], {}).get("name", row["dungeon_id"]),
            "difficulty": row["difficulty"], "status": row["status"],
            "xp": int(row["xp_reward"]), "gold": int(row["gold_reward"]),
            "item": item_view(row["item_reward"]) if row.get("item_reward") else None,
        })
    return {
        "character": character_summary(db, character, telegram_id),
        "dungeons": dungeons,
        "group": _group_view(group, character["id"]) if group else None,
        "pending_rewards": pending,
        "rewards_today": dungeon_rewards_today(db, character["id"]),
        "rewards_limit": 4,
    }


def run_dungeon(db: Any, telegram_id: int, character_id: int,
                dungeon_id: str, difficulty: str) -> dict[str, Any]:
    """Expedición de cinco jugadores con tanque y sanador obligatorios."""
    character = owned_character(db, telegram_id, character_id)
    if dungeon_id not in DUNGEONS or difficulty not in DUNGEON_DIFFICULTIES:
        raise ServiceError("Esa mazmorra o dificultad no existe.")
    group = get_group_for_character(db, character["id"])
    if not group:
        raise ServiceError("Debes formar un grupo de cinco jugadores antes de entrar en una mazmorra.")
    if len(group["members"]) != DUNGEON_PARTY_SIZE:
        raise ServiceError(
            f"El grupo está incompleto: {len(group['members'])}/{DUNGEON_PARTY_SIZE}. "
            "Necesitas cinco jugadores para iniciar."
        )
    if int(group["leader_character_id"]) != int(character["id"]):
        raise ServiceError("Solo el líder del grupo puede iniciar la expedición.")
    member_ids = [int(m["id"]) for m in group["members"]]
    for member_id in member_ids:
        battle = db.get_battle(member_id)
        if battle and battle.get("status") == "active":
            raise ServiceError(
                "Todos los integrantes deben terminar sus combates antes de entrar.")
    from dungeon_engine import simulate_dungeon

    seed = int(datetime.now(timezone.utc).timestamp())
    try:
        result = simulate_dungeon(db, member_ids, dungeon_id, difficulty, seed=seed)
    except ValueError as exc:
        raise ServiceError(str(exc))
    run_id = save_dungeon_run(db, int(group["id"]), dungeon_id, difficulty,
                              seed, result)
    if run_id is None:
        raise ServiceError(
            "No se pudo registrar la expedición. Espera unos minutos antes de repetirla.")
    names = {int(m["id"]): m["name"] for m in group["members"]}
    claimed = []
    for member_id in member_ids:
        reward = claim_dungeon_rewards(db, run_id, member_id)
        if reward:
            claimed.append({
                "character_id": member_id, "name": names.get(member_id, ""),
                "mine": member_id == int(character["id"]),
                "hp_remaining": int(reward["hp_remaining"]),
                "healing_done": next((int(row.get("healing_done", 0)) for row in result.get("rewards", [])
                                      if int(row.get("character_id", 0)) == member_id), 0),
                "xp": int(reward["xp"]), "gold": int(reward["gold"]),
                "item": item_view(reward["item_id"]) if reward.get("item_id") else None,
            })
    return {
        "run_id": run_id, "success": bool(result.get("success")),
        "dungeon_name": result.get("dungeon_name"),
        "difficulty_name": result.get("difficulty_name"),
        "party_roles": result.get("party_roles", {}),
        "missing_dps": bool(result.get("missing_dps")),
        "composition_warning": result.get("composition_warning"),
        "art": dungeon_art(dungeon_id),
        "encounters": [
            {"enemy_name": e.get("enemy_name"), "rank": e.get("rank"),
             "is_boss": e.get("enemy_id") == DUNGEONS[dungeon_id]["boss_id"],
             "outcome": e.get("outcome"), "rounds": int(e.get("rounds", 0))}
            for e in result.get("encounters", [])
        ],
        "rewards": claimed,
        "character": character_summary(
            db, owned_character(db, telegram_id, character_id), telegram_id),
    }


def claim_dungeon(db: Any, telegram_id: int, character_id: int,
                  run_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    reward = claim_dungeon_rewards(db, int(run_id), character["id"])
    if not reward:
        raise ServiceError("No tienes esa recompensa pendiente.")
    return {
        "run_id": int(run_id), "xp": int(reward["xp"]),
        "gold": int(reward["gold"]),
        "item": item_view(reward["item_id"]) if reward.get("item_id") else None,
        "character": character_summary(
            db, owned_character(db, telegram_id, character_id), telegram_id),
    }


# --- Grupo ------------------------------------------------------------------

def _group_view(group: dict, character_id: int) -> dict[str, Any]:
    return {
        "id": int(group["id"]),
        "leader_character_id": int(group["leader_character_id"]),
        "is_leader": int(group["leader_character_id"]) == int(character_id),
        "members": [_member_view(m) for m in group["members"]],
    }


def _friend_view(row: dict) -> dict[str, Any]:
    # Nunca se expone el ID de cuenta ni el correo en la app.
    character_name = str(row.get("character_name") or "").strip()
    return {"username": row.get("username"),
            "character_name": character_name,
            # El nombre del personaje es el identificador visible y también se
            # resuelve en _telegram_id_for_username para aceptar la solicitud.
            "identifier": character_name or row.get("username"),
            "display_name": character_name or row.get("first_name") or row.get("username") or "Jugador",
            "first_name": row.get("first_name") or ""}


def _telegram_id_for_username(db: Any, username: str) -> int | None:
    clean = str(username or "").strip().lstrip("@").casefold()
    if not clean:
        return None
    with db.connection() as conn:
        row = conn.execute(
            """SELECT u.telegram_id FROM users u
               WHERE lower(COALESCE(u.username,''))=?
                  OR EXISTS (SELECT 1 FROM characters c
                             WHERE c.telegram_id=u.telegram_id
                               AND lower(c.name)=?)
               ORDER BY CASE WHEN lower(COALESCE(u.username,''))=? THEN 0 ELSE 1 END
               LIMIT 1""",
            (clean, clean, clean)).fetchone()
    return int(row["telegram_id"]) if row else None


def group_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    group = get_group_for_character(db, character["id"])
    return {
        "character": character_summary(db, character, telegram_id),
        "group": _group_view(group, character["id"]) if group else None,
        "invites": [
            {"group_id": int(i["group_id"]), "leader_name": i["leader_name"]}
            for i in incoming_group_invites(db, telegram_id)
        ],
        "friends": [_friend_view(f) for f in list_friends(db, telegram_id)],
        "messages": _chat_view(
            recent_group_messages(db, character["id"], 20)) if group else [],
    }


def _chat_view(rows: list[dict]) -> list[dict[str, Any]]:
    return [{"sender_name": r.get("sender_name") or "?", "message": r["message"],
             "created_at": r.get("created_at")} for r in rows]


def group_create(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not create_group(db, character["id"]):
        raise ServiceError("Ya estás en un grupo activo.")
    return group_view(db, telegram_id, character_id)


def group_invite(db: Any, telegram_id: int, character_id: int,
                 username: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    friend_id = _telegram_id_for_username(db, username)
    if friend_id is None:
        raise ServiceError("Ese amigo no tiene username visible; invítalo desde el bot.")
    result = invite_group_friend(db, character["id"], friend_id)
    messages = {
        "sent": "Invitación enviada.", "not_leader": "Solo el líder puede invitar.",
        "not_friend": "Solo puedes invitar a tus amigos.",
        "already_grouped": "Ese amigo ya está en un grupo.",
        "full": "El grupo está lleno (5).",
        "already_invited": "Ya tiene una invitación pendiente.",
        "user_missing": "Esa cuenta no existe.",
    }
    if result != "sent":
        raise ServiceError(messages.get(result, "No se pudo invitar."))
    return {"message": messages["sent"]}


def group_accept(db: Any, telegram_id: int, character_id: int,
                 group_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not accept_group_invite(db, telegram_id, character["id"], int(group_id)):
        raise ServiceError("No se pudo aceptar: invitación caducada, grupo lleno o ya estás en un grupo.")
    return group_view(db, telegram_id, character_id)


def group_leave(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not leave_group(db, character["id"]):
        raise ServiceError("No estás en ningún grupo.")
    return {"message": "Saliste del grupo."}


def group_role(db: Any, telegram_id: int, character_id: int,
               role: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not set_group_role(db, character["id"], str(role)):
        raise ServiceError("Rol no válido o no estás en un grupo.")
    return group_view(db, telegram_id, character_id)


def group_chat(db: Any, telegram_id: int, character_id: int,
               message: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = post_group_message(db, character["id"], telegram_id, message)
    if not result:
        raise ServiceError("No estás en un grupo o el mensaje no es válido (máx. 400).")
    if result.get("error") == "rate_limited":
        raise ServiceError("Vas muy rápido: espera un minuto para seguir escribiendo.", 429)
    return {"message": "Mensaje enviado.",
            "messages": _chat_view(recent_group_messages(db, character["id"], 20))}


# --- Gremio -----------------------------------------------------------------

GUILD_GOAL_NAMES = {
    "donation": "Donar oro al banco del gremio",
    "dungeon": "Completar mazmorras en grupo",
}


def _guild_event_view(event: dict, my_role: str | None) -> dict[str, Any]:
    target = max(1, int(event["goal_target"]))
    progress = int(event["goal_progress"])
    return {
        "id": int(event["id"]),
        "title": event["title"],
        "description": event.get("description") or "",
        "goal_type": event["goal_type"],
        "goal_type_name": GUILD_GOAL_NAMES.get(event["goal_type"], event["goal_type"]),
        "goal_target": target,
        "goal_progress": progress,
        "progress_percent": min(100, int(round(progress * 100 / target))),
        "reward_gold": int(event.get("reward_gold") or 0),
        "reward_guild_xp": int(event.get("reward_guild_xp") or 0),
        "status": event["status"],
        "ends_at": event["ends_at"],
        "created_at": event.get("created_at"),
        "completed_at": event.get("completed_at"),
        "participant_count": int(event.get("participant_count") or 0),
        "rewarded_count": int(event.get("rewarded_count") or 0),
        "joined": bool(event.get("joined")),
        "can_cancel": event["status"] == "active" and my_role in ("leader", "officer"),
    }


def _guild_view(guild: dict, character_id: int) -> dict[str, Any]:
    members = []
    for m in guild["members"]:
        view = _member_view(m)
        view["guild_role"] = m.get("role")
        view["guild_role_name"] = GUILD_ROLE_NAMES.get(m.get("role"), m.get("role"))
        view["role"] = None
        view["role_name"] = view["guild_role_name"]
        view["contribution_xp"] = int(m.get("contribution_xp") or 0)
        view["donated_gold"] = int(m.get("donated_gold") or 0)
        view["donated_items"] = int(m.get("donated_items") or 0)
        members.append(view)
    level = int(guild.get("level") or 1)
    xp = int(guild.get("xp") or 0)
    progress = guild_level_progress(level, xp)
    bank_items = [
        {"item": item_view(row["item_id"], row["quantity"]), "quantity": int(row["quantity"])}
        for row in guild.get("bank_items", [])
    ]
    return {
        "id": int(guild["id"]), "name": guild["name"],
        "leader_character_id": int(guild["leader_character_id"]),
        "my_role": guild.get("member_role"),
        "my_role_name": GUILD_ROLE_NAMES.get(guild.get("member_role"), ""),
        "members": members,
        "level": level,
        "xp": xp,
        "current_level_xp": int(progress["current_level_xp"] or 0),
        "next_level_xp": progress["next_level_xp"],
        "progress_percent": int(progress["progress_percent"]),
        "member_limit": guild_member_limit(level),
        "event_reward_bonus_percent": int(round((guild_event_reward_bonus(level) - 1) * 100)),
        "perks": guild_perks(level),
        "notice": guild.get("notice") or "",
        "bank_gold": int(guild.get("bank_gold") or 0),
        "bank_items": bank_items,
    }


def guild_view(db: Any, telegram_id: int, character_id: int,
               query: str = "") -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    guild = get_guild_for_character(db, character["id"])
    events: list[dict[str, Any]] = []
    bank_log: list[dict[str, Any]] = []
    if guild:
        my_role = guild.get("member_role")
        events = [
            _guild_event_view(event, my_role)
            for event in list_guild_events(db, int(guild["id"]), character["id"], 12)
        ]
        bank_log = get_guild_bank(db, int(guild["id"]))["log"]
    return {
        "character": character_summary(db, character, telegram_id),
        "guild": _guild_view(guild, character["id"]) if guild else None,
        "public_guilds": [
            {"id": int(g["id"]), "name": g["name"],
             "leader_name": g["leader_name"],
             "member_count": int(g["member_count"]),
             "level": int(g.get("level") or 1),
             "member_limit": int(g.get("member_limit") or guild_member_limit(g.get("level") or 1))}
            for g in list_public_guilds(db, query, 12)
        ] if not guild else [],
        "invites": [
            {"guild_id": int(i["guild_id"]), "guild_name": i.get("guild_name") or i.get("name") or ""}
            for i in incoming_guild_invites(db, telegram_id)
        ],
        "friends": [_friend_view(f) for f in list_friends(db, telegram_id)],
        "messages": _chat_view(
            recent_guild_messages(db, character["id"], 20)) if guild else [],
        "events": events,
        "bank_log": bank_log,
        "inventory": [
            item_view(row["item_id"], row["quantity"])
            for row in db.get_items(character["id"], "inventory")
        ] if guild else [],
        "leaderboard": [
            {"rank": int(g["rank"]), "id": int(g["id"]), "name": g["name"],
             "level": int(g["level"]), "xp": int(g["xp"]),
             "member_count": int(g["member_count"]),
             "member_limit": int(g["member_limit"])}
            for g in guild_leaderboard(db, 10)
        ],
    }


def guild_create(db: Any, telegram_id: int, character_id: int,
                 name: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not create_guild(db, character["id"], name):
        raise ServiceError(
            "No se pudo crear: nombre de 3 a 24 caracteres, único, sin ANK "
            "reservado y sin estar ya en un gremio.")
    return guild_view(db, telegram_id, character_id)


def guild_join(db: Any, telegram_id: int, character_id: int,
               guild_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = join_public_guild(db, telegram_id, character["id"], int(guild_id))
    if result != "joined":
        raise ServiceError({
            "already_in_guild": "Ya estás en un gremio.",
            "not_available": "Ese gremio ya no está disponible.",
            "full": "Ese gremio está lleno (30).",
        }.get(result, "No se pudo unir al gremio."))
    return guild_view(db, telegram_id, character_id)


def guild_invite(db: Any, telegram_id: int, character_id: int,
                 username: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    friend_id = _telegram_id_for_username(db, username)
    if friend_id is None:
        raise ServiceError("Ese amigo no tiene username visible; invítalo desde el bot.")
    result = invite_guild_friend(db, character["id"], friend_id)
    if result != "sent":
        raise ServiceError({
            "not_officer": "Solo líder y oficiales pueden invitar.",
            "not_friend": "Solo puedes invitar a tus amigos.",
            "already_in_guild": "Ese amigo ya está en un gremio.",
            "full": "El gremio está lleno (30).",
            "already_invited": "Ya tiene una invitación pendiente.",
            "user_missing": "Esa cuenta no existe.",
        }.get(result, "No se pudo invitar."))
    return {"message": "Invitación enviada."}


def guild_accept(db: Any, telegram_id: int, character_id: int,
                 guild_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    if not accept_guild_invite(db, telegram_id, character["id"], int(guild_id)):
        raise ServiceError("No se pudo aceptar: invitación caducada, gremio lleno o ya estás en un gremio.")
    return guild_view(db, telegram_id, character_id)


def guild_leave(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = leave_guild(db, character["id"])
    if result == "not_member":
        raise ServiceError("No estás en ningún gremio.")
    return {"message": {
        "left": "Saliste del gremio.",
        "disbanded": "El gremio quedó disuelto al salir su único miembro.",
        "leadership_transferred": "Saliste y el liderazgo pasó a otro miembro.",
    }.get(result, "Saliste del gremio.")}


def guild_member_role(db: Any, telegram_id: int, character_id: int,
                      target_character_id: int, role: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = set_guild_member_role(
        db, character["id"], int(target_character_id), str(role))
    if result != "updated":
        raise ServiceError({
            "not_leader": "Solo el líder cambia roles.",
            "not_same_guild": "Ese personaje no está en tu gremio.",
            "self": "No puedes cambiar tu propio rol.",
            "leader": "El rol del líder no se cambia así.",
            "invalid_role": "Rol no válido.",
        }.get(result, "No se pudo cambiar el rol."))
    return guild_view(db, telegram_id, character_id)


def guild_kick(db: Any, telegram_id: int, character_id: int,
               target_character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = kick_guild_member(db, character["id"], int(target_character_id))
    if result != "removed":
        raise ServiceError({
            "no_permission": "No tienes permiso para expulsar a ese miembro.",
            "not_same_guild": "Ese personaje no está en tu gremio.",
            "self": "Para salir usa «Salir del gremio».",
            "leader": "No se puede expulsar al líder.",
        }.get(result, "No se pudo expulsar."))
    return guild_view(db, telegram_id, character_id)


def guild_chat(db: Any, telegram_id: int, character_id: int,
               message: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = post_guild_message(db, character["id"], telegram_id, message)
    if not result:
        raise ServiceError("No estás en un gremio o el mensaje no es válido (máx. 400).")
    if result.get("error") == "rate_limited":
        raise ServiceError("Vas muy rápido: espera un minuto para seguir escribiendo.", 429)
    return {"message": "Mensaje enviado.",
            "messages": _chat_view(recent_guild_messages(db, character["id"], 20))}


_GUILD_BANK_ERRORS = {
    "not_member": "No perteneces a ningún gremio activo.",
    "no_permission": "Solo el líder y los oficiales pueden hacer eso.",
    "invalid_amount": "Escribe una cantidad válida (mínimo 10 de oro).",
    "insufficient_gold": "No tienes oro suficiente.",
    "insufficient_bank": "El banco del gremio no tiene tantas unidades.",
    "unknown_item": "Ese objeto no existe.",
    "bound_item": "Ese objeto está ligado a su creador y no puede donarse.",
    "not_enough_items": "No tienes esa cantidad en la mochila.",
    "invalid_quantity": "Cantidad no válida.",
}


def _guild_level_message(result: dict) -> str:
    guild = (result or {}).get("guild") or {}
    if guild.get("level_up"):
        return f" 🏆 ¡El gremio subió al nivel {guild.get('level')}!"
    return ""


def _guild_events_completed_message(completed: list[dict]) -> str:
    lines = []
    for item in completed or []:
        line = (f"🎉 Evento de gremio completado: «{item['title']}» · "
                f"+{item['reward_gold_each']} oro a {item['participants']} participante(s)")
        if item.get("guild_level_up"):
            line += f" · ¡gremio al nivel {item['guild_level']}!"
        lines.append(line)
    return ("\n" + "\n".join(lines)) if lines else ""


def guild_donate_gold(db: Any, telegram_id: int, character_id: int,
                      amount: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = guild_contribute_gold(db, character["id"], int(amount))
    if isinstance(result, str):
        raise ServiceError(_GUILD_BANK_ERRORS.get(result, "No se pudo donar."))
    message = (f"💰 Donaste {result['amount']} de oro al banco del gremio "
               f"(+{result['xp_gained']} XP de gremio).")
    message += _guild_level_message(result)
    message += _guild_events_completed_message(result.get("completed_events", []))
    return {"message": message, "result": result}


def guild_donate_item(db: Any, telegram_id: int, character_id: int,
                      item_id: str, quantity: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = guild_contribute_item(db, character["id"], str(item_id), int(quantity))
    if isinstance(result, str):
        raise ServiceError(_GUILD_BANK_ERRORS.get(result, "No se pudo donar el objeto."))
    message = (f"📦 Donaste {result['quantity']} × {result['item_name']} al banco "
               f"del gremio (+{result['xp_gained']} XP de gremio).")
    message += _guild_level_message(result)
    return {"message": message, "result": result}


def guild_take_gold(db: Any, telegram_id: int, character_id: int,
                    amount: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = guild_withdraw_gold(db, character["id"], int(amount))
    if isinstance(result, str):
        raise ServiceError(_GUILD_BANK_ERRORS.get(result, "No se pudo retirar el oro."))
    return {"message": f"Retiraste {result['amount']} de oro del banco del gremio.",
            "result": result}


def guild_take_item(db: Any, telegram_id: int, character_id: int,
                    item_id: str, quantity: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = guild_withdraw_item(db, character["id"], str(item_id), int(quantity))
    if isinstance(result, str):
        raise ServiceError(_GUILD_BANK_ERRORS.get(result, "No se pudo retirar el objeto."))
    return {"message": f"Retiraste {result['quantity']} × {result['item_name']} del banco del gremio.",
            "result": result}


def guild_notice_set(db: Any, telegram_id: int, character_id: int,
                     notice: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = set_guild_notice(db, character["id"], notice)
    if result != "updated":
        raise ServiceError(_GUILD_BANK_ERRORS.get(result, "No se pudo guardar el aviso."))
    return {"message": "Aviso del gremio actualizado."}


_GUILD_EVENT_ERRORS = {
    "not_member": "No perteneces a ningún gremio activo.",
    "no_permission": "Solo el líder y los oficiales pueden gestionar eventos de gremio.",
    "invalid_title": "El título debe tener entre 3 y 60 caracteres.",
    "invalid_goal_type": "Tipo de objetivo no válido.",
    "invalid_goal": "Objetivo fuera de rango: donación 100-1.000.000 de oro o 1-50 mazmorras.",
    "invalid_duration": "La duración debe estar entre 1 y 168 horas.",
    "too_many_active": f"Ya hay {GUILD_EVENT_MAX_ACTIVE} eventos activos en el gremio.",
    "not_available": "Ese evento ya no está disponible.",
    "expired": "Ese evento ya terminó.",
    "already_joined": "Ya estás apuntado a ese evento.",
}


def guild_event_create(db: Any, telegram_id: int, character_id: int, title: str,
                       description: str, goal_type: str, goal_target: int,
                       duration_hours: int = 72) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = create_guild_event(
        db, character["id"], title, description, str(goal_type),
        int(goal_target), int(duration_hours))
    if isinstance(result, str):
        raise ServiceError(_GUILD_EVENT_ERRORS.get(result, "No se pudo crear el evento."))
    return {"event_id": result, "message": "Evento de gremio publicado."}


def guild_event_signup(db: Any, telegram_id: int, character_id: int,
                       event_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = join_guild_event(db, character["id"], int(event_id))
    if result != "joined":
        raise ServiceError(_GUILD_EVENT_ERRORS.get(result, "No se pudo apuntar al evento."))
    return {"message": "Te apuntaste al evento de gremio."}


def guild_event_remove(db: Any, telegram_id: int, character_id: int,
                       event_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = cancel_guild_event(db, character["id"], int(event_id))
    if result != "cancelled":
        raise ServiceError(_GUILD_EVENT_ERRORS.get(result, "No se pudo cancelar el evento."))
    return {"message": "Evento de gremio cancelado."}


# --- Amigos y referidos -----------------------------------------------------

def friends_view(db: Any, telegram_id: int) -> dict[str, Any]:
    return {
        "friends": [_friend_view(f) for f in list_friends(db, telegram_id)],
        "requests": [_friend_view(r)
                     for r in incoming_friend_requests(db, telegram_id)],
        "referral_code": get_referral_code(db, telegram_id),
    }


def friend_search(db: Any, telegram_id: int, query: str) -> dict[str, Any]:
    return {"results": search_players(db, telegram_id, query)}


def friend_request(db: Any, telegram_id: int, username: str) -> dict[str, Any]:
    result = request_friend(db, telegram_id, username)
    messages = {
        "sent": "Solicitud enviada.", "accepted": "¡Ahora sois amigos!",
        "already_friends": "Ya sois amigos.",
        "already_pending": "Ya le enviaste una solicitud.",
        "not_found": "No hay ninguna cuenta con ese username.",
        "self": "No puedes agregarte a ti mismo.",
        "blocked": "No se puede agregar a esa cuenta.",
        "invalid": "Escribe un username válido.",
    }
    if result not in ("sent", "accepted"):
        raise ServiceError(messages.get(result, "No se pudo enviar la solicitud."))
    return {"message": messages[result], **friends_view(db, telegram_id)}


def friend_accept(db: Any, telegram_id: int, username: str) -> dict[str, Any]:
    requester_id = _telegram_id_for_username(db, username)
    if requester_id is None or not accept_friend(db, telegram_id, requester_id):
        raise ServiceError("Esa solicitud ya no está pendiente.")
    return {"message": "¡Ahora sois amigos!", **friends_view(db, telegram_id)}


def referral_register(db: Any, telegram_id: int, code: str) -> dict[str, Any]:
    result = register_referral(db, telegram_id, code)
    messages = {
        "registered": "Referido registrado: al llegar a nivel 5, ambos ganáis oro.",
        "not_found": "Ese código no existe.", "self": "No puedes referirte a ti mismo.",
        "already_registered": "Ya tienes un referido registrado.",
        "too_late": "Ya pasaste el nivel 5; el referido es para cuentas nuevas.",
        "invalid": "Escribe un código válido.",
    }
    if result != "registered":
        raise ServiceError(messages.get(result, "No se pudo registrar."))
    return {"message": messages[result]}


# --- Eventos ----------------------------------------------------------------

def events_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    with db.connection() as conn:
        joined = {int(r[0]) for r in conn.execute(
            "SELECT event_id FROM community_event_signups WHERE telegram_id=?",
            (telegram_id,)).fetchall()}
    return {
        "character": character_summary(db, character, telegram_id),
        "can_manage": effective_rank(db, telegram_id) is not None,
        "events": [
            {"id": int(e["id"]), "title": e["title"],
             "description": e.get("description") or "",
             "starts_at": e["starts_at"], "min_level": int(e["min_level"]),
             "max_level": int(e["max_level"]), "capacity": int(e["capacity"]),
             "participant_count": int(e["participant_count"]),
             "joined": int(e["id"]) in joined,
             "mine": int(e["created_by"]) == int(telegram_id)}
            for e in list_community_events(db, 20)
        ],
    }


def event_join(db: Any, telegram_id: int, character_id: int,
               event_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    result = join_community_event(db, telegram_id, character["id"], int(event_id))
    if result != "joined":
        raise ServiceError({
            "already_joined": "Ya estás apuntado.",
            "full": "El evento ya no tiene plazas.",
            "level": "Tu nivel no cumple los requisitos.",
            "not_available": "Ese evento ya no está disponible.",
        }.get(result, "No se pudo apuntar."))
    return {"message": "Te has apuntado al evento."}


def event_create(db: Any, telegram_id: int, title: str, description: str,
                 starts_at: str, min_level: int, max_level: int,
                 capacity: int) -> dict[str, Any]:
    if effective_rank(db, telegram_id) is None:
        raise ServiceError("Crear eventos está reservado a la administración.", 403)
    event_id = create_community_event(
        db, telegram_id, title, description, starts_at,
        int(min_level), int(max_level), int(capacity))
    if not event_id:
        raise ServiceError(
            "Revisa título (3-60), fecha con zona horaria, niveles y plazas (1-500).")
    return {"event_id": event_id, "message": "Evento publicado."}


def event_close(db: Any, telegram_id: int, event_id: int) -> dict[str, Any]:
    if effective_rank(db, telegram_id) is None:
        raise ServiceError("Cerrar eventos está reservado a la administración.", 403)
    if not close_community_event(db, int(event_id), telegram_id):
        raise ServiceError("No existe un evento abierto creado por ti con ese ID.")
    return {"message": "Inscripciones cerradas."}


# --- Administración (solo rangos, igual que en el bot) ----------------------

_ADMIN_ERRORS = {
    "permission_denied": "Tu rango no permite esa acción.",
    "target_not_found": "Esa cuenta no existe.",
    "character_not_found": "Ese personaje no existe.",
    "invalid_rank": "Rango no válido.",
    "cannot_change_own_rank": "No puedes cambiar tu propio rango.",
    "cannot_suspend_self": "No puedes suspenderte a ti mismo.",
    "bootstrap_owner_immutable": "La cuenta owner de arranque no se puede tocar así.",
    "target_rank_too_high": "Esa cuenta tiene un rango que no puedes tocar.",
    "invalid_amount": "Cantidad no válida.",
    "insufficient_gold": "Ese personaje no tiene oro suficiente.",
    "unknown_item": "Ese objeto no existe.",
    "invalid_location": "Ubicación no válida.",
    "reason_required": "Escribe el motivo.",
    "reason_too_long": "Motivo demasiado largo (máx. 300).",
    "idempotency_key_required": "Falta la clave de seguridad; recarga la página.",
}


def _require_permission(db: Any, telegram_id: int, permission: str) -> str:
    rank = effective_rank(db, telegram_id)
    if not rank or not has_permission(db, telegram_id, permission):
        raise ServiceError("Esta zona es solo para la administración.", 403)
    return rank


def _admin_result(result: dict) -> dict[str, Any]:
    if result.get("status") == "error":
        raise ServiceError(_ADMIN_ERRORS.get(
            result.get("code", ""), f"No se pudo: {result.get('code')}"))
    return {"ok": True, "result": result}


def admin_view(db: Any, telegram_id: int) -> dict[str, Any]:
    rank = _require_permission(db, telegram_id, "view")
    accounts = []
    for account in db.get_accounts_report(activity_limit=0):
        state = account_admin_state(db, int(account["telegram_id"]))
        accounts.append({
            "telegram_id": int(account["telegram_id"]),
            "username": account.get("username"),
            "first_name": account.get("first_name") or "",
            "rank": state["rank"], "suspended": state["suspended"],
            "characters": [
                {"id": int(c["id"]), "name": c["name"],
                 "level": int(c["level"]), "xp": int(c["xp"]),
                 "gold": int(c["gold"])}
                for c in account.get("characters", [])
            ],
        })
    return {
        "rank": rank, "permissions": sorted(PERMISSIONS[rank]),
        "ranks": list(RANKS), "accounts": accounts,
        "items": [{"id": item_id, "name": item_view(item_id)["name"]}
                  for item_id in _all_item_ids()],
        "audit": list_admin_audit(db, 20) if has_permission(db, telegram_id, "audit") else [],
    }


def _all_item_ids() -> list[str]:
    from item_data import ITEMS
    return sorted(ITEMS)


def admin_set_rank(db: Any, telegram_id: int, target_id: int,
                   rank: str | None, reason: str, key: str) -> dict[str, Any]:
    _require_permission(db, telegram_id, "ranks")
    return _admin_result(set_rank(db, telegram_id, int(target_id),
                                  rank or None, reason, key))


def admin_set_suspension(db: Any, telegram_id: int, target_id: int,
                         suspended: bool, reason: str,
                         key: str) -> dict[str, Any]:
    _require_permission(db, telegram_id, "suspend")
    result = _admin_result(set_suspension(
        db, telegram_id, int(target_id), bool(suspended), reason, key))
    if suspended:
        from web_auth import revoke_account_sessions
        revoke_account_sessions(db, int(target_id))
    return result


def admin_adjust_gold(db: Any, telegram_id: int, character_id: int,
                      delta: int, reason: str, key: str) -> dict[str, Any]:
    _require_permission(db, telegram_id, "economy")
    return _admin_result(adjust_gold(db, telegram_id, int(character_id),
                                     int(delta), reason, key))


def admin_adjust_item(db: Any, telegram_id: int, character_id: int,
                      item_id: str, delta: int, reason: str, key: str,
                      location: str = "inventory") -> dict[str, Any]:
    _require_permission(db, telegram_id, "economy")
    return _admin_result(adjust_item(db, telegram_id, int(character_id),
                                     str(item_id), int(delta), reason, key,
                                     str(location)))


def admin_grant_xp(db: Any, telegram_id: int, character_id: int,
                   amount: int, reason: str, key: str) -> dict[str, Any]:
    _require_permission(db, telegram_id, "economy")
    return _admin_result(grant_xp(db, telegram_id, int(character_id),
                                  int(amount), reason, key))


# --- Profesiones ------------------------------------------------------------
def _profession_call(func, *args):
    from profession_system import ProfessionError
    try:
        return func(*args)
    except ProfessionError as exc:
        raise ServiceError(str(exc), exc.status)

def professions(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    from profession_system import professions_view
    character = owned_character(db, telegram_id, character_id)
    view = professions_view(db, character)
    view["character"] = character_summary(db, character, telegram_id)
    return view

def profession_learn(db: Any, telegram_id: int, character_id: int,
                     profession_id: str) -> dict[str, Any]:
    from profession_system import learn_profession
    character = owned_character(db, telegram_id, character_id)
    result = _profession_call(learn_profession, db, character, profession_id)
    result["character"] = character_summary(
        db, owned_character(db, telegram_id, character_id), telegram_id)
    return result

def profession_forget(db: Any, telegram_id: int, character_id: int,
                      profession_id: str) -> dict[str, Any]:
    from profession_system import forget_profession
    character = owned_character(db, telegram_id, character_id)
    return _profession_call(forget_profession, db, character["id"], profession_id)

def profession_rank(db: Any, telegram_id: int, character_id: int,
                    profession_id: str) -> dict[str, Any]:
    from profession_system import unlock_rank
    character = owned_character(db, telegram_id, character_id)
    return _profession_call(unlock_rank, db, character["id"], profession_id)

def profession_tool(db: Any, telegram_id: int, character_id: int,
                    profession_id: str) -> dict[str, Any]:
    from profession_system import buy_tool
    character = owned_character(db, telegram_id, character_id)
    return _profession_call(buy_tool, db, character["id"], profession_id)

def profession_gather(db: Any, telegram_id: int, character_id: int,
                      node_id: str) -> dict[str, Any]:
    from profession_system import gather
    character = owned_character(db, telegram_id, character_id)
    return _profession_call(gather, db, character, node_id)

def profession_skin(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    from profession_system import skin
    character = owned_character(db, telegram_id, character_id)
    return _profession_call(skin, db, character)

def profession_craft(db: Any, telegram_id: int, character_id: int,
                     recipe_id: str, quantity: int = 1) -> dict[str, Any]:
    from profession_system import craft
    character = owned_character(db, telegram_id, character_id)
    return _profession_call(craft, db, character, recipe_id, quantity)

def use_item(db: Any, telegram_id: int, character_id: int,
             item_id: str) -> dict[str, Any]:
    from profession_system import use_consumable
    character = owned_character(db, telegram_id, character_id)
    result = _profession_call(use_consumable, db, character, item_id)
    result["character"] = character_summary(
        db, owned_character(db, telegram_id, character_id), telegram_id)
    return result


def rest_at_inn(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    """Servicio de posada: cura fuera de combate a cambio de oro."""
    character = owned_character(db, telegram_id, character_id)
    battle = db.get_battle(character["id"])
    if battle and battle.get("status") == "active":
        raise ServiceError("No puedes descansar en la posada durante un combate.")
    db.regenerate_health(character["id"])
    stats = db.get_character_stats(character["id"]) or {}
    current_hp = int(stats.get("hp", 0))
    max_hp = int(stats.get("max_hp", 0))
    if current_hp >= max_hp:
        raise ServiceError("Ya tienes toda la salud.")
    cost = max(10, int(character["level"]) * 5)
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT gold FROM characters WHERE id=?", (character["id"],)).fetchone()
        if not row or int(row["gold"]) < cost:
            raise ServiceError(f"Necesitas {cost} de oro para descansar.")
        conn.execute("UPDATE characters SET gold=gold-? WHERE id=?", (cost, character["id"]))
        balance = conn.execute("SELECT gold FROM characters WHERE id=?", (character["id"],)).fetchone()
        conn.execute(
            """INSERT INTO gold_transactions(character_id,amount,balance_after,category,description,reference_id)
               VALUES(?,?,?,?,?,?)""",
            (character["id"], -cost, int(balance["gold"]), "inn_rest",
             "Descanso y recuperación completa", None),
        )
        conn.execute("UPDATE character_stats SET hp=?,health_regen_at=? WHERE character_id=?", (max_hp, time.time(), character["id"]))
    updated = owned_character(db, telegram_id, character_id)
    return {"message": f"Has descansado y recuperado toda la salud por {cost} de oro.", "cost": cost, "hp": max_hp, "max_hp": max_hp, "character": character_summary(db, updated, telegram_id)}


# --- Bandas de diez jugadores ---------------------------------------------

def raid_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    group = get_raid_group_for_character(db, character["id"])
    raids = []
    for raid_id, raid in RAIDS.items():
        raids.append({
            "id": raid_id, "name": raid["name"], "icon": raid["icon"],
            "description": raid["description"],
            "min_level": int(raid["min_level"]), "max_level": int(raid["max_level"]),
            "minimum_gear_level": int(raid["minimum_gear_level"]),
            "minimum_gear_pieces": int(raid["minimum_gear_pieces"]),
            "tier": int(raid["tier"]),
            "bosses": [{"id": b["id"], "name": b["name"],
                        "mechanics": [p["name"] for p in b["phases"]]}
                       for b in raid["bosses"]],
            "unlocked": int(raid["min_level"]) <= int(character["level"]) <= int(raid["max_level"]),
        })
    if group:
        for member in group["members"]:
            member["available_roles"] = list(get_class_group_roles(member["class_id"]))
            member["is_me"] = int(member["id"]) == int(character["id"])
    return {
        "character": character_summary(db, character, telegram_id),
        "raids": raids,
        "group": group,
        "invites": raid_invites_for_user(db, telegram_id),
        "party_size": RAID_PARTY_SIZE,
    }


def raid_create(db: Any, telegram_id: int, character_id: int, raid_id: str) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    raid = RAIDS.get(raid_id)
    if not raid:
        raise ServiceError("Esa banda no existe.")
    if not int(raid["min_level"]) <= int(character["level"]) <= int(raid["max_level"]):
        raise ServiceError(
            f"Esta banda admite niveles {raid['min_level']}–{raid['max_level']}."
        )
    result = create_raid_group(db, character["id"], raid_id)
    if not isinstance(result, int):
        messages = {
            "invalid_raid": "La banda seleccionada no existe.",
            "already_in_raid": "Ya formas parte de una banda activa.",
        }
        raise ServiceError(messages.get(result, "No se pudo crear la banda."))
    return raid_view(db, telegram_id, character_id)


def raid_invite(db: Any, telegram_id: int, character_id: int,
                username: str) -> dict[str, Any]:
    owned_character(db, telegram_id, character_id)
    result = invite_raid_member(db, character_id, username)
    messages = {
        "sent": "Invitación enviada.",
        "not_leader": "Solo el líder puede invitar jugadores.",
        "full": "La banda ya tiene diez integrantes.",
        "not_found": "No se encontró esa cuenta o personaje.",
        "self": "No puedes invitarte a ti mismo.",
        "already_in_raid": "Ese jugador ya está en otra banda.",
        "invalid": "Escribe un nombre de usuario.",
    }
    if result != "sent":
        raise ServiceError(messages.get(result, "No se pudo enviar la invitación."))
    return raid_view(db, telegram_id, character_id)


def raid_accept(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    owned_character(db, telegram_id, character_id)
    result = accept_raid_invite(db, telegram_id, character_id)
    messages = {
        "joined": "Te has unido a la banda.",
        "not_owner": "Ese personaje no pertenece a tu cuenta.",
        "already_in_raid": "Ese personaje ya está en una banda.",
        "no_invite": "No tienes una invitación pendiente.",
        "full": "La banda ya está completa.",
    }
    if result != "joined":
        raise ServiceError(messages.get(result, "No se pudo aceptar la invitación."))
    return raid_view(db, telegram_id, character_id)


def raid_role(db: Any, telegram_id: int, character_id: int, role: str,
              healing_assignment: str = "", tank_assignment: str = "") -> dict[str, Any]:
    owned_character(db, telegram_id, character_id)
    if not set_raid_member_role(db, character_id, role, healing_assignment, tank_assignment):
        raise ServiceError("La clase no admite ese rol o falta elegir la asignación del sanador/tanque.")
    return raid_view(db, telegram_id, character_id)


def raid_leave(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    owned_character(db, telegram_id, character_id)
    if not leave_raid_group(db, character_id):
        raise ServiceError("No estás en una banda activa.")
    return raid_view(db, telegram_id, character_id)


def raid_run(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    group = get_raid_group_for_character(db, character["id"])
    if not group:
        raise ServiceError("Primero crea una banda e invita a nueve jugadores.")
    if int(group["leader_character_id"]) != int(character["id"]):
        raise ServiceError("Solo el líder puede iniciar la banda.")
    if len(group["members"]) != RAID_PARTY_SIZE or group["status"] != "ready":
        raise ServiceError(f"La banda está incompleta: {len(group['members'])}/10.")
    member_ids = [int(m["id"]) for m in group["members"]]
    for member_id in member_ids:
        battle = db.get_battle(member_id)
        if battle and battle.get("status") == "active":
            raise ServiceError("Todos deben terminar sus combates antes de entrar.")
    from raid_engine import simulate_raid
    seed = int(datetime.now(timezone.utc).timestamp())
    try:
        result = simulate_raid(db, member_ids, str(group["raid_id"]), seed)
    except ValueError as exc:
        raise ServiceError(str(exc))
    run_id = save_raid_run(db, int(group["id"]), str(group["raid_id"]), seed, result)
    if run_id is None:
        raise ServiceError("No se pudo registrar la banda. Espera unos minutos antes de repetirla.")
    names = {int(m["id"]): m["name"] for m in group["members"]}
    rewards = []
    for member_id in member_ids:
        reward = claim_raid_rewards(db, run_id, member_id)
        if reward:
            source = next((r for r in result["rewards"]
                           if int(r["character_id"]) == member_id), {})
            rewards.append({
                "character_id": member_id, "name": names.get(member_id, ""),
                "mine": member_id == int(character["id"]),
                "role": source.get("role", "damage"),
                "hp_remaining": int(reward["hp_remaining"]),
                "damage_done": int(source.get("damage_done", 0)),
                "healing_done": int(source.get("healing_done", 0)),
                "xp": int(reward["xp"]), "gold": int(reward["gold"]),
                "item": item_view(reward["item_id"]) if reward.get("item_id") else None,
            })
    return {
        "run_id": run_id, "success": bool(result["success"]),
        "raid_name": result["raid_name"], "encounters": result["encounters"],
        "party_roles": result["party_roles"], "rewards": rewards,
        "character": character_summary(db, owned_character(db, telegram_id, character_id), telegram_id),
    }


def economy_view(db: Any, telegram_id: int, character_id: int) -> dict[str, Any]:
    character = owned_character(db, telegram_id, character_id)
    with db.connection() as conn:
        rows = conn.execute(
            """SELECT amount,balance_after,category,description,reference_id,created_at
               FROM gold_transactions WHERE character_id=?
               ORDER BY id DESC LIMIT 40""",
            (character["id"],),
        ).fetchall()
        totals = conn.execute(
            """SELECT COALESCE(SUM(CASE WHEN amount>0 THEN amount ELSE 0 END),0) AS income,
                      COALESCE(SUM(CASE WHEN amount<0 THEN -amount ELSE 0 END),0) AS expenses
               FROM gold_transactions WHERE character_id=?""",
            (character["id"],),
        ).fetchone()
    return {
        "character": character_summary(db, character, telegram_id),
        "gold": int(character["gold"]),
        "recorded_income": int(totals["income"]),
        "recorded_expenses": int(totals["expenses"]),
        "transactions": [dict(row) for row in rows],
        "sinks": [
            {"name":"Contratos especiales","description":"Pagas al aceptar; recibes experiencia y equipo, nunca oro.","prices":"60 / 420 / 1.350 / 3.200"},
            {"name":"Posada","description":"Recupera toda la salud fuera de combate.","prices":"5 monedas por nivel (mínimo 10)"},
            {"name":"Banco del gremio","description":"Aportaciones voluntarias para subir el nivel y financiar eventos.","prices":"Desde 10 monedas"},
            {"name":"Mercado de jugadores","description":"Cada compraventa cobra una comisión del 5%.","prices":"5% del precio"},
            {"name":"Profesiones","description":"Aprendizaje, herramientas, rangos y fabricación consumen recursos y/o oro.","prices":"Según receta y servicio"},
        ],
    }
