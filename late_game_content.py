"""Contenido de progresión 41–60: dos regiones, enemigos, equipo y misiones.

Los valores son contenido jugable provisional, centralizado para que combate,
misiones, botín y mazmorras compartan los mismos identificadores.
"""
from __future__ import annotations

LATE_GAME_ZONES = {
    "cumbres_ceniza": {"name": "Cumbres de Ceniza", "min_level": 41, "max_level": 50},
    "trono_eclipse": {"name": "Trono del Eclipse", "min_level": 51, "max_level": 60},
}

LATE_GAME_ZONE_NAMES = {
    "cumbres_ceniza": "Cumbres de Ceniza",
    "trono_eclipse": "Trono del Eclipse",
}

# nivel, id enemigo, nombre, icono, descripción, id objeto, nombre objeto,
# ranura y familia del objeto.
_LEVEL_CONTENT = (
    (41, "ash_wanderer", "Errante de ceniza", "🌋", "Una silueta cubierta de hollín sigue las antiguas rutas de los mineros y roba el calor de las antorchas.", "ashbound_axe", "Hacha del errante de ceniza", "weapon", "weapon"),
    (42, "slag_forgemaster", "Maestro de escoria", "⚒️", "Un forjador deformado golpea metal vivo dentro de una fragua que no se ha apagado en siglos.", "cinder_hood", "Capucha de la fragua cineraria", "head", "armor"),
    (43, "caldera_raven", "Cuervo de la caldera", "🐦‍⬛", "Sus plumas guardan brasas y sus graznidos anuncian desprendimientos en las paredes volcánicas.", "caldera_mail", "Malla de la caldera", "chest", "armor"),
    (44, "basalt_keeper", "Custodio de basalto", "🗿", "Una estatua móvil protege los canales por los que la ceniza llega hasta las aldeas.", "basalt_grips", "Guanteletes de basalto", "hands", "armor"),
    (45, "ash_watchman", "Vigía de la ceniza", "👁️", "El vigía marca a los intrusos con polvo ardiente y llama a los guardianes enterrados.", "ashen_leggings", "Grebas del vigía ceniciento", "legs", "armor"),
    (46, "fumarole_wyrm", "Sierpe de fumarola", "🐉", "Una sierpe ciega emerge de respiraderos que conectan con cámaras bajo la montaña.", "fumarole_boots", "Botas de la fumarola", "feet", "armor"),
    (47, "ember_monk", "Monje de brasas", "🔥", "Custodia un voto antiguo: nadie debe cruzar la montaña llevando fragmentos de Ankara.", "ember_buckler", "Broquel de brasas", "offhand", "armor"),
    (48, "cinder_golem", "Gólem de clinker", "🪨", "Un cuerpo de roca vitrificada avanza lentamente, pero cada golpe quiebra el suelo.", "coal_ring", "Anillo de carbón estelar", "ring", "accessory"),
    (49, "soot_devourer", "Devorador de hollín", "👹", "Se alimenta del humo de la fragua y deja sin aire a quienes se acercan demasiado.", "hollow_amulet", "Amuleto del hollín profundo", "amulet", "accessory"),
    (50, "crucible_herald", "Heraldo del crisol", "⚔️", "El último emisario de la forja reúne ejércitos para despertar al coloso encadenado.", "crucible_cloak", "Capa del crisol despierto", "cloak", "armor"),
    (51, "eclipse_wraith", "Espectro del eclipse", "🌘", "Una sombra que no proyecta reflejo recorre los puentes suspendidos del Trono.", "eclipse_blade", "Filo del eclipse", "weapon", "weapon"),
    (52, "lunar_guard", "Guardia lunar", "🌙", "Su armadura absorbe la luz de los astros y devuelve golpes en forma de ondas oscuras.", "lunar_hood", "Yelmo de la guardia lunar", "head", "armor"),
    (53, "void_weaver", "Tejedora del vacío", "🕸️", "Hila grietas entre planos y atrapa recuerdos de quienes intentan cruzarlas.", "voidweave_armor", "Coraza de tejido vacío", "chest", "armor"),
    (54, "threshold_knight", "Caballero del umbral", "🛡️", "Defiende una puerta que aparece solo cuando dos lunas coinciden sobre Ankara.", "umbra_gloves", "Guantes del umbral", "hands", "armor"),
    (55, "sunless_oracle", "Oráculo sin sol", "🔮", "Predice el final de cada viajero, pero nunca recuerda el suyo.", "sunless_legs", "Calzas del oráculo sin sol", "legs", "armor"),
    (56, "light_devourer", "Devorador de luz", "🦇", "Caza en los corredores iluminados y apaga las runas que mantienen estable la fortaleza.", "eclipse_boots", "Botas devoraluz", "feet", "armor"),
    (57, "shadow_architect", "Arquitecto de sombras", "📐", "Construye pasillos que se pliegan sobre sí mismos y separan a los grupos.", "shadow_buckler", "Broquel del arquitecto de sombras", "offhand", "armor"),
    (58, "broken_seraph", "Serafín quebrado", "🪽", "Sus alas conservan la forma de un símbolo anterior a la fractura y su canto desorienta.", "last_star_ring", "Anillo de la última estrella", "ring", "accessory"),
    (59, "last_jailer", "Carcelero del final", "⛓️", "Guarda las cadenas que sujetan el corazón oscuro bajo el Trono del Eclipse.", "warden_amulet", "Amuleto del último carcelero", "amulet", "accessory"),
    (60, "eclipse_sovereign", "Soberano del eclipse", "👑", "La voluntad que gobierna el Trono intenta borrar los nombres que el Bosque de Vaelora logró conservar.", "eclipse_mantle", "Manto del soberano del eclipse", "cloak", "armor"),
)

