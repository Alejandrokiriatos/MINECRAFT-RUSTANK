"""Profesiones de GAME ANK: datos originales, diseño aprobado 2026-12-17.

7 profesiones principales (máximo 2 por personaje) + Cocina secundaria
gratuita. Habilidad 1-300 en 4 rangos por región (75/150/225/300).
"""
from __future__ import annotations

PROFESSIONS = {
    "mineria": {"name": "Minería", "icon": "⛏️", "kind": "gathering",
                "description": "Menas, piedra y gemas en bruto de las rutas de Alderyn.",
                "feeds": "Herrería y Joyería"},
    "herboristeria": {"name": "Herboristería", "icon": "🌿", "kind": "gathering",
                      "description": "Plantas, raíces y savia para pociones y cocina.",
                      "feeds": "Alquimia y Cocina"},
    "desuello": {"name": "Desuello", "icon": "🐾", "kind": "gathering",
                 "description": "Pieles, escamas y restos de las criaturas que derrotas.",
                 "feeds": "Peletería"},
    "herreria": {"name": "Herrería", "icon": "🔨", "kind": "crafting",
                 "description": "Armas, armadura pesada, escudos y piedras de afilar.",
                 "feeds": "Equipo sólido y afilado temporal"},
    "peleteria": {"name": "Peletería", "icon": "🧵", "kind": "crafting",
                  "description": "Armadura ligera, capas y parches de refuerzo.",
                  "feeds": "Equipo ágil y parches vendibles"},
    "alquimia": {"name": "Alquimia", "icon": "🧪", "kind": "crafting",
                 "description": "Pociones de salud y elixires que se gastan siempre.",
                 "feeds": "Consumibles con demanda constante"},
    "joyeria": {"name": "Joyería", "icon": "💎", "kind": "crafting",
                "description": "Anillos, amuletos y gemas talladas para todos.",
                "feeds": "Accesorios a medida"},
    "cocina": {"name": "Cocina", "icon": "🍲", "kind": "secondary",
               "description": "Comida de camino con beneficio pequeño. No ocupa hueco.",
               "feeds": "Banquetes para ti y tu grupo"},
}
MAIN_PROFESSIONS = [p for p, d in PROFESSIONS.items() if d["kind"] != "secondary"]
GATHERING = ["mineria", "herboristeria", "desuello"]
CRAFTING = ["herreria", "peleteria", "alquimia", "joyeria"]
RANKS = [(75, "Aprendiz"), (150, "Oficial"), (225, "Experto"), (300, "Maestro")]
RANK_UNLOCK_COST = {75: 50, 150: 200, 225: 800}  # oro para subir de rango
LEARN_COST = 0  # desde nivel 1, sin oro (orden del propietario)
TOOL_COST = {1: 100, 2: 500, 3: 2000}
GATHER_COOLDOWN_SECONDS = 25

REGIONS = ["aster", "cuenca_nhalor", "salinas_orveth", "bosque_vaelora"]
REGION_NAMES = {"aster": "Aster", "cuenca_nhalor": "Cuenca de Nhalor",
                "salinas_orveth": "Salinas de Orveth",
                "bosque_vaelora": "Bosque de Vaelora"}

# Materiales por región: (común, poco común, raro) con nombre original.
_MATERIAL_NAMES = {
    "mineria": [("Mena cobriza", "Piedra de Aster", "Esquirla de alba"),
                ("Mena de eco", "Obsidiana bruta", "Cristal de señal"),
                ("Mena salina", "Vidrio de sal", "Perla espejo"),
                ("Mena de raíz", "Corteza mineral", "Corazón rúnico")],
    "herboristeria": [("Raíz de alba", "Flor de caravana", "Semilla de ruta"),
                      ("Flor de bruma", "Junco de polvo", "Eco en flor"),
                      ("Junco salobre", "Flor de espejo", "Sal de cantor"),
                      ("Savia antigua", "Hoja de nombres", "Flor del velo")],
    "desuello": [("Piel áspera", "Cuero de lobo", "Garra negra"),
                 ("Escama de grieta", "Piel de araña", "Seda de obsidiana"),
                 ("Piel espejo", "Escama vítrea", "Corazón salobre"),
                 ("Piel de zarza", "Corteza viva", "Astas rúnicas")],
}
_MEAT_NAMES = ["Carne de camino", "Carne de bruma", "Carne salobre", "Carne de zarza"]
_RARITY = ["common", "uncommon", "rare"]
_PRICE = [3, 12, 60, 10, 40, 220, 35, 130, 650, 110, 420, 2000]

