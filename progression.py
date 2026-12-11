"""Reglas centrales de experiencia y progresión del personaje.

La curva actual conserva los valores que ya utilizaba el juego. Está centralizada
para que las recompensas de misiones, combate y contratos diarios no diverjan.
Los valores siguen siendo provisionales hasta completar la simulación 1–60.
"""
from __future__ import annotations

MAX_LEVEL = 60


def xp_required_for_next_level(level: int) -> int:
    """XP necesaria para pasar de este nivel al siguiente; 0 al alcanzar el tope."""
    level = int(level)
    if level < 1:
        raise ValueError("El nivel debe ser como mínimo 1")
    if level >= MAX_LEVEL:
        return 0
    step = level - 1
    return 100 + step * 45 + step * step * 8


def apply_xp(level: int, current_xp: int, gained_xp: int) -> tuple[int, int]:
    """Suma XP y procesa todos los niveles alcanzados respetando el máximo 60."""
    level = int(level)
    current_xp = int(current_xp)
    gained_xp = int(gained_xp)
    if not 1 <= level <= MAX_LEVEL:
        raise ValueError("Nivel fuera del rango 1–60")
    if current_xp < 0 or gained_xp < 0:
        raise ValueError("La experiencia no puede ser negativa")
    xp = current_xp + gained_xp
    while level < MAX_LEVEL:
        required = xp_required_for_next_level(level)
        if xp < required:
            break
        xp -= required
        level += 1
    return level, xp


def total_xp_to_level(target_level: int) -> int:
    """Experiencia acumulada necesaria para alcanzar target_level desde nivel 1."""
    target_level = int(target_level)
    if not 1 <= target_level <= MAX_LEVEL:
        raise ValueError("Nivel objetivo fuera del rango 1–60")
    return sum(xp_required_for_next_level(level) for level in range(1, target_level))


def candidate_curve_total(
    target_level: int, base: int, linear: int, quadratic: int
) -> int:
    """Evalúa una curva alternativa sin activarla en el juego."""
    target_level = int(target_level)
    if not 1 <= target_level <= MAX_LEVEL:
        raise ValueError("Nivel objetivo fuera del rango 1–60")
    if min(base, linear, quadratic) < 0:
        raise ValueError("Los coeficientes no pueden ser negativos")
    return sum(
        int(base + linear * (level - 1) + quadratic * (level - 1) ** 2)
        for level in range(1, target_level)
    )