LATE_GAME_DUNGEON_NAMES = (
    "Galería del Camino",
    "Cripta del Caparazón",
    "Foso de Ceniza",
    "Bóveda del Juramento",
    "Cámara Cartográfica",
    "Foso de Esquirlas",
    "Santuario del Heraldo",
    "Nido del Guiverno",
    "Torre del Aullido",
    "Observatorio del Primer Umbral",
    "Falla del Saltador",
    "Acuífero de Polvo",
    "Galería del Eco",
    "Nido de Obsidiana",
    "Santuario de la Bruma",
    "Bastión sin Rostro",
    "Terraza de Cristal",
    "Campanario Hundido",
    "Serpentario de Vidrio",
    "Archivo de la Cuenca",
    "Cripta Salobre",
    "Espejo del Chacal",
    "Capilla de la Sal",
    "Foso del Escorpión",
    "Cámara del Eco Ahogado",
    "Fortaleza del Espejo",
    "Faro de Mareas",
    "Coro de la Marea",
    "Paso Velado",
    "Archivo Inverso",
    "Raíz de Zarza",
    "Santuario del Corazón Rúnico",
    "Cripta de Corteza",
    "Nido Devorahojas",
    "Bastión Fracturado",
    "Fauces de Raíz",
    "Coliseo del Musgo",
    "Canal de Savia",
    "Santuario de Raíces",
    "Corazón de los Nombres",
    "Bastión de Ceniza",
    "Forja de la Escoria",
    "Nido de la Caldera",
    "Cripta de Basalto",
    "Vigilia de las Brasas",
    "Fumarola Profunda",
    "Claustro del Fuego",
    "Coliseo de Clinker",
    "Pozo del Hollín",
    "Crisol de los Juramentos",
    "Bóveda del Eclipse",
    "Observatorio Lunar",
    "Telar del Vacío",
    "Puerta del Umbral",
    "Santuario sin Sol",
    "Galería Devoraluz",
    "Torre del Arquitecto",
    "Catedral Quebrada",
    "Prisión del Último Nombre",
    "Trono del Eclipse",
)

LATE_GAME_ITEMS = {}
LATE_GAME_ENEMIES = {}
LATE_GAME_QUESTS = {}

