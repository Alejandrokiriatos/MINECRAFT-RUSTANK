"""Contratos rotativos diarios, deterministas por personaje y fecha UTC."""
from __future__ import annotations

from random import Random
from combat_data import available_enemies


def build_daily_contract(character_level: int, day_key: str, character_id: int) -> dict | None:
    """El mismo personaje recibe la misma encomienda durante todo el día UTC."""
    candidates = [
        (enemy_id, enemy) for enemy_id, enemy in available_enemies(character_level)
        if enemy.get("rank", "normal") != "boss"
    ]
    if not candidates:
        return None
    day_number = int(day_key.replace("-", ""))
    index = (day_number + character_id * 17) % len(candidates)
    enemy_id, enemy = candidates[index]
    rank = enemy.get("rank", "normal")
    count = 2 if rank == "normal" else 1
    xp_reward = max(15, int(enemy["xp"] * count * 0.5))
    gold_reward = max(5, int(enemy["gold"] * count))
    # El contrato puede incluir una pieza del enemigo; la probabilidad respeta
    # su tabla de botín y se decide una sola vez al asignarlo.
    rng = Random(f"{day_key}:{character_id}:{enemy_id}:daily")
    drops = list(enemy.get("drops", []))
    total_chance = sum(float(chance) for _, chance in drops)
    weighted = [(item_id, float(chance)) for item_id, chance in drops]
    if total_chance < 1:
        weighted.append((None, 1 - total_chance))
    item_reward = rng.choices(
        [item_id for item_id, _ in weighted],
        weights=[chance for _, chance in weighted],
        k=1,
    )[0] if weighted else None
    return {
        "quest_id": f"daily_{enemy_id}",
        "enemy_id": enemy_id,
        "target_count": count,
        "xp_reward": xp_reward,
        "gold_reward": gold_reward,
        "item_reward": item_reward,
    }
