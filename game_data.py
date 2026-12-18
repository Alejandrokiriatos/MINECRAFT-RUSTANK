"""Catálogos de GAME ANK. La compatibilidad raza-clase es una matriz inicial editable."""
from __future__ import annotations

# El contenido jugable actual termina en el nivel 40.
MAX_CHARACTER_LEVEL = 40

FACTIONS = {
    "pacto": {
        "name": "El Pacto", "icon": "🛡️",
        "motto": "Contener el poder antes de que vuelva a consumir el mundo.",
        "description": "El Pacto cree que Ankara no debe gobernar a quienes la poseen. Sus guardianes protegen los fragmentos, estudian sus efectos y buscan una forma de apagar su influencia sin condenar a los pueblos que dependen de ella.",
    },
    "legion": {
        "name": "La Legión", "icon": "⚔️",
        "motto": "Dominar el poder antes de que el mundo vuelva a temerlo.",
        "description": "La Legión considera que esconder Ankara solo prolonga el sufrimiento. Sus compañías quieren comprender y dirigir su energía para levantar defensas, recuperar territorios y evitar que otros decidan el destino de su gente.",
    },
}

# Las ventajas raciales son cifras de prueba, pendientes de simulación y balance.
# La compatibilidad es una propuesta de trabajo editable, no canon definitivo.
RACES = {
    "pacto": [
        {"id":"auralis","name":"Auralis","icon":"☀️","description":"Pueblos de ciudades altas que aprendieron a escuchar los cambios del cielo.","talent":"Voto del alba: recibe un 1% más de sanación.","compatible_classes":["bastion","juramentado","luminar","arcanista","guardaverde"]},
        {"id":"brumarios","name":"Brumarios","icon":"🌫️","description":"Viajeros de los valles cubiertos de niebla; sobreviven gracias a la paciencia y al sigilo.","talent":"Paso velado: obtiene un 1% de evasión.","compatible_classes":["rastreador","duelista","vinculador","sepulcral","arcanista"]},
        {"id":"keldran","name":"Keldran","icon":"⛰️","description":"Comunidades de canteros y fortificadores, famosas por no abandonar una posición.","talent":"Piel de cantera: obtiene un 1% de armadura física.","compatible_classes":["bastion","juramentado","rastreador","tempestario","sepulcral"]},
        {"id":"nymari","name":"Nymari","icon":"🎼","description":"Pueblos ribereños que conservan tradiciones de memoria, música y disciplina.","talent":"Pulso sereno: recupera un 1% más de recurso de clase.","compatible_classes":["luminar","tempestario","arcanista","guardaverde","duelista"]},
        {"id":"odrakai","name":"Odrakai","icon":"🏹","description":"Exploradores de mesetas que trazan rutas donde otros solo ven precipicios.","talent":"Ojo del vigía: obtiene un 1% de precisión a distancia.","compatible_classes":["rastreador","duelista","bastion","tempestario","arcanista"]},
        {"id":"silvar","name":"Silvar","icon":"🌿","description":"Habitantes de bosques antiguos que pactan con la tierra sin pretender poseerla.","talent":"Savia antigua: obtiene un 1% de resistencia natural.","compatible_classes":["guardaverde","rastreador","luminar","tempestario","vinculador"]},
        {"id":"thaleri","name":"Thaleri","icon":"🌊","description":"Pueblos costeros que construyeron sus hogares entre mareas impredecibles.","talent":"Sangre de marea: obtiene un 1% de resistencia mágica.","compatible_classes":["tempestario","rastreador","duelista","guardaverde","luminar"]},
    ],
    "legion": [
        {"id":"varkh","name":"Varkh","icon":"🐺","description":"Clanes de frontera que convierten la adversidad en disciplina y fuerza colectiva.","talent":"Furia contenida: inflige un 1% más de daño cuando está en peligro.","compatible_classes":["bastion","duelista","juramentado","sepulcral","vinculador"]},
        {"id":"dravari","name":"Dravari","icon":"🔥","description":"Pueblos de tierras volcánicas, acostumbrados a reconstruir después de cada erupción.","talent":"Piel de brasa: obtiene un 1% de resistencia al fuego.","compatible_classes":["bastion","tempestario","arcanista","vinculador","juramentado"]},
        {"id":"umbrios","name":"Umbríos de Khar","icon":"🌑","description":"Moradores de ciudades subterráneas que dominan la orientación en oscuridad total.","talent":"Instinto crepuscular: obtiene un 1% de probabilidad crítica.","compatible_classes":["duelista","sepulcral","vinculador","arcanista","rastreador"]},
        {"id":"xelkar","name":"Xelkar","icon":"⚒️","description":"Peregrinos de llanuras minerales, célebres por su voluntad y sus juramentos.","talent":"Voluntad acerada: reduce un 1% la duración de controles recibidos.","compatible_classes":["juramentado","bastion","luminar","arcanista","tempestario"]},
        {"id":"morvani","name":"Morvani","icon":"🐊","description":"Comunidades de marismas que aprendieron a resistir enfermedades y terrenos hostiles.","talent":"Sangre templada: reduce un 1% el daño de sangrado.","compatible_classes":["guardaverde","sepulcral","luminar","tempestario","vinculador"]},
        {"id":"zhurai","name":"Zhurai","icon":"🌪️","description":"Navegantes de estepas abiertas que leen el viento como otros leen mapas.","talent":"Eco del vendaval: obtiene un 1% de velocidad de acción.","compatible_classes":["rastreador","duelista","tempestario","arcanista","guardaverde"]},
        {"id":"kharvek","name":"Kharvek","icon":"🛡️","description":"Forjadores de fortalezas móviles que valoran la resistencia por encima del brillo.","talent":"Hambre de hierro: recupera un 0,5% del daño infligido como salud.","compatible_classes":["bastion","juramentado","sepulcral","arcanista","vinculador"]},
    ],
}

