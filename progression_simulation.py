"""Auditoría reproducible de la progresión actual y del contenido XP disponible.

Ejecuta: python progression_simulation.py
No modifica ni reemplaza la curva activa.
"""
from __future__ import annotations

from datetime import date, timedelta
import json
from typing import Any

from combat_data import ENEMIES
from daily_quest_data import build_daily_contract
from progression import (
    candidate_curve_total,
    total_xp_to_level,
)
from quest_data import QUESTS


def campaign_xp_breakdown() -> dict[str, Any]:
    """Suma XP de misiones y muertes necesarias para entregar los encargos de caza."""
    bands = ((1, 10), (11, 20), (21, 30))
    result = []
    for minimum, maximum in bands:
        group = [
            quest for quest in QUESTS.values()
            if minimum <= int(quest["level"]) <= maximum
        ]
        quest_xp = sum(int(quest.get("xp", 0)) for quest in group)
        required_kill_xp = 0
        for quest in group:
            if quest.get("type") != "hunt":
                continue
            enemy = ENEMIES.get(quest.get("enemy_id"))
            if enemy:
                required_kill_xp += int(enemy["xp"]) * int(quest.get("count", 1))
        result.append({
            "levels": f"{minimum}-{maximum}",
            "missions": len(group),
            "mission_xp": quest_xp,
            "required_kill_xp": required_kill_xp,
            "total_xp": quest_xp + required_kill_xp,
        })
    mission_xp = sum(item["mission_xp"] for item in result)
    kill_xp = sum(item["required_kill_xp"] for item in result)
    return {
        "mission_xp": mission_xp,
        "required_kill_xp": kill_xp,
        "total_campaign_xp": mission_xp + kill_xp,
        "bands": result,
    }


def daily_contract_xp_sample(
    character_level: int,
    days: int = 30,
    character_id: int = 123,
    start_day: date = date(2026, 1, 1),
) -> dict[str, Any]:
    """Simula días UTC consecutivos usando el generador real de contratos."""
    if days < 1:
        raise ValueError("La muestra debe contener al menos un día")
    gains: list[int] = []
    unavailable_days = 0
    for offset in range(days):
        day_key = (start_day + timedelta(days=offset)).isoformat()
        contract = build_daily_contract(character_level, day_key, character_id)
        if not contract:
            unavailable_days += 1
            continue
        enemy = ENEMIES.get(contract["enemy_id"])
        if not enemy:
            unavailable_days += 1
            continue
        count = int(contract["target_count"])
        scale = 0.5 if character_level >= int(enemy["level"]) + 3 else 1.0
        battle_xp_per_kill = max(1, int(int(enemy["xp"]) * scale))
        gains.append(int(contract["xp_reward"]) + battle_xp_per_kill * count)
    return {
        "level": int(character_level),
        "days_sampled": days,
        "available_days": len(gains),
        "unavailable_days": unavailable_days,
        "average_xp_per_available_day": round(sum(gains) / len(gains)) if gains else 0,
        "minimum_xp": min(gains) if gains else 0,
        "maximum_xp": max(gains) if gains else 0,
    }


def build_progression_report() -> dict[str, Any]:
    """Compara el contenido disponible con la curva actual y dos curvas candidatas."""
    milestones = (1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60)
    current = {
        str(level): total_xp_to_level(level)
        for level in milestones
    }
    campaign = campaign_xp_breakdown()
    current_thirty = total_xp_to_level(30)
    campaign["coverage_to_level_30_percent"] = round(
        campaign["total_campaign_xp"] / current_thirty * 100, 1
    ) if current_thirty else 0
    scenarios = [
        {
            "name": "moderate",
            "formula": "150 + 90*(nivel-1) + 16*(nivel-1)^2",
            "total_xp_to_60": candidate_curve_total(60, 150, 90, 16),
            "xp_to_30": candidate_curve_total(30, 150, 90, 16),
        },
        {
            "name": "longer",
            "formula": "180 + 130*(nivel-1) + 25*(nivel-1)^2",
            "total_xp_to_60": candidate_curve_total(60, 180, 130, 25),
            "xp_to_30": candidate_curve_total(30, 180, 130, 25),
        },
    ]
    daily = [
        daily_contract_xp_sample(level)
        for level in (1, 5, 10, 15, 20, 25, 30, 31, 32, 33)
    ]
    highest_enemy_level = max(int(enemy["level"]) for enemy in ENEMIES.values())
    return {
        "active_curve": "100 + 45*(nivel-1) + 8*(nivel-1)^2",
        "active_total_xp_to_60": total_xp_to_level(60),
        "active_xp_milestones": current,
        "campaign": campaign,
        "daily_contract_samples_30_days": daily,
        "highest_enemy_level_in_content": highest_enemy_level,
        "candidate_curves_not_enabled": scenarios,
        "limitations": [
            "La cadena actual y las criaturas llegan hasta nivel 30; no hay datos de XP para zonas 31–60.",
            "Los contratos diarios dejan de generar encargos cuando el rango de enemigos disponibles queda vacío.",
            "Los escenarios alternativos son comparaciones, no una curva aprobada ni activada.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(build_progression_report(), ensure_ascii=False, indent=2))
