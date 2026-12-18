"""Catálogo de mazmorras de cinco jugadores y jefes de mundo de GAME ANK."""
from __future__ import annotations

DUNGEONS = {
    "camera_cartografica": {"name":"Cámara Cartográfica","icon":"🗺️","description":"Una cámara enterrada bajo Aster conserva las rutas anteriores a la fractura de Ankara.","min_level":5,"zone":"aster","recommended_party":5,"encounters":["cinder_hound","broken_herald","chamber_sentinel"],"boss_id":"chamber_sentinel","type":"dungeon"},
    "vault_aster": {"name":"Bóveda del Primer Umbral","icon":"🏛️","description":"Las cámaras altas de Aster guardan el mapa que condujo a la primera fractura.","min_level":10,"zone":"aster","recommended_party":5,"encounters":["shard_burrower","amber_wyvern","ancient_cartographer"],"boss_id":"ancient_cartographer","type":"dungeon"},
    "catacumbas_nhalor": {"name":"Catacumbas de Nhalor","icon":"🌫️","description":"Bajo la Cuenca, una red de túneles conserva las señales que precedieron a la niebla.","min_level":15,"zone":"cuenca_nhalor","recommended_party":5,"encounters":["dust_hare","mist_sentinel","mist_warden_boss"],"boss_id":"mist_warden_boss","type":"dungeon"},
    "archivo_campanas": {"name":"Archivo de las Campanas","icon":"🔔","description":"El archivo registra cada sonido que la Hermandad intentó borrar de la Cuenca.","min_level":20,"zone":"cuenca_nhalor","recommended_party":5,"encounters":["bell_warden","glass_serpent","cuenca_chronicler"],"boss_id":"cuenca_chronicler","type":"dungeon"},
    "foso_sal": {"name":"Foso de Vidrio Salino","icon":"🌊","description":"La marea inversa alimenta una arena bajo las salinas donde despierta un leviatán.","min_level":25,"zone":"salinas_orveth","recommended_party":5,"encounters":["drowned_echo","mirror_knight","saltglass_leviathan"],"boss_id":"saltglass_leviathan","type":"dungeon"},
    "observatorio_inverso": {"name":"Observatorio de la Ruta Inversa","icon":"🔮","description":"El observatorio permite ver caminos que nunca existieron y está custodiado por el archivista.","min_level":30,"zone":"salinas_orveth","recommended_party":5,"encounters":["tide_cantor","veiled_waykeeper","inverse_archivist"],"boss_id":"inverse_archivist","type":"dungeon"},
    "corazon_vaelora": {"name":"Corazón de Vaelora","icon":"🌳","description":"Las raíces del bosque forman una cámara viva que protege la memoria de sus guardianes.","min_level":35,"zone":"bosque_vaelora","recommended_party":5,"encounters":["fractured_grovekeeper","sap_centipede","vaelora_grove_heart"],"boss_id":"vaelora_grove_heart","type":"dungeon"},
    "archivo_nombres": {"name":"Archivo de los Nombres","icon":"📜","description":"La cámara final de Vaelora conserva los nombres que la Hermandad quiso borrar.","min_level":40,"zone":"bosque_vaelora","recommended_party":5,"encounters":["ancient_rootkeeper","veil_panther","heart_of_names"],"boss_id":"heart_of_names","type":"dungeon"},
    "ciudadela_ceniza": {"name":"Ciudadela de Ceniza","icon":"🔥","description":"Una ciudad-fundición se mantiene en pie sobre un crisol que consume todo lo que toca.","min_level":45,"zone":"citadel_ceniza","recommended_party":5,"encounters":["ash_hound","ember_knight","cinder_colossus"],"boss_id":"cinder_colossus","type":"dungeon"},
    "templo_aurora": {"name":"Templo del Cenit","icon":"🌠","description":"El templo recoge la luz de una aurora que no pertenece a ningún cielo conocido.","min_level":50,"zone":"citadel_ceniza","recommended_party":5,"encounters":["aurora_herald","boreal_serpent","zenith_guardian"],"boss_id":"zenith_guardian","type":"dungeon"},
    "espira_abismo": {"name":"Espira del Abismo","icon":"🌌","description":"Una torre suspendida entre constelaciones conduce a la noche que precede al final.","min_level":55,"zone":"firmamento_quebrado","recommended_party":5,"encounters":["void_stalker","astral_devourer","eclipse_harbinger"],"boss_id":"eclipse_harbinger","type":"dungeon"},
    "trono_umbral": {"name":"Trono del Umbral","icon":"👑","description":"El Trono del Umbral se encuentra más allá de las rutas conocidas y solo se abre a una compañía preparada.","min_level":60,"zone":"firmamento_quebrado","recommended_party":5,"encounters":["rift_reaver","chronal_drake","fragment_echo"],"boss_id":"fragment_echo","type":"dungeon"},
    "world_cinder_colossus": {"name":"Coloso del Crisol","icon":"🔥","description":"Jefe de mundo de la Ciudadela de Ceniza. Reúne una compañía completa para contener sus golpes de área.","min_level":45,"zone":"citadel_ceniza","recommended_party":5,"encounters":["cinder_colossus"],"boss_id":"cinder_colossus","type":"world_boss"},
    "world_zenith_guardian": {"name":"Guardián del Cenit","icon":"🌠","description":"Jefe de mundo del Templo del Cenit. Sus pulsos castigan a los grupos sin defensa sostenida.","min_level":50,"zone":"citadel_ceniza","recommended_party":5,"encounters":["zenith_guardian"],"boss_id":"zenith_guardian","type":"world_boss"},
    "world_eclipse_harbinger": {"name":"Heraldo del Eclipse","icon":"🌑","description":"Jefe de mundo de la Espira del Abismo. Sin sanación constante, el grupo se desmorona.","min_level":55,"zone":"firmamento_quebrado","recommended_party":5,"encounters":["eclipse_harbinger"],"boss_id":"eclipse_harbinger","type":"world_boss"},
    "world_fragment_echo": {"name":"Eco del Fragmento","icon":"👑","description":"Jefe de mundo final. La compañía debe resistir fases de daño extremo y mantener presión constante.","min_level":60,"zone":"firmamento_quebrado","recommended_party":5,"encounters":["fragment_echo"],"boss_id":"fragment_echo","type":"world_boss"},
}

DUNGEON_DIFFICULTIES = {
    "normal": {"name":"Normal","min_level":5,"hp_multiplier":1.0,"attack_multiplier":1.0,"defense_multiplier":1.0,"reward_multiplier":1.0},
    "heroic": {"name":"Heroica","min_level":10,"hp_multiplier":1.45,"attack_multiplier":1.25,"defense_multiplier":1.15,"reward_multiplier":1.4},
    "mythic": {"name":"Mítica","min_level":15,"hp_multiplier":1.9,"attack_multiplier":1.5,"defense_multiplier":1.3,"reward_multiplier":1.9},
}


def available_dungeons(character_level: int) -> list[dict]:
    level = max(1, int(character_level))
    return [
        {"id": dungeon_id, **dungeon}
        for dungeon_id, dungeon in DUNGEONS.items()
        if dungeon.get("type", "dungeon") == "dungeon"
        and level >= int(dungeon["min_level"])
    ]


def available_world_bosses(character_level: int) -> list[dict]:
    level = max(1, int(character_level))
    return [
        {"id": boss_id, **boss}
        for boss_id, boss in DUNGEONS.items()
        if boss.get("type") == "world_boss" and level >= int(boss["min_level"])
    ]
