"""Bandas originales de GAME ANK inspiradas en el diseño de encuentros de ICC 10.

No reutilizan nombres ni textos de jefes protegidos: toman ideas de diseño
como cambios de fase, plagas, adds, intercambio de amenaza y daño de banda.
"""
RAID_PARTY_SIZE = 10
RAID_REQUIRED_TANKS = 2
RAID_REQUIRED_HEALERS = 2
RAID_REQUIRED_DPS = 4
RAID_REQUIRED_HEALING_ASSIGNMENTS = ("tank", "raid")
RAID_REQUIRED_TANK_ASSIGNMENTS = ("main", "off")
RAID_REQUIRED_GEAR_PIECES = 7
RAID_MAX_ROUNDS_PER_BOSS = 28

RAIDS = {
    "bastion_vigilia": {
        "name": "Bastión de la Vigilia",
        "icon": "🏰",
        "description": "Primera banda de diez. La expedición debe dominar el intercambio de tanques, limpiar las plagas y sobrevivir a un soberano que cambia de fase.",
        "min_level": 5, "max_level": 10, "tier": 1,
        "minimum_gear_level": 8, "minimum_gear_tier": 1,
        "minimum_gear_pieces": 7,
        "gear_items": [f"raid_1_{slot}" for slot in ("weapon","head","chest","hands","legs","feet","offhand")],
        "xp_reward": 950,
        "bosses": [
            {"id":"frost_gatekeeper","name":"Centinela del Umbral Helado","hp":7600,"attack":30,"raid_damage":7,"defense":5,"special_every":4,"special_damage":14,"enrage_round":23,"mechanic":"frost","phases":[{"at":0.65,"name":"Aliento glacial","raid_damage":10},{"at":0.30,"name":"Pilares de hielo","raid_damage":14}]},
            {"id":"plague_matron","name":"Matriarca de la Peste Cenicienta","hp":8900,"attack":34,"raid_damage":8,"defense":6,"special_every":3,"special_damage":17,"enrage_round":22,"mechanic":"plague","phases":[{"at":0.60,"name":"Nube infecciosa","raid_damage":13},{"at":0.25,"name":"Eclosión de esporas","raid_damage":17}]},
            {"id":"ashen_sovereign","name":"Soberano de la Ceniza Eterna","hp":11200,"attack":38,"raid_damage":9,"defense":7,"special_every":3,"special_damage":19,"enrage_round":21,"mechanic":"soul","phases":[{"at":0.70,"name":"Marca del soberano","raid_damage":13},{"at":0.40,"name":"Almas encadenadas","raid_damage":17},{"at":0.15,"name":"Último invierno","raid_damage":23}]},
        ],
    },
    "cripta_campanas": {
        "name": "Cripta de las Campanas",
        "icon": "🔔",
        "description": "Banda de nivel medio. Sus guardianes alternan ataques de sangre, oleadas de criaturas y pulsos que exigen coordinación de sanación.",
        "min_level": 15, "max_level": 20, "tier": 2,
        "minimum_gear_level": 15, "minimum_gear_tier": 2,
        "minimum_gear_pieces": 7,
        "gear_items": [f"raid_2_{slot}" for slot in ("weapon","head","chest","hands","legs","feet","offhand")],
        "xp_reward": 2100,
        "bosses": [
            {"id":"bloodbound_duke","name":"Duque de Sangre Sellada","hp":18800,"attack":56,"raid_damage":12,"defense":12,"special_every":4,"special_damage":22,"enrage_round":23,"mechanic":"blood","phases":[{"at":0.65,"name":"Pacto carmesí","raid_damage":17},{"at":0.30,"name":"Drenaje vital","raid_damage":21}]},
            {"id":"crypt_devourer","name":"Devorador de la Cripta","hp":20500,"attack":60,"raid_damage":13,"defense":13,"special_every":3,"special_damage":25,"enrage_round":22,"mechanic":"adds","phases":[{"at":0.60,"name":"Llamada de los caídos","raid_damage":20},{"at":0.25,"name":"Marea de huesos","raid_damage":24}]},
            {"id":"bell_tyrant","name":"Tirano de la Campana Negra","hp":24800,"attack":66,"raid_damage":15,"defense":15,"special_every":3,"special_damage":28,"enrage_round":21,"mechanic":"soul","phases":[{"at":0.70,"name":"Campanada de ruptura","raid_damage":20},{"at":0.40,"name":"Cosecha de nombres","raid_damage":24},{"at":0.15,"name":"Silencio absoluto","raid_damage":31}]},
        ],
    },
    "trono_marea": {
        "name": "Trono de la Marea Inversa",
        "icon": "🌊",
        "description": "Banda avanzada. Los espejos duplican amenazas, el agua altera el ritmo del combate y el jefe final castiga los errores de posicionamiento.",
        "min_level": 25, "max_level": 30, "tier": 3,
        "minimum_gear_level": 25, "minimum_gear_tier": 3,
        "minimum_gear_pieces": 7,
        "gear_items": [f"raid_3_{slot}" for slot in ("weapon","head","chest","hands","legs","feet","offhand")],
        "xp_reward": 3900,
        "bosses": [
            {"id":"mirror_colossus","name":"Coloso de los Mil Reflejos","hp":34500,"attack":88,"raid_damage":19,"defense":20,"special_every":4,"special_damage":32,"enrage_round":23,"mechanic":"mirror","phases":[{"at":0.65,"name":"Reflejos hostiles","raid_damage":25},{"at":0.30,"name":"Fragmentación","raid_damage":30}]},
            {"id":"drowned_empress","name":"Emperatriz de las Profundidades","hp":37200,"attack":94,"raid_damage":21,"defense":22,"special_every":3,"special_damage":36,"enrage_round":22,"mechanic":"tide","phases":[{"at":0.60,"name":"Marea creciente","raid_damage":28},{"at":0.25,"name":"Abismo abierto","raid_damage":34}]},
            {"id":"inverse_archon","name":"Arconte de la Marea Inversa","hp":43800,"attack":102,"raid_damage":24,"defense":24,"special_every":3,"special_damage":40,"enrage_round":21,"mechanic":"frost","phases":[{"at":0.70,"name":"Reloj invertido","raid_damage":30},{"at":0.40,"name":"Prisión de cristal","raid_damage":35},{"at":0.15,"name":"Marea final","raid_damage":44}]},
        ],
    },
    "corazon_vaelora": {
        "name": "Corazón de Vaelora",
        "icon": "🌳",
        "description": "Banda final del nivel 40. Tres encuentros de varias fases ponen a prueba la amenaza, la curación de banda, la sanación de tanques y el daño sostenido.",
        "min_level": 35, "max_level": 40, "tier": 4,
        "minimum_gear_level": 35, "minimum_gear_tier": 4,
        "minimum_gear_pieces": 7,
        "gear_items": [f"raid_4_{slot}" for slot in ("weapon","head","chest","hands","legs","feet","offhand")],
        "xp_reward": 6500,
        "bosses": [
            {"id":"root_colossus","name":"Coloso de las Raíces Negras","hp":62000,"attack":126,"raid_damage":28,"defense":31,"special_every":4,"special_damage":48,"enrage_round":23,"mechanic":"adds","phases":[{"at":0.65,"name":"Raíces invasoras","raid_damage":36},{"at":0.30,"name":"Despertar del bosque","raid_damage":42}]},
            {"id":"nameless_voice","name":"Voz sin Nombre","hp":68000,"attack":134,"raid_damage":31,"defense":33,"special_every":3,"special_damage":52,"enrage_round":22,"mechanic":"soul","phases":[{"at":0.60,"name":"Eco de los ausentes","raid_damage":40},{"at":0.25,"name":"Borrado de memoria","raid_damage":48}]},
            {"id":"vaelora_monarch","name":"Monarca del Corazón Eterno","hp":79000,"attack":145,"raid_damage":34,"defense":36,"special_every":3,"special_damage":58,"enrage_round":21,"mechanic":"soul","phases":[{"at":0.70,"name":"La corte despierta","raid_damage":42},{"at":0.40,"name":"Juicio de los nombres","raid_damage":50},{"at":0.15,"name":"Última raíz","raid_damage":64}]},
        ],
    },
}


def available_raids(level: int) -> list[dict]:
    safe = int(level)
    return [
        {"id": raid_id, **raid}
        for raid_id, raid in RAIDS.items()
        if int(raid["min_level"]) <= safe <= int(raid["max_level"])
    ]
