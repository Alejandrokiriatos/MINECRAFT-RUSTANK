"""Catálogo inicial de equipo de GAME ANK. Objetos originales y balance provisional."""
from __future__ import annotations

SLOTS = {
    "weapon": "Arma", "head": "Cabeza", "chest": "Pecho", "hands": "Manos",
    "legs": "Piernas", "feet": "Pies", "offhand": "Mano secundaria",
    "ring": "Anillo", "amulet": "Amuleto",
}

RARITIES = {
    "common": ("Común", "⚪"), "uncommon": ("Poco común", "🟢"),
    "rare": ("Raro", "🔵"), "epic": ("Épico", "🟣"),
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
}

STARTER_ITEMS = ["rusty_sword", "oak_staff", "hunter_bow", "traveler_hood", "patched_vest",
                 "leather_gloves", "trail_leggings", "soft_boots", "wooden_buckler",
                 "copper_ring", "river_amulet"]

def get_item(item_id: str) -> dict | None:
    item = ITEMS.get(item_id)
    return {"id": item_id, **item} if item else None
