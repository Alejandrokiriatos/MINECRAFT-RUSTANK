"""Simulador automático y reproducible de mazmorras para GAME ANK."""
from __future__ import annotations

import random
from typing import Any

from combat_data import ENEMIES
from combat_engine import player_profile, resolve_turn, roll_drop
from item_data import NORMAL_DUNGEON_GEAR_SETS, get_item
from dungeon_data import (DUNGEONS, DUNGEON_DIFFICULTIES, DUNGEON_PARTY_SIZE,
                          DUNGEON_REQUIRED_ROLES, DUNGEON_RECOMMENDED_DAMAGE)
from talent_data import calculate_expedition_talent_effects
from game_data import get_class_group_roles

MAX_DUNGEON_PARTY = 5
MAX_ENCOUNTER_ROUNDS = 35
PARTY_XP_SHARES = {5: 0.6}


def _role_for_class(class_id: str) -> str:
    if class_id in {"bastion", "juramentado", "sepulcral"}:
        return "tank"
    if class_id in {"luminar", "guardaverde"}:
        return "healer"
    if class_id in {"tempestario", "vinculador"}:
        return "support"
    return "damage"


def _validate_party_roles(members: list[dict]) -> dict[str, int]:
    """Exige cinco aventureros, al menos un tanque y un sanador."""
    if len(members) != DUNGEON_PARTY_SIZE:
        raise ValueError(
            f"Esta mazmorra requiere exactamente {DUNGEON_PARTY_SIZE} jugadores. "
            "Un grupo incompleto no puede iniciar la expedición."
        )
    counts = {
        role: sum(1 for member in members if member["role"] == role)
        for role in ("tank", "healer", "damage", "support")
    }
    if counts["tank"] < DUNGEON_REQUIRED_ROLES["tank"]:
        raise ValueError("Falta un Tanque. Sin alguien que sostenga la amenaza, los enemigos acabarán con el grupo.")
    if counts["healer"] < DUNGEON_REQUIRED_ROLES["healer"]:
        raise ValueError("Falta un Sanador. La expedición exige curación para mantener vivo al grupo.")
    return counts


def _dps_composition_penalty(role_counts: dict[str, int]) -> tuple[int, float, float]:
    """Devuelve DPS que faltan, multiplicador de daño y multiplicador de vida enemiga."""
    shortfall = max(0, DUNGEON_RECOMMENDED_DAMAGE - int(role_counts.get("damage", 0)))
    damage_multipliers = (1.0, 0.88, 0.72, 0.58)
    enemy_hp_multipliers = (1.0, 1.05, 1.15, 1.25)
    index = min(shortfall, len(damage_multipliers) - 1)
    return shortfall, damage_multipliers[index], enemy_hp_multipliers[index]


def _profile_for_expedition(db: Any, character: dict) -> dict:
    profile = player_profile(db, character)
    ranks = {
        row["talent_id"]: int(row["rank"])
        for row in db.get_character_talents(character["id"], "expedition")
    }
    effects = calculate_expedition_talent_effects(character["class_id"], ranks)
    damage_bonus = max(0.0, effects.get("expedition_damage_pct", 0.0))
    support_bonus = max(0.0, effects.get("expedition_support_pct", 0.0))
    survival_bonus = max(0.0, effects.get("expedition_survival_pct", 0.0))
    boss_bonus = max(0.0, effects.get("expedition_boss_pct", 0.0))
    profile = dict(profile)
    profile["attack"] = max(1, int(round(profile["attack"] * (1 + damage_bonus))))
    profile["defense"] = max(0, int(round(profile["defense"] * (1 + support_bonus + survival_bonus))))
    profile["expedition_healing_pct"] = max(0.0, effects.get("expedition_healing_pct", 0.0))
    profile["expedition_recovery_pct"] = max(0.0, effects.get("expedition_recovery_pct", 0.0))
    profile["expedition_loot_pct"] = max(0.0, effects.get("expedition_loot_pct", 0.0))
    profile["expedition_boss_pct"] = boss_bonus
    profile["expedition_effects"] = effects
    return profile


