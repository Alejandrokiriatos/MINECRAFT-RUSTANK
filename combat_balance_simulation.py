"""Auditoría Monte Carlo del combate usando el motor real de GAME ANK.

No escribe en SQLite ni modifica recompensas. La carga completa representa el
mejor objeto conocido por ranura con fuente desbloqueada hasta ese nivel; no
es una promesa de que un jugador medio posea todas esas piezas.
"""
from __future__ import annotations

import argparse
import random
import re
from collections import defaultdict
from typing import Any

from ability_data import CLASS_ABILITIES
from combat_data import ENEMIES, available_enemies
from combat_engine import player_profile, resolve_turn
from item_data import (
    ITEMS,
    SLOTS,
    get_item,
    get_starter_items_for_class,
)
from quest_data import QUESTS


LEVEL_CHECKPOINTS = (1, 5, 10, 15, 20, 25, 30, 35, 40)
NEUTRAL_RACE_ID = "combat_simulation_neutral"


class _SimulationProfileSource:
    """Fuente de solo lectura para construir el mismo perfil que usa el combate."""

    def __init__(self, equipment_ids: list[str]) -> None:
        self._equipment = [{"item_id": item_id} for item_id in equipment_ids]

    def get_equipment(self, character_id: int) -> list[dict[str, str]]:
        return list(self._equipment)

    def get_character_talents(
        self, character_id: int, branch_id: str = "combat"
    ) -> list[dict[str, Any]]:
        return []


def _best_item_per_slot(item_ids: set[str] | list[str], level: int) -> list[str]:
    best: dict[str, tuple[tuple[int, int, int, str], str]] = {}
    for item_id in sorted(set(item_ids)):
        item = get_item(item_id)
        if not item or int(item["level"]) > level:
            continue
        slot = str(item["slot"])
        score = (
            int(item.get("attack", 0)) + int(item.get("defense", 0)),
            int(item.get("attack", 0)),
            int(item.get("defense", 0)),
            item_id,
        )
        if slot not in best or score > best[slot][0]:
            best[slot] = (score, item_id)
    return [best[slot][1] for slot in SLOTS if slot in best]


def _earliest_enemy_level(enemy_id: str) -> int:
    """Primer nivel en el que el enemigo aparece en los encuentros de su región."""
    for player_level in range(1, 41):
        if any(
            available_id == enemy_id
            for available_id, _enemy in available_enemies(player_level)
        ):
            return player_level
    return 41


def _quest_unlock_level(
    quest_id: str,
    memo: dict[str, int] | None = None,
    visiting: set[str] | None = None,
) -> int:
    """Nivel mínimo teórico de una misión, respetando prerrequisitos y enemigo."""
    memo = memo if memo is not None else {}
    visiting = visiting if visiting is not None else set()
    if quest_id in memo:
        return memo[quest_id]
    quest = QUESTS.get(quest_id)
    if not quest or quest_id in visiting:
        return 41
    visiting.add(quest_id)
    unlock_level = int(quest.get("level", 1))
    for prerequisite in quest.get("prerequisites", []):
        unlock_level = max(
            unlock_level,
            _quest_unlock_level(prerequisite, memo, visiting),
        )
    if quest.get("type") == "hunt" and quest.get("enemy_id"):
        unlock_level = max(
            unlock_level,
            _earliest_enemy_level(str(quest["enemy_id"])),
        )
    visiting.remove(quest_id)
    memo[quest_id] = unlock_level
    return unlock_level


def _quest_reward_item_ids(level: int) -> set[str]:
    """Equipo garantizado al empezar ``level``.

    Solo cuentan misiones desbloqueadas en niveles anteriores. Incluir las
    del mismo nivel sería circular: el perfil podría equipar antes del
    combate la recompensa que entrega ese propio tramo. Es una cota
    conservadora, no todo lo obtenible dentro del nivel.
    """
    memo: dict[str, int] = {}
    item_ids: set[str] = set()
    for quest_id, quest in QUESTS.items():
        if _quest_unlock_level(quest_id, memo) < level:
            item_ids.update(quest.get("items", []))
    return item_ids


def _reachable_item_ids(level: int, class_id: str) -> set[str]:
    item_ids = set(get_starter_items_for_class(class_id))
    item_ids.update(_quest_reward_item_ids(level))
    # Solo cuentan los enemigos que el personaje puede encontrar en su
    # región y rango actuales. Incluir todas las regiones por nivel permitiría
    # equipar drops de zonas anteriores a las que el juego ya no da acceso libre.
    for _enemy_id, enemy in available_enemies(level):
        item_ids.update(item_id for item_id, _chance in enemy.get("drops", []))
    return item_ids


