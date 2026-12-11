"""Criaturas, élites, jefes y técnicas de clase de GAME ANK."""
from __future__ import annotations

ENEMIES = {
    "road_wolf": {"name":"Lobo del camino","icon":"🐺","level":1,"rank":"normal",
        "description":"Un depredador hambriento que merodea junto a los carros abandonados.",
        "hp":34,"attack":6,"defense":1,"xp":22,"gold":4,
        "drops":[("wolf_pelt_boots",0.24),("leather_gloves",0.12)]},
    "caravan_thief": {"name":"Saqueador de la caravana","icon":"🗡️","level":1,"rank":"normal",
        "description":"Un ladrón nervioso que conoce los senderos secundarios.",
        "hp":42,"attack":8,"defense":2,"xp":30,"gold":7,
        "drops":[("bandit_sabre",0.20),("traveler_hood",0.14),("copper_ring",0.08)]},
    "ruin_beetle": {"name":"Escarabajo de las ruinas","icon":"🪲","level":2,"rank":"normal",
        "description":"Su caparazón está atravesado por vetas minerales azuladas.",
        "hp":56,"attack":9,"defense":4,"xp":42,"gold":10,
        "drops":[("beetle_shell_vest",0.22),("amber_ring",0.10),("river_amulet",0.08)]},
    "ash_goblin": {"name":"Goblin de ceniza","icon":"👺","level":3,"rank":"normal",
        "description":"Un saqueador pequeño que aprendió a usar fragmentos calientes como armas.",
        "hp":68,"attack":11,"defense":3,"xp":56,"gold":14,
        "drops":[("goblin_spark_knife",0.20),("swift_boots",0.12),("grip_gloves",0.10)]},
    "hollow_warden": {"name":"Vigilante hueco","icon":"🗿","level":4,"rank":"normal",
        "description":"Una antigua armadura que todavía obedece una orden olvidada.",
        "hp":92,"attack":14,"defense":5,"xp":82,"gold":23,
        "drops":[("warden_signet",0.16),("aster_blade",0.08),("hermandad_amulet",0.08)]},
    "cinder_hound": {"name":"Sabueso de escoria","icon":"🔥","level":5,"rank":"normal",
        "description":"Una bestia de las laderas de Aster cuya piel conserva brasas bajo las cicatrices.",
        "hp":112,"attack":15,"defense":5,"xp":96,"gold":27,
        "drops":[("cinder_maul",0.16),("ember_guard",0.14),("shale_hood",0.12),("claw_wristband",0.08)]},
    "chamber_sentinel": {"name":"Centinela de la Cámara","icon":"👑","level":5,"min_player_level":5,"rank":"boss",
        "description":"El último guardián de la cámara cartográfica. Sus placas se encienden cuando detectan un fragmento de Ankara.",
        "hp":188,"attack":17,"defense":6,"xp":190,"gold":64,
        "enrage_below":0.40,"enrage_bonus":5,"special_attack_every":3,"special_attack_bonus":4,
        "drops":[("archivist_diadem",0.16),("treaty_sentinel_plate",0.12),("mapkeeper_mantle",0.11),("gem_of_first_route",0.035)]},
    "shard_burrower": {"name":"Excavador de esquirlas","icon":"🦂","level":6,"rank":"normal",
        "description":"Se desplaza bajo las piedras y deja túneles llenos de polvo cristalino.",
        "hp":138,"attack":18,"defense":6,"xp":116,"gold":31,
        "drops":[("burrower_greaves",0.16),("crystal_recurve",0.13),("mapkeeper_mantle",0.09),("shard_ring",0.08)]},
    "broken_herald": {"name":"Heraldo quebrado","icon":"🕯️","level":7,"rank":"elite",
        "description":"Un antiguo mensajero de la Hermandad, torcido por una señal que ya no comprende.",
        "hp":158,"attack":20,"defense":7,"xp":142,"gold":39,
        "special_attack_every":3,"special_attack_bonus":4,
        "drops":[("herald_scepter",0.15),("hollow_cuirass",0.13),("shard_ring",0.12),("rune_gloves",0.07)]},
    "amber_wyvern": {"name":"Guiverno de ámbar","icon":"🐉","level":8,"rank":"elite",
        "description":"Una criatura alada que anida sobre las vetas cálidas de las ruinas altas.",
        "hp":184,"attack":23,"defense":8,"xp":174,"gold":48,
        "special_attack_every":3,"special_attack_bonus":5,
        "drops":[("wyvern_scale_helm",0.14),("storm_treads",0.13),("sunspun_cape",0.11),("windrunner_boots",0.06)]},
    "storm_howler": {"name":"Aullador de tormenta","icon":"🌩️","level":9,"rank":"elite",
        "description":"Su rugido atrae corrientes violentas que barren los pasos montañosos.",
        "hp":208,"attack":25,"defense":9,"xp":205,"gold":56,
        "special_attack_every":3,"special_attack_bonus":6,
        "drops":[("howler_bow",0.14),("thunder_girdle",0.13),("north_star_cloak",0.11),("moon_ring",0.07)]},
    "ancient_cartographer": {"name":"Cartógrafo del Primer Umbral","icon":"🌌","level":10,"min_player_level":10,"rank":"boss",
        "description":"Una figura de piedra y luz conserva el mapa anterior a la división de Ankara. Cada paso suyo altera las rutas de la cámara.",
        "hp":310,"attack":27,"defense":10,"xp":360,"gold":110,
        "enrage_below":0.35,"enrage_bonus":8,"special_attack_every":3,"special_attack_bonus":7,
        "drops":[("cartographer_staff",0.15),("fractured_ankara_ring",0.13),("treaty_sentinel_plate",0.12),("gem_of_first_route",0.06)]},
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

RANK_LABELS = {"normal":"Normal","elite":"Élite","boss":"Jefe"}

def available_enemies(level: int) -> list[tuple[str, dict]]:
    """Devuelve criaturas hasta un nivel por encima y conserva rivales recientes."""
    minimum = max(1, level - 3)
    maximum = level + 1
    return [
        (enemy_id, enemy) for enemy_id, enemy in ENEMIES.items()
        if minimum <= enemy["level"] <= maximum
        and level >= enemy.get("min_player_level", 1)
    ]
