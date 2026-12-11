"""Resolución de combate por turnos; números iniciales sujetos a balance."""
from __future__ import annotations
import random
from typing import Any
from combat_data import CLASS_SKILLS
from ability_data import get_class_abilities, get_locked_class_abilities
from item_data import get_item
from talent_data import calculate_talent_effects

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
    class_id = character["class_id"]
    level = int(character["level"])
    talents = db.get_talents(character["id"])
    effects = calculate_talent_effects(class_id, talents)
    raw_attack = int(stats["attack"]) + bonus_attack
    attack = raw_attack * (1 + effects["damage_bonus"])
    defense = int(stats["defense"]) + bonus_defense + int(effects["defense_flat"])
    return {"hp":int(stats["hp"]),"max_hp":int(stats["max_hp"]),
            "attack":attack,"defense":defense,
            "base_attack":raw_attack,"base_defense":int(stats["defense"])+bonus_defense,
            "skill":CLASS_SKILLS.get(class_id,CLASS_SKILLS["bastion"]),
            "abilities":get_class_abilities(class_id, level),
            "locked_abilities":get_locked_class_abilities(class_id, level),
            "talent_ranks":talents,"talent_effects":effects}

def roll_drop(enemy: dict) -> str | None:
    roll = random.random()
    for item_id, chance in enemy.get("drops", []):
        roll -= chance
        if roll < 0:
            return item_id
    return None

def resolve_turn(battle: dict, enemy: dict, profile: dict, action: str) -> dict:
    round_number = int(battle["round"])
    ability = None
    if action == "attack":
        pass
    elif action == "skill":
        # Conserva la acción directa de técnica básica y su recarga histórica.
        ability = {**profile["skill"], "cooldown": 3}
    else:
        ability = next(
            (entry for entry in profile.get("abilities", []) if entry["id"] == action),
            None,
        )
        if ability is None:
            raise ValueError("Esa habilidad no está desbloqueada para tu personaje.")
    if ability:
        cooldown = max(1, int(ability.get("cooldown", 3)))
        if (round_number - 1) % cooldown != 0:
            raise ValueError(f"{ability['name']} todavía está recargándose; se activa cada {cooldown} rondas.")

    player_hp, enemy_hp = int(battle["player_hp"]), int(battle["enemy_hp"])
    shield = 0
    if action == "attack":
        damage = max(1,int(float(profile["attack"])+random.randint(0,2)-int(enemy["defense"])))
        log = f"Atacas y causas {damage} de daño."
    else:
        effects = profile.get("talent_effects", {})
        pierce = max(0, int(ability.get("pierce", 0)) + int(effects.get("pierce_bonus", 0)))
        enemy_defense = max(0, int(enemy["defense"]) - pierce)
        damage = max(1,
            int(float(profile["attack"]) * float(ability["multiplier"])
                * (1 + float(effects.get("ability_bonus", 0))))
            + random.randint(0,3) - enemy_defense
        )
        healed = min(int(profile["max_hp"]) - player_hp, max(0, int(ability.get("heal", 0))))
        player_hp += healed
        shield = max(0, int(ability.get("shield", 0))
                     + int(profile.get("talent_effects", {}).get("shield_bonus", 0)))
        log = f"✨ {ability['name']}: causas {damage} de daño"
        if pierce:
            log += f" (penetración {pierce})"
        if healed:
            log += f" y recuperas {healed} de salud"
        if shield:
            log += f"; levantas un escudo de {shield}"
        log += "."

    if enemy.get("rank") in ("elite", "boss"):
        elite_bonus = float(profile.get("talent_effects", {}).get("elite_bonus", 0))
        damage = int(damage * (1 + elite_bonus))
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
    incoming = max(1, incoming_base - int(profile["defense"]) - shield)
    player_hp = max(0,player_hp-incoming)
    log += f" El enemigo responde y te causa {incoming} de daño."
    if player_hp == 0:
        return {"player_hp":0,"enemy_hp":enemy_hp,"outcome":"defeated","log":log+" Has sido derrotado."}
    return {"player_hp":player_hp,"enemy_hp":enemy_hp,"outcome":"active","log":log}

def scaled_rewards(character_level: int, enemy: dict) -> tuple[int,int]:
    scale = 0.5 if character_level >= int(enemy["level"])+3 else 1.0
    return max(1,int(enemy["xp"]*scale)), max(1,int(enemy["gold"]*scale))
