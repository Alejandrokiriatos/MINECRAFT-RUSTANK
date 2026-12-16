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

# Crecimiento base por nivel. Es la única fuente para la base de datos y la
# simulación de balance; cambiar estos valores exige medir el juego real.
BASE_MAX_HP = 100
BASE_ATTACK = 10
BASE_DEFENSE = 3
MAX_HP_GROWTH_PER_LEVEL = 18
ATTACK_GROWTH_PER_LEVEL = 2
DEFENSE_GROWTH_PER_LEVEL = 1


def growth_for_levels(levels: int) -> tuple[int, int, int]:
    """(salud máxima, ataque, defensa) ganados por ``levels`` niveles."""
    safe_levels = max(0, int(levels))
    return (
        safe_levels * MAX_HP_GROWTH_PER_LEVEL,
        safe_levels * ATTACK_GROWTH_PER_LEVEL,
        safe_levels * DEFENSE_GROWTH_PER_LEVEL,
    )


def base_stats_for_level(level: int) -> dict[str, int]:
    """Atributos base sin equipo para un nivel jugable."""
    safe_level = max(1, int(level))
    hp_gain, attack_gain, defense_gain = growth_for_levels(safe_level - 1)
    max_hp = BASE_MAX_HP + hp_gain
    return {
        "hp": max_hp,
        "max_hp": max_hp,
        "attack": BASE_ATTACK + attack_gain,
        "defense": BASE_DEFENSE + defense_gain,
    }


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


def total_xp_to_reach_level(level: int) -> int:
    """XP acumulada desde nivel 1 hasta ``level`` con la curva vigente.

    El dominio jugable es 1–40; valores fuera de ese rango se recortan al
    límite actual para no presentar niveles 41–60 como disponibles.
    """
    target_level = max(1, min(MAX_CHARACTER_LEVEL, int(level)))
    return sum(xp_to_next_level(current) for current in range(1, target_level))


def apply_experience(level: int, current_xp: int, gained_xp: int) -> tuple[int, int]:
    """Aplica XP sin superar el límite jugable ni rebajar personajes legados."""
    requested_level = max(1, int(level))
    xp = max(0, int(current_xp)) + max(0, int(gained_xp))
    if requested_level > MAX_CHARACTER_LEVEL:
        # Un personaje anterior al límite actual conserva su nivel; acumula
        # XP, pero no sigue subiendo hasta que exista contenido 41–60.
        return requested_level, xp
    current_level = requested_level
    while current_level < MAX_CHARACTER_LEVEL:
        needed = xp_to_next_level(current_level)
        if xp < needed:
            break
        xp -= needed
        current_level += 1
    return current_level, xp
