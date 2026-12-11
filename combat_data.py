"""Enemigos y técnicas de clase para el primer territorio de GAME ANK."""
from __future__ import annotations

ENEMIES = {
    "road_wolf": {"name":"Lobo del camino","icon":"🐺","level":1,
        "description":"Un depredador hambriento que merodea junto a los carros abandonados.",
        "hp":34,"attack":6,"defense":1,"xp":22,"gold":4,
        "drops":[("wolf_pelt_boots",0.24),("leather_gloves",0.12)]},
    "caravan_thief": {"name":"Saqueador de la caravana","icon":"🗡️","level":1,
        "description":"Un ladrón nervioso que conoce los senderos secundarios.",
        "hp":42,"attack":8,"defense":2,"xp":30,"gold":7,
        "drops":[("bandit_sabre",0.20),("traveler_hood",0.14),("copper_ring",0.08)]},
    "ruin_beetle": {"name":"Escarabajo de las ruinas","icon":"🪲","level":2,
        "description":"Su caparazón está atravesado por vetas minerales azuladas.",
        "hp":56,"attack":9,"defense":4,"xp":42,"gold":10,
        "drops":[("beetle_shell_vest",0.22),("amber_ring",0.10),("river_amulet",0.08)]},
    "ash_goblin": {"name":"Goblin de ceniza","icon":"👺","level":3,
        "description":"Un saqueador pequeño que aprendió a usar fragmentos calientes como armas.",
        "hp":68,"attack":11,"defense":3,"xp":56,"gold":14,
        "drops":[("goblin_spark_knife",0.20),("swift_boots",0.12),("grip_gloves",0.10)]},
    "hollow_warden": {"name":"Vigilante hueco","icon":"🗿","level":4,
        "description":"Una antigua armadura que todavía obedece una orden olvidada.",
        "hp":92,"attack":14,"defense":5,"xp":82,"gold":23,
        "drops":[("warden_signet",0.16),("aster_blade",0.08),("hermandad_amulet",0.08)]},
}

CLASS_SKILLS = {
    "bastion":{"name":"Golpe de muralla","multiplier":1.55,"heal":0},
    "juramentado":{"name":"Voto luminoso","multiplier":1.30,"heal":10},
    "rastreador":{"name":"Disparo preciso","multiplier":1.70,"heal":0},
    "duelista":{"name":"Estocada doble","multiplier":1.60,"heal":0},
    "luminar":{"name":"Luz restauradora","multiplier":1.20,"heal":18},
    "tempestario":{"name":"Descarga tempestuosa","multiplier":1.65,"heal":0},
    "arcanista":{"name":"Lanza arcana","multiplier":1.75,"heal":0},
    "vinculador":{"name":"Drenaje vital","multiplier":1.35,"heal":12},
    "guardaverde":{"name":"Raíz viviente","multiplier":1.25,"heal":16},
    "sepulcral":{"name":"Toque del umbral","multiplier":1.45,"heal":10},
}

def available_enemies(level: int) -> list[tuple[str, dict]]:
    minimum = max(1, level - 3)
    maximum = level + 1
    return [(enemy_id, enemy) for enemy_id, enemy in ENEMIES.items()
            if minimum <= enemy["level"] <= maximum]
