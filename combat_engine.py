"""Resolución de combate por turnos; números iniciales sujetos a balance."""
from __future__ import annotations
import random
from typing import Any
from combat_data import CLASS_SKILLS
from ability_data import get_class_abilities, get_locked_class_abilities
from item_data import get_item
from talent_data import calculate_talent_effects
from game_data import get_racial_combat_effects

# Defensa con rendimientos decrecientes: permite que la armadura sea útil sin
# convertir los ataques enemigos en 1 punto cuando el equipo supera su ataque.
DEFENSE_SCALING_FACTOR = 200


def mitigate_incoming_damage(raw_damage: int, defense: int) -> int:
    """Escala el golpe por armadura; la defensa nunca se resta como valor plano."""
    damage = max(0, int(raw_damage))
    if damage == 0:
        return 0
    armor = max(0, int(defense))
    scaled = damage * DEFENSE_SCALING_FACTOR / (
        DEFENSE_SCALING_FACTOR + armor
    )
    return max(1, int(scaled + 0.5))

def player_profile(
    db: Any, character: dict, stats: dict | None = None
) -> dict:
    """Calcula una sola ficha de combate con atributos base, equipo y talentos."""
    if stats is None:
        stats = db.get_character_stats(character["id"])
    if not stats:
        raise ValueError("No existen estadísticas para el personaje")
    bonus_attack = bonus_defense = 0
    equipment_piece_count = 0
    for entry in db.get_equipment(character["id"]):
        item = get_item(entry["item_id"])
        if item:
            equipment_piece_count += 1
            bonus_attack += item["attack"]
            bonus_defense += item["defense"]
    class_id = character["class_id"]
    level = int(character["level"])
    talent_ranks = {row["talent_id"]: int(row["rank"])
                    for row in db.get_character_talents(character["id"], "combat")}
    talent_effects = calculate_talent_effects(class_id, talent_ranks)
    from profession_system import active_buffs
    buff_attack, buff_defense = active_buffs(db, character["id"])
    return {"hp":int(stats["hp"]),"max_hp":int(stats["max_hp"]),
            "attack":int(stats["attack"])+bonus_attack+buff_attack,
            "defense":int(stats["defense"])+bonus_defense+buff_defense+int(talent_effects["defense_bonus"]),
            "base_attack":int(stats["attack"]),
            "base_defense":int(stats["defense"]),
            "equipment_attack_bonus":bonus_attack,
            "equipment_defense_bonus":bonus_defense,
            "equipment_piece_count":equipment_piece_count,
            "talent_defense_bonus":int(talent_effects["defense_bonus"]),
            "skill":CLASS_SKILLS.get(class_id,CLASS_SKILLS["bastion"]),
            "abilities":get_class_abilities(class_id, level),
            "locked_abilities":get_locked_class_abilities(class_id, level),
            "talent_ranks":talent_ranks,"talent_effects":talent_effects,
            "racial_effects":get_racial_combat_effects(character["race_id"])}

def roll_drop(enemy: dict) -> str | None:
    roll = random.random()
    for item_id, chance in enemy.get("drops", []):
        roll -= chance
        if roll < 0:
            return item_id
    return None

def _fractional_round(value: float) -> int:
    """Redondeo probabilístico para que porcentajes pequeños tengan efecto a largo plazo."""
    whole = int(value)
    fraction = value - whole
    if fraction > 0 and random.random() < fraction:
        whole += 1
    return whole


