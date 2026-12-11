"""Reglas centrales de experiencia y crecimiento de GAME ANK.

La curva incluida sigue siendo provisional. El objetivo de este módulo es
mantener un único cálculo para misiones, combate y contratos diarios.
"""
from __future__ import annotations

MAX_LEVEL = 60

# Fórmula de prototipo: 100 + 45*(nivel-1) + 8*(nivel-1)^2.
# No es el balance final aprobado.
XP_BASE = 100
XP_LINEAR_FACTOR = 45
XP_QUADRATIC_FACTOR = 8

# Crecimiento de atributos aplicado una sola vez por nivel ganado.
HP_PER_LEVEL = 18
ATTACK_PER_LEVEL = 2
DEFENSE_PER_LEVEL = 1


def xp_required_for_next_level(level: int) -> int:
    """XP necesaria para pasar del nivel indicado al siguiente."""
    level = int(level)
    if not 1 <= level <= MAX_LEVEL:
        raise ValueError(f"El nivel debe estar entre 1 y {MAX_LEVEL}.")
    if level == MAX_LEVEL:
        return 0
    offset = level - 1
    return XP_BASE + XP_LINEAR_FACTOR * offset + XP_QUADRATIC_FACTOR * offset * offset


def add_experience(level: int, current_xp: int, gained_xp: int) -> tuple[int, int, int]:
    """Devuelve (nivel, XP restante, niveles ganados) usando una sola curva."""
    level, current_xp, gained_xp = int(level), int(current_xp), int(gained_xp)
    if not 1 <= level <= MAX_LEVEL:
        raise ValueError(f"El nivel debe estar entre 1 y {MAX_LEVEL}.")
    if current_xp < 0 or gained_xp < 0:
        raise ValueError("La experiencia no puede ser negativa.")

    xp = current_xp + gained_xp
    levels_gained = 0
    while level < MAX_LEVEL:
        required = xp_required_for_next_level(level)
        if xp < required:
            break
        xp -= required
        level += 1
        levels_gained += 1
    # Igual que la versión anterior: el nivel 60 no sube más, pero conserva XP sobrante.
    return level, xp, levels_gained


def total_xp_to_reach_level(target_level: int) -> int:
    """Total acumulado necesario desde nivel 1 para alcanzar target_level."""
    target_level = int(target_level)
    if not 1 <= target_level <= MAX_LEVEL:
        raise ValueError(f"El nivel objetivo debe estar entre 1 y {MAX_LEVEL}.")
    return sum(xp_required_for_next_level(level) for level in range(1, target_level))


def growth_for_levels(levels_gained: int) -> dict[str, int]:
    """Atributos permanentes añadidos al ganar un número de niveles."""
    levels_gained = int(levels_gained)
    if levels_gained < 0:
        raise ValueError("Los niveles ganados no pueden ser negativos.")
    return {
        "max_hp": levels_gained * HP_PER_LEVEL,
        "attack": levels_gained * ATTACK_PER_LEVEL,
        "defense": levels_gained * DEFENSE_PER_LEVEL,
    }
