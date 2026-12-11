"""Resolución de combate por turnos; números iniciales sujetos a balance."""
from __future__ import annotations
import random
from typing import Any
from combat_data import CLASS_SKILLS
from item_data import get_item

def player_profile(db: Any, character: dict) -> dict:
    stats = db.get_character_stats(character["id"])
    if not stats:
        raise ValueError("No existen estadísticas para el personaje")
    bonus_attack = bonus_defense = 0
    for entry in db.get_equipment(character["id"]):
        item = get_item(entry["item_id"])
        if item:
            bonus_attack += item["attack"]
            bonus_defense += item["defense"]
    return {"hp":int(stats["hp"]),"max_hp":int(stats["max_hp"]),
            "attack":int(stats["attack"])+bonus_attack,
            "defense":int(stats["defense"])+bonus_defense,
            "skill":CLASS_SKILLS.get(character["class_id"],CLASS_SKILLS["bastion"])}

def roll_drop(enemy: dict) -> str | None:
    roll = random.random()
    for item_id, chance in enemy.get("drops", []):
        roll -= chance
        if roll < 0:
            return item_id
    return None

def resolve_turn(battle: dict, enemy: dict, profile: dict, action: str) -> dict:
    round_number = int(battle["round"])
    if action not in ("attack","skill"):
        raise ValueError("Acción de combate desconocida")
    if action == "skill" and (round_number - 1) % 3 != 0:
        raise ValueError("La habilidad todavía está recargándose")
    player_hp, enemy_hp = int(battle["player_hp"]), int(battle["enemy_hp"])
    if action == "attack":
        damage = max(1,int(profile["attack"])+random.randint(0,2)-int(enemy["defense"]))
        log = f"Atacas y causas {damage} de daño."
    else:
        skill = profile["skill"]
        damage = max(1,int(int(profile["attack"])*skill["multiplier"])+random.randint(0,3)-int(enemy["defense"]))
        healed = min(int(profile["max_hp"])-player_hp,int(skill["heal"]))
        player_hp += healed
        log = f"✨ {skill['name']}: causas {damage} de daño"
        if healed:
            log += f" y recuperas {healed} de salud"
        log += "."
    enemy_hp = max(0,enemy_hp-damage)
    if enemy_hp == 0:
        return {"player_hp":player_hp,"enemy_hp":0,"outcome":"won","log":log+" El enemigo ha caído."}
    incoming_base = int(enemy["attack"]) + random.randint(0, 2)
    is_enraged = bool(enemy.get("enrage_below") is not None
                      and enemy_hp <= int(int(enemy["hp"]) * float(enemy["enrage_below"])))
    if is_enraged:
        incoming_base += int(enemy.get("enrage_bonus", 0))
        log += " El enemigo entra en furia."
    special_every = int(enemy.get("special_attack_every", 0))
    if special_every > 0 and round_number % special_every == 0:
        incoming_base += int(enemy.get("special_attack_bonus", 0))
        log += " Desata un ataque especial."
    incoming = max(1, incoming_base - int(profile["defense"]))
    player_hp = max(0,player_hp-incoming)
    log += f" El enemigo responde y te causa {incoming} de daño."
    if player_hp == 0:
        return {"player_hp":0,"enemy_hp":enemy_hp,"outcome":"defeated","log":log+" Has sido derrotado."}
    return {"player_hp":player_hp,"enemy_hp":enemy_hp,"outcome":"active","log":log}

def scaled_rewards(character_level: int, enemy: dict) -> tuple[int,int]:
    scale = 0.5 if character_level >= int(enemy["level"])+3 else 1.0
    return max(1,int(enemy["xp"]*scale)), max(1,int(enemy["gold"]*scale))
