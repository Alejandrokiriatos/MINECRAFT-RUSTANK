"""Catálogo inicial de contenido. Razas y clases son propuestas editables."""
from __future__ import annotations

FACTIONS = {
    "pacto": {
        "name": "El Pacto",
        "motto": "Contener el poder antes de que vuelva a consumir el mundo.",
        "description": "El Pacto cree que Ankara no debe gobernar a quienes la poseen. Sus guardianes protegen los fragmentos, estudian sus efectos y buscan una forma de apagar su influencia sin condenar a los pueblos que dependen de ella.",
    },
    "legion": {
        "name": "La Legión",
        "motto": "Dominar el poder antes de que el mundo vuelva a temerlo.",
        "description": "La Legión considera que esconder Ankara solo prolonga el sufrimiento. Sus compañías quieren comprender y dirigir su energía para levantar defensas, recuperar territorios y evitar que otros decidan el destino de su gente.",
    },
}

# Las ventajas son pequeñas cifras de prueba, pendientes de simulación y balance.
RACES = {
    "pacto": [
        {"id":"auralis","name":"Auralis","description":"Pueblos de ciudades altas que aprendieron a escuchar los cambios del cielo.","talent":"Voto del alba: recibe un 1% más de sanación."},
        {"id":"brumarios","name":"Brumarios","description":"Viajeros de los valles cubiertos de niebla; sobreviven gracias a la paciencia y al sigilo.","talent":"Paso velado: obtiene un 1% de evasión."},
        {"id":"keldran","name":"Keldran","description":"Comunidades de canteros y fortificadores, famosas por no abandonar una posición.","talent":"Piel de cantera: obtiene un 1% de armadura física."},
        {"id":"nymari","name":"Nymari","description":"Pueblos ribereños que conservan tradiciones de memoria, música y disciplina.","talent":"Pulso sereno: recupera un 1% más de recurso de clase."},
        {"id":"odrakai","name":"Odrakai","description":"Exploradores de mesetas que trazan rutas donde otros solo ven precipicios.","talent":"Ojo del vigía: obtiene un 1% de precisión a distancia."},
        {"id":"silvar","name":"Silvar","description":"Habitantes de bosques antiguos que pactan con la tierra sin pretender poseerla.","talent":"Savia antigua: obtiene un 1% de resistencia natural."},
        {"id":"thaleri","name":"Thaleri","description":"Pueblos costeros que construyeron sus hogares entre mareas impredecibles.","talent":"Sangre de marea: obtiene un 1% de resistencia mágica."},
    ],
    "legion": [
        {"id":"varkh","name":"Varkh","description":"Clanes de frontera que convierten la adversidad en disciplina y fuerza colectiva.","talent":"Furia contenida: inflige un 1% más de daño cuando está en peligro."},
        {"id":"dravari","name":"Dravari","description":"Pueblos de tierras volcánicas, acostumbrados a reconstruir después de cada erupción.","talent":"Piel de brasa: obtiene un 1% de resistencia al fuego."},
        {"id":"umbrios","name":"Umbríos de Khar","description":"Moradores de ciudades subterráneas que dominan la orientación en oscuridad total.","talent":"Instinto crepuscular: obtiene un 1% de probabilidad crítica."},
        {"id":"xelkar","name":"Xelkar","description":"Peregrinos de llanuras minerales, célebres por su voluntad y sus juramentos.","talent":"Voluntad acerada: reduce un 1% la duración de controles recibidos."},
        {"id":"morvani","name":"Morvani","description":"Comunidades de marismas que aprendieron a resistir enfermedades y terrenos hostiles.","talent":"Sangre templada: reduce un 1% el daño de sangrado."},
        {"id":"zhurai","name":"Zhurai","description":"Navegantes de estepas abiertas que leen el viento como otros leen mapas.","talent":"Eco del vendaval: obtiene un 1% de velocidad de acción."},
        {"id":"kharvek","name":"Kharvek","description":"Forjadores de fortalezas móviles que valoran la resistencia por encima del brillo.","talent":"Hambre de hierro: recupera un 0,5% del daño infligido como salud."},
    ],
}

# Arquetipos originales basados en funciones reconocibles del género.
CLASSES = [
    {"id":"bastion","name":"Bastión","role":"Defensa / daño","description":"Combatiente de primera línea que controla el espacio y protege al grupo."},
    {"id":"juramentado","name":"Juramentado","role":"Defensa / apoyo","description":"Guerrero consagrado a un voto; combina protección, disciplina y luz ritual."},
    {"id":"rastreador","name":"Rastreador","role":"Daño a distancia / control","description":"Especialista en rastreo, trampas y ataques calculados desde lejos."},
    {"id":"duelista","name":"Duelista","role":"Daño / movilidad","description":"Luchador ágil que busca aperturas, debilita y remata objetivos."},
    {"id":"luminar","name":"Luminar","role":"Sanación / daño mágico","description":"Canaliza fuerzas de restauración y juicio para sostener o castigar."},
    {"id":"tempestario","name":"Tempestario","role":"Daño / apoyo","description":"Interpreta corrientes elementales y las convierte en protección o tormenta."},
    {"id":"arcanista","name":"Arcanista","role":"Daño mágico / control","description":"Estudia patrones de energía y altera el campo de batalla con precisión."},
    {"id":"vinculador","name":"Vinculador","role":"Daño / invocación","description":"Establece pactos con entidades y paga un precio por cada poder prestado."},
    {"id":"guardaverde","name":"Guardaverde","role":"Híbrido / sanación","description":"Adopta aspectos de la naturaleza y cambia de función según la necesidad."},
    {"id":"sepulcral","name":"Sepulcral","role":"Defensa / daño","description":"Manipula la frontera entre aliento y silencio sin servir necesariamente a la crueldad."},
]

def get_race(faction_id: str, race_id: str) -> dict | None:
    return next((race for race in RACES.get(faction_id, []) if race["id"] == race_id), None)

def get_class(class_id: str) -> dict | None:
    return next((item for item in CLASSES if item["id"] == class_id), None)