def _best_partial_loadout(best_items: list[str], piece_count: int) -> list[str]:
    """Elige las mejores N ranuras del conjunto disponible y conserva su orden."""
    ranked = sorted(
        best_items,
        key=lambda item_id: (
            int(get_item(item_id).get("attack", 0))
            + int(get_item(item_id).get("defense", 0)),
            int(get_item(item_id).get("attack", 0)),
            int(get_item(item_id).get("defense", 0)),
            item_id,
        ),
        reverse=True,
    )
    selected = set(ranked[:max(0, int(piece_count))])
    return [item_id for item_id in best_items if item_id in selected]


def build_loadouts(level: int, class_id: str) -> dict[str, list[str]]:
    """Compara vacío, kit real, equipo parcial y techo disponible por nivel."""
    starter_items = get_starter_items_for_class(class_id)
    starter = _best_item_per_slot(starter_items, level)
    mission_item_ids = set(starter_items) | _quest_reward_item_ids(level)
    mission_rewards = _best_item_per_slot(mission_item_ids, level)
    best = _best_item_per_slot(_reachable_item_ids(level, class_id), level)
    return {
        "sin_equipo": [],
        "kit_inicial": starter,
        "recompensas_mision": mission_rewards,
        "mejor_parcial_3": _best_partial_loadout(best, 3),
        "mejor_parcial_6": _best_partial_loadout(best, 6),
        "mejor_disponible": best,
    }


def _build_profile(class_id: str, level: int, equipment_ids: list[str]) -> dict:
    max_hp = 100 + 18 * (level - 1)
    stats = {
        "hp": max_hp,
        "max_hp": max_hp,
        "attack": 10 + 2 * (level - 1),
        "defense": 3 + (level - 1),
    }
    character = {
        "id": 1,
        "class_id": class_id,
        "level": level,
        "race_id": NEUTRAL_RACE_ID,
    }
    profile = player_profile(
        _SimulationProfileSource(equipment_ids), character, stats=stats
    )
    # Se aísla el balance de clase; las pasivas raciales se auditan aparte.
    profile["racial_effects"] = {}
    return profile


def choose_simulation_action(
    battle: dict, enemy: dict, profile: dict
) -> str:
    """Política heurística explícita: daño, curación útil y escudo."""
    round_number = int(battle["round"])
    hp = int(battle["player_hp"])
    max_hp = max(1, int(profile["max_hp"]))
    health_ratio = hp / max_hp
    missing_hp = max(0, max_hp - hp)

    basic_damage = max(
        1,
        int(profile["attack"]) + 1 - int(enemy.get("defense", 0)),
    )
    best_action = "attack"
    best_score = float(basic_damage)

    if health_ratio <= 0.35:
        heal_weight, shield_weight = 2.2, 0.85
    elif health_ratio <= 0.60:
        heal_weight, shield_weight = 1.6, 0.65
    elif health_ratio <= 0.80:
        heal_weight, shield_weight = 0.9, 0.40
    else:
        heal_weight, shield_weight = 0.20, 0.15

    for ability in profile.get("abilities", []):
        cooldown = max(1, int(ability.get("cooldown", 3)))
        if (round_number - 1) % cooldown != 0:
            continue
        pierce = max(0, int(ability.get("pierce", 0)))
        enemy_defense = max(0, int(enemy.get("defense", 0)) - pierce)
        expected_damage = max(
            1,
            int(int(profile["attack"]) * float(ability["multiplier"]))
            + 1
            - enemy_defense,
        )
        useful_heal = min(missing_hp, max(0, int(ability.get("heal", 0))))
        shield = max(0, int(ability.get("shield", 0)))
        score = (
            expected_damage
            + useful_heal * heal_weight
            + shield * shield_weight
        )
        if score > best_score:
            best_score = score
            best_action = str(ability["id"])
    return best_action