for level, enemy_id, enemy_name, icon, description, item_id, item_name, slot, kind in _LEVEL_CONTENT:
    zone = "cumbres_ceniza" if level <= 50 else "trono_eclipse"
    step = level - 41
    if slot == "weapon":
        attack, defense = 66 + step * 2, 15 + step
    elif kind == "accessory":
        attack, defense = 38 + step * 2, 34 + step
    else:
        attack, defense = 20 + step, 52 + step * 2
    rarity = "epic" if level < 50 else "legendary"
    LATE_GAME_ITEMS[item_id] = {
        "name": item_name,
        "slot": slot,
        "rarity": rarity,
        "level": level,
        "attack": attack,
        "defense": defense,
        "price": 5200 + step * 360,
        "kind": kind,
    }

    hp = 3500 + step * 245
    enemy_attack = 145 + step * 4
    enemy_defense = 60 + step * 2
    xp = 4600 + step * 260
    gold = 1180 + step * 62
    LATE_GAME_ENEMIES[enemy_id] = {
        "name": enemy_name,
        "icon": icon,
        "level": level,
        "rank": "normal",
        "zone": zone,
        "description": description,
        "hp": hp,
        "attack": enemy_attack,
        "defense": enemy_defense,
        "xp": xp,
        "gold": gold,
        "drops": [(item_id, 0.34)],
    }

    quest_id = f"late_campaign_{level}"
    previous = "heart_of_names_46" if level == 41 else f"late_campaign_{level - 1}"
    LATE_GAME_QUESTS[quest_id] = {
        "title": f"Las crónicas de {enemy_name.lower()}",
        "level": level,
        "type": "hunt",
        "prerequisites": [previous],
        "enemy_id": enemy_id,
        "count": 1,
        "summary": description,
        "accept": (
            f"El mapa de Ankara señala una nueva amenaza: {enemy_name}. "
            f"Los exploradores de {LATE_GAME_ZONE_NAMES[zone]} advierten que "
            "la criatura protege una ruta que conduce a una cámara sellada. "
            "Debes derrotarla y recuperar la pieza que lleva consigo."
        ),
        "objective": f"Derrota a {enemy_name}.",
        "report": (
            f"La amenaza de {enemy_name} ha caído. El objeto recuperado confirma "
            "que las señales de Ankara continúan más allá de las regiones conocidas. "
            "Una nueva ruta queda abierta para el grupo."
        ),
        "xp": 4600 + step * 260,
        "gold": 1180 + step * 62,
        "items": [item_id],
    }

# Reliquias exclusivas de jefes de mundo: no forman parte del stock de tiendas
# ni de las recompensas garantizadas de las misiones.
LATE_GAME_ITEMS["heart_of_the_crucible"] = {
    "name": "Corazón del Coloso",
    "slot": "amulet",
    "rarity": "legendary",
    "level": 50,
    "attack": 72,
    "defense": 58,
    "price": 18000,
    "kind": "accessory",
}
LATE_GAME_ITEMS["crown_of_the_last_eclipse"] = {
    "name": "Corona del Último Eclipse",
    "slot": "head",
    "rarity": "legendary",
    "level": 60,
    "attack": 86,
    "defense": 82,
    "price": 26000,
    "kind": "armor",
}
LATE_GAME_ITEMS["heart_of_the_salt"] = {
    "name": "Corazón de la Marea",
    "slot": "amulet",
    "rarity": "legendary",
    "level": 30,
    "attack": 44,
    "defense": 36,
    "price": 11000,
    "kind": "accessory",
}
LATE_GAME_ITEMS["seed_of_vaelora"] = {
    "name": "Semilla del Guardián",
    "slot": "ring",
    "rarity": "legendary",
    "level": 40,
    "attack": 60,
    "defense": 50,
    "price": 16500,
    "kind": "accessory",
}

# Élite de zona cada cinco niveles: amenazas opcionales para cacerías y mazmorras.
LATE_GAME_ELITES = {}
for level in (45, 50, 55, 60):
    row = next(entry for entry in _LEVEL_CONTENT if entry[0] == level)
    _, enemy_id, enemy_name, icon, description, item_id, *_ = row
    base = LATE_GAME_ENEMIES[enemy_id]
    LATE_GAME_ELITES[f"{enemy_id}_elite"] = {
        **base,
        "name": f"{enemy_name} veterano",
        "icon": icon,
        "rank": "elite",
        "hp": int(base["hp"] * 1.65),
        "attack": int(base["attack"] * 1.18),
        "defense": int(base["defense"] * 1.12),
        "xp": int(base["xp"] * 1.45),
        "gold": int(base["gold"] * 1.35),
        "drops": [(item_id, 0.40)],
    }

