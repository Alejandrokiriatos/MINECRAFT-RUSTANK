"""Simulación de la curva de profesiones 1-300 (calibración del diseño).

Estima acciones y tiempo activo para llegar a Maestro recolectando en nodos
de la región adecuada, con enfriamiento y desplazamiento entre nodos.
Uso: python profession_simulation.py [--trials 200]
"""
from __future__ import annotations

import argparse
import random
import statistics

from profession_data import SKILL_GAIN_CHANCE, skill_color

def simulate_one(rng: random.Random) -> tuple[int, float]:
    skill, actions = 1, 0
    while skill < 300:
        tier = min(3, (skill - 1) // 75)
        # Nodo adecuado: requisito dentro del tramo, cerca de la habilidad.
        required = min(tier * 75 + 60, max(tier * 75 + 1, skill - rng.randint(0, 20)))
        color = skill_color(skill, required)
        actions += 1
        if rng.random() < SKILL_GAIN_CHANCE[color]:
            skill += 1
    # 25 s de enfriamiento + desplazamiento/combate ocasional.
    minutes = actions * 50 / 60
    return actions, minutes / 60

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=200)
    args = parser.parse_args()
    rng = random.Random(20261217)
    results = [simulate_one(rng) for _ in range(args.trials)]
    actions = [r[0] for r in results]
    hours = [r[1] for r in results]
    print(f"Profesión 1-300: acciones media {statistics.mean(actions):.0f} "
          f"(p10 {sorted(actions)[len(actions)//10]}, "
          f"p90 {sorted(actions)[len(actions)*9//10]})")
    print(f"Tiempo activo estimado: {statistics.mean(hours):.1f} h "
          f"(banda de diseño: 9-13 h)")

if __name__ == "__main__":
    main()
