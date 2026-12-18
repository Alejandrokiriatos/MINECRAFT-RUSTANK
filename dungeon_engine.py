"""Motor reproducible de mazmorras y jefes de mundo para grupos de cinco."""
from __future__ import annotations

import random
from typing import Any

from combat_engine import player_profile, resolve_turn, roll_drop
from dungeon_data import (
    ALL_DUNGEON_ACTIVITIES,
    DUNGEON_DIFFICULTIES,
    MAX_DUNGEON_LEVEL,
    activity_enemy,
)
from party_roles import analyze_party, role_for_class
from talent_data import calculate_expedition_talent_effects

MAX_DUNGEON_PARTY = 5
MAX_ENCOUNTER_ROUNDS = 35
PARTY_XP_SHARES = {5: 0.60}
TANK_DAMAGE_MULTIPLIER = 0.80


def _role_for_class(class_id: str) -> str:
    """Compatibilidad histórica; el rol siempre lo determina la clase."""
    return role_for_class(class_id)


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
    profile["defense"] = max(
        0, int(round(profile["defense"] * (1 + support_bonus + survival_bonus)))
    )
    profile["expedition_healing_pct"] = max(
        0.0, effects.get("expedition_healing_pct", 0.0)
    )
    profile["expedition_recovery_pct"] = max(
        0.0, effects.get("expedition_recovery_pct", 0.0)
    )
    profile["expedition_loot_pct"] = max(
        0.0, effects.get("expedition_loot_pct", 0.0)
    )
    profile["expedition_boss_pct"] = boss_bonus
    profile["expedition_effects"] = effects
    return profile


def _ready_abilities(profile: dict, round_number: int) -> list[dict]:
    return [
        ability for ability in profile.get("abilities", [])
        if (round_number - 1) % max(1, int(ability.get("cooldown", 3))) == 0
    ]


def _party_heal_target(members: list[dict]) -> dict | None:
    alive = [member for member in members if member["hp"] > 0]
    if not alive:
        return None
    target = min(alive, key=lambda member: member["hp"] / max(1, member["max_hp"]))
    return target if target["hp"] < target["max_hp"] * 0.88 else None