CLASSES = [
    {"id":"bastion","name":"Bastión","icon":"🛡️","role":"Defensa / daño","description":"Combatiente de primera línea que controla el espacio y protege al grupo."},
    {"id":"juramentado","name":"Juramentado","icon":"✨","role":"Defensa / apoyo","description":"Guerrero consagrado a un voto; combina protección, disciplina y luz ritual."},
    {"id":"rastreador","name":"Rastreador","icon":"🏹","role":"Daño a distancia / control","description":"Especialista en rastreo, trampas y ataques calculados desde lejos."},
    {"id":"duelista","name":"Duelista","icon":"🗡️","role":"Daño / movilidad","description":"Luchador ágil que busca aperturas, debilita y remata objetivos."},
    {"id":"luminar","name":"Luminar","icon":"🌟","role":"Sanación / daño mágico","description":"Canaliza fuerzas de restauración y juicio para sostener o castigar."},
    {"id":"tempestario","name":"Tempestario","icon":"🌩️","role":"Daño / apoyo","description":"Interpreta corrientes elementales y las convierte en protección o tormenta."},
    {"id":"arcanista","name":"Arcanista","icon":"🔮","role":"Daño mágico / control","description":"Estudia patrones de energía y altera el campo de batalla con precisión."},
    {"id":"vinculador","name":"Vinculador","icon":"🕯️","role":"Daño / invocación","description":"Establece pactos con entidades y paga un precio por cada poder prestado."},
    {"id":"guardaverde","name":"Guardaverde","icon":"🌿","role":"Híbrido / sanación","description":"Adopta aspectos de la naturaleza y cambia de función según la necesidad."},
    {"id":"sepulcral","name":"Sepulcral","icon":"☠️","role":"Defensa / daño","description":"Manipula la frontera entre aliento y silencio sin servir necesariamente a la crueldad."},
]



# Roles de grupo disponibles por clase. El jugador puede elegir una función
# válida para su clase; nunca puede declararse tanque/sanador sin tener ese kit.
CLASS_GROUP_ROLES = {
    "bastion": ("tank", "damage"),
    "juramentado": ("tank", "support"),
    "rastreador": ("damage",),
    "duelista": ("damage",),
    "luminar": ("healer", "damage"),
    "tempestario": ("damage", "support"),
    "arcanista": ("damage",),
    "vinculador": ("damage", "support"),
    "guardaverde": ("healer", "support", "damage"),
    "sepulcral": ("tank", "damage"),
}


def get_class_group_roles(class_id: str) -> tuple[str, ...]:
    """Roles que una clase puede asumir de forma válida en una expedición."""
    return CLASS_GROUP_ROLES.get(str(class_id), ())


# Pasivas raciales que ya se pueden aplicar con las mecánicas actuales.
# Las demás descripciones se mantienen pendientes hasta tener su sistema de combate
# correspondiente (recurso de clase, daño elemental, control, sangrado, iniciativa).
RACIAL_COMBAT_EFFECTS = {
    "auralis": {"healing_bonus_pct": 0.01},
    "brumarios": {"evasion_chance": 0.01},
    "keldran": {"physical_damage_reduction_pct": 0.01},
    "varkh": {"low_health_damage_bonus_pct": 0.01},
    "umbrios": {"critical_chance": 0.01},
    "kharvek": {"lifesteal_pct": 0.005},
}


def get_racial_combat_effects(race_id: str) -> dict[str, float]:
    """Devuelve una copia de las pasivas raciales soportadas por el combate actual."""
    return dict(RACIAL_COMBAT_EFFECTS.get(race_id, {}))


def get_race(faction_id: str, race_id: str) -> dict | None:
    return next((race for race in RACES.get(faction_id, []) if race["id"] == race_id), None)


def get_class(class_id: str) -> dict | None:
    return next((item for item in CLASSES if item["id"] == class_id), None)


def get_available_classes(faction_id: str, race_id: str) -> list[dict]:
    """Devuelve solo las clases compatibles con una raza de esa facción."""
    race = get_race(faction_id, race_id)
    if not race:
        return []
    allowed_ids = set(race["compatible_classes"])
    return [item for item in CLASSES if item["id"] in allowed_ids]


def is_class_compatible(faction_id: str, race_id: str, class_id: str) -> bool:
    """Validación central para impedir combinaciones no permitidas."""
    race = get_race(faction_id, race_id)
    return bool(race and class_id in race["compatible_classes"] and get_class(class_id))
