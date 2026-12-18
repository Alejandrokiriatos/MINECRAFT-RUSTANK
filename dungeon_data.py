"""Catálogo de GAME ANK: 20 mazmorras con niveles mínimos y máximos.

Los rangos se solapan para ofrecer varias rutas durante la progresión 5–40.
El nivel máximo de entrada impide que personajes sobreleveleados trivialicen
las primeras instancias. La progresión del personaje termina en nivel 40.
"""
from __future__ import annotations

DUNGEON_PARTY_SIZE = 5
DUNGEON_REQUIRED_ROLES = {"tank": 1, "healer": 1}
DUNGEON_RECOMMENDED_DAMAGE = 3

DUNGEONS = {
    "camera_cartografica": {
        "name": "Cámara Cartográfica",
        "icon": "🗺️",
        "description": "Bajo Aster, la Hermandad dejó una cámara que todavía intenta expulsar a cualquiera que conozca sus rutas.",
        "min_level": 5,
        "max_level": 10,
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
        "max_level": 16,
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
        "max_level": 21,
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
        "max_level": 26,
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
        "max_level": 31,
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
        "max_level": 36,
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
        "max_level": 40,
        "zone": "bosque_vaelora",
        "recommended_party": 5,
        "encounters": ["briarling", "runehart_stag", "bark_wraith", "morrow_leaf_eater", "fractured_grovekeeper"],
        "boss_id": "fractured_grovekeeper",
    },
    "corazon_de_los_nombres": {
        "name": "Corazón de los Nombres",
        "icon": "💠",
        "description": "La última cámara de Vaelora guarda los nombres que Ankara intentó borrar. El Corazón pondrá a prueba la resistencia, la sanación y el daño de toda la expedición.",
        "min_level": 38,
        "max_level": 40,
        "zone": "bosque_vaelora",
        "recommended_party": 5,
        "encounters": ["root_maw", "moss_colossus", "sap_centipede", "ancient_rootkeeper", "heart_of_names"],
        "boss_id": "heart_of_names",
    },

    "ruinas_del_viento": {
        "name": "Ruinas del Viento", "icon": "🌬️",
        "description": "Un antiguo observatorio quedó suspendido sobre los riscos. Sus vigías de tormenta aún defienden el mecanismo que mantenía unido el cielo.",
        "min_level": 6, "max_level": 12, "zone": "aster", "recommended_party": 5,
        "encounters": ["cinder_hound", "storm_howler", "amber_wyvern", "broken_herald", "stormbound_warden"], "boss_id": "stormbound_warden",
    },
    "galeria_de_ceniza": {
        "name": "Galería de Ceniza", "icon": "🔥",
        "description": "Los túneles mineros de Aster se sellaron cuando la ceniza comenzó a moverse contra el viento. Algo sigue alimentando los hornos.",
        "min_level": 8, "max_level": 14, "zone": "aster", "recommended_party": 5,
        "encounters": ["shard_burrower", "cinder_hound", "broken_herald", "chamber_sentinel", "ashforge_matriarch"], "boss_id": "ashforge_matriarch",
    },
    "puente_de_cristal": {
        "name": "Puente de Cristal", "icon": "💎",
        "description": "El paso elevado de Nhalor se recompone y se rompe bajo los pies de los intrusos. El guardián conoce cada grieta.",
        "min_level": 12, "max_level": 18, "zone": "aster", "recommended_party": 5,
        "encounters": ["amber_wyvern", "rift_leaper", "crystal_wolf", "mist_sentinel", "glasswing_colossus"], "boss_id": "glasswing_colossus",
    },
    "jardin_de_las_lapidas": {
        "name": "Jardín de las Lápidas", "icon": "🪦",
        "description": "En este cementerio nadie está realmente enterrado. Las lápidas cambian de sitio para separar a los grupos.",
        "min_level": 14, "max_level": 20, "zone": "cuenca_nhalor", "recommended_party": 5,
        "encounters": ["dust_watchman", "echo_raider", "obsidian_spider", "mist_sentinel", "gravebell_keeper"], "boss_id": "gravebell_keeper",
    },
    "observatorio_sin_luna": {
        "name": "Observatorio sin Luna", "icon": "🌑",
        "description": "Los astrónomos de Nhalor dejaron de mirar las estrellas cuando una de ellas empezó a responderles.",
        "min_level": 17, "max_level": 23, "zone": "cuenca_nhalor", "recommended_party": 5,
        "encounters": ["rift_leaper", "faceless_halberdier", "bell_warden", "cuenca_chronicler", "moonless_oracle"], "boss_id": "moonless_oracle",
    },
    "catacumbas_del_eco": {
        "name": "Catacumbas del Eco", "icon": "🕯️",
        "description": "Cada palabra pronunciada en las catacumbas vuelve convertida en una criatura hostil. Avanzar exige coordinación.",
        "min_level": 18, "max_level": 24, "zone": "cuenca_nhalor", "recommended_party": 5,
        "encounters": ["echo_raider", "obsidian_spider", "glass_serpent", "cuenca_chronicler", "echo_devourer"], "boss_id": "echo_devourer",
    },
    "jardin_de_sal": {
        "name": "Jardín de Sal", "icon": "🧂",
        "description": "Las estatuas de sal de Orveth se alimentan de la humedad de los viajeros. Su custodio no abandona el jardín.",
        "min_level": 22, "max_level": 28, "zone": "salinas_orveth", "recommended_party": 5,
        "encounters": ["saltcrawler", "brine_acolyte", "glass_scorpion", "drowned_echo", "saltcrown_behemoth"], "boss_id": "saltcrown_behemoth",
    },
    "nido_de_los_espejos": {
        "name": "Nido de los Espejos", "icon": "🪞",
        "description": "Un laberinto de espejos reproduce copias imperfectas de la expedición y castiga a quien pierda de vista a sus compañeros.",
        "min_level": 23, "max_level": 29, "zone": "salinas_orveth", "recommended_party": 5,
        "encounters": ["mirror_jackal", "brine_acolyte", "drowned_echo", "mirror_knight", "mirror_queen"], "boss_id": "mirror_queen",
    },
    "bastion_de_las_mareas": {
        "name": "Bastión de las Mareas", "icon": "🌊",
        "description": "La fortaleza costera se inunda siguiendo un ritmo imposible. El comandante cambia el campo de batalla en cada avance.",
        "min_level": 26, "max_level": 32, "zone": "salinas_orveth", "recommended_party": 5,
        "encounters": ["tide_watcher", "tide_cantor", "veiled_waykeeper", "inverse_archivist", "tidebreaker"], "boss_id": "tidebreaker",
    },
    "biblioteca_sumergida": {
        "name": "Biblioteca Sumergida", "icon": "📖",
        "description": "Los libros de esta biblioteca respiran bajo el agua y guardan hechizos que no deberían volver a pronunciarse.",
        "min_level": 27, "max_level": 33, "zone": "salinas_orveth", "recommended_party": 5,
        "encounters": ["brine_acolyte", "glass_serpent", "tide_cantor", "inverse_archivist", "drowned_librarian"], "boss_id": "drowned_librarian",
    },
    "bosque_de_las_raices_negras": {
        "name": "Bosque de las Raíces Negras", "icon": "🌳",
        "description": "Las raíces de Vaelora han cubierto un asentamiento entero. Bajo la corteza se oyen voces de expediciones desaparecidas.",
        "min_level": 29, "max_level": 35, "zone": "bosque_vaelora", "recommended_party": 5,
        "encounters": ["briarling", "bark_wraith", "morrow_leaf_eater", "fractured_grovekeeper", "blackroot_harbinger"], "boss_id": "blackroot_harbinger",
    },
    "sima_del_coloso": {
        "name": "Sima del Coloso", "icon": "🪨",
        "description": "Una grieta atraviesa el corazón del bosque. El coloso que duerme en el fondo despierta cuando detecta pasos sobre sus raíces.",
        "min_level": 32, "max_level": 38, "zone": "bosque_vaelora", "recommended_party": 5,
        "encounters": ["runehart_stag", "bark_wraith", "moss_colossus", "ancient_rootkeeper", "rift_colossus"], "boss_id": "rift_colossus",
    },
    "sendero_de_los_lobos": {
        "name": "Sendero de los Lobos", "icon": "🐺",
        "description": "Una ruta de caravanas quedó tomada por una manada que obedece a un alfa más astuto que los demás.",
        "min_level": 1, "max_level": 3, "zone": "aster", "recommended_party": 5,
        "encounters": ["road_wolf", "caravan_thief", "alpha_road_wolf"], "boss_id": "alpha_road_wolf",
    },
    "campamento_del_carro_roto": {
        "name": "Campamento del Carro Roto", "icon": "🛞",
        "description": "Los saqueadores levantaron un campamento junto a un carro volcado y esconden allí el botín de varias caravanas.",
        "min_level": 2, "max_level": 4, "zone": "aster", "recommended_party": 5,
        "encounters": ["ruin_beetle", "caravan_thief", "ash_goblin", "caravan_captain"], "boss_id": "caravan_captain",
    },
    "nido_de_escoria": {
        "name": "Nido de Escoria", "icon": "🔥",
        "description": "Los goblins de ceniza excavan bajo las ruinas y protegen a su cabecilla con trampas de fragmentos calientes.",
        "min_level": 3, "max_level": 5, "zone": "aster", "recommended_party": 5,
        "encounters": ["ash_goblin", "ruin_beetle", "hollow_warden", "ash_goblin_chieftain"], "boss_id": "ash_goblin_chieftain",
    },
    "cripta_del_vado": {
        "name": "Cripta del Vado", "icon": "🗿",
        "description": "Bajo el vado, los vigilantes huecos custodian una orden que nadie recuerda haber dado.",
        "min_level": 4, "max_level": 6, "zone": "aster", "recommended_party": 5,
        "encounters": ["hollow_warden", "cinder_hound", "shard_burrower", "hollow_warden_captain"], "boss_id": "hollow_warden_captain",
    },
}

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
    return sorted(
        [
            {"id": dungeon_id, **dungeon}
            for dungeon_id, dungeon in DUNGEONS.items()
            if int(dungeon["min_level"]) <= level <= int(dungeon["max_level"])
        ],
        key=lambda dungeon: (
            int(dungeon["min_level"]),
            int(dungeon["max_level"]),
            str(dungeon["name"]),
        ),
    )
