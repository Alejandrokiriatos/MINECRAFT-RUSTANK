"""Simulador automático y reproducible de mazmorras para GAME ANK."""
from __future__ import annotations

import random
from typing import Any

from combat_data import ENEMIES
from combat_engine import player_profile, resolve_turn, roll_drop
from dungeon_data import DUNGEONS, DUNGEON_DIFFICULTIES
from talent_data import calculate_expedition_talent_effects

MAX_DUNGEON_PARTY = 5
MAX_ENCOUNTER_ROUNDS = 35
PARTY_XP_SHARES = {1: 1.0, 2: 0.9, 3: 0.8, 4: 0.7, 5: 0.6}


def _role_for_class(class_id: str) -> str:
    if class_id in {"bastion", "juramentado", "sepulcral"}:
        return "tank"
    if class_id in {"luminar", "guardaverde"}:
        return "healer"
    if class_id in {"tempestario", "vinculador"}:
        return "support"
    return "damage"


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
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("La compañía debe tener cinco personajes distintos.")
    if len(ids) != MAX_DUNGEON_PARTY:
        raise ValueError("La mazmorra exige exactamente cinco jugadores; no se puede entrar con menos.")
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
        group_roles = {
            int(row["character_id"]): str(row["role"])
            for row in conn.execute(
                f"SELECT character_id,role FROM game_group_members WHERE character_id IN ({','.join('?' for _ in ids)})",
                ids,
            ).fetchall()
        }
    for character_id in ids:
        character = characters_by_id.get(character_id)
        if not character:
            raise ValueError("Uno de los personajes no existe.")
        if int(character["level"]) < max(int(dungeon["min_level"]), int(mode["min_level"])):
            raise ValueError(
                f"{dungeon['name']} ({mode['name']}) requiere nivel "
                f"{max(int(dungeon['min_level']), int(mode['min_level']))}."
            )
        stats = db.get_character_stats(character_id)
        if not stats or int(stats["hp"]) <= 0:
            raise ValueError(f"{character['name']} no tiene salud suficiente para iniciar.")
        profile = _profile_for_expedition(db, character)
        members.append({
            "character_id": character_id,
            "name": character["name"],
            "level": int(character["level"]),
            "class_id": character["class_id"],
            "role": group_roles.get(character_id) or _role_for_class(character["class_id"]),
            "hp": int(stats["hp"]),
            "max_hp": int(profile["max_hp"]),
            "profile": profile,
            "damage_done": 0,
            "damage_taken": 0,
            "healing_done": 0,
            "knocked_out": False,
        })

    role_classes = {
        "tank": {"bastion", "juramentado", "sepulcral"},
        "healer": {"luminar", "guardaverde"},
        "support": {"tempestario", "vinculador", "guardaverde", "juramentado"},
        "damage": {"bastion", "juramentado", "rastreador", "duelista", "luminar",
                   "tempestario", "arcanista", "vinculador", "guardaverde", "sepulcral"},
    }
    for member in members:
        if member["class_id"] not in role_classes.get(member["role"], set()):
            raise ValueError(
                f"La clase de {member['name']} no puede cumplir el rol {member['role']}."
            )
    role_counts = {
        role: sum(1 for member in members if member["role"] == role)
        for role in ("tank", "healer", "damage", "support")
    }
    if role_counts["tank"] < 1:
        raise ValueError("Falta un Tanque. Sin alguien que aguante la amenaza, el grupo no puede iniciar.")
    if role_counts["healer"] < 1:
        raise ValueError("Falta un Sanador. La compañía necesita curación para sobrevivir.")
    damage_count = role_counts["damage"]
    damage_modifier = 0.62 if damage_count == 0 else 0.82 if damage_count == 1 else 1.0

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
            enemy["hp"] = max(1, int(int(enemy["hp"]) * float(mode["hp_multiplier"])))
            enemy["attack"] = max(1, int(int(enemy["attack"]) * float(mode["attack_multiplier"])))
            enemy["defense"] = max(0, int(int(enemy["defense"]) * float(mode["defense_multiplier"])))
            if dungeon.get("type") == "world_boss":
                enemy["hp"] = int(enemy["hp"] * 2.2)
                enemy["attack"] = int(enemy["attack"] * 1.25)
                enemy["defense"] = int(enemy["defense"] * 1.15)
            if damage_count == 0:
                enemy["hp"] = int(enemy["hp"] * 1.25)
                enemy["attack"] = int(enemy["attack"] * 1.10)
            elif damage_count == 1:
                enemy["hp"] = int(enemy["hp"] * 1.10)
            is_boss = enemy.get("rank") == "boss"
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
                    if damage_modifier < 1.0:
                        profile["attack"] = max(1, int(profile["attack"] * damage_modifier))
                    if is_boss and profile.get("expedition_boss_pct"):
                        profile["attack"] = int(
                            profile["attack"] * (1 + float(profile["expedition_boss_pct"]))
                        )
                    abilities = profile.get("abilities", [])
                    ready_abilities = [
                        ability for ability in abilities
                        if (round_number - 1) % max(1, int(ability.get("cooldown", 3))) == 0
                    ]
                    living_targets = [candidate for candidate in alive if candidate["hp"] > 0]
                    healing_target = min(
                        living_targets,
                        key=lambda candidate: candidate["hp"] / max(1, candidate["max_hp"]),
                    )
                    if member["role"] == "healer":
                        usable = [
                            ability for ability in ready_abilities
                            if ability.get("heal", 0) > 0
                            and healing_target["hp"] < healing_target["max_hp"] * 0.90
                        ]
                    else:
                        usable = [
                            ability for ability in ready_abilities
                            if ability.get("heal", 0) > 0
                            and member["hp"] < member["max_hp"] * 0.65
                        ]
                    if usable:
                        action = max(usable, key=lambda ability: ability.get("heal", 0))["id"]
                    elif ready_abilities:
                        action = max(ready_abilities, key=lambda ability: ability.get("multiplier", 1))["id"]
                    else:
                        action = "attack"
                    ability_by_id = {ability["id"]: ability for ability in abilities}
                    ally_heal = 0
                    ally_heal_target = None
                    if member["role"] == "healer" and action in ability_by_id:
                        selected = ability_by_id[action]
                        if int(selected.get("heal", 0)) > 0 and healing_target["hp"] < healing_target["max_hp"] * 0.90:
                            ally_heal_target = healing_target
                            ally_heal = int(
                                int(selected.get("heal", 0))
                                * (1 + float(profile.get("expedition_healing_pct", 0.0)))
                            )
                            # La curación se aplica al aliado elegido, no se duplica sobre el sanador.
                            profile["abilities"] = [
                                {**ability, "heal": 0} if ability["id"] == action else ability
                                for ability in abilities
                            ]
                    elif action in ability_by_id and profile.get("expedition_healing_pct"):
                        profile["abilities"] = [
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
                    elif member["role"] == "tank":
                        profile["defense"] = max(0, int(profile["defense"] * 1.25))
                    hp_before_turn = int(member["hp"])
                    turn = resolve_turn(
                        {
                            "round": round_number,
                            "player_hp": hp_before_turn,
                            "enemy_hp": enemy_hp,
                        },
                        enemy_for_turn,
                        profile,
                        action,
                    )
                    damage = max(0, enemy_hp - int(turn["enemy_hp"]))
                    member["damage_done"] += damage
                    member["damage_taken"] += max(0, hp_before_turn - int(turn["player_hp"]))
                    member["hp"] = int(turn["player_hp"])
                    if ally_heal_target is not None and ally_heal > 0:
                        healed = min(
                            ally_heal,
                            max(0, int(ally_heal_target["max_hp"]) - int(ally_heal_target["hp"])),
                        )
                        ally_heal_target["hp"] += healed
                        member["healing_done"] = int(member.get("healing_done", 0)) + healed
                    enemy_hp = int(turn["enemy_hp"])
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
                "damage_taken": int(member.get("damage_taken", 0)),
                "healing_done": int(member.get("healing_done", 0)),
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
        "damage_modifier": damage_modifier,
        "dungeon_type": dungeon.get("type", "dungeon"),
        "encounters": report,
        "rewards": rewards,
        "seed": int(seed),
    }