def _simulate_battle(
    profile: dict,
    enemy: dict,
    *,
    seed: int,
    max_rounds: int,
    initial_hp: int | None = None,
) -> dict[str, Any]:
    old_random_state = random.getstate()
    random.seed(seed)
    try:
        max_hp = max(1, int(profile["max_hp"]))
        starting_hp = (
            max_hp
            if initial_hp is None
            else max(0, min(max_hp, int(initial_hp)))
        )
        battle = {
            "round": 1,
            "player_hp": starting_hp,
            "enemy_hp": int(enemy["hp"]),
        }
        total_recovered = 0
        total_incoming_damage = 0
        for turn_number in range(1, max_rounds + 1):
            action = choose_simulation_action(battle, enemy, profile)
            result = resolve_turn(battle, enemy, profile, action)
            recovered = sum(
                int(amount)
                for amount in re.findall(
                    r"recuperas\s+(\d+)\s+de salud",
                    str(result.get("log", "")),
                    flags=re.IGNORECASE,
                )
            )
            total_recovered += recovered
            incoming = re.search(
                r"te causa\s+(\d+)\s+de daño",
                str(result.get("log", "")),
                flags=re.IGNORECASE,
            )
            if incoming:
                total_incoming_damage += int(incoming.group(1))
            outcome = str(result["outcome"])
            if outcome != "active":
                hp_pct = (
                    100.0 * int(result["player_hp"]) / int(profile["max_hp"])
                )
                return {
                    "outcome": outcome,
                    "turns": turn_number,
                    "remaining_hp_pct": hp_pct,
                    "recovered_health": total_recovered,
                    "incoming_damage": total_incoming_damage,
                }
            battle = {
                "round": int(battle["round"]) + 1,
                "player_hp": int(result["player_hp"]),
                "enemy_hp": int(result["enemy_hp"]),
            }
        return {
            "outcome": "timeout",
            "turns": max_rounds,
            "remaining_hp_pct": (
                100.0 * int(battle["player_hp"]) / int(profile["max_hp"])
            ),
            "recovered_health": total_recovered,
            "incoming_damage": total_incoming_damage,
        }
    finally:
        random.setstate(old_random_state)


def _new_bucket() -> dict[str, float]:
    return {
        "battles": 0,
        "wins": 0,
        "defeats": 0,
        "timeouts": 0,
        "turns_all": 0,
        "turns_on_wins": 0,
        "remaining_hp_pct_on_wins": 0.0,
        "healed_health": 0,
        "incoming_damage": 0,
    }


def _record(bucket: dict[str, float], result: dict[str, Any]) -> None:
    bucket["battles"] += 1
    bucket["turns_all"] += int(result["turns"])
    bucket["healed_health"] += int(result["recovered_health"])
    bucket["incoming_damage"] += int(result["incoming_damage"])
    if result["outcome"] == "won":
        bucket["wins"] += 1
        bucket["turns_on_wins"] += int(result["turns"])
        bucket["remaining_hp_pct_on_wins"] += float(
            result["remaining_hp_pct"]
        )
    elif result["outcome"] == "defeated":
        bucket["defeats"] += 1
    else:
        bucket["timeouts"] += 1


def _finish_bucket(bucket: dict[str, float]) -> dict[str, Any]:
    battles = int(bucket["battles"])
    wins = int(bucket["wins"])
    return {
        "battles": battles,
        "wins": wins,
        "defeats": int(bucket["defeats"]),
        "timeouts": int(bucket["timeouts"]),
        "win_rate_pct": round(100.0 * wins / battles, 2) if battles else 0.0,
        "avg_turns_on_wins": (
            round(bucket["turns_on_wins"] / wins, 2) if wins else None
        ),
        "avg_turns": (
            round(bucket["turns_all"] / battles, 2) if battles else None
        ),
        "avg_hp_pct_on_wins": (
            round(bucket["remaining_hp_pct_on_wins"] / wins, 2)
            if wins
            else None
        ),
        "avg_healing_per_battle": (
            round(bucket["healed_health"] / battles, 2) if battles else 0.0
        ),
        "avg_incoming_damage_per_battle": (
            round(bucket["incoming_damage"] / battles, 2) if battles else 0.0
        ),
    }


