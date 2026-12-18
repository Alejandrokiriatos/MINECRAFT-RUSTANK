"""Catálogo inicial de equipo de GAME ANK. Objetos originales y balance provisional."""
from __future__ import annotations

SLOTS = {
    "weapon": "Arma", "head": "Cabeza", "chest": "Pecho", "hands": "Manos",
    "legs": "Piernas", "feet": "Pies", "offhand": "Mano secundaria",
    "ring": "Anillo", "amulet": "Amuleto", "cloak": "Capa",
}

RARITIES = {
    "common": ("Común", "⚪"), "uncommon": ("Poco común", "🟢"),
    "rare": ("Raro", "🔵"), "epic": ("Épico", "🟣"), "legendary": ("Legendario", "🟠"),
}

# Se comparten armas y armaduras entre clases compatibles: no hay un catálogo
# artificialmente limitado a unos pocos objetos exclusivos por clase.
ITEMS = {
    "rusty_sword": {"name":"Espada de guardia gastada","slot":"weapon","rarity":"common","level":1,"attack":2,"defense":0,"price":8,"kind":"weapon"},
    "oak_staff": {"name":"Bastón de roble nudoso","slot":"weapon","rarity":"common","level":1,"attack":1,"defense":1,"price":8,"kind":"weapon"},
    "hunter_bow": {"name":"Arco de cazador remendado","slot":"weapon","rarity":"common","level":1,"attack":2,"defense":0,"price":8,"kind":"weapon"},
    "iron_axe": {"name":"Hacha de hierro de cantera","slot":"weapon","rarity":"uncommon","level":4,"attack":5,"defense":0,"price":32,"kind":"weapon"},
    "blue_wand": {"name":"Vara de vidrio azulado","slot":"weapon","rarity":"uncommon","level":4,"attack":4,"defense":1,"price":32,"kind":"weapon"},
    "traveler_hood": {"name":"Capucha del caminante","slot":"head","rarity":"common","level":1,"attack":0,"defense":1,"price":5,"kind":"armor"},
    "patched_vest": {"name":"Jubón de viaje remendado","slot":"chest","rarity":"common","level":1,"attack":0,"defense":2,"price":7,"kind":"armor"},
    "leather_gloves": {"name":"Guantes de cuero curtido","slot":"hands","rarity":"common","level":1,"attack":0,"defense":1,"price":4,"kind":"armor"},
    "trail_leggings": {"name":"Calzas del sendero","slot":"legs","rarity":"common","level":1,"attack":0,"defense":1,"price":5,"kind":"armor"},
    "soft_boots": {"name":"Botas de suela blanda","slot":"feet","rarity":"common","level":1,"attack":0,"defense":1,"price":4,"kind":"armor"},
    "wooden_buckler": {"name":"Broquel de fresno","slot":"offhand","rarity":"common","level":1,"attack":0,"defense":2,"price":7,"kind":"armor"},
    "copper_ring": {"name":"Anillo de cobre grabado","slot":"ring","rarity":"common","level":1,"attack":1,"defense":0,"price":6,"kind":"accessory"},
    "river_amulet": {"name":"Amuleto de piedra de río","slot":"amulet","rarity":"common","level":1,"attack":0,"defense":1,"price":6,"kind":"accessory"},
    "scout_hood": {"name":"Capucha del explorador gris","slot":"head","rarity":"uncommon","level":4,"attack":1,"defense":2,"price":20,"kind":"armor"},
    "reinforced_coat": {"name":"Coraza ligera reforzada","slot":"chest","rarity":"uncommon","level":4,"attack":0,"defense":5,"price":28,"kind":"armor"},
    "grip_gloves": {"name":"Guantes de agarre firme","slot":"hands","rarity":"uncommon","level":4,"attack":1,"defense":2,"price":18,"kind":"armor"},
    "warden_leggings": {"name":"Grebas del guardián","slot":"legs","rarity":"uncommon","level":4,"attack":0,"defense":3,"price":22,"kind":"armor"},
    "swift_boots": {"name":"Botas de paso ligero","slot":"feet","rarity":"uncommon","level":4,"attack":1,"defense":2,"price":20,"kind":"armor"},
    "iron_buckler": {"name":"Broquel de hierro martillado","slot":"offhand","rarity":"uncommon","level":4,"attack":0,"defense":4,"price":25,"kind":"armor"},
    "amber_ring": {"name":"Anillo de ámbar vivo","slot":"ring","rarity":"uncommon","level":4,"attack":2,"defense":1,"price":24,"kind":"accessory"},
    "herald_amulet": {"name":"Amuleto del heraldo","slot":"amulet","rarity":"uncommon","level":4,"attack":1,"defense":2,"price":24,"kind":"accessory"},
    "aster_blade": {"name":"Filo de Aster","slot":"weapon","rarity":"rare","level":8,"attack":9,"defense":1,"price":90,"kind":"weapon"},
    "storm_staff": {"name":"Báculo de tormenta menor","slot":"weapon","rarity":"rare","level":8,"attack":8,"defense":2,"price":90,"kind":"weapon"},
    "deepwood_bow": {"name":"Arco de madera profunda","slot":"weapon","rarity":"rare","level":8,"attack":9,"defense":0,"price":90,"kind":"weapon"},
    "sentinel_helm": {"name":"Yelmo del centinela","slot":"head","rarity":"rare","level":8,"attack":1,"defense":4,"price":55,"kind":"armor"},
    "caravan_plate": {"name":"Peto recuperado de la caravana","slot":"chest","rarity":"rare","level":8,"attack":0,"defense":8,"price":75,"kind":"armor"},
    "rune_gloves": {"name":"Guantes con runas de Aster","slot":"hands","rarity":"rare","level":8,"attack":2,"defense":4,"price":50,"kind":"armor"},
    "stoneguard_legs": {"name":"Grebas de piedra guardiana","slot":"legs","rarity":"rare","level":8,"attack":0,"defense":6,"price":60,"kind":"armor"},
    "windrunner_boots": {"name":"Botas del corredor del viento","slot":"feet","rarity":"rare","level":8,"attack":2,"defense":4,"price":55,"kind":"armor"},
    "rune_buckler": {"name":"Broquel de runa antigua","slot":"offhand","rarity":"rare","level":8,"attack":1,"defense":7,"price":70,"kind":"armor"},
    "moon_ring": {"name":"Anillo de luna quebrada","slot":"ring","rarity":"rare","level":8,"attack":4,"defense":2,"price":65,"kind":"accessory"},
    "hermandad_amulet": {"name":"Amuleto de la Hermandad","slot":"amulet","rarity":"rare","level":8,"attack":3,"defense":3,"price":65,"kind":"accessory"},
    "wolf_pelt_boots": {"name":"Botas de piel de lobo","slot":"feet","rarity":"common","level":1,"attack":0,"defense":2,"price":12,"kind":"armor"},
    "bandit_sabre": {"name":"Sable mellado del salteador","slot":"weapon","rarity":"common","level":2,"attack":4,"defense":0,"price":18,"kind":"weapon"},
    "beetle_shell_vest": {"name":"Chaleco de caparazón","slot":"chest","rarity":"uncommon","level":2,"attack":0,"defense":4,"price":27,"kind":"armor"},
    "goblin_spark_knife": {"name":"Cuchillo chispeante goblin","slot":"weapon","rarity":"uncommon","level":4,"attack":7,"defense":0,"price":42,"kind":"weapon"},
    "warden_signet": {"name":"Anillo del guardián hueco","slot":"ring","rarity":"rare","level":8,"attack":4,"defense":3,"price":72,"kind":"accessory"},
    "cinder_maul": {"name":"Maza de escoria ardiente","slot":"weapon","rarity":"uncommon","level":5,"attack":8,"defense":1,"price":48,"kind":"weapon"},
    "ember_guard": {"name":"Pechera de brasas apagadas","slot":"chest","rarity":"uncommon","level":5,"attack":0,"defense":7,"price":46,"kind":"armor"},
    "shale_hood": {"name":"Capucha de pizarra roja","slot":"head","rarity":"uncommon","level":5,"attack":1,"defense":4,"price":31,"kind":"armor"},
    "claw_wristband": {"name":"Brazal de garra negra","slot":"hands","rarity":"rare","level":5,"attack":4,"defense":3,"price":52,"kind":"armor"},
    "burrower_greaves": {"name":"Grebas del excavador","slot":"legs","rarity":"rare","level":6,"attack":1,"defense":7,"price":62,"kind":"armor"},
    "crystal_recurve": {"name":"Arco recurvo de cristal","slot":"weapon","rarity":"rare","level":6,"attack":11,"defense":1,"price":78,"kind":"weapon"},
    "mapkeeper_mantle": {"name":"Manto del guardamapas","slot":"cloak","rarity":"rare","level":6,"attack":2,"defense":5,"price":74,"kind":"armor"},
    "shard_ring": {"name":"Anillo de esquirla tallada","slot":"ring","rarity":"rare","level":6,"attack":5,"defense":3,"price":70,"kind":"accessory"},
    "herald_scepter": {"name":"Cetro del heraldo roto","slot":"weapon","rarity":"rare","level":7,"attack":13,"defense":2,"price":104,"kind":"weapon"},
    "hollow_cuirass": {"name":"Coraza del juramento vacío","slot":"chest","rarity":"rare","level":7,"attack":1,"defense":10,"price":98,"kind":"armor"},
    "wyvern_scale_helm": {"name":"Yelmo de escamas de ámbar","slot":"head","rarity":"rare","level":8,"attack":3,"defense":7,"price":118,"kind":"armor"},
    "storm_treads": {"name":"Grebas del paso tormentoso","slot":"feet","rarity":"rare","level":8,"attack":2,"defense":8,"price":112,"kind":"armor"},
    "sunspun_cape": {"name":"Capa tejida al sol","slot":"cloak","rarity":"epic","level":8,"attack":4,"defense":6,"price":145,"kind":"armor"},
    "howler_bow": {"name":"Arco del último aullido","slot":"weapon","rarity":"epic","level":9,"attack":16,"defense":1,"price":168,"kind":"weapon"},
    "thunder_girdle": {"name":"Cinturón de trueno contenido","slot":"chest","rarity":"epic","level":9,"attack":2,"defense":12,"price":156,"kind":"armor"},
    "north_star_cloak": {"name":"Capa de la estrella del norte","slot":"cloak","rarity":"epic","level":9,"attack":5,"defense":8,"price":172,"kind":"armor"},
    "archivist_diadem": {"name":"Diadema del archivista","slot":"head","rarity":"epic","level":5,"attack":4,"defense":5,"price":92,"kind":"armor"},
    "treaty_sentinel_plate": {"name":"Placa del centinela del Pacto","slot":"chest","rarity":"epic","level":5,"attack":1,"defense":12,"price":118,"kind":"armor"},
    "cartographer_staff": {"name":"Báculo del primer cartógrafo","slot":"weapon","rarity":"epic","level":10,"attack":19,"defense":4,"price":220,"kind":"weapon"},
    "fractured_ankara_ring": {"name":"Anillo de Ankara fracturada","slot":"ring","rarity":"epic","level":10,"attack":10,"defense":7,"price":215,"kind":"accessory"},
    "gem_of_first_route": {"name":"Gema de la primera ruta","slot":"amulet","rarity":"legendary","level":10,"attack":15,"defense":12,"price":380,"kind":"accessory"},
    "riftglass_blade": {"name":"Filo de vidrio de grieta","slot":"weapon","rarity":"rare","level":11,"attack":20,"defense":2,"price":255,"kind":"weapon"},
    "cuenca_scout_hood": {"name":"Capucha del rastreador de Nhalor","slot":"head","rarity":"rare","level":11,"attack":3,"defense":8,"price":180,"kind":"armor"},
    "dustweave_coat": {"name":"Manto tejido con polvo de señal","slot":"chest","rarity":"rare","level":12,"attack":2,"defense":13,"price":220,"kind":"armor"},
    "tunnel_claws": {"name":"Guanteletes de túnel","slot":"hands","rarity":"rare","level":13,"attack":8,"defense":7,"price":205,"kind":"armor"},
    "echo_compass": {"name":"Brújula de eco persistente","slot":"ring","rarity":"epic","level":13,"attack":8,"defense":6,"price":285,"kind":"accessory"},
    "obsidian_legguards": {"name":"Grebas de obsidiana negra","slot":"legs","rarity":"rare","level":14,"attack":3,"defense":15,"price":245,"kind":"armor"},
    "mist_sentinel_crest": {"name":"Cimera del centinela de bruma","slot":"head","rarity":"epic","level":15,"attack":7,"defense":13,"price":330,"kind":"armor"},
    "signal_buckler": {"name":"Broquel de señales antiguas","slot":"offhand","rarity":"epic","level":15,"attack":3,"defense":17,"price":345,"kind":"armor"},
    "faceless_glaive": {"name":"Alabarda del rostro ausente","slot":"weapon","rarity":"epic","level":16,"attack":25,"defense":4,"price":390,"kind":"weapon"},
    "crystal_hide_vest": {"name":"Coraza de piel cristalina","slot":"chest","rarity":"epic","level":17,"attack":5,"defense":19,"price":410,"kind":"armor"},
    "bellkeeper_cloak": {"name":"Capa del custodio de campanas","slot":"cloak","rarity":"epic","level":18,"attack":8,"defense":14,"price":445,"kind":"armor"},
    "resonance_staff": {"name":"Báculo de resonancia profunda","slot":"weapon","rarity":"epic","level":18,"attack":29,"defense":6,"price":470,"kind":"weapon"},
    "glass_serpent_diadem": {"name":"Diadema de la serpiente vítrea","slot":"head","rarity":"epic","level":19,"attack":10,"defense":16,"price":485,"kind":"armor"},
    "chime_ring": {"name":"Anillo de campanadas mudas","slot":"ring","rarity":"epic","level":19,"attack":12,"defense":9,"price":460,"kind":"accessory"},
    "chronicle_cape": {"name":"Capa del cronista oculto","slot":"cloak","rarity":"epic","level":20,"attack":12,"defense":20,"price":590,"kind":"armor"},
    "inverse_route_seal": {"name":"Sello de la ruta inversa","slot":"amulet","rarity":"legendary","level":20,"attack":25,"defense":22,"price":950,"kind":"accessory"},
    "saltglass_sabre": {"name":"Sable de vidrio salino","slot":"weapon","rarity":"epic","level":21,"attack":34,"defense":5,"price":720,"kind":"weapon"},
    "orveth_traveler_wrap": {"name":"Manto del viajero de Orveth","slot":"cloak","rarity":"rare","level":21,"attack":8,"defense":19,"price":510,"kind":"armor"},
    "mirror_shard_ring": {"name":"Anillo de esquirla espejo","slot":"ring","rarity":"epic","level":22,"attack":17,"defense":12,"price":650,"kind":"accessory"},
    "sunken_signal_amulet": {"name":"Amuleto de la señal sumergida","slot":"amulet","rarity":"epic","level":22,"attack":12,"defense":18,"price":680,"kind":"accessory"},
    "brineweave_chest": {"name":"Coraza de tejido salobre","slot":"chest","rarity":"epic","level":23,"attack":7,"defense":27,"price":760,"kind":"armor"},
    "salt_prayer_gloves": {"name":"Guantes de la oración salina","slot":"hands","rarity":"rare","level":23,"attack":13,"defense":16,"price":610,"kind":"armor"},
    "glassbarb_leggings": {"name":"Grebas de aguijón vítreo","slot":"legs","rarity":"epic","level":24,"attack":10,"defense":25,"price":790,"kind":"armor"},
    "drowned_echo_cloak": {"name":"Capa del eco sumergido","slot":"cloak","rarity":"epic","level":25,"attack":14,"defense":24,"price":860,"kind":"armor"},
    "tideglass_staff": {"name":"Báculo de vidrio de marea","slot":"weapon","rarity":"epic","level":25,"attack":39,"defense":8,"price":920,"kind":"weapon"},
    "mirror_knight_plate": {"name":"Placa del caballero espejo","slot":"chest","rarity":"epic","level":26,"attack":12,"defense":35,"price":1050,"kind":"armor"},
    "tide_watcher_helm": {"name":"Yelmo del vigía de mareas","slot":"head","rarity":"epic","level":27,"attack":14,"defense":31,"price":980,"kind":"armor"},
    "cantor_resonance_robe": {"name":"Túnica de resonancia del cantor","slot":"chest","rarity":"epic","level":28,"attack":19,"defense":29,"price":1180,"kind":"armor"},
    "inverse_tide_ring": {"name":"Anillo de la marea inversa","slot":"ring","rarity":"epic","level":28,"attack":23,"defense":18,"price":1160,"kind":"accessory"},
    "veiled_waykeeper_hood": {"name":"Capucha del guardarrutas velado","slot":"head","rarity":"epic","level":29,"attack":20,"defense":32,"price":1320,"kind":"armor"},
    "inverse_archivist_mantle": {"name":"Manto del archivista inverso","slot":"cloak","rarity":"legendary","level":30,"attack":28,"defense":42,"price":1950,"kind":"armor"},
    "heart_of_reverse_route": {"name":"Corazón de la ruta inversa","slot":"amulet","rarity":"legendary","level":30,"attack":42,"defense":34,"price":2300,"kind":"accessory"},
    "briar_thorn_blade": {"name":"Filo de espina de Vaelora","slot":"weapon","rarity":"epic","level":31,"attack":45,"defense":7,"price":2450,"kind":"weapon"},
    "vaelora_walker_cloak": {"name":"Capa del caminante de Vaelora","slot":"cloak","rarity":"epic","level":31,"attack":12,"defense":26,"price":1780,"kind":"armor"},
    "runeheart_ring": {"name":"Anillo del corazón rúnico","slot":"ring","rarity":"epic","level":32,"attack":23,"defense":16,"price":1900,"kind":"accessory"},
    "barkweave_armor": {"name":"Coraza de corteza tejida","slot":"chest","rarity":"epic","level":32,"attack":9,"defense":34,"price":2050,"kind":"armor"},
    "wisp_gloves": {"name":"Guantes del espectro de corteza","slot":"hands","rarity":"epic","level":33,"attack":18,"defense":22,"price":1860,"kind":"armor"},
    "rootbound_leggings": {"name":"Grebas de raíz firme","slot":"legs","rarity":"epic","level":34,"attack":13,"defense":32,"price":2160,"kind":"armor"},
    "echo_bark_hood": {"name":"Capucha del eco de corteza","slot":"head","rarity":"epic","level":34,"attack":16,"defense":28,"price":2110,"kind":"armor"},
    "grovekeeper_helm": {"name":"Yelmo del guardabosques fracturado","slot":"head","rarity":"epic","level":35,"attack":21,"defense":35,"price":2580,"kind":"armor"},
    "sap_resonance_staff": {"name":"Báculo de resonancia de savia","slot":"weapon","rarity":"epic","level":35,"attack":54,"defense":10,"price":2800,"kind":"weapon"},
    "mycelium_shield": {"name":"Escudo de micelio antiguo","slot":"offhand","rarity":"epic","level":36,"attack":8,"defense":39,"price":2380,"kind":"armor"},
    "moss_colossus_boots": {"name":"Botas del coloso de musgo","slot":"feet","rarity":"epic","level":37,"attack":14,"defense":36,"price":2400,"kind":"armor"},
    "namekeeper_amulet": {"name":"Amuleto del guardanombres","slot":"amulet","rarity":"epic","level":37,"attack":24,"defense":22,"price":2520,"kind":"accessory"},
    "deepwood_cuirass": {"name":"Coraza de madera profunda","slot":"chest","rarity":"epic","level":38,"attack":12,"defense":43,"price":2870,"kind":"armor"},
    "ancient_root_staff": {"name":"Báculo de la raíz antigua","slot":"weapon","rarity":"epic","level":39,"attack":62,"defense":13,"price":3200,"kind":"weapon"},
    "veil_of_names": {"name":"Velo de los nombres borrados","slot":"cloak","rarity":"legendary","level":40,"attack":29,"defense":44,"price":4100,"kind":"armor"},
    "heartwood_crown": {"name":"Corona del corazón de madera","slot":"head","rarity":"legendary","level":40,"attack":38,"defense":52,"price":4600,"kind":"armor"},
    "name_without_shadow": {"name":"Nombre sin sombra","slot":"amulet","rarity":"legendary","level":40,"attack":49,"defense":39,"price":4900,"kind":"accessory"},
}


