"""Catálogo original de mazmorras de GAME ANK."""
from __future__ import annotations

DUNGEONS = {
    "camera_cartografica": {
        "name": "Cámara Cartográfica",
        "icon": "🗺️",
        "description": "Una cámara enterrada bajo Aster conserva las rutas anteriores a la fractura de Ankara.",
        "min_level": 5,
        "zone": "aster",
        "recommended_party": 3,
        "encounters": ["cinder_hound", "broken_herald", "chamber_sentinel"],
        "boss_id": "chamber_sentinel",
    },
}

DUNGEON_DIFFICULTIES = {
    "normal": {
        "name": "Normal",
        "min_level": 5,
        "hp_multiplier": 1.0,
        "attack_multiplier": 1.0,
        "defense_multiplier": 1.0,
        "reward_multiplier": 1.0,
    },
    "heroic": {
        "name": "Heroica",
        "min_level": 10,
        "hp_multiplier": 1.45,
        "attack_multiplier": 1.25,
        "defense_multiplier": 1.15,
        "reward_multiplier": 1.4,
    },
    "mythic": {
        "name": "Mítica",
        "min_level": 15,
        "hp_multiplier": 1.9,
        "attack_multiplier": 1.5,
        "defense_multiplier": 1.3,
        "reward_multiplier": 1.9,
    },
}


def available_dungeons(character_level: int) -> list[dict]:
    level = max(1, int(character_level))
    return [
        {"id": dungeon_id, **dungeon}
        for dungeon_id, dungeon in DUNGEONS.items()
        if level >= int(dungeon["min_level"])
    ]
