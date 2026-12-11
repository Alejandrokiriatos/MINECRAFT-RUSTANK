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
}

STARTER_ITEMS = ["rusty_sword", "oak_staff", "hunter_bow", "traveler_hood", "patched_vest",
                 "leather_gloves", "trail_leggings", "soft_boots", "wooden_buckler",
                 "copper_ring", "river_amulet"]

def get_item(item_id: str) -> dict | None:
    item = ITEMS.get(item_id)
    return {"id": item_id, **item} if item else None
