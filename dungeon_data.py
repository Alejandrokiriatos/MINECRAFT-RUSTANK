"""Catálogo de mazmorras de GAME ANK: progresión completa de nivel 5 a 40.

Cada tramo de cinco niveles abre una instancia nueva dentro de su región.
Las cuatro primeras zonas narrativas (niveles 1–4) se completan mediante la
cadena de misiones inicial; la primera mazmorra se abre al nivel 5.
"""
from __future__ import annotations

DUNGEON_PARTY_SIZE = 5
DUNGEON_REQUIRED_ROLES = {"tank": 1, "healer": 1}
DUNGEON_RECOMMENDED_DAMAGE = 1

DUNGEONS = {
    "camera_cartografica": {
        "name": "Cámara Cartográfica",
        "icon": "🗺️",
        "description": "Bajo Aster, la Hermandad dejó una cámara que todavía intenta expulsar a cualquiera que conozca sus rutas.",
        "min_level": 5,
        "zone": "aster",
        "recommended_party": 5,
        "encounters": ["cinder_hound", "shard_burrower", "broken_herald", "chamber_sentinel"],
        "boss_id": "chamber_sentinel",
    },
    "torre_del_primer_umbral": {
        "name": "Torre del Primer Umbral",
        "icon": "🌌",
        "description": "Una torre de señales conecta los riscos de Aster con el mapa anterior a la fractura. El Cartógrafo no permitirá que nadie lea su última ruta.",
        "min_level": 10,
        "zone": "aster",
        "recommended_party": 5,
        "encounters": ["amber_wyvern", "storm_howler", "ancient_cartographer"],
        "boss_id": "ancient_cartographer",
    },
    "cripta_de_la_bruma": {
        "name": "Cripta de la Bruma",
        "icon": "🌫️",
        "description": "En las galerías de Nhalor, las campanas despiertan guardianes que confunden a los vivos con recuerdos extraviados.",
        "min_level": 15,
        "zone": "cuenca_nhalor",
        "recommended_party": 5,
        "encounters": ["rift_leaper", "dust_watchman", "echo_raider", "obsidian_spider", "mist_sentinel"],
        "boss_id": "mist_sentinel",
    },
    "archivo_de_las_campanas": {
        "name": "Archivo de las Campanas",
        "icon": "🔔",
        "description": "El archivo profundo conserva los nombres borrados de Nhalor. Su Cronista castiga a quien intente sacar una página.",
        "min_level": 20,
        "zone": "cuenca_nhalor",
        "recommended_party": 5,
        "encounters": ["faceless_halberdier", "crystal_wolf", "bell_warden", "glass_serpent", "cuenca_chronicler"],
        "boss_id": "cuenca_chronicler",
    },
    "foso_del_espejo": {
        "name": "Foso del Espejo",
        "icon": "🪞",
        "description": "Las salinas de Orveth esconden una cámara de reflejos. El Caballero del Espejo convierte cada error del grupo en una oportunidad para contraatacar.",
        "min_level": 25,
        "zone": "salinas_orveth",
        "recommended_party": 5,
        "encounters": ["saltcrawler", "mirror_jackal", "brine_acolyte", "glass_scorpion", "drowned_echo", "mirror_knight"],
        "boss_id": "mirror_knight",
    },
    "archivo_de_la_ruta_inversa": {
        "name": "Archivo de la Ruta Inversa",
        "icon": "📚",
        "description": "En el corazón de Orveth, el Archivista escribe caminos que invierten el espacio y separan a quienes no avanzan coordinados.",
        "min_level": 30,
        "zone": "salinas_orveth",
        "recommended_party": 5,
        "encounters": ["tide_watcher", "tide_cantor", "veiled_waykeeper", "inverse_archivist"],
        "boss_id": "inverse_archivist",
    },
    "santuario_de_la_corteza": {
        "name": "Santuario de la Corteza",
        "icon": "🌿",
        "description": "Vaelora protege su primer archivo bajo raíces vivas. El Guardabosques fracturado cambia de objetivo para romper las defensas del grupo.",
        "min_level": 35,
        "zone": "bosque_vaelora",
        "recommended_party": 5,
        "encounters": ["briarling", "runehart_stag", "bark_wraith", "morrow_leaf_eater", "fractured_grovekeeper"],
        "boss_id": "fractured_grovekeeper",
    },
    "corazon_de_los_nombres": {
        "name": "Corazón de los Nombres",
        "icon": "💠",
        "description": "La última cámara de Vaelora guarda los nombres que Ankara intentó borrar. El Corazón pondrá a prueba la resistencia, la sanación y el daño de toda la expedición.",
        "min_level": 40,
        "zone": "bosque_vaelora",
        "recommended_party": 5,
        "encounters": ["root_maw", "moss_colossus", "sap_centipede", "ancient_rootkeeper", "heart_of_names"],
        "boss_id": "heart_of_names",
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