def material_id(profession: str, tier: int, rarity_index: int) -> str:
    return f"mat_{profession}_{tier}_{rarity_index}"

def meat_id(tier: int) -> str:
    return f"mat_carne_{tier}"

PROFESSION_ITEMS: dict[str, dict] = {}
for _prof, _tiers in _MATERIAL_NAMES.items():
    for _tier, _names in enumerate(_tiers):
        for _ri, _name in enumerate(_names):
            PROFESSION_ITEMS[material_id(_prof, _tier, _ri)] = {
                "name": _name, "slot": None, "rarity": _RARITY[_ri],
                "level": 1 + _tier * 10, "attack": 0, "defense": 0,
                "price": _PRICE[_tier * 3 + _ri], "kind": "material",
                "description": f"Material de {PROFESSIONS[_prof]['name']} de "
                               f"{REGION_NAMES[REGIONS[_tier]]}."}
for _tier, _name in enumerate(_MEAT_NAMES):
    PROFESSION_ITEMS[meat_id(_tier)] = {
        "name": _name, "slot": None, "rarity": "common",
        "level": 1 + _tier * 10, "attack": 0, "defense": 0,
        "price": 4 + _tier * 12, "kind": "material",
        "description": "Ingrediente de Cocina de las criaturas de la región."}

# --- Desuello: qué animal da qué recurso -----------------------------------
# Cada bestia despellejable da su recurso principal claro, el material común
# de su región, a veces el raro de la región y carne para Cocina si es
# comestible. Las bestias nuevas tienen recurso propio; las de siempre dan
# el poco común de su región como recurso principal.
def beast_item_id(enemy_id: str) -> str:
    return f"mat_bestia_{enemy_id}"

# enemy_id: (tier, nombre del recurso propio o None, probabilidad de carne)
_SKINNING_SPEC = {
    # Aster
    "river_fox": (0, "Piel de zorro de ribera", 0.5),
    "road_wolf": (0, None, 0.5),
    "caravan_boar": (0, "Cuero de jabalí de caravana", 0.7),
    "ruin_beetle": (0, None, 0.0),
    "cinder_hound": (0, None, 0.4),
    "ruin_hawk": (0, "Plumas de halcón de ruina", 0.25),
    "shard_burrower": (0, None, 0.0),
    "amber_wyvern": (0, None, 0.3),
    "quarry_bear": (0, "Piel de oso de cantera", 0.6),
    "storm_howler": (0, None, 0.4),
    # Cuenca de Nhalor
    "dust_hare": (1, "Piel de liebre de polvo", 0.6),
    "obsidian_spider": (1, None, 0.0),
    "echo_bat": (1, "Alas de murciélago del eco", 0.2),
    "crystal_wolf": (1, None, 0.5),
    "terrace_puma": (1, "Piel de puma de terraza", 0.6),
    "signal_crocodile": (1, "Escamas de cocodrilo de señales", 0.5),
    "glass_serpent": (1, None, 0.3),
    # Salinas de Orveth
    "salt_fox": (2, "Piel de zorro de sal", 0.5),
    "saltcrawler": (2, None, 0.4),
    "mirror_jackal": (2, None, 0.5),
    "brine_turtle": (2, "Caparazón salobre", 0.5),
    "glass_scorpion": (2, None, 0.0),
    "mirror_vulture": (2, "Plumas espejo", 0.25),
    "tide_serpent": (2, "Escamas de marea", 0.4),
    # Bosque de Vaelora
    "thorn_rabbit": (3, "Piel de conejo de zarza", 0.6),
    "runehart_stag": (3, None, 0.6),
    "sap_owl": (3, "Plumas de búho de savia", 0.25),
    "morrow_leaf_eater": (3, None, 0.2),
    "moss_boar": (3, "Cuero de jabalí de musgo", 0.7),
    "sap_centipede": (3, None, 0.0),
    "veil_panther": (3, "Piel de pantera del velo", 0.6),
}
SKINNING_YIELDS: dict[str, dict] = {}
for _eid, (_tier, _own, _meat_chance) in _SKINNING_SPEC.items():
    if _own:
        PROFESSION_ITEMS[beast_item_id(_eid)] = {
            "name": _own, "slot": None, "rarity": "uncommon",
            "level": 1 + _tier * 10, "attack": 0, "defense": 0,
            "price": _PRICE[_tier * 3 + 1], "kind": "material",
            "description": f"Recurso de Desuello de {REGION_NAMES[REGIONS[_tier]]}. "
                           "Se usa en Peletería y se vende en el Mercado."}
    SKINNING_YIELDS[_eid] = {
        "tier": _tier,
        "primary": beast_item_id(_eid) if _own else material_id("desuello", _tier, 1),
        "common": material_id("desuello", _tier, 0),
        "rare": material_id("desuello", _tier, 2),
        "meat_chance": _meat_chance,
    }