def simulate_dungeon(
    db: Any,
    character_ids: list[int],
    dungeon_id: str,
    difficulty: str = "normal",
    seed: int = 0,
) -> dict[str, Any]:
    """Simula una expedición sin escribir progreso ni entregar recompensas.

    La función devuelve un informe y recompensas calculadas. La persistencia y
    liquidación deben realizarse en una transacción separada e idempotente.
    """
    if dungeon_id not in DUNGEONS or difficulty not in DUNGEON_DIFFICULTIES:
        raise ValueError("Mazmorra o dificultad inexistente.")
    ids = [int(value) for value in character_ids]
    if len(ids) != DUNGEON_PARTY_SIZE or len(set(ids)) != len(ids):
        raise ValueError(f"La mazmorra requiere exactamente {DUNGEON_PARTY_SIZE} personajes distintos.")
    dungeon = DUNGEONS[dungeon_id]
    mode = DUNGEON_DIFFICULTIES[difficulty]
    members = []
    with db.connection() as conn:
        characters_by_id = {
            int(row["id"]): dict(row)
            for row in conn.execute(
                f"SELECT * FROM characters WHERE id IN ({','.join('?' for _ in ids)})",
                ids,
            ).fetchall()
        }
        configured_roles = {
            int(row["character_id"]): str(row["role"])
            for row in conn.execute(
                f"""SELECT gm.character_id,gm.role
                    FROM game_group_members gm
                    JOIN game_groups g ON g.id=gm.group_id
                    WHERE g.status='active'
                      AND gm.character_id IN ({','.join('?' for _ in ids)})""",
                ids,
            ).fetchall()
        }
    for character_id in ids:
        character = characters_by_id.get(character_id)
        if not character:
            raise ValueError("Uno de los personajes no existe.")
        level = int(character["level"])
        required_level = max(int(dungeon["min_level"]), int(mode["min_level"]))
        maximum_level = int(dungeon["max_level"])
        if level < required_level or level > maximum_level:
            if level < required_level:
                reason = f"requiere nivel mínimo {required_level}"
            else:
                reason = f"solo admite personajes hasta nivel {maximum_level}"
            raise ValueError(f"{dungeon['name']} ({mode['name']}) {reason}.")
        stats = db.get_character_stats(character_id)
        if not stats or int(stats["hp"]) <= 0:
            raise ValueError(f"{character['name']} no tiene salud suficiente para iniciar.")
        profile = _profile_for_expedition(db, character)
        members.append({
            "character_id": character_id,
            "name": character["name"],
            "level": int(character["level"]),
            "class_id": character["class_id"],
            "role": (
                configured_roles.get(character_id)
                if configured_roles.get(character_id) in get_class_group_roles(character["class_id"])
                else _role_for_class(character["class_id"])
            ),
            "hp": int(stats["hp"]),
            "max_hp": int(profile["max_hp"]),
            "profile": profile,
            "damage_done": 0,
            "healing_done": 0,
            "knocked_out": False,
        })

    role_counts = _validate_party_roles(members)
    # La composición ideal de cinco es 1 Tanque + 1 Sanador + 3 DPS.
    # Cada DPS que falta reduce el daño y alarga la pelea; nunca se bloquea
    # por ausencia de DPS, pero la penalización crece con cada puesto vacío.
    dps_shortfall, party_damage_multiplier, enemy_hp_multiplier = _dps_composition_penalty(role_counts)
    missing_dps = dps_shortfall > 0

    rng_state = random.getstate()
    random.seed(int(seed))
    report = []
    total_xp = total_gold = 0
    success = True
    try:
        for enemy_id in dungeon["encounters"]:
            base_enemy = ENEMIES.get(enemy_id)
            if not base_enemy:
                raise ValueError(f"El encuentro {enemy_id} no existe.")
            enemy = dict(base_enemy)
            enemy["hp"] = max(1, int(int(enemy["hp"]) * float(mode["hp_multiplier"]) * enemy_hp_multiplier))
            enemy["attack"] = max(1, int(int(enemy["attack"]) * float(mode["attack_multiplier"])))
            enemy["defense"] = max(0, int(int(enemy["defense"]) * float(mode["defense_multiplier"])))
            is_boss = enemy.get("rank") == "boss" or enemy_id == dungeon["boss_id"]
            encounter_log = []
            enemy_hp = int(enemy["hp"])
            defeated = False

            for round_number in range(1, MAX_ENCOUNTER_ROUNDS + 1):
                alive = [member for member in members if member["hp"] > 0]
                if not alive:
                    break
                tank = next((member for member in alive if member["role"] == "tank"), None)
                target = tank or min(alive, key=lambda member: member["hp"] / max(1, member["max_hp"]))
                for member in alive:
                    if enemy_hp <= 0:
                        break
                    profile = dict(member["profile"])
                    if is_boss and profile.get("expedition_boss_pct"):
                        profile["attack"] = int(
                            profile["attack"] * (1 + float(profile["expedition_boss_pct"]))
                        )
                    abilities = profile.get("abilities", [])
                    ready_abilities = [
                        ability for ability in abilities
                        if (round_number - 1) % max(1, int(ability.get("cooldown", 3))) == 0
                    ]
                    lowest_ally = min(
                        alive,
                        key=lambda candidate: candidate["hp"] / max(1, candidate["max_hp"]),
                    )
                    usable = [
                        ability for ability in ready_abilities
                        if ability.get("heal", 0) > 0
                        and (
                            (member["role"] == "healer"
                             and lowest_ally["hp"] < lowest_ally["max_hp"] * 0.82)
                            or member["hp"] < member["max_hp"] * 0.65
                        )
                    ]
                    if usable:
                        action = max(usable, key=lambda ability: ability.get("heal", 0))["id"]
                    elif ready_abilities:
                        action = max(ready_abilities, key=lambda ability: ability.get("multiplier", 1))["id"]
                    else:
                        action = "attack"
                    ability_by_id = {ability["id"]: ability for ability in abilities}
                    selected_ability = ability_by_id.get(action)
                    turn_profile = dict(profile)
                    turn_profile["attack"] = max(
                        1, int(round(int(profile["attack"]) * party_damage_multiplier))
                    )
                    if member["role"] == "healer" and selected_ability and selected_ability.get("heal", 0) > 0:
                        # El sanador transfiere la curación al aliado más herido
                        # en vez de consumirla solo sobre sí mismo.
                        turn_profile["abilities"] = [
                            {**ability, "heal": 0} for ability in abilities
                        ]
                    elif profile.get("expedition_healing_pct"):
                        turn_profile["abilities"] = [
                            {
                                **ability,
                                "heal": int(
                                    int(ability.get("heal", 0))
                                    * (1 + float(profile["expedition_healing_pct"]))
                                ),
                            }
                            for ability in abilities
                        ]
                    # El enemigo golpea al objetivo de amenaza una vez por ronda.
                    # Los demás héroes realizan su acción sin recibir un segundo ataque.
                    enemy_for_turn = dict(enemy)
                    if member["character_id"] != target["character_id"]:
                        enemy_for_turn["attack"] = 0
                    turn = resolve_turn(
                        {
                            "round": round_number,
                            "player_hp": int(member["hp"]),
                            "enemy_hp": enemy_hp,
                        },
                        enemy_for_turn,
                        turn_profile,
                        action,
                    )
                    damage = max(0, enemy_hp - int(turn["enemy_hp"]))
                    member["damage_done"] += damage
                    member["hp"] = int(turn["player_hp"])
                    enemy_hp = int(turn["enemy_hp"])
                    if member["role"] == "healer" and selected_ability and selected_ability.get("heal", 0) > 0:
                        wounded = [
                            candidate for candidate in members if candidate["hp"] > 0
                        ]
                        if wounded:
                            target_ally = min(
                                wounded,
                                key=lambda candidate: candidate["hp"] / max(1, candidate["max_hp"]),
                            )
                            talent_effects = profile.get("talent_effects", {})
                            racial_effects = profile.get("racial_effects", {})
                            heal = int(
                                int(selected_ability.get("heal", 0))
                                * (
                                    1
                                    + float(talent_effects.get("healing_pct", 0))
                                    + float(racial_effects.get("healing_bonus_pct", 0))
                                    + float(profile.get("expedition_healing_pct", 0))
                                )
                                + float(talent_effects.get("healing_flat", 0))
                            )
                            actual_heal = min(
                                max(0, target_ally["max_hp"] - target_ally["hp"]),
                                max(0, heal),
                            )
                            target_ally["hp"] += actual_heal
                            member["healing_done"] += actual_heal
                    if member["hp"] <= 0:
                        member["knocked_out"] = True
                    if enemy_hp <= 0:
                        defeated = True
                        break
                if defeated:
                    break
                if not any(member["hp"] > 0 for member in members):
                    break

            if not defeated:
                success = False
                report.append({
                    "enemy_id": enemy_id,
                    "enemy_name": enemy["name"],
                    "rank": enemy.get("rank", "normal"),
                    "outcome": "failed",
                    "rounds": round_number,
                    "remaining_hp": enemy_hp,
                })
                break

            encounter_xp = max(1, int(int(base_enemy.get("xp", 0)) * float(mode["reward_multiplier"])))
            encounter_gold = max(1, int(int(base_enemy.get("gold", 0)) * float(mode["reward_multiplier"])))
            total_xp += encounter_xp
            total_gold += encounter_gold
            report.append({
                "enemy_id": enemy_id,
                "enemy_name": enemy["name"],
                "rank": enemy.get("rank", "normal"),
                "outcome": "won",
                "rounds": round_number,
                "xp": encounter_xp,
                "gold": encounter_gold,
            })
            for member in members:
                if member["hp"] > 0:
                    recovery = 0.10 + float(member["profile"].get("expedition_recovery_pct", 0.0))
                    member["hp"] = min(
                        member["max_hp"],
                        member["hp"] + max(1, int(member["max_hp"] * recovery)),
                    )

        share = PARTY_XP_SHARES[len(members)]
        rewards = []
        for member in members:
            item_reward = None
            if success:
                boss = ENEMIES[dungeon["boss_id"]]
                loot_bonus = min(0.15, float(member["profile"].get("expedition_loot_pct", 0.0)))
                loot_table = dict(boss)
                drops = [
                    (item_id, min(0.95, chance * (1 + loot_bonus)))
                    for item_id, chance in boss.get("drops", [])
                ]
                midpoint = (int(dungeon["min_level"]) + int(dungeon["max_level"])) // 2
                gear_tier = 1 if midpoint < 15 else 2 if midpoint < 25 else 3 if midpoint < 35 else 4
                for gear_id in NORMAL_DUNGEON_GEAR_SETS.get(gear_tier, []):
                    gear_item = get_item(gear_id)
                    if gear_item and int(gear_item["level"]) <= int(dungeon["max_level"]):
                        drops.append((gear_id, 0.025))
                loot_table["drops"] = drops
                item_reward = roll_drop(loot_table)
            rewards.append({
                "character_id": member["character_id"],
                "xp": max(0, int(total_xp * share)) if success else 0,
                "gold": max(0, int(total_gold * share)) if success else 0,
                "item_id": item_reward,
                "hp_remaining": max(0, int(member["hp"])),
                "damage_done": int(member["damage_done"]),
                "healing_done": int(member["healing_done"]),
                "role": member["role"],
            })
    finally:
        random.setstate(rng_state)

    return {
        "dungeon_id": dungeon_id,
        "dungeon_name": dungeon["name"],
        "difficulty": difficulty,
        "difficulty_name": mode["name"],
        "success": success,
        "party_size": len(members),
        "party_roles": role_counts,
        "missing_dps": missing_dps,
        "dps_shortfall": dps_shortfall,
        "party_damage_multiplier": party_damage_multiplier,
        "enemy_hp_multiplier": enemy_hp_multiplier,
        "composition_warning": (f"Faltan {dps_shortfall} DPS: daño del grupo x{party_damage_multiplier:.0%} y salud enemiga x{enemy_hp_multiplier:.0%}." if missing_dps else None),
        "encounters": report,
        "rewards": rewards,
        "seed": int(seed),
    }