WORLD_BOSS_ENEMIES = {
    "world_boss_crucible": {
        "name": "Azhur, Coloso del Crisol",
        "icon": "🌋",
        "level": 50,
        "min_player_level": 50,
        "rank": "boss",
        "zone": "cumbres_ceniza",
        "description": "Un coloso encadenado bajo la fragua despierta cuando la ceniza cubre el cielo.",
        "hp": 14500,
        "attack": 220,
        "defense": 85,
        "xp": 18500,
        "gold": 6200,
        "special_attack_every": 3,
        "special_attack_bonus": 66,
        "enrage_below": 0.35,
        "enrage_bonus": 78,
        "drops": [("heart_of_the_crucible", 0.18)],
    },
    "world_boss_eclipse": {
        "name": "Nhar-Zul, Soberano del Eclipse",
        "icon": "👑",
        "level": 60,
        "min_player_level": 60,
        "rank": "boss",
        "zone": "trono_eclipse",
        "description": "La voluntad que habita el Trono intenta borrar todos los nombres conservados por Ankara.",
        "hp": 22000,
        "attack": 275,
        "defense": 112,
        "xp": 26000,
        "gold": 9000,
        "special_attack_every": 3,
        "special_attack_bonus": 88,
        "enrage_below": 0.35,
        "enrage_bonus": 100,
        "drops": [("crown_of_the_last_eclipse", 0.18)],
    },
    "world_boss_orveth": {
        "name": "Varkh, Devorador de Sal",
        "icon": "🦂",
        "level": 30,
        "min_player_level": 30,
        "rank": "boss",
        "zone": "salinas_orveth",
        "description": "Una criatura colosal emerge de las salinas y absorbe la fuerza de quienes cruzan su territorio.",
        "hp": 7200,
        "attack": 130,
        "defense": 52,
        "xp": 9200,
        "gold": 2800,
        "special_attack_every": 3,
        "special_attack_bonus": 45,
        "enrage_below": 0.35,
        "enrage_bonus": 55,
        "drops": [("heart_of_the_salt", 0.18)],
    },
    "world_boss_vaelora": {
        "name": "Eldra, Corazón Marchito",
        "icon": "🌳",
        "level": 40,
        "min_player_level": 40,
        "rank": "boss",
        "zone": "bosque_vaelora",
        "description": "El espíritu corrompido del bosque despierta y convierte sus raíces en armas contra la expedición.",
        "hp": 11500,
        "attack": 175,
        "defense": 70,
        "xp": 14500,
        "gold": 4400,
        "special_attack_every": 3,
        "special_attack_bonus": 60,
        "enrage_below": 0.35,
        "enrage_bonus": 75,
        "drops": [("seed_of_vaelora", 0.18)],
    },
}

WORLD_BOSS_ACTIVITIES = {
    "world_boss_crucible": {
        "name": "Azhur, Coloso del Crisol",
        "icon": "🌋",
        "description": "Jefe de mundo de las Cumbres de Ceniza. Requiere cinco jugadores y una composición de tanque, sanador y daño.",
        "min_level": 50,
        "zone": "cumbres_ceniza",
        "recommended_party": 5,
        "encounters": ["world_boss_crucible"],
        "boss_id": "world_boss_crucible",
        "world_boss": True,
    },
    "world_boss_eclipse": {
        "name": "Nhar-Zul, Soberano del Eclipse",
        "icon": "👑",
        "description": "Jefe de mundo final del Trono del Eclipse. Sus fases castigan a los grupos sin tanque, sanador o daño sostenido.",
        "min_level": 60,
        "zone": "trono_eclipse",
        "recommended_party": 5,
        "encounters": ["world_boss_eclipse"],
        "boss_id": "world_boss_eclipse",
        "world_boss": True,
    },
    "world_boss_orveth": {
        "name": "Varkh, Devorador de Sal",
        "icon": "🦂",
        "description": "Jefe de mundo de las Salinas de Orveth. Exige cinco jugadores, un Tanque y un Sanador; sin tres DPS el combate se alarga.",
        "min_level": 30,
        "zone": "salinas_orveth",
        "recommended_party": 5,
        "encounters": ["world_boss_orveth"],
        "boss_id": "world_boss_orveth",
        "world_boss": True,
    },
    "world_boss_vaelora": {
        "name": "Eldra, Corazón Marchito",
        "icon": "🌳",
        "description": "Jefe de mundo de Vaelora. Sus raíces castigan a los grupos sin Tanque, Sanador y daño sostenido.",
        "min_level": 40,
        "zone": "bosque_vaelora",
        "recommended_party": 5,
        "encounters": ["world_boss_vaelora"],
        "boss_id": "world_boss_vaelora",
        "world_boss": True,
    },
}