def skinning_required(enemy_level: int, tier: int) -> int:
    """Habilidad de Desuello según la bestia: las de fin de región piden más."""
    return tier * 75 + ((enemy_level - 1) % 10) * 7 + 1

# Nodos de recolección: 4 por profesión y región, habilidad creciente.
_NODE_NAMES = {
    "mineria": [["Cantera del camino", "Ruinas bajas", "Veta del refugio", "Corte de la caravana"],
                ["Grieta del eco", "Túneles de polvo", "Cantera de señales", "Veta de obsidiana"],
                ["Salinas vítreas", "Mina sumergida", "Espejos de sal", "Galería del cantor"],
                ["Raíces mineralizadas", "Cámara de corteza", "Veta del velo", "Corazón de la arboleda"]],
    "herboristeria": [["Ribera del alba", "Caravana perdida", "Huerto del refugio", "Claro de rutas"],
                      ["Bruma baja", "Orilla de señales", "Juncal de polvo", "Claro del eco"],
                      ["Juncales salobres", "Espejos de sal", "Orilla del cantor", "Jardín vítreo"],
                      ["Savia antigua", "Claro de nombres", "Arboleda del velo", "Raíz madre"]],
}
NODES: dict[str, dict] = {}
for _prof in ("mineria", "herboristeria"):
    for _tier, _region in enumerate(REGIONS):
        for _i, _name in enumerate(_NODE_NAMES[_prof][_tier]):
            _nid = f"nodo_{_prof}_{_tier}_{_i}"
            NODES[_nid] = {
                "id": _nid, "name": _name, "profession": _prof,
                "region": _region, "tier": _tier,
                "skill_required": _tier * 75 + (1, 20, 40, 60)[_i],
                "charges": 3,
                "respawn_seconds": 480 + _i * 120 + _tier * 60,  # 8-15 min
                "danger": _i >= 2,  # nodos buenos junto a enemigos
            }

def skill_color(skill: int, required: int) -> str:
    """Ventana útil estilo clásico: naranja/amarillo/verde/gris."""
    diff = skill - required
    if diff < 0:
        return "bloqueado"
    if diff <= 15:
        return "naranja"
    if diff <= 35:
        return "amarillo"
    if diff <= 60:
        return "verde"
    return "gris"

SKILL_GAIN_CHANCE = {"naranja": 0.50, "amarillo": 0.30, "verde": 0.12,
                     "gris": 0.0, "bloqueado": 0.0}
COLOR_LABELS = {"naranja": "🟠", "amarillo": "🟡", "verde": "🟢",
                "gris": "⚪", "bloqueado": "🔒"}

def effect_summary(effect: dict | None) -> str:
    """Texto corto y claro de lo que hace un consumible."""
    if not effect:
        return ""
    parts = []
    if effect.get("heal"):
        parts.append(f"cura {effect['heal']} de salud" +
                     (" al grupo" if effect.get("group") else ""))
    buff_atk = int(effect.get("buff_attack", 0))
    buff_def = int(effect.get("buff_defense", 0))
    if buff_atk and buff_def:
        parts.append(f"+{buff_atk} ataque y +{buff_def} defensa")
    elif buff_atk:
        parts.append(f"+{buff_atk} ataque")
    elif buff_def:
        parts.append(f"+{buff_def} defensa")
    if buff_atk or buff_def:
        parts.append(f"durante {int(effect.get('minutes', 30))} min")
    return ", ".join(parts)

TOOL_TIER_NAMES = {0: "Manos vacías", 1: "Herramienta de aprendiz",
                   2: "Herramienta de oficial", 3: "Herramienta de maestro"}

def rank_for_cap(cap: int) -> str:
    for limit, name in RANKS:
        if cap <= limit:
            return name
    return "Maestro"