def run_combat_balance_audit(
    *,
    trials: int = 12,
    levels: tuple[int, ...] = LEVEL_CHECKPOINTS,
    class_ids: tuple[str, ...] | None = None,
    loadout_names: tuple[str, ...] | None = None,
    seed: int = 20261212,
    max_rounds: int = 200,
) -> dict[str, Any]:
    """Ejecuta encuentros disponibles por nivel, clase, equipo y semilla."""
    if trials < 1 or max_rounds < 1:
        raise ValueError("trials y max_rounds deben ser positivos")
    selected_classes = class_ids or tuple(CLASS_ABILITIES)
    overall: dict[str, dict] = defaultdict(_new_bucket)
    by_class: dict[str, dict[str, dict]] = defaultdict(
        lambda: defaultdict(_new_bucket)
    )
    scenarios: dict[tuple, dict] = defaultdict(_new_bucket)
    by_rank: dict[tuple, dict] = defaultdict(_new_bucket)
    by_class_rank: dict[tuple, dict] = defaultdict(_new_bucket)
    by_level: dict[tuple, dict] = defaultdict(_new_bucket)
    battle_seed = seed
    encounter_count = 0

    for level in levels:
        encounters = available_enemies(level)
        if not encounters:
            continue
        for class_id in selected_classes:
            if class_id not in CLASS_ABILITIES:
                raise ValueError(f"Clase no reconocida: {class_id}")
            loadouts = build_loadouts(level, class_id)
            selected_loadouts = loadout_names or tuple(loadouts)
            for loadout_name in selected_loadouts:
                if loadout_name not in loadouts:
                    raise ValueError(f"Equipo no reconocido: {loadout_name}")
                profile = _build_profile(
                    class_id, level, loadouts[loadout_name]
                )
                for enemy_id, enemy in encounters:
                    scenario_key = (
                        class_id,
                        level,
                        enemy_id,
                        loadout_name,
                        str(enemy.get("rank", "normal")),
                    )
                    for _ in range(trials):
                        result = _simulate_battle(
                            profile,
                            enemy,
                            seed=battle_seed,
                            max_rounds=max_rounds,
                        )
                        battle_seed += 1
                        _record(overall[loadout_name], result)
                        _record(by_class[class_id][loadout_name], result)
                        _record(scenarios[scenario_key], result)
                        enemy_rank = str(enemy.get("rank", "normal"))
                        _record(by_rank[(loadout_name, enemy_rank)], result)
                        _record(
                            by_class_rank[(class_id, loadout_name, enemy_rank)],
                            result,
                        )
                        _record(by_level[(loadout_name, level)], result)
                        encounter_count += 1

    weakest = []
    for key, bucket in scenarios.items():
        class_id, level, enemy_id, loadout_name, rank = key
        finished = _finish_bucket(bucket)
        weakest.append({
            "class": class_id,
            "level": level,
            "enemy_id": enemy_id,
            "rank": rank,
            "loadout": loadout_name,
            **finished,
        })
    weakest.sort(
        key=lambda row: (
            row["win_rate_pct"],
            row["avg_hp_pct_on_wins"]
            if row["avg_hp_pct_on_wins"] is not None
            else -1,
            row["avg_turns_on_wins"]
            if row["avg_turns_on_wins"] is not None
            else max_rounds,
        )
    )

    return {
        "trials": trials,
        "max_rounds": max_rounds,
        "levels": list(levels),
        "encounter_count": encounter_count,
        "by_loadout": {
            name: _finish_bucket(bucket)
            for name, bucket in overall.items()
        },
        "by_class": {
            class_id: {
                loadout_name: _finish_bucket(bucket)
                for loadout_name, bucket in loadouts.items()
            }
            for class_id, loadouts in by_class.items()
        },
        "by_rank": {
            f"{loadout_name}:{rank}": _finish_bucket(bucket)
            for (loadout_name, rank), bucket in sorted(by_rank.items())
        },
        "by_class_rank": {
            f"{class_id}:{loadout_name}:{rank}": _finish_bucket(bucket)
            for (class_id, loadout_name, rank), bucket in sorted(
                by_class_rank.items()
            )
        },
        "by_level": {
            f"{loadout_name}:nivel_{level}": _finish_bucket(bucket)
            for (loadout_name, level), bucket in sorted(by_level.items())
        },
        "weakest_scenarios": weakest[:10],
    }