# Equipo de mazmorra normal que habilita el acceso a bandas. Se marca por
# tramo y solo se entrega mediante botín de jefes de mazmorra normal.
NORMAL_DUNGEON_GEAR_SETS = {
    1: ["aster_blade","sentinel_helm","caravan_plate","rune_gloves","stoneguard_legs","windrunner_boots","rune_buckler"],
    2: ["faceless_glaive","mist_sentinel_crest","crystal_hide_vest","signal_buckler","bellkeeper_cloak","chime_ring","inverse_route_seal"],
    3: ["tideglass_staff","tide_watcher_helm","mirror_knight_plate","drowned_echo_cloak","inverse_tide_ring","heart_of_reverse_route","orveth_tideguard_shield"],
    4: ["sap_resonance_staff","grovekeeper_helm","deepwood_cuirass","mycelium_shield","moss_colossus_boots","veil_of_names","name_without_shadow"],
}
for _tier, _gear_ids in NORMAL_DUNGEON_GEAR_SETS.items():
    for _gear_id in _gear_ids:
        if _gear_id in ITEMS:
            ITEMS[_gear_id]["normal_dungeon_tier"] = _tier

# Escudo normal de Orveth: completa el conjunto de siete ranuras del tercer tramo.
ITEMS["orveth_tideguard_shield"] = {
    "name":"Escudo del vigía de Orveth","slot":"offhand","rarity":"epic",
    "level":26,"attack":8,"defense":34,"price":1080,"kind":"armor",
    "normal_dungeon_tier":3,
}