# --- Recetas ---------------------------------------------------------------
# Plantillas por profesión: (nombre por tramo, producto, materiales, habilidad)
_TIER_LEVEL = [5, 15, 25, 35]
_TIER_PRICE = [70, 320, 900, 2400]

def _add_item(item_id, name, slot, kind, tier, attack, defense, rarity="rare",
              bound=False, effect=None):
    PROFESSION_ITEMS[item_id] = {
        "name": name, "slot": slot, "rarity": rarity,
        "level": _TIER_LEVEL[tier], "attack": attack, "defense": defense,
        "price": _TIER_PRICE[tier], "kind": kind,
        "bound_to_crafter": bound,
        "description": "Fabricado por un profesional de Alderyn." +
                       (" Solo lo puede usar quien lo fabricó." if bound else ""),
        **({"effect": effect} if effect else {})}

RECIPES: dict[str, dict] = {}

def _recipe(profession, tier, index, name, product_id, materials, skill_offset):
    rid = f"receta_{profession}_{tier}_{index}"
    RECIPES[rid] = {
        "id": rid, "profession": profession, "tier": tier, "name": name,
        "product_id": product_id, "materials": materials,
        "skill_required": tier * 75 + skill_offset}

# Herrería: lingote (procesado), arma, pecho, piedra de afilar; pieza ligada en maestro.
_H_NAMES = [("Lingote cobrizo", "Daga de cantera", "Broquel remachado", "Piedra de afilar basta"),
            ("Lingote de eco", "Espada de señal", "Peto de obsidiana", "Piedra de afilar fina"),
            ("Lingote salino", "Sable vítreo", "Placa espejo", "Cadena de escudo"),
            ("Lingote de raíz", "Hoja de zarza forjada", "Coraza de corteza mineral", "Piedra de afilar rúnica")]
_P_NAMES = [("Cuero curtido", "Botas de sendero", "Guantes de agarre", "Parche de refuerzo menor"),
            ("Cuero de grieta", "Capa de bruma", "Grebas de escama", "Parche de refuerzo"),
            ("Cuero espejo", "Manto salobre", "Botas vítreas", "Parche mayor"),
            ("Cuero de zarza", "Capa del velo", "Coraza de corteza viva", "Parche rúnico")]
_A_NAMES = [("Poción menor de salud", "Elixir de pulso", "Tónico de raíz", "Poción de aguante"),
            ("Poción de salud", "Elixir de bruma", "Frasco de grupo menor", "Tónico de señales"),
            ("Poción mayor de salud", "Elixir espejo", "Antídoto salobre", "Frasco de marea"),
            ("Poción de savia antigua", "Elixir del velo", "Frasco de grupo mayor", "Tónico de nombres")]
_J_NAMES = [("Anillo cobrizo", "Amuleto de raíz", "Gema de alba tallada", "Anillo de caravana"),
            ("Anillo de eco", "Amuleto de señal", "Gema de bruma", "Anillo de obsidiana"),
            ("Anillo espejo", "Amuleto de perla", "Gema salina", "Anillo del cantor"),
            ("Anillo rúnico", "Amuleto de nombres", "Gema del velo", "Anillo de zarza")]
_C_NAMES = [("Guiso de camino", "Caldo de raíz", "Asado de caravana", "Pan de ruta"),
            ("Caldo de bruma", "Guiso de señales", "Asado de grieta", "Sopa de polvo"),
            ("Asado salobre", "Guiso espejo", "Caldo del cantor", "Banquete de sal"),
            ("Banquete de Vaelora", "Guiso de savia", "Asado de zarza", "Caldo de nombres")]

