"""Cadena inicial de misiones de GAME ANK, niveles 1–5."""
QUESTS = {
    "caravana_01": {
        "title": "La caravana que no llegó", "level": 1, "type": "investigate",
        "prerequisites": [],
        "summary": "Una caravana se perdió junto al viejo camino de Aster. Sus señales se apagaron al anochecer.",
        "accept": (
            "Ilyra Sen extiende un mapa sobre la mesa del refugio.\n\n"
            "«La caravana de Saren llevaba harina, herramientas y medicinas. No quiero "
            "que juegues al héroe: averigua qué ocurrió y vuelve con algo que podamos comprobar».\n\n"
            "Al salir, notas un olor metálico que viene del camino."
        ),
        "investigate": (
            "La ruta se divide junto a un mojón partido. A un lado hay huellas de ruedas "
            "que abandonan el camino; al otro, una caja abierta con marcas azuladas. "
            "La madera está fría y quebradiza, como si hubiera envejecido décadas."
        ),
        "choices": {
            "tracks": "Sigues las huellas hasta un barranco. Encuentras una rueda arrancada y pisadas que se interrumpen de golpe. Alguien arrastró algo pesado hacia el arroyo seco.",
            "cargo": "Examinas la caja. Una herramienta conserva un símbolo de los antiguos cartógrafos de la Hermandad. La marca todavía palpita con una luz azul.",
        },
        "choice_labels": {"tracks": "Seguir las huellas", "cargo": "Examinar la mercancía"},
        "report": (
            "Ilyra escucha tu informe y pierde la calma. «Eso no es obra de bandidos. "
            "Hace años que nadie ve una señal de la Hermandad fuera de las ruinas. "
            "Quizá los pasajeros sigan vivos... o quizá algo esté usando sus rutas para dejar mensajes»."
        ),
        "xp": 45, "gold": 12, "items": [],
    },
    "wolf_pelts_02": {
        "title": "Colmillos junto al camino", "level": 1, "type": "hunt",
        "prerequisites": ["caravana_01"], "enemy_id": "road_wolf", "count": 2,
        "summary": "Los lobos se han acercado demasiado al refugio desde que desapareció la caravana.",
        "accept": (
            "Ilyra señala los carros vacíos. «Los lobos siguen el olor de la comida y "
            "ahora rondan las rutas de los viajeros. Reduce la manada antes de que alguien "
            "más desaparezca. Tráeme pruebas de dos bestias»."
        ),
        "objective": "Derrota a 2 lobos del camino.",
        "report": "Ilyra examina los colmillos. «No resolverá el misterio de la caravana, pero al menos el camino vuelve a ser transitable».",
        "xp": 70, "gold": 15, "items": ["wolf_pelt_boots"],
    },
    "thieves_03": {
        "title": "Los bolsillos del saqueador", "level": 1, "type": "hunt",
        "prerequisites": ["caravana_01"], "enemy_id": "caravan_thief", "count": 2,
        "summary": "Alguien está aprovechando el caos para registrar los restos de los carros.",
        "accept": (
            "El guardia del portón reconoce unas huellas recientes. «No todos los que "
            "merodean aquí son bestias. Algunos saqueadores han encontrado la mercancía "
            "perdida. Detén a dos y recupera lo que puedas»."
        ),
        "objective": "Derrota a 2 saqueadores de la caravana.",
        "report": "El guardia recupera un pequeño fajo de recibos. «Al menos sabemos quién está robando a los viajeros».",
        "xp": 75, "gold": 18, "items": ["bandit_sabre"],
    },
    "blue_shell_04": {
        "title": "La coraza que respira", "level": 2, "type": "hunt",
        "prerequisites": ["wolf_pelts_02", "thieves_03"], "enemy_id": "ruin_beetle", "count": 2,
        "summary": "Los escarabajos de las ruinas llevan fragmentos azules incrustados en el caparazón.",
        "accept": (
            "La artesana Nara necesita muestras de los caparazones. «La veta azul no es "
            "mineral corriente. Tráeme dos muestras; quizá podamos descubrir qué está "
            "alterando a las criaturas»."
        ),
        "objective": "Derrota a 2 escarabajos de las ruinas.",
        "report": "Nara compara las placas. «Esto responde a la misma energía que marcó las cajas de la caravana. El rastro conduce hacia Aster».",
        "xp": 95, "gold": 22, "items": ["beetle_shell_vest"],
    },
    "ash_embers_05": {
        "title": "Humo sobre Aster", "level": 3, "type": "hunt",
        "prerequisites": ["blue_shell_04"], "enemy_id": "ash_goblin", "count": 2,
        "summary": "Un grupo de goblins de ceniza está reuniendo fragmentos en las colinas.",
        "accept": (
            "Nara entrega un mapa con dos fogatas marcadas. «Los goblins no suelen "
            "trabajar juntos. Si están reuniendo fragmentos, alguien los está guiando. "
            "Despeja el campamento y vuelve»."
        ),
        "objective": "Derrota a 2 goblins de ceniza.",
        "report": "Entre las cenizas encuentras un mapa con el dibujo de una puerta antigua. La ruta lleva a un puesto de vigilancia abandonado.",
        "xp": 110, "gold": 26, "items": ["goblin_spark_knife"],
    },
    "hollow_guard_06": {
        "title": "El guardián sin juramento", "level": 4, "type": "hunt",
        "prerequisites": ["ash_embers_05"], "enemy_id": "hollow_warden", "count": 1,
        "summary": "Una armadura antigua protege el puesto de vigilancia y no reconoce a los vivos.",
        "accept": (
            "Ilyra observa el dibujo del mapa. «Ese puesto pertenecía a los cartógrafos. "
            "Si el guardián sigue en pie, puede que conozca el origen de las señales. "
            "Acaba con su vigilancia y trae cualquier marca que encuentres»."
        ),
        "objective": "Derrota al vigilante hueco.",
        "report": "La armadura cae y deja libre una placa grabada. «La Hermandad estaba protegiendo algo, no escondiéndolo», murmura Ilyra.",
        "xp": 160, "gold": 32, "items": ["warden_signet"],
    },
    "hermandad_07": {
        "title": "La señal bajo las piedras", "level": 5, "type": "investigate",
        "prerequisites": ["hollow_guard_06"],
        "summary": "La placa del guardián señala una cámara cartográfica enterrada bajo el puesto.",
        "accept": (
            "Ilyra te entrega la placa. «La puerta de la cámara está bajo el puesto. "
            "No sabemos qué dejó allí la Hermandad. Entra, observa y no toques nada "
            "que no comprendas»."
        ),
        "investigate": (
            "La cámara contiene dos mecanismos. Uno proyecta un mapa de rutas antiguas; "
            "el otro emite voces apagadas que parecen repetir nombres de viajeros."
        ),
        "choices": {
            "map": "Activar el mapa revela que la caravana tomó una ruta que no existe en los mapas actuales. La señal azul procede de una región mucho más al norte.",
            "voices": "Acercas el oído al mecanismo. Entre las voces reconoces el nombre de Saren y una frase: «El fragmento aún recuerda el camino de vuelta».",
        },
        "choice_labels": {"map": "Activar el mapa", "voices": "Escuchar las voces"},
        "report": (
            "Ilyra guarda silencio al escuchar tu relato. «Ankara no solo dejó dos fragmentos. "
            "Parece que también dejó recuerdos en los lugares que tocó. Esto es más grande "
            "que una caravana perdida»."
        ),
        "xp": 180, "gold": 40, "items": ["caravan_plate"],
    },

    "chamber_sentinel_08": {
        "title": "El centinela de la Cámara", "level": 5, "type": "hunt",
        "prerequisites": ["hermandad_07"], "enemy_id": "chamber_sentinel", "count": 1,
        "summary": "La cámara cartográfica no está abandonada: una última defensa despierta al detectar la placa del guardián.",
        "accept": (
            "La placa vibra al acercarse al mecanismo central. Ilyra retrocede un paso. "
            "«La Hermandad dejó un protector para que nadie alterara el mapa. Si queremos "
            "seguir la señal de Saren, tendrás que superar su última defensa»."
        ),
        "objective": "Derrota al Centinela de la Cámara.",
        "report": (
            "El centinela se arrodilla y sus placas se apagan. Bajo su armadura encuentras "
            "un registro de viajeros y una ruta sellada. La cámara ya no intenta expulsarte."
        ),
        "xp": 220, "gold": 72, "items": ["treaty_sentinel_plate"],
    },
    "shard_burrower_09": {
        "title": "Lo que se mueve bajo Aster", "level": 6, "type": "hunt",
        "prerequisites": ["chamber_sentinel_08"], "enemy_id": "shard_burrower", "count": 2,
        "summary": "La ruta al norte se hunde bajo túneles abiertos por criaturas que siguen las esquirlas.",
        "accept": (
            "Nara extiende el mapa recuperado. «Los túneles se cruzan bajo el camino. "
            "Los excavadores están llevando fragmentos hacia las colinas; elimina dos y "
            "podremos estudiar qué buscan»."
        ),
        "objective": "Derrota a 2 excavadores de esquirlas.",
        "report": "Las placas cristalinas encajan con las marcas de la cámara. El rastro continúa hacia una torre de señales.",
        "xp": 250, "gold": 54, "items": ["burrower_greaves"],
    },
    "broken_herald_10": {
        "title": "El mensaje del heraldo roto", "level": 7, "type": "hunt",
        "prerequisites": ["shard_burrower_09"], "enemy_id": "broken_herald", "count": 1,
        "summary": "Un mensajero de la Hermandad repite una orden incompleta desde una torre derruida.",
        "accept": (
            "En la torre, una voz metálica repite el mismo nombre una y otra vez. "
            "«No es un simple monstruo», advierte Ilyra. «Fue un mensajero. Si sigue "
            "repitiendo una orden, quizá aún proteja el mensaje que buscamos»."
        ),
        "objective": "Derrota al Heraldo quebrado.",
        "report": "El sello del heraldo contiene una coordenada y un nombre: Saren. La caravana llegó más lejos de lo que nadie imaginaba.",
        "xp": 285, "gold": 66, "items": ["herald_scepter"],
    },
    "amber_wyvern_11": {
        "title": "Las alas sobre la veta", "level": 8, "type": "hunt",
        "prerequisites": ["broken_herald_10"], "enemy_id": "amber_wyvern", "count": 1,
        "summary": "Una guiverno custodia la veta de ámbar que alimenta la torre de señales.",
        "accept": (
            "La coordenada del heraldo conduce a un risco cubierto de cristales. "
            "Una guiverno ha hecho su nido sobre la veta y ataca a cualquiera que se acerque. "
            "Abre el paso para que Nara pueda estudiar la fuente."
        ),
        "objective": "Derrota a la Guiverno de ámbar.",
        "report": "La veta no produce energía: la refleja. Alguien está enviando señales desde un lugar que no aparece en los mapas.",
        "xp": 320, "gold": 78, "items": ["sunspun_cape"],
    },
    "storm_howler_12": {
        "title": "El silencio después del aullido", "level": 9, "type": "hunt",
        "prerequisites": ["amber_wyvern_11"], "enemy_id": "storm_howler", "count": 1,
        "summary": "El último paso de montaña está bloqueado por una criatura que atrae tormentas.",
        "accept": (
            "La señal apunta más allá del paso, pero cada intento de cruzarlo termina "
            "con una tormenta repentina. El Aullador de tormenta parece reaccionar a los "
            "fragmentos que llevas. Deténlo para alcanzar la última coordenada."
        ),
        "objective": "Derrota al Aullador de tormenta.",
        "report": "Cuando el aullido cesa, las nubes se abren. En el suelo aparece la misma marca azul de la caravana, orientada hacia una puerta enterrada.",
        "xp": 365, "gold": 92, "items": ["north_star_cloak"],
    },
    "first_threshold_13": {
        "title": "El cartógrafo del Primer Umbral", "level": 10, "type": "hunt",
        "prerequisites": ["storm_howler_12"], "enemy_id": "ancient_cartographer", "count": 1,
        "summary": "La puerta enterrada conduce al cartógrafo que conserva el mapa anterior a la división de Ankara.",
        "accept": (
            "La puerta se abre al acercar la placa y el sello del heraldo. Dentro te espera "
            "una figura construida con piedra y luz. Ilyra habla por el comunicador: "
            "«No sabemos si recuerda a la Hermandad o si solo repite sus órdenes. "
            "Ten cuidado: ese mapa puede cambiar lo que creemos saber de Ankara»."
        ),
        "objective": "Derrota al Cartógrafo del Primer Umbral.",
        "report": (
            "La figura se deshace en polvo luminoso y deja un mapa que muestra dos rutas "
            "nacidas de un mismo punto. La señal de la caravana no era un accidente: "
            "alguien intentaba regresar al lugar donde Ankara se dividió."
        ),
        "xp": 470, "gold": 135, "items": ["gem_of_first_route"],
    },
}