def print_report(report: dict[str, Any]) -> None:
    print(
        "AUDITORÍA DE COMBATE · resolve_turn real · sin escrituras en la base"
    )
    print(
        f"Intentos por encuentro: {report['trials']} · "
        f"niveles: {','.join(map(str, report['levels']))} · "
        f"batallas simuladas: {report['encounter_count']}"
    )
    print(
        "\nEQUIPO | BATALLAS | VICTORIAS | DERROTAS | LÍMITE | "
        "VICTORIA % | TURNOS/VIC. | HP FINAL/VIC."
    )
    for name, result in report["by_loadout"].items():
        turns = result["avg_turns_on_wins"]
        hp = result["avg_hp_pct_on_wins"]
        print(
            f"{name} | {result['battles']} | {result['wins']} | "
            f"{result['defeats']} | {result['timeouts']} | "
            f"{result['win_rate_pct']:.2f}% | "
            f"{turns if turns is not None else '-'} | "
            f"{hp if hp is not None else '-'}%"
        )

    print("\nRESULTADOS POR TIPO DE ENEMIGO")
    print("EQUIPO | RANGO | BATALLAS | VICTORIA % | TURNOS/VIC. | CURACIÓN/BATALLA")
    for key, result in report["by_rank"].items():
        loadout_name, rank = key.split(":", 1)
        print(
            f"{loadout_name} | {rank} | {result['battles']} | "
            f"{result['win_rate_pct']:.2f}% | "
            f"{result['avg_turns_on_wins']} | "
            f"{result['avg_healing_per_battle']}"
        )

    print("\nPROGRESIÓN POR NIVEL")
    print("EQUIPO | NIVEL | BATALLAS | VICTORIA % | TURNOS/VIC. | HP FINAL/VIC.")
    for key, result in report["by_level"].items():
        loadout_name, level_text = key.split(":nivel_", 1)
        print(
            f"{loadout_name} | {level_text} | {result['battles']} | "
            f"{result['win_rate_pct']:.2f}% | "
            f"{result['avg_turns_on_wins']} | "
            f"{result['avg_hp_pct_on_wins']}%"
        )

    print("\nCLASE | EQUIPO | NORMALES | ÉLITES | JEFES | CURACIÓN/BATALLA")
    for class_id in sorted(report["by_class"]):
        for loadout_name in (
            "sin_equipo",
            "kit_inicial",
            "mejor_parcial_3",
            "mejor_parcial_6",
            "mejor_disponible",
        ):
            if loadout_name not in report["by_class"][class_id]:
                continue
            rates = []
            for rank in ("normal", "elite", "boss"):
                key = f"{class_id}:{loadout_name}:{rank}"
                rank_result = report["by_class_rank"].get(key)
                rates.append(
                    f"{rank_result['win_rate_pct']:.2f}%"
                    if rank_result else "—"
                )
            healing = report["by_class"][class_id][loadout_name][
                "avg_healing_per_battle"
            ]
            print(
                f"{class_id} | {loadout_name} | {rates[0]} | "
                f"{rates[1]} | {rates[2]} | {healing}"
            )

    print("\nDURACIÓN MEDIA POR CLASE Y TIPO DE ENEMIGO (TURNOS)")
    print(
        "CLASE | EQUIPO | NORMALES | ÉLITES | JEFES | "
        "VICTORIA-NORMALES | VICTORIA-ÉLITES | VICTORIA-JEFES"
    )
    for class_id in sorted(report["by_class"]):
        for loadout_name in (
            "sin_equipo",
            "kit_inicial",
            "mejor_parcial_3",
            "mejor_parcial_6",
            "mejor_disponible",
        ):
            if loadout_name not in report["by_class"][class_id]:
                continue
            turns = []
            turns_on_wins = []
            for rank in ("normal", "elite", "boss"):
                key = f"{class_id}:{loadout_name}:{rank}"
                rank_result = report["by_class_rank"].get(key)
                if not rank_result:
                    turns.append("—")
                    turns_on_wins.append("—")
                    continue
                avg_turns = rank_result.get("avg_turns")
                wins_turns = rank_result.get("avg_turns_on_wins")
                turns.append(f"{avg_turns}" if avg_turns is not None else "—")
                turns_on_wins.append(
                    f"{wins_turns}" if wins_turns is not None else "—"
                )
            print(
                f"{class_id} | {loadout_name} | {turns[0]} | {turns[1]} | "
                f"{turns[2]} | {turns_on_wins[0]} | {turns_on_wins[1]} | "
                f"{turns_on_wins[2]}"
            )

    print("\nDAÑO RECIBIDO MEDIO POR COMBATE")
    for name, result in report["by_loadout"].items():
        print(
            f"{name}: {result['avg_incoming_damage_per_battle']} puntos "
            f"de daño entrante por batalla"
        )

    print("\n10 ESCENARIOS MÁS DIFÍCILES")
    for row in report["weakest_scenarios"]:
        print(
            f"{row['class']} · Nv.{row['level']} · {row['enemy_id']} "
            f"({row['rank']}) · {row['loadout']}: "
            f"{row['win_rate_pct']:.2f}% victorias, "
            f"{row['defeats']} derrotas, "
            f"{row['timeouts']} límites, "
            f"HP final {row['avg_hp_pct_on_wins']}%"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Audita el balance del motor real de combate GAME ANK."
    )
    parser.add_argument("--trials", type=int, default=12)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument("--max-rounds", type=int, default=200)
    parser.add_argument(
        "--levels",
        default=",".join(map(str, LEVEL_CHECKPOINTS)),
        help="Niveles separados por comas; por defecto 1,5,10,...,40.",
    )
    args = parser.parse_args()
    levels = tuple(int(value) for value in args.levels.split(",") if value)
    print_report(
        run_combat_balance_audit(
            trials=args.trials,
            levels=levels,
            seed=args.seed,
            max_rounds=args.max_rounds,
        )
    )


if __name__ == "__main__":
    main()