for tier in range(4):
    atk = [7, 18, 32, 48][tier]; dfn = [6, 15, 27, 40][tier]
    # Herrería
    lingote = f"craft_lingote_{tier}"
    PROFESSION_ITEMS[lingote] = {
        "name": _H_NAMES[tier][0], "slot": None, "rarity": "uncommon",
        "level": _TIER_LEVEL[tier], "attack": 0, "defense": 0,
        "price": _PRICE[tier * 3] * 3, "kind": "material",
        "description": "Metal listo para la fragua."}
    _recipe("herreria", tier, 0, _H_NAMES[tier][0], lingote,
            {material_id("mineria", tier, 0): 2}, 1)
    arma = f"craft_arma_herreria_{tier}"
    _add_item(arma, _H_NAMES[tier][1], "weapon", "weapon", tier, atk, 1,
              bound=(tier == 3))
    _recipe("herreria", tier, 1, _H_NAMES[tier][1], arma,
            {lingote: 3, material_id("mineria", tier, 1): 1}, 20)
    pecho = f"craft_pecho_herreria_{tier}"
    _add_item(pecho, _H_NAMES[tier][2], "chest" if tier % 2 else "offhand",
              "armor", tier, 1, dfn, bound=(tier == 3))
    _recipe("herreria", tier, 2, _H_NAMES[tier][2], pecho,
            {lingote: 4, material_id("mineria", tier, 1): 2}, 40)
    afilar = f"craft_afilar_{tier}"
    _add_item(afilar, _H_NAMES[tier][3], None, "consumable", tier, 0, 0,
              rarity="uncommon",
              effect={"buff_attack": 2 + tier * 3, "minutes": 30})
    _recipe("herreria", tier, 3, _H_NAMES[tier][3], afilar,
            {material_id("mineria", tier, 1): 2}, 55)
    # Peletería
    cuero = f"craft_cuero_{tier}"
    PROFESSION_ITEMS[cuero] = {
        "name": _P_NAMES[tier][0], "slot": None, "rarity": "uncommon",
        "level": _TIER_LEVEL[tier], "attack": 0, "defense": 0,
        "price": _PRICE[tier * 3] * 3, "kind": "material",
        "description": "Cuero tratado y listo para coser."}
    _recipe("peleteria", tier, 0, _P_NAMES[tier][0], cuero,
            {material_id("desuello", tier, 0): 2}, 1)
    botas = f"craft_pieza_peleteria_{tier}_a"
    _add_item(botas, _P_NAMES[tier][1], "feet" if tier % 2 == 0 else "cloak",
              "armor", tier, 2 + tier * 3, dfn - 2, bound=(tier == 3))
    _recipe("peleteria", tier, 1, _P_NAMES[tier][1], botas,
            {cuero: 3, material_id("desuello", tier, 1): 1}, 20)
    guantes = f"craft_pieza_peleteria_{tier}_b"
    _add_item(guantes, _P_NAMES[tier][2], "hands" if tier % 2 == 0 else "legs",
              "armor", tier, 2 + tier * 3, dfn - 1, bound=(tier == 3))
    _recipe("peleteria", tier, 2, _P_NAMES[tier][2], guantes,
            {cuero: 4, material_id("desuello", tier, 1): 2}, 40)
    parche = f"craft_parche_{tier}"
    _add_item(parche, _P_NAMES[tier][3], None, "consumable", tier, 0, 0,
              rarity="uncommon",
              effect={"buff_defense": 2 + tier * 3, "minutes": 30})
    _recipe("peleteria", tier, 3, _P_NAMES[tier][3], parche,
            {cuero: 2}, 55)
    # Alquimia
    pocion = f"craft_pocion_{tier}"
    _add_item(pocion, _A_NAMES[tier][0], None, "consumable", tier, 0, 0,
              rarity="uncommon", effect={"heal": [60, 180, 420, 900][tier]})
    _recipe("alquimia", tier, 0, _A_NAMES[tier][0], pocion,
            {material_id("herboristeria", tier, 0): 2}, 1)
    elixir = f"craft_elixir_{tier}"
    _add_item(elixir, _A_NAMES[tier][1], None, "consumable", tier, 0, 0,
              effect={"buff_attack": 3 + tier * 3,
                      "buff_defense": 3 + tier * 3, "minutes": 30})
    _recipe("alquimia", tier, 1, _A_NAMES[tier][1], elixir,
            {material_id("herboristeria", tier, 0): 2,
             material_id("herboristeria", tier, 1): 1}, 25)
    frasco = f"craft_frasco_{tier}"
    _add_item(frasco, _A_NAMES[tier][2], None, "consumable", tier, 0, 0,
              effect={"heal": [40, 120, 300, 650][tier], "group": True})
    _recipe("alquimia", tier, 2, _A_NAMES[tier][2], frasco,
            {material_id("herboristeria", tier, 1): 2,
             material_id("herboristeria", tier, 2): 1}, 45)
    tonico = f"craft_tonico_{tier}"
    _add_item(tonico, _A_NAMES[tier][3], None, "consumable", tier, 0, 0,
              rarity="uncommon",
              effect={"buff_defense": 4 + tier * 3, "minutes": 30})
    _recipe("alquimia", tier, 3, _A_NAMES[tier][3], tonico,
            {material_id("herboristeria", tier, 0): 3}, 60)
    # Joyería
    anillo = f"craft_anillo_{tier}"
    _add_item(anillo, _J_NAMES[tier][0], "ring", "accessory", tier,
              3 + tier * 6, 2 + tier * 4, bound=(tier == 3))
    _recipe("joyeria", tier, 0, _J_NAMES[tier][0], anillo,
            {material_id("mineria", tier, 0): 3}, 1)
    amuleto = f"craft_amuleto_{tier}"
    _add_item(amuleto, _J_NAMES[tier][1], "amulet", "accessory", tier,
              2 + tier * 5, 3 + tier * 5, bound=(tier == 3))
    _recipe("joyeria", tier, 1, _J_NAMES[tier][1], amuleto,
            {material_id("mineria", tier, 1): 2,
             material_id("herboristeria", tier, 1): 1}, 25)
    gema = f"craft_gema_{tier}"
    _add_item(gema, _J_NAMES[tier][2], None, "consumable", tier, 0, 0,
              effect={"buff_attack": 2 + tier * 2,
                      "buff_defense": 2 + tier * 2, "minutes": 60})
    _recipe("joyeria", tier, 2, _J_NAMES[tier][2], gema,
            {material_id("mineria", tier, 2): 1}, 45)
    anillo2 = f"craft_anillo_b_{tier}"
    _add_item(anillo2, _J_NAMES[tier][3], "ring", "accessory", tier,
              4 + tier * 6, 3 + tier * 4)
    _recipe("joyeria", tier, 3, _J_NAMES[tier][3], anillo2,
            {material_id("mineria", tier, 0): 2,
             material_id("mineria", tier, 1): 2}, 60)
    # Cocina
    for idx in range(4):
        comida = f"craft_comida_{tier}_{idx}"
        _add_item(comida, _C_NAMES[tier][idx], None, "consumable", tier, 0, 0,
                  rarity="common" if idx < 2 else "uncommon",
                  effect={"buff_attack": 1 + tier * 2 + idx,
                          "buff_defense": 1 + tier * 2,
                          "heal": 20 + tier * 40, "minutes": 30,
                          "food": True})
        _recipe("cocina", tier, idx, _C_NAMES[tier][idx], comida,
                {meat_id(tier): 1 + idx,
                 material_id("herboristeria", tier, 0): 1},
                (1, 20, 40, 60)[idx])

