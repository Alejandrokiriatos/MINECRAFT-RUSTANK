"""Catálogo original de profesiones recolectoras y nodos compartidos por región."""
from __future__ import annotations

PROFESSIONS = {
    "mining": {
        "name": "Minería", "icon": "⛏️", "category": "gathering",
        "description": "Extrae minerales, piedras y cristales de los yacimientos del mundo.",
    },
    "herbalism": {
        "name": "Herboristería", "icon": "🌿", "category": "gathering",
        "description": "Recolecta hierbas, flores y componentes naturales para futuras recetas.",
    },
    "skinning": {
        "name": "Desuello", "icon": "🪶", "category": "gathering",
        "description": "Obtén pieles, caparazones y fibras de criaturas del mundo.",
    },
}

REGIONS = {
    "aster": {"name": "Rutas de Aster", "min_player_level": 1, "skill_cap": 75},
    "cuenca_nhalor": {"name": "Cuenca de Nhalor", "min_player_level": 11, "skill_cap": 150},
    "salinas_orveth": {"name": "Salinas de Orveth", "min_player_level": 21, "skill_cap": 225},
}

# Un nodo pertenece al mundo compartido: todos los personajes compiten por su
# disponibilidad y el servidor controla su reaparición.
RESOURCE_NODES = [
    # Aster: habilidad profesional 1–75.
    {"id":"aster_copper_vein","profession_id":"mining","region_id":"aster","name":"Veta de cobre de Aster","item_id":"aster_copper_ore","required_skill":1,"profession_xp":70,"min_yield":1,"max_yield":3,"respawn_seconds":600},
    {"id":"aster_blue_quartz","profession_id":"mining","region_id":"aster","name":"Geoda de cuarzo azulado","item_id":"aster_blue_quartz","required_skill":25,"profession_xp":85,"min_yield":1,"max_yield":2,"respawn_seconds":900},
    {"id":"aster_ironstone","profession_id":"mining","region_id":"aster","name":"Cantera de piedra férrea","item_id":"aster_ironstone","required_skill":50,"profession_xp":100,"min_yield":1,"max_yield":2,"respawn_seconds":1200},
    {"id":"wayfarer_herbs","profession_id":"herbalism","region_id":"aster","name":"Matorral del caminante","item_id":"wayfarer_herb","required_skill":1,"profession_xp":70,"min_yield":1,"max_yield":3,"respawn_seconds":600},
    {"id":"blue_aster_bloom","profession_id":"herbalism","region_id":"aster","name":"Flor azul de Aster","item_id":"blue_aster_bloom","required_skill":25,"profession_xp":85,"min_yield":1,"max_yield":2,"respawn_seconds":900},
    {"id":"ashroot_patch","profession_id":"herbalism","region_id":"aster","name":"Parche de raíz de ceniza","item_id":"ashroot","required_skill":50,"profession_xp":100,"min_yield":1,"max_yield":2,"respawn_seconds":1200},
    {"id":"road_wolf_tracks","profession_id":"skinning","region_id":"aster","name":"Rastro de lobos del camino","item_id":"road_wolf_pelt_material","required_skill":1,"profession_xp":70,"min_yield":1,"max_yield":3,"respawn_seconds":600},
    {"id":"beetle_carapace","profession_id":"skinning","region_id":"aster","name":"Restos de escarabajo de ruinas","item_id":"beetle_carapace_fragment","required_skill":25,"profession_xp":85,"min_yield":1,"max_yield":2,"respawn_seconds":900},
    {"id":"goblin_ash_hide","profession_id":"skinning","region_id":"aster","name":"Piel de goblin de ceniza","item_id":"goblin_ash_hide","required_skill":50,"profession_xp":100,"min_yield":1,"max_yield":2,"respawn_seconds":1200},

    # Nhalor: habilidad profesional 76–150.
    {"id":"nhalor_salt_vein","profession_id":"mining","region_id":"cuenca_nhalor","name":"Veta salina de Nhalor","item_id":"nhalor_salt_ore","required_skill":76,"profession_xp":125,"min_yield":1,"max_yield":3,"respawn_seconds":900},
    {"id":"echo_crystal_geode","profession_id":"mining","region_id":"cuenca_nhalor","name":"Geoda de cristal de eco","item_id":"echo_crystal_fragment","required_skill":100,"profession_xp":145,"min_yield":1,"max_yield":2,"respawn_seconds":1200},
    {"id":"brume_silver_lode","profession_id":"mining","region_id":"cuenca_nhalor","name":"Filón de plata de bruma","item_id":"brume_silver","required_skill":125,"profession_xp":165,"min_yield":1,"max_yield":2,"respawn_seconds":1500},
    {"id":"mist_lotus_bed","profession_id":"herbalism","region_id":"cuenca_nhalor","name":"Lecho de loto de niebla","item_id":"mist_lotus","required_skill":76,"profession_xp":125,"min_yield":1,"max_yield":3,"respawn_seconds":900},
    {"id":"signal_moss_wall","profession_id":"herbalism","region_id":"cuenca_nhalor","name":"Muro de musgo de señales","item_id":"signal_moss","required_skill":100,"profession_xp":145,"min_yield":1,"max_yield":2,"respawn_seconds":1200},
    {"id":"echo_mint_garden","profession_id":"herbalism","region_id":"cuenca_nhalor","name":"Jardín de menta de eco","item_id":"echo_mint","required_skill":125,"profession_xp":165,"min_yield":1,"max_yield":2,"respawn_seconds":1500},
    {"id":"rift_leaper_trail","profession_id":"skinning","region_id":"cuenca_nhalor","name":"Rastro del saltador de grieta","item_id":"rift_leaper_hide","required_skill":76,"profession_xp":125,"min_yield":1,"max_yield":3,"respawn_seconds":900},
    {"id":"dust_guardian_remains","profession_id":"skinning","region_id":"cuenca_nhalor","name":"Restos del vigía de polvo","item_id":"dust_guardian_clay","required_skill":100,"profession_xp":145,"min_yield":1,"max_yield":2,"respawn_seconds":1200},
    {"id":"obsidian_silk_nest","profession_id":"skinning","region_id":"cuenca_nhalor","name":"Nido de seda de obsidiana","item_id":"obsidian_silk","required_skill":125,"profession_xp":165,"min_yield":1,"max_yield":2,"respawn_seconds":1500},

    # Orveth: habilidad profesional 151–225.
    {"id":"orveth_saltglass_seam","profession_id":"mining","region_id":"salinas_orveth","name":"Costura de salvidrio","item_id":"orveth_saltglass","required_skill":151,"profession_xp":180,"min_yield":1,"max_yield":3,"respawn_seconds":1200},
    {"id":"mirror_ore_pocket","profession_id":"mining","region_id":"salinas_orveth","name":"Bolsa de mineral espejo","item_id":"mirror_ore","required_skill":175,"profession_xp":205,"min_yield":1,"max_yield":2,"respawn_seconds":1500},
    {"id":"inverted_crystal_spire","profession_id":"mining","region_id":"salinas_orveth","name":"Espira de cristal invertido","item_id":"inverted_crystal","required_skill":200,"profession_xp":230,"min_yield":1,"max_yield":2,"respawn_seconds":1800},
    {"id":"saltbloom_flats","profession_id":"herbalism","region_id":"salinas_orveth","name":"Llanura de flor salina","item_id":"saltbloom","required_skill":151,"profession_xp":180,"min_yield":1,"max_yield":3,"respawn_seconds":1200},
    {"id":"tidegrass_pool","profession_id":"herbalism","region_id":"salinas_orveth","name":"Poza de hierba de marea","item_id":"tidegrass","required_skill":175,"profession_xp":205,"min_yield":1,"max_yield":2,"respawn_seconds":1500},
    {"id":"mirror_thistle_patch","profession_id":"herbalism","region_id":"salinas_orveth","name":"Parche de cardo espejo","item_id":"mirror_thistle","required_skill":200,"profession_xp":230,"min_yield":1,"max_yield":2,"respawn_seconds":1800},
    {"id":"saltcrawler_shells","profession_id":"skinning","region_id":"salinas_orveth","name":"Caparazones de reptador salino","item_id":"saltcrawler_chitin","required_skill":151,"profession_xp":180,"min_yield":1,"max_yield":3,"respawn_seconds":1200},
    {"id":"mirror_jackal_pelt","profession_id":"skinning","region_id":"salinas_orveth","name":"Rastro de chacales espejo","item_id":"mirror_jackal_hide","required_skill":175,"profession_xp":205,"min_yield":1,"max_yield":2,"respawn_seconds":1500},
    {"id":"drowned_echo_fibers","profession_id":"skinning","region_id":"salinas_orveth","name":"Fibras del eco sumergido","item_id":"drowned_echo_fiber","required_skill":200,"profession_xp":230,"min_yield":1,"max_yield":2,"respawn_seconds":1800},
]


def profession_region_cap(character_level: int) -> int:
    if character_level >= 21:
        return 225
    if character_level >= 11:
        return 150
    return 75


def profession_level_for_region(region_id: str) -> int:
    return int(REGIONS[region_id]["min_player_level"])


def profession_xp_needed(skill_level: int) -> int:
    """Curva inicial de XP profesional, independiente de la experiencia del héroe."""
    return 30 + max(0, int(skill_level) - 1) * 4


def profession_rank_name(skill_level: int) -> str:
    if skill_level <= 75:
        return "Aprendiz"
    if skill_level <= 150:
        return "Oficial"
    if skill_level <= 225:
        return "Experto"
    return "Maestro"
