"""Roles reales por clase y validación de grupos de mazmorra."""
from __future__ import annotations

CLASS_ROLES = {
    "bastion": "tank",
    "juramentado": "tank",
    "sepulcral": "tank",
    "luminar": "healer",
    "guardaverde": "healer",
    "tempestario": "support",
    "vinculador": "support",
    "rastreador": "damage",
    "duelista": "damage",
    "arcanista": "damage",
}

ROLE_NAMES = {
    "tank": "Tanque",
    "healer": "Sanador",
    "damage": "DPS",
    "support": "Apoyo",
}


def role_for_class(class_id: str) -> str:
    return CLASS_ROLES.get(str(class_id or ""), "damage")


def analyze_party(members: list[dict]) -> dict:
    """Evalúa cinco personajes: tanque y sanador obligatorios, DPS recomendado."""
    counts = {"tank": 0, "healer": 0, "damage": 0, "support": 0}
    for member in members:
        counts[role_for_class(member.get("class_id", ""))] += 1

    issues = []
    if len(members) != 5:
        issues.append(f"Se necesitan exactamente 5 jugadores; hay {len(members)}.")
    if counts["tank"] < 1:
        issues.append("Falta un Tanque: sin él los enemigos derribarán al grupo.")
    if counts["healer"] < 1:
        issues.append("Falta un Sanador: sin curación de grupo no se puede completar la expedición.")
    if counts["damage"] < 1:
        issues.append("Se necesita al menos 1 DPS para poder derrotar a los enemigos.")

    # La composición ideal es 1 Tanque + 1 Sanador + 3 DPS.
    # Apoyo contribuye parcialmente al daño, pero no sustituye a un DPS completo.
    damage_units = counts["damage"] + counts["support"] * 0.35
    shortage = max(0.0, 3.0 - damage_units)
    damage_multiplier = max(0.55, 1.0 - shortage * 0.24)
    return {
        "ready": not issues,
        "issues": issues,
        "counts": counts,
        "damage_units": round(damage_units, 2),
        "recommended_damage_units": 3,
        "damage_multiplier": round(damage_multiplier, 3),
        "ideal": counts["tank"] >= 1 and counts["healer"] >= 1 and damage_units >= 2.9,
    }