# Recetas que aprovechan los recursos de bestia (una por tramo y profesión).
_BEAST_RECIPE = [
    ("Manto de pieles de Aster", "Asado de jabalí de caravana",
     "river_fox", "quarry_bear", "caravan_boar"),
    ("Capa de alas de Nhalor", "Asado de puma de terraza",
     "echo_bat", "signal_crocodile", "terrace_puma"),
    ("Manto de escamas de Orveth", "Asado de zorro de sal",
     "brine_turtle", "tide_serpent", "salt_fox"),
    ("Manto de pantera del velo", "Asado de jabalí de musgo",
     "sap_owl", "veil_panther", "moss_boar"),
]
for tier, (manto, asado, beast_a, beast_b, beast_meat) in enumerate(_BEAST_RECIPE):
    pieza = f"craft_manto_bestia_{tier}"
    _add_item(pieza, manto, "cloak", "armor", tier,
              3 + tier * 3, [5, 14, 26, 39][tier])
    _recipe("peleteria", tier, 4, manto, pieza,
            {beast_item_id(beast_a): 2, beast_item_id(beast_b): 1,
             f"craft_cuero_{tier}": 2}, 65)
    comida = f"craft_asado_bestia_{tier}"
    _add_item(comida, asado, None, "consumable", tier, 0, 0,
              rarity="uncommon",
              effect={"buff_attack": 3 + tier * 2,
                      "buff_defense": 2 + tier * 2,
                      "heal": 40 + tier * 60, "minutes": 30, "food": True})
    _recipe("cocina", tier, 4, asado, comida,
            {meat_id(tier): 2, beast_item_id(beast_meat): 1}, 65)

def recipes_for(profession: str) -> list[dict]:
    return sorted((r for r in RECIPES.values() if r["profession"] == profession),
                  key=lambda r: r["skill_required"])

def used_in(item_id: str) -> list[str]:
    return [r["name"] for r in RECIPES.values() if item_id in r["materials"]]