def resolve_turn(battle: dict, enemy: dict, profile: dict, action: str) -> dict:
    round_number = int(battle["round"])
    ability = None
    if action in ("attack", "defend"):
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
    racial_effects = profile.get("racial_effects", {})
    low_health = player_hp <= int(profile["max_hp"]) * 0.30
    if action == "attack":
        damage = max(1,int(profile["attack"]*(1.0+float(talent_effects.get("basic_damage_pct",0))))
                     +random.randint(0,2)-int(enemy["defense"]))
        log = f"Atacas y causas {damage} de daño."
    elif action == "defend":
        damage = 0
        log = "Adoptas una guardia firme y te preparas para amortiguar el siguiente golpe."
    else:
        pierce = max(0, int(float(ability.get("pierce", 0)) + float(talent_effects.get("pierce_bonus", 0))))
        enemy_defense = max(0, int(enemy["defense"]) - pierce)
        damage = max(1,
            int(int(profile["attack"]) * float(ability["multiplier"])
                * (1.0 + float(talent_effects.get("ability_damage_pct", 0))))
            + random.randint(0,3) - enemy_defense
        )
        healing = _fractional_round(
            int(ability.get("heal", 0))
            * (1.0 + float(talent_effects.get("healing_pct", 0))
               + float(racial_effects.get("healing_bonus_pct", 0)))
            + float(talent_effects.get("healing_flat", 0))
        )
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

    if low_health and damage > 0:
        bonus = max(0.0, float(racial_effects.get("low_health_damage_bonus_pct", 0)))
        if bonus:
            previous_damage = damage
            damage = max(1, _fractional_round(damage * (1.0 + bonus)))
            if damage != previous_damage:
                log = log.replace(f"causas {previous_damage} de daño", f"causas {damage} de daño")
            log += " Tu instinto racial se impone al luchar al límite."

    critical_chance = max(0.0, min(1.0, float(racial_effects.get("critical_chance", 0))))
    if damage > 0 and critical_chance and random.random() < critical_chance:
        previous_damage = damage
        damage = max(1, int(damage * 1.5))
        log = log.replace(f"causas {previous_damage} de daño", f"causas {damage} de daño")
        log += " ¡Golpe crítico!"

    # El robo de vida solo debe considerar el daño que realmente recibió
    # el enemigo, no el exceso de daño cuando el golpe lo remata.
    damage_dealt = min(max(0, enemy_hp), damage)
    enemy_hp = max(0, enemy_hp - damage)

    lifesteal_pct = max(0.0, float(racial_effects.get("lifesteal_pct", 0)))
    if lifesteal_pct and damage_dealt > 0:
        stolen = _fractional_round(damage_dealt * lifesteal_pct)
        stolen = min(max(0, int(profile["max_hp"]) - player_hp), stolen)
        if stolen:
            player_hp += stolen
            log += f" Recuperas {stolen} de salud por Hambre de hierro."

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
    incoming = mitigate_incoming_damage(
        incoming_base, int(profile["defense"])
    )
    if action == "defend":
        # La guardia reduce un 55% el daño recibido en esta respuesta.
        incoming = max(1, int(incoming * 0.45 + 0.5))
    incoming = max(1, incoming - shield)
    damage_type = enemy.get("damage_type", "physical")
    physical_resistance = max(
        0.0, float(racial_effects.get("physical_damage_reduction_pct", 0))
    )
    if damage_type == "physical" and physical_resistance:
        incoming = max(1, _fractional_round(incoming * (1.0 - physical_resistance)))

    evasion_chance = max(0.0, min(1.0, float(racial_effects.get("evasion_chance", 0))))
    if evasion_chance and random.random() < evasion_chance:
        log += " Paso velado: esquivas el contraataque."
        return {"player_hp":player_hp,"enemy_hp":enemy_hp,"outcome":"active","log":log}

    player_hp = max(0,player_hp-incoming)
    log += f" El enemigo responde y te causa {incoming} de daño."
    if player_hp == 0:
        return {"player_hp":0,"enemy_hp":enemy_hp,"outcome":"defeated","log":log+" Has sido derrotado."}
    return {"player_hp":player_hp,"enemy_hp":enemy_hp,"outcome":"active","log":log}

def scaled_rewards(character_level: int, enemy: dict) -> tuple[int,int]:
    scale = 0.5 if character_level >= int(enemy["level"])+3 else 1.0
    return max(1,int(enemy["xp"]*scale)), max(1,int(enemy["gold"]*scale))