# Recompensas de banda: equipo épico garantizado al completar la banda.
RAID_GEAR_ITEMS = {
    "raid_1_weapon": {"name":"Filo de la Vigilia","slot":"weapon","rarity":"epic","level":10,"attack":23,"defense":3,"price":2200,"kind":"weapon","raid_tier":1,"description":"Pieza de élite de la banda 1; recompensa del asalto de nivel 10."},
    "raid_1_head": {"name":"Yelmo del Juramento","slot":"head","rarity":"epic","level":10,"attack":3,"defense":14,"price":2200,"kind":"armor","raid_tier":1,"description":"Pieza de élite de la banda 1; recompensa del asalto de nivel 10."},
    "raid_1_chest": {"name":"Coraza del Guardián","slot":"chest","rarity":"epic","level":10,"attack":2,"defense":20,"price":2200,"kind":"armor","raid_tier":1,"description":"Pieza de élite de la banda 1; recompensa del asalto de nivel 10."},
    "raid_1_hands": {"name":"Guanteletes de la Vigilia","slot":"hands","rarity":"epic","level":10,"attack":2,"defense":11,"price":2200,"kind":"armor","raid_tier":1,"description":"Pieza de élite de la banda 1; recompensa del asalto de nivel 10."},
    "raid_1_legs": {"name":"Grebas del Bastión","slot":"legs","rarity":"epic","level":10,"attack":1,"defense":13,"price":2200,"kind":"armor","raid_tier":1,"description":"Pieza de élite de la banda 1; recompensa del asalto de nivel 10."},
    "raid_1_feet": {"name":"Botas del Centinela","slot":"feet","rarity":"epic","level":10,"attack":1,"defense":11,"price":2200,"kind":"armor","raid_tier":1,"description":"Pieza de élite de la banda 1; recompensa del asalto de nivel 10."},
    "raid_1_offhand": {"name":"Égida del Juramento","slot":"offhand","rarity":"epic","level":10,"attack":0,"defense":16,"price":2200,"kind":"armor","raid_tier":1,"description":"Pieza de élite de la banda 1; recompensa del asalto de nivel 10."},
    "raid_2_weapon": {"name":"Alabarda del Último Sello","slot":"weapon","rarity":"epic","level":20,"attack":38,"defense":7,"price":4400,"kind":"weapon","raid_tier":2,"description":"Pieza de élite de la banda 2; recompensa del asalto de nivel 20."},
    "raid_2_head": {"name":"Corona de la Campana","slot":"head","rarity":"epic","level":20,"attack":6,"defense":29,"price":4400,"kind":"armor","raid_tier":2,"description":"Pieza de élite de la banda 2; recompensa del asalto de nivel 20."},
    "raid_2_chest": {"name":"Peto del Cronista","slot":"chest","rarity":"epic","level":20,"attack":3,"defense":36,"price":4400,"kind":"armor","raid_tier":2,"description":"Pieza de élite de la banda 2; recompensa del asalto de nivel 20."},
    "raid_2_hands": {"name":"Manoplas de la Cripta","slot":"hands","rarity":"epic","level":20,"attack":3,"defense":22,"price":4400,"kind":"armor","raid_tier":2,"description":"Pieza de élite de la banda 2; recompensa del asalto de nivel 20."},
    "raid_2_legs": {"name":"Grebas del Eco","slot":"legs","rarity":"epic","level":20,"attack":2,"defense":25,"price":4400,"kind":"armor","raid_tier":2,"description":"Pieza de élite de la banda 2; recompensa del asalto de nivel 20."},
    "raid_2_feet": {"name":"Botas de la Resonancia","slot":"feet","rarity":"epic","level":20,"attack":2,"defense":23,"price":4400,"kind":"armor","raid_tier":2,"description":"Pieza de élite de la banda 2; recompensa del asalto de nivel 20."},
    "raid_2_offhand": {"name":"Escudo de la Campana","slot":"offhand","rarity":"epic","level":20,"attack":1,"defense":30,"price":4400,"kind":"armor","raid_tier":2,"description":"Pieza de élite de la banda 2; recompensa del asalto de nivel 20."},
    "raid_3_weapon": {"name":"Tridente de la Marea Inversa","slot":"weapon","rarity":"epic","level":30,"attack":54,"defense":12,"price":6600,"kind":"weapon","raid_tier":3,"description":"Pieza de élite de la banda 3; recompensa del asalto de nivel 30."},
    "raid_3_head": {"name":"Yelmo del Abismo","slot":"head","rarity":"epic","level":30,"attack":12,"defense":42,"price":6600,"kind":"armor","raid_tier":3,"description":"Pieza de élite de la banda 3; recompensa del asalto de nivel 30."},
    "raid_3_chest": {"name":"Coraza del Caballero Espejo","slot":"chest","rarity":"epic","level":30,"attack":6,"defense":55,"price":6600,"kind":"armor","raid_tier":3,"description":"Pieza de élite de la banda 3; recompensa del asalto de nivel 30."},
    "raid_3_hands": {"name":"Guantes de la Marea","slot":"hands","rarity":"epic","level":30,"attack":5,"defense":34,"price":6600,"kind":"armor","raid_tier":3,"description":"Pieza de élite de la banda 3; recompensa del asalto de nivel 30."},
    "raid_3_legs": {"name":"Grebas del Naufragio","slot":"legs","rarity":"epic","level":30,"attack":4,"defense":38,"price":6600,"kind":"armor","raid_tier":3,"description":"Pieza de élite de la banda 3; recompensa del asalto de nivel 30."},
    "raid_3_feet": {"name":"Botas del Oleaje","slot":"feet","rarity":"epic","level":30,"attack":4,"defense":35,"price":6600,"kind":"armor","raid_tier":3,"description":"Pieza de élite de la banda 3; recompensa del asalto de nivel 30."},
    "raid_3_offhand": {"name":"Égida de Orveth","slot":"offhand","rarity":"epic","level":30,"attack":3,"defense":46,"price":6600,"kind":"armor","raid_tier":3,"description":"Pieza de élite de la banda 3; recompensa del asalto de nivel 30."},
    "raid_4_weapon": {"name":"Báculo del Corazón Verde","slot":"weapon","rarity":"epic","level":40,"attack":74,"defense":18,"price":8800,"kind":"weapon","raid_tier":4,"description":"Pieza de élite de la banda 4; recompensa del asalto de nivel 40."},
    "raid_4_head": {"name":"Corona de la Raíz Antigua","slot":"head","rarity":"epic","level":40,"attack":18,"defense":62,"price":8800,"kind":"armor","raid_tier":4,"description":"Pieza de élite de la banda 4; recompensa del asalto de nivel 40."},
    "raid_4_chest": {"name":"Coraza del Nombre Eterno","slot":"chest","rarity":"epic","level":40,"attack":10,"defense":78,"price":8800,"kind":"armor","raid_tier":4,"description":"Pieza de élite de la banda 4; recompensa del asalto de nivel 40."},
    "raid_4_hands": {"name":"Guantes del Guardanombres","slot":"hands","rarity":"epic","level":40,"attack":8,"defense":49,"price":8800,"kind":"armor","raid_tier":4,"description":"Pieza de élite de la banda 4; recompensa del asalto de nivel 40."},
    "raid_4_legs": {"name":"Grebas de Savia","slot":"legs","rarity":"epic","level":40,"attack":7,"defense":55,"price":8800,"kind":"armor","raid_tier":4,"description":"Pieza de élite de la banda 4; recompensa del asalto de nivel 40."},
    "raid_4_feet": {"name":"Botas del Coloso","slot":"feet","rarity":"epic","level":40,"attack":6,"defense":51,"price":8800,"kind":"armor","raid_tier":4,"description":"Pieza de élite de la banda 4; recompensa del asalto de nivel 40."},
    "raid_4_offhand": {"name":"Escudo del Último Árbol","slot":"offhand","rarity":"epic","level":40,"attack":5,"defense":66,"price":8800,"kind":"armor","raid_tier":4,"description":"Pieza de élite de la banda 4; recompensa del asalto de nivel 40."},

}
ITEMS.update(RAID_GEAR_ITEMS)


