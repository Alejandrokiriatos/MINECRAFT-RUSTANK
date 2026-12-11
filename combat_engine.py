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
    talent_ranks = {row["talent_id"]: int(row["rank"])
                    for row in db.get_character_talents(character["id"], "combat")}
    talent_effects = calculate_talent_effects(class_id, talent_ranks)
    return {"hp":int(stats["hp"]),"max_hp":int(stats["max_hp"]),
            "attack":int(stats["attack"])+bonus_attack,
            "defense":int(stats["defense"])+bonus_defense+int(talent_effects["defense_bonus"]),
            "skill":CLASS_SKILLS.get(class_id,CLASS_SKILLS["bastion"]),
            "abilities":get_class_abilities(class_id, level),
            "locked_abilities":get_locked_class_abilities(class_id, level),
            "talent_ranks":talent_ranks,"talent_effects":talent_effects}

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
    talent_effects = profile.get("talent_effects", {})
    if action == "attack":
        damage = max(1,int(profile["attack"]*(1.0+float(talent_effects.get("basic_damage_pct",0))))
                     +random.randint(0,2)-int(enemy["defense"]))
        log = f"Atacas y causas {damage} de daño."
    else:
        pierce = max(0, int(float(ability.get("pierce", 0)) + float(talent_effects.get("pierce_bonus", 0))))
        enemy_defense = max(0, int(enemy["defense"]) - pierce)
        damage = max(1,
            int(int(profile["attack"]) * float(ability["multiplier"])
                * (1.0 + float(talent_effects.get("ability_damage_pct", 0))))
            + random.randint(0,3) - enemy_defense
        )
        healing = int(int(ability.get("heal", 0))
                      * (1.0 + float(talent_effects.get("healing_pct", 0)))
                      + float(talent_effects.get("healing_flat", 0)))
        healed = min(int(profile["max_hp"]) - player_hp, max(0, healing))
        player_hp += healed
        shield = max(0, int(float(ability.get("shield", 0)) + float(talent_effects.get("shield_bonus", 0))))
        log = f"✨ {ability['name']}: causas {damage} de daño"
        if pierce:
            log += f" (penetración {pierce})"
        if healed:
            log += f" y recuperas {healed} de salud"
        if shield:
            log += f"; levantas un escudo de {shield}"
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
    incoming = max(1, incoming_base - int(profile["defense"]) - shield)
    player_hp = max(0,player_hp-incoming)
    log += f" El enemigo responde y te causa {incoming} de daño."
    if player_hp == 0:
        return {"player_hp":0,"enemy_hp":enemy_hp,"outcome":"defeated","log":log+" Has sido derrotado."}
    return {"player_hp":player_hp,"enemy_hp":enemy_hp,"outcome":"active","log":log}

def scaled_rewards(character_level: int, enemy: dict) -> tuple[int,int]:
    scale = 0.5 if character_level >= int(enemy["level"])+3 else 1.0
    return max(1,int(enemy["xp"]*scale)), max(1,int(enemy["gold"]*scale))