def simulate_dungeon(
    db: Any,
    character_ids: list[int],
    dungeon_id: str,
    difficulty: str = "normal",
    seed: int = 0,
) -> dict[str, Any]:
    """Resuelve una expedición con cinco jugadores y roles de clase reales.

    Requisitos: cinco personajes distintos, al menos un tanque, un sanador y
    un DPS. La composición ideal es 1 tanque + 1 sanador + 3 DPS. Si hay menos
    daño directo, el grupo conserva acceso pero pierde daño de forma importante.
    """
    if dungeon_id not in ALL_DUNGEON_ACTIVITIES or difficulty not in DUNGEON_DIFFICULTIES:
        raise ValueError("Mazmorra, jefe de mundo o dificultad inexistente.")
    ids = [int(value) for value in character_ids]
    if len(ids) != MAX_DUNGEON_PARTY or len(set(ids)) != len(ids):
        raise ValueError("La expedición requiere exactamente cinco personajes distintos.")

    activity = ALL_DUNGEON_ACTIVITIES[dungeon_id]
    if int(activity.get("min_level", 1)) > MAX_DUNGEON_LEVEL:
        raise ValueError("Esta expedición pertenece a una expansión futura.")
    mode = DUNGEON_DIFFICULTIES[difficulty]
    required_level = max(int(activity["min_level"]), int(mode["min_level"]))
    with db.connection() as conn:
        characters_by_id = {
            int(row["id"]): dict(row)
            for row in conn.execute(
                f"SELECT * FROM characters WHERE id IN ({','.join('?' for _ in ids)})",
                ids,
            ).fetchall()
        }

    members = []
    for character_id in ids:
        character = characters_by_id.get(character_id)
        if not character:
            raise ValueError("Uno de los personajes no existe.")
        if int(character["level"]) < required_level:
            raise ValueError(
                f"{activity['name']} ({mode['name']}) requiere nivel {required_level}."
            )
        stats = db.get_character_stats(character_id)
        if not stats or int(stats["hp"]) <= 0:
            raise ValueError(
                f"{character['name']} no tiene salud suficiente para iniciar."
            )
        profile = _profile_for_expedition(db, character)
        members.append({
            "character_id": character_id,
            "name": character["name"],
            "level": int(character["level"]),
            "class_id": character["class_id"],
            "role": role_for_class(character["class_id"]),
            "hp": int(stats["hp"]),
            "max_hp": int(profile["max_hp"]),
            "profile": profile,
            "damage_done": 0,
            "healing_done": 0,
            "knocked_out": False,
        })

    composition = analyze_party(members)
    if not composition["ready"]:
        raise ValueError("Composición de grupo insuficiente: " + " ".join(composition["issues"]))

    damage_multiplier = float(composition["damage_multiplier"])
    rng_state = random.getstate()
    random.seed(int(seed))
    report = []
    total_xp = total_gold = 0
    success = True
    try:
        for enemy_id in activity["encounters"]:
            base_enemy = activity_enemy(enemy_id)
            if not base_enemy:
                raise ValueError(f"El encuentro {enemy_id} no existe.")
            enemy = dict(base_enemy)
            enemy["hp"] = max(
                1, int(int(enemy["hp"]) * float(mode["hp_multiplier"]))
            )
            enemy["attack"] = max(
                1, int(int(enemy["attack"]) * float(mode["attack_multiplier"]))
            )
            enemy["defense"] = max(
                0, int(int(enemy["defense"]) * float(mode["defense_multiplier"]))
            )
            is_boss = enemy.get("rank") == "boss" or enemy_id == activity["boss_id"]
            enemy_hp = int(enemy["hp"])
            defeated = False
            round_number = 0

            for round_number in range(1, MAX_ENCOUNTER_ROUNDS + 1):
                alive = [member for member in members if member["hp"] > 0]
                if not alive:
                    break
                tank = next(
                    (member for member in alive if member["role"] == "tank"), None
                )
                target = tank or min(
                    alive,
                    key=lambda member: member["hp"] / max(1, member["max_hp"]),
                )

                for member in alive:
                    if enemy_hp <= 0:
                        break
                    profile = dict(member["profile"])
                    profile["attack"] = max(
                        1, int(round(profile["attack"] * damage_multiplier))
                    )
                    if is_boss and profile.get("expedition_boss_pct"):
                        profile["attack"] = int(
                            profile["attack"]
                            * (1 + float(profile["expedition_boss_pct"]))
                        )

                    ready = _ready_abilities(profile, round_number)
                    healing_target = (
                        _party_heal_target(members)
                        if member["role"] == "healer"
                        else None
                    )
                    healing_abilities = [
                        ability for ability in ready
                        if int(ability.get("heal", 0)) > 0
                    ]
                    selected_heal = (
                        max(healing_abilities, key=lambda a: int(a.get("heal", 0)))
                        if healing_target and healing_abilities
                        else None
                    )
                    if selected_heal:
                        action = selected_heal["id"]
                    else:
                        useful_self_heals = [
                            ability for ability in ready
                            if int(ability.get("heal", 0)) > 0
                            and member["hp"] < member["max_hp"] * 0.65
                        ]
                        if useful_self_heals:
                            action = max(
                                useful_self_heals,
                                key=lambda ability: int(ability.get("heal", 0)),
                            )["id"]
                        elif ready:
                            action = max(
                                ready,
                                key=lambda ability: float(ability.get("multiplier", 1)),
                            )["id"]
                        else:
                            action = "attack"

                    # El sanador cura a un aliado, no solo a sí mismo. La habilidad
                    # conserva su daño, pero su curación se aplica al objetivo real.
                    if selected_heal:
                        profile["abilities"] = [
                            {**ability, "heal": 0}
                            for ability in profile.get("abilities", [])
                        ]
                    elif profile.get("expedition_healing_pct"):
                        profile["abilities"] = [
                            {
                                **ability,
                                "heal": int(
                                    int(ability.get("heal", 0))
                                    * (1 + float(profile["expedition_healing_pct"]))
                                ),
                            }
                            for ability in profile.get("abilities", [])
                        ]

                    enemy_for_turn = dict(enemy)
                    if member["character_id"] != target["character_id"]:
                        enemy_for_turn["attack"] = 0
                        enemy_for_turn["special_attack_bonus"] = 0
                        enemy_for_turn["enrage_bonus"] = 0
                    elif member["role"] == "tank":
                        enemy_for_turn["attack"] = max(
                            1, int(enemy_for_turn["attack"] * TANK_DAMAGE_MULTIPLIER)
                        )
                        if "special_attack_bonus" in enemy_for_turn:
                            enemy_for_turn["special_attack_bonus"] = int(
                                enemy_for_turn["special_attack_bonus"]
                                * TANK_DAMAGE_MULTIPLIER
                            )
                        if "enrage_bonus" in enemy_for_turn:
                            enemy_for_turn["enrage_bonus"] = int(
                                enemy_for_turn["enrage_bonus"]
                                * TANK_DAMAGE_MULTIPLIER
                            )

                    turn = resolve_turn(
                        {
                            "round": round_number,
                            "player_hp": int(member["hp"]),
                            "enemy_hp": enemy_hp,
                        },
                        enemy_for_turn,
                        profile,
                        action,
                    )
                    damage = max(0, enemy_hp - int(turn["enemy_hp"]))
                    member["damage_done"] += damage
                    member["hp"] = int(turn["player_hp"])
                    enemy_hp = int(turn["enemy_hp"])

                    if selected_heal and healing_target:
                        heal_amount = int(
                            int(selected_heal.get("heal", 0))
                            * (1 + float(member["profile"].get("expedition_healing_pct", 0.0)))
                        )
                        actual_heal = min(
                            max(0, healing_target["max_hp"] - healing_target["hp"]),
                            max(0, heal_amount),
                        )
                        healing_target["hp"] += actual_heal
                        member["healing_done"] += actual_heal

                    if member["hp"] <= 0:
                        member["knocked_out"] = True
                    if enemy_hp <= 0:
                        defeated = True
                        break

                if defeated or not any(member["hp"] > 0 for member in members):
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

            encounter_xp = max(
                1, int(int(base_enemy.get("xp", 0)) * float(mode["reward_multiplier"]))
            )
            encounter_gold = max(
                1, int(int(base_enemy.get("gold", 0)) * float(mode["reward_multiplier"]))
            )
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
                    recovery = 0.10 + float(
                        member["profile"].get("expedition_recovery_pct", 0.0)
                    )
                    member["hp"] = min(
                        member["max_hp"],
                        member["hp"] + max(1, int(member["max_hp"] * recovery)),
                    )

        share = PARTY_XP_SHARES[5]
        rewards = []
        boss = activity_enemy(activity["boss_id"])
        for member in members:
            item_reward = None
            if success and boss:
                loot_bonus = min(
                    0.15,
                    float(member["profile"].get("expedition_loot_pct", 0.0)),
                )
                loot_table = dict(boss)
                if loot_bonus:
                    loot_table["drops"] = [
                        (item_id, min(0.95, chance * (1 + loot_bonus)))
                        for item_id, chance in boss.get("drops", [])
                    ]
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
        "dungeon_name": activity["name"],
        "difficulty": difficulty,
        "difficulty_name": mode["name"],
        "success": success,
        "party_size": len(members),
        "party_composition": composition,
        "damage_multiplier": damage_multiplier,
        "world_boss": bool(activity.get("world_boss")),
        "encounters": report,
        "rewards": rewards,
        "seed": int(seed),
    }