# Materiales, consumibles y equipo fabricado por profesiones.
from profession_data import PROFESSION_ITEMS as _PROFESSION_ITEMS
ITEMS.update(_PROFESSION_ITEMS)

STARTER_ITEMS = ["rusty_sword", "oak_staff", "hunter_bow", "traveler_hood", "patched_vest",
                 "leather_gloves", "trail_leggings", "soft_boots", "wooden_buckler",
                 "copper_ring", "river_amulet"]

def get_item(item_id: str) -> dict | None:
    item = ITEMS.get(item_id)
    return {"id": item_id, **item} if item else None


# Cada clase recibe un arma inicial apropiada y el mismo equipo básico de viaje.
STARTER_WEAPON_BY_CLASS = {
    "bastion": "rusty_sword",
    "juramentado": "rusty_sword",
    "rastreador": "hunter_bow",
    "duelista": "rusty_sword",
    "luminar": "oak_staff",
    "tempestario": "oak_staff",
    "arcanista": "oak_staff",
    "vinculador": "oak_staff",
    "guardaverde": "oak_staff",
    "sepulcral": "oak_staff",
}


def get_starter_items_for_class(class_id: str) -> list[str]:
    """Devuelve el kit inicial sin armas duplicadas y adaptado a la clase."""
    weapon_id = STARTER_WEAPON_BY_CLASS.get(class_id)
    if not weapon_id:
        raise ValueError("No existe un arma inicial para esa clase.")
    gear_ids = [
        item_id for item_id in STARTER_ITEMS
        if item_id in ITEMS and ITEMS[item_id]["slot"] != "weapon"
    ]
    starter_ids = [weapon_id, *gear_ids]
    if len(starter_ids) != len(set(starter_ids)):
        raise ValueError("El equipo inicial contiene objetos duplicados.")
    if any(item_id not in ITEMS for item_id in starter_ids):
        raise ValueError("El equipo inicial contiene un objeto inexistente.")
    return starter_ids
