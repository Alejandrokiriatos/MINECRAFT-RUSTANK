"""Catálogo activo de 40 mazmorras de grupo y jefes de mundo de GAME ANK."""
from __future__ import annotations

from combat_data import ENEMIES, available_enemies
from late_game_content import (
    LATE_GAME_DUNGEON_NAMES,
    WORLD_BOSS_ACTIVITIES,
    WORLD_BOSS_ENEMIES,
)
from dungeon_level_content import DUNGEON_CONTENT_BY_LEVEL

MAX_DUNGEON_LEVEL = 40
RECOMMENDED_PARTY = 5
DUNGEON_ENEMIES: dict[str, dict] = {}

# La Cámara Cartográfica conserva su identidad e historial. Ahora exige la
# misma composición de cinco que el resto de las mazmorras.
DUNGEONS = {
    "camera_cartografica": {
        "name": "Cámara Cartográfica",
        "icon": "🗺️",
        "description": "Una cámara enterrada bajo Aster conserva las rutas anteriores a la fractura de Ankara.",
        "min_level": 5,
        "zone": "aster",
        "recommended_party": RECOMMENDED_PARTY,
        "encounters": ["cinder_hound", "broken_herald", "chamber_sentinel"],
        "boss_id": "chamber_sentinel",
    },
}


def _base_enemy_for_level(level: int) -> tuple[str, dict]:
    """Escoge una criatura normal de la franja del personaje, sin adelantar niveles."""
    candidates = [
        (enemy_id, enemy)
        for enemy_id, enemy in available_enemies(level)
        if enemy.get("rank", "normal") == "normal"
        and int(enemy.get("level", 1)) <= level
    ]
    if not candidates:
        candidates = [
            (enemy_id, enemy)
            for enemy_id, enemy in available_enemies(level)
            if int(enemy.get("level", 1)) <= level
        ]
    if not candidates:
        raise RuntimeError(f"No hay enemigo normal para crear la mazmorra de nivel {level}.")
    return max(candidates, key=lambda pair: int(pair[1].get("level", 1)))


for level, fallback_name in enumerate(LATE_GAME_DUNGEON_NAMES[:MAX_DUNGEON_LEVEL], start=1):
    base_id, base = _base_enemy_for_level(level)
    dungeon_name, normal_name, elite_name, boss_name, description, boss_description = (
        DUNGEON_CONTENT_BY_LEVEL[level]
    )
    normal_id = f"dungeon_guard_{level:02d}"
    elite_id = f"dungeon_elite_{level:02d}"
    boss_id = f"dungeon_boss_{level:02d}"
    base_drops = list(base.get("drops", []))
    DUNGEON_ENEMIES[normal_id] = {
        **base,
        "name": normal_name,
        "description": description,
        "rank": "normal",
        "dungeon_level": level,
        "drops": base_drops,
    }
    DUNGEON_ENEMIES[elite_id] = {
        **base,
        "name": elite_name,
        "description": f"{elite_name} protege el acceso a {dungeon_name}. {description}",
        "dungeon_level": level,
        "rank": "elite",
        "hp": max(1, int(base["hp"] * 1.5)),
        "attack": max(1, int(base["attack"] * 1.15)),
        "defense": max(0, int(base["defense"] * 1.10)),
        "xp": max(1, int(base.get("xp", 0) * 1.35)),
        "gold": max(1, int(base.get("gold", 0) * 1.25)),
        "drops": base_drops,
    }
    DUNGEON_ENEMIES[boss_id] = {
        **base,
        "name": boss_name,
        "description": boss_description,
        "dungeon_level": level,
        "rank": "boss",
        "hp": max(1, int(base["hp"] * 2.0)),
        "attack": max(1, int(base["attack"] * 1.30)),
        "defense": max(0, int(base["defense"] * 1.15)),
        "xp": max(1, int(base.get("xp", 0) * 2.0)),
        "gold": max(1, int(base.get("gold", 0) * 2.0)),
        "special_attack_every": 2 + (level % 3),
        "special_attack_bonus": max(4, int(base["attack"] * (0.35 + (level % 4) * 0.05))),
        "enrage_below": 0.35,
        "enrage_bonus": max(5, int(base["attack"] * (0.40 + (level % 3) * 0.08))),
        "drops": base_drops,
    }
    DUNGEONS[f"mazmorra_nivel_{level:02d}"] = {
        "name": dungeon_name,
        "icon": "🏰",
        "description": (
            f"Expedición de nivel {level}. Supera el destacamento de entrada, "
            f"rompe la guardia de élite y derrota al Guardián de {dungeon_name}."
        ),
        "min_level": level,
        "zone": str(base.get("zone", "aster")),
        "recommended_party": RECOMMENDED_PARTY,
        "encounters": [normal_id, elite_id, boss_id],
        "boss_id": boss_id,
    }
    dungeon_id = "camera_cartografica" if level == 5 else f"mazmorra_nivel_{level:02d}"
    DUNGEONS[dungeon_id] = {
        "name": dungeon_name,
        "icon": "🗺️" if level == 5 else "🏰",
        "description": description,
        "min_level": level,
        "zone": str(base.get("zone", "aster")),
        "recommended_party": RECOMMENDED_PARTY,
        "encounters": [normal_id, elite_id, boss_id],
        "boss_id": boss_id,
    }

DUNGEONS = dict(sorted(
    DUNGEONS.items(), key=lambda item: int(item[1]["min_level"])
))

DUNGEON_DIFFICULTIES = {
    "normal": {
        "name": "Normal",
        "min_level": 1,
        "hp_multiplier": 1.0,
        "attack_multiplier": 1.0,
        "defense_multiplier": 1.0,
        "reward_multiplier": 1.0,
    },
    "heroic": {
        "name": "Heroica",
        "min_level": 20,
        "hp_multiplier": 1.45,
        "attack_multiplier": 1.25,
        "defense_multiplier": 1.15,
        "reward_multiplier": 1.4,
    },
    "mythic": {
        "name": "Mítica",
        "min_level": 40,
        "hp_multiplier": 1.9,
        "attack_multiplier": 1.5,
        "defense_multiplier": 1.3,
        "reward_multiplier": 1.9,
    },
}

WORLD_BOSSES = WORLD_BOSS_ACTIVITIES
ALL_DUNGEON_ACTIVITIES = {**DUNGEONS, **WORLD_BOSSES}


def activity_enemy(enemy_id: str) -> dict | None:
    return ENEMIES.get(enemy_id) or DUNGEON_ENEMIES.get(enemy_id) or WORLD_BOSS_ENEMIES.get(enemy_id)


def available_dungeons(character_level: int) -> list[dict]:
    level = max(1, min(MAX_DUNGEON_LEVEL, int(character_level)))
    return [
        {"id": dungeon_id, **dungeon}
        for dungeon_id, dungeon in DUNGEONS.items()
        if level >= int(dungeon["min_level"])
    ]


def available_world_bosses(character_level: int) -> list[dict]:
    level = max(1, min(MAX_DUNGEON_LEVEL, int(character_level)))
    return [
        {"id": boss_id, **boss}
        for boss_id, boss in WORLD_BOSSES.items()
        if level >= int(boss["min_level"])
    ]
