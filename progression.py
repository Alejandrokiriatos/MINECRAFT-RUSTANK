"""Curva central de experiencia para GAME ANK.

La franja de niveles 5–15 requiere más juego que la curva de prototipo anterior.
El ajuste se mantiene en un único punto para que combate, misiones, contratos y
futuras mazmorras compartan exactamente las mismas reglas.
"""
from __future__ import annotations

from game_data import MAX_CHARACTER_LEVEL

SLOW_LEVEL_START = 5
SLOW_LEVEL_END = 15
SLOW_LEVEL_MULTIPLIER = 1.70
RECOVERY_END_LEVEL = 20


def base_xp_to_next_level(level: int) -> int:
    """Curva histórica del prototipo, conservada como base de comparación."""
    safe_level = max(1, int(level))
    return 100 + (safe_level - 1) * 45 + (safe_level - 1) ** 2 * 8


def xp_multiplier(level: int) -> float:
    """Aumenta el coste entre 5–15 y lo normaliza gradualmente hasta nivel 20."""
    safe_level = max(1, int(level))
    if safe_level < SLOW_LEVEL_START:
        return 1.0
    if safe_level <= SLOW_LEVEL_END:
        return SLOW_LEVEL_MULTIPLIER
    if safe_level >= RECOVERY_END_LEVEL:
        return 1.0
    span = RECOVERY_END_LEVEL - SLOW_LEVEL_END
    progress = (safe_level - SLOW_LEVEL_END) / span
    return SLOW_LEVEL_MULTIPLIER - (SLOW_LEVEL_MULTIPLIER - 1.0) * progress


def xp_to_next_level(level: int) -> int:
    """XP necesaria para avanzar desde el nivel indicado."""
    base = base_xp_to_next_level(level)
    return max(base, int(base * xp_multiplier(level) + 0.5))


def apply_experience(level: int, current_xp: int, gained_xp: int) -> tuple[int, int]:
    """Aplica XP y niveles sin superar el límite jugable configurado."""
    current_level = max(1, min(MAX_CHARACTER_LEVEL, int(level)))
    xp = max(0, int(current_xp)) + max(0, int(gained_xp))
    while current_level < MAX_CHARACTER_LEVEL:
        needed = xp_to_next_level(current_level)
        if xp < needed:
            break
        xp -= needed
        current_level += 1
    return current_level, xp
