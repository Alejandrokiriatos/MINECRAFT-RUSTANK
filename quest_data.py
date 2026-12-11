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

    "nhalor_entry_14": {
        "title": "La cuenca que no figura", "level": 11, "type": "investigate",
        "prerequisites": ["first_threshold_13"],
        "summary": "El mapa del Primer Umbral revela una cuenca borrada de los registros: Nhalor.",
        "accept": (
            "Ilyra compara el mapa nuevo con los planos del refugio. «Esta cuenca no aparece "
            "en ninguno de nuestros registros. Darel Venn mantiene un puesto de señales al "
            "norte; llévale el mapa y averigua por qué alguien borró toda una región»."
        ),
        "investigate": (
            "Darel Venn despliega el mapa sobre una mesa llena de campanillas de cobre. "
            "En la entrada de la cuenca hay dos mecanismos: una rueda que repite el último "
            "pulso y un muro cubierto de nombres raspados."
        ),
        "choices": {
            "wheel": "Giras la rueda. Una señal recorre la cuenca y las campanas responden una por una, aunque algunas suenan desde lugares enterrados.",
            "wall": "Lees el muro. Bajo los nombres raspados aparece una frase: «Los caminos no desaparecen; alguien aprende a caminar por ellos al revés».",
        },
        "choice_labels": {"wheel": "Activar la rueda de señales", "wall": "Leer el muro borrado"},
        "report": (
            "Darel escucha tu relato y baja la voz. «Nhalor fue un archivo de rutas, no una "
            "ciudad. La Hermandad guardaba aquí los mensajes que no debían llegar a Ankara. "
            "Y alguien ha vuelto a encender las señales»."
        ),
        "xp": 240, "gold": 55, "items": ["echo_compass"],
    },
    "rift_leapers_15": {
        "title": "Saltos entre grietas", "level": 12, "type": "hunt",
        "prerequisites": ["nhalor_entry_14"], "enemy_id": "rift_leaper", "count": 2,
        "summary": "Las grietas de luz atraen criaturas que aparecen en medio de los caminos.",
        "accept": (
            "Darel señala tres destellos junto a la calzada. «Los saltadores cruzan los "
            "pliegues y desorientan a los viajeros. Derriba dos antes de que las señales "
            "vuelvan a cambiar de lugar»."
        ),
        "objective": "Derrota a 2 saltadores de grieta.",
        "report": "Los destellos se apagan. Entre los restos hay fragmentos de vidrio que apuntan hacia las acequias del este.",
        "xp": 310, "gold": 72, "items": ["riftglass_blade"],
    },
    "dust_watchers_16": {
        "title": "Guardias de barro", "level": 13, "type": "hunt",
        "prerequisites": ["rift_leapers_15"], "enemy_id": "dust_watchman", "count": 2,
        "summary": "Los vigías de polvo bloquean las acequias que conducen al centro de Nhalor.",
        "accept": (
            "Darel muestra una marca en el mapa. «Esos guardianes no son bandidos: "
            "fueron construidos para vigilar el agua y las rutas. Si siguen activos, "
            "alguien los ha despertado. Desactiva dos»."
        ),
        "objective": "Derrota a 2 vigías del polvo.",
        "report": "En el barro endurecido encuentras una clave de cobre. La señal conduce a un antiguo puesto de intercambio.",
        "xp": 350, "gold": 82, "items": ["dustweave_coat"],
    },
    "echo_raiders_17": {
        "title": "Voces en la piedra", "level": 14, "type": "hunt",
        "prerequisites": ["dust_watchers_16"], "enemy_id": "echo_raider", "count": 2,
        "summary": "Los saqueadores del eco imitan las voces de los viajeros para atraerlos fuera de la ruta.",
        "accept": (
            "Una voz conocida te llama desde un corredor vacío. Darel niega con la cabeza. "
            "«No sigas las voces. Son saqueadores que aprendieron a repetir conversaciones "
            "grabadas en las paredes. Encuentra su escondite»."
        ),
        "objective": "Derrota a 2 saqueadores del eco.",
        "report": "Las paredes dejan de repetir voces ajenas. Recuperas una brújula que señala hacia las columnas negras.",
        "xp": 390, "gold": 92, "items": ["tunnel_claws"],
    },
    "obsidian_spiders_18": {
        "title": "La red de las columnas negras", "level": 15, "type": "hunt",
        "prerequisites": ["echo_raiders_17"], "enemy_id": "obsidian_spider", "count": 2,
        "summary": "Los arácnidos de obsidiana han cubierto de filamentos el antiguo paso de la cuenca.",
        "accept": (
            "Los filamentos cortan el paso y vibran cuando una campana suena a lo lejos. "
            "«Limpia el corredor», pide Darel. «Necesitamos llegar al centinela de bruma "
            "que protege la siguiente estación»."
        ),
        "objective": "Derrota a 2 arácnidos de obsidiana.",
        "report": "La red se desploma y deja libre una puerta de piedra con el emblema de una campana.",
        "xp": 430, "gold": 104, "items": ["obsidian_legguards"],
    },
    "mist_sentinel_19": {
        "title": "El centinela que se desvanece", "level": 16, "type": "hunt",
        "prerequisites": ["obsidian_spiders_18"], "enemy_id": "mist_sentinel", "count": 1,
        "summary": "Un guardián de élite protege la puerta de la estación de señales.",
        "accept": (
            "La bruma se reúne con cada golpe de campana. «Ese centinela conserva el sello "
            "de entrada», explica Darel. «No bastará con apartarlo: tendrás que resistir "
            "sus embestidas y recuperar la cimera que lleva»."
        ),
        "objective": "Derrota al Centinela de bruma.",
        "report": "La niebla se disipa y la puerta se abre. Detrás hay una galería de armaduras sin rostro.",
        "xp": 560, "gold": 145, "items": ["mist_sentinel_crest"],
    },
    "faceless_guard_20": {
        "title": "La guardia sin rostro", "level": 17, "type": "hunt",
        "prerequisites": ["mist_sentinel_19"], "enemy_id": "faceless_halberdier", "count": 2,
        "summary": "Los alabarderos vacíos mantienen una formación aunque ya no haya nadie a quien proteger.",
        "accept": (
            "Las armaduras se mueven al mismo ritmo que las campanas. «Eran la guardia "
            "del archivo», dice Darel. «Rompe la formación antes de que la estación "
            "active todas sus defensas»."
        ),
        "objective": "Derrota a 2 alabarderos sin rostro.",
        "report": "Una de las armaduras cae sosteniendo un fragmento de cristal grabado con rutas.",
        "xp": 510, "gold": 128, "items": ["faceless_glaive"],
    },
    "crystal_wolves_21": {
        "title": "Huellas de cristal", "level": 18, "type": "hunt",
        "prerequisites": ["faceless_guard_20"], "enemy_id": "crystal_wolf", "count": 2,
        "summary": "Los lobos de cristal siguen las vibraciones de una campana que nadie ha tocado.",
        "accept": (
            "Darel observa las huellas brillantes. «Estas bestias no cazan por hambre; "
            "siguen el pulso de la estación. Derriba dos y podremos medir la frecuencia "
            "sin que nos ataquen»."
        ),
        "objective": "Derrota a 2 lobos de cristal.",
        "report": "Las huellas se apagan. La frecuencia coincide con una torre de campanas al otro lado de la cuenca.",
        "xp": 560, "gold": 142, "items": ["crystal_hide_vest"],
    },
    "bell_warden_22": {
        "title": "La campana que responde", "level": 19, "type": "hunt",
        "prerequisites": ["crystal_wolves_21"], "enemy_id": "bell_warden", "count": 1,
        "summary": "El custodio de las campanas protege el mecanismo que envía las señales a Nhalor.",
        "accept": (
            "La torre responde incluso antes de que Darel toque la campana. «Ese custodio "
            "controla el ritmo de toda la cuenca. Si lo derrotas, podremos escuchar el "
            "mensaje completo que ha estado repitiéndose bajo tierra»."
        ),
        "objective": "Derrota al Custodio de las campanas.",
        "report": "El mecanismo deja de sonar. Una voz grabada pronuncia una coordenada y el nombre de la antigua Cámara.",
        "xp": 710, "gold": 180, "items": ["bellkeeper_cloak"],
    },
    "glass_serpent_23": {
        "title": "El último reflejo", "level": 20, "type": "hunt",
        "prerequisites": ["bell_warden_22"], "enemy_id": "glass_serpent", "count": 1,
        "summary": "La serpiente de vidrio custodia el acceso a la cámara central de Nhalor.",
        "accept": (
            "La coordenada conduce a una galería de espejos. La serpiente se mueve entre "
            "los reflejos y cada golpe de su cola altera el camino. «No pierdas de vista "
            "la marca verdadera», advierte Darel."
        ),
        "objective": "Derrota a la Serpiente de vidrio.",
        "report": "Los espejos se apagan y dejan ver una escalera que baja al archivo profundo.",
        "xp": 760, "gold": 205, "items": ["glass_serpent_diadem"],
    },
    "cuenca_chronicler_24": {
        "title": "El cronista de Nhalor", "level": 20, "type": "hunt",
        "prerequisites": ["glass_serpent_23"], "enemy_id": "cuenca_chronicler", "count": 1,
        "summary": "El Cronista conserva el registro que explica por qué la Hermandad borró Nhalor.",
        "accept": (
            "En el archivo profundo, un ser de piedra y tinta pasa páginas sin tocarlas. "
            "Darel se queda en la entrada. «No destruyas los registros si puedes evitarlo. "
            "Necesitamos saber por qué la Hermandad ocultó esta región y quién ha vuelto "
            "a activar sus señales»."
        ),
        "objective": "Derrota al Cronista de la Cuenca.",
        "report": (
            "El Cronista cae y una página queda suspendida en el aire. No revela una "
            "respuesta completa, pero confirma que la Hermandad envió aquí mensajes "
            "sobre una ruta que invertía las señales. El archivo guarda más secretos."
        ),
        "xp": 1250, "gold": 340, "items": ["inverse_route_seal"],
    },

    "orveth_arrival_25": {
        "title": "El mar que desapareció", "level": 21, "type": "investigate",
        "prerequisites": ["cuenca_chronicler_24"],
        "summary": "El registro de Nhalor señala una ruta hacia una costa que ya no existe en los mapas.",
        "accept": (
            "La página del Cronista muestra una extensión de agua rodeada por torres blancas. "
            "Darel Venn compara la tinta con sus cartas: «Aquí hubo un mar interior. Las señales "
            "dicen que la ruta sigue abierta, pero el agua desapareció. Busca a la exploradora "
            "Seyra Orven en el límite de las salinas»."
        ),
        "investigate": (
            "Seyra coloca dos fragmentos de mapa sobre la mesa. Uno marca una línea de mojones "
            "cubiertos de sal; el otro señala una torre enterrada bajo una costra brillante. "
            "Ambos caminos terminan en el mismo símbolo, dibujado al revés."
        ),
        "choices": {
            "markers": "Sigues los mojones. Sus sombras apuntan en dirección contraria al sol y, al caer la tarde, la sal refleja una costa que no está allí.",
            "tower": "Examinas la torre enterrada. Dentro hay una campana seca y un mensaje: «Cuando el mar se retire, la ruta mostrará su otra cara».",
        },
        "choice_labels": {"markers": "Seguir los mojones invertidos", "tower": "Examinar la torre enterrada"},
        "report": (
            "Seyra guarda los mapas. «Orveth no perdió el mar por una sequía. Alguien cambió "
            "la ruta que lo alimentaba. Las criaturas de las salinas están reaccionando a "
            "ese cambio; si queremos llegar al archivo, tendremos que abrirnos paso»."
        ),
        "xp": 850, "gold": 220, "items": ["orveth_traveler_wrap"],
    },
    "saltcrawlers_26": {
        "title": "Bajo la costra blanca", "level": 22, "type": "hunt",
        "prerequisites": ["orveth_arrival_25"], "enemy_id": "saltcrawler", "count": 2,
        "summary": "Los reptadores de sal se ocultan bajo la superficie quebradiza de Orveth.",
        "accept": (
            "Seyra señala unas huellas que terminan en mitad de la llanura. «No camines "
            "sobre la sal hueca. Los reptadores salen desde abajo; derrota a dos para "
            "que podamos asegurar el primer tramo»."
        ),
        "objective": "Derrota a 2 reptadores de sal.",
        "report": "La costra deja de vibrar. Entre los restos encuentras un filo de vidrio salino.",
        "xp": 920, "gold": 240, "items": ["saltglass_sabre"],
    },
    "mirror_jackals_27": {
        "title": "Rostros en el reflejo", "level": 23, "type": "hunt",
        "prerequisites": ["saltcrawlers_26"], "enemy_id": "mirror_jackal", "count": 2,
        "summary": "Los chacales de espejo atraen viajeros con reflejos de personas conocidas.",
        "accept": (
            "Un viajero jura haber visto a su hermana entre los espejos de sal. Seyra "
            "explica que los chacales copian siluetas y voces. «No respondas a lo que veas; "
            "rastrea sus huellas y derriba a dos»."
        ),
        "objective": "Derrota a 2 chacales de espejo.",
        "report": "Los reflejos desaparecen. En sus guaridas recuperas un amuleto que vibra con la señal sumergida.",
        "xp": 980, "gold": 255, "items": ["sunken_signal_amulet"],
    },
    "brine_acolytes_28": {
        "title": "La plegaria de la sal", "level": 24, "type": "hunt",
        "prerequisites": ["mirror_jackals_27"], "enemy_id": "brine_acolyte", "count": 2,
        "summary": "Los acólitos salobres repiten un juramento que la Hermandad dejó incompleto.",
        "accept": (
            "Los acólitos se reúnen alrededor de un pozo seco. Sus palabras coinciden con "
            "una inscripción hallada en Nhalor. «Interrumpir ese canto quizá revele quién "
            "les dio la orden», dice Seyra."
        ),
        "objective": "Derrota a 2 acólitos salobres.",
        "report": "La plegaria se detiene. Bajo el pozo encuentras un tejido reforzado con sal cristalizada.",
        "xp": 1050, "gold": 270, "items": ["brineweave_chest"],
    },
    "glass_scorpions_29": {
        "title": "Aguijones bajo el sol", "level": 25, "type": "hunt",
        "prerequisites": ["brine_acolytes_28"], "enemy_id": "glass_scorpion", "count": 2,
        "summary": "Los escorpiones de vidrio protegen las marcas que conducen a la torre de la marea.",
        "accept": (
            "La arena brilla como cristal molido. Seyra marca una ruta entre las rocas: "
            "«Los escorpiones esconden la entrada. Elimina dos y podremos colocar los "
            "instrumentos de medición»."
        ),
        "objective": "Derrota a 2 escorpiones de vidrio.",
        "report": "La ruta queda despejada y aparece una escalera hacia la antigua línea de costa.",
        "xp": 1120, "gold": 285, "items": ["glassbarb_leggings"],
    },
    "drowned_echoes_30": {
        "title": "Lo que recuerda el agua", "level": 26, "type": "hunt",
        "prerequisites": ["glass_scorpions_29"], "enemy_id": "drowned_echo", "count": 2,
        "summary": "Los ecos sumergidos repiten los últimos recuerdos de quienes cruzaron la costa.",
        "accept": (
            "Las figuras de agua pronuncian nombres de personas desaparecidas hace siglos. "
            "Seyra escucha una frase entre los ecos: «La ruta no se cerró; fue doblada». "
            "Derrota a dos para recuperar el sonido original."
        ),
        "objective": "Derrota a 2 ecos sumergidos.",
        "report": "El agua cae y deja una página impermeable. La señal apunta hacia una fortaleza reflejada en el horizonte.",
        "xp": 1220, "gold": 310, "items": ["drowned_echo_cloak"],
    },
    "mirror_knight_31": {
        "title": "El caballero de las dos caras", "level": 27, "type": "hunt",
        "prerequisites": ["drowned_echoes_30"], "enemy_id": "mirror_knight", "count": 1,
        "summary": "Un caballero de élite guarda la entrada a la fortaleza reflejada.",
        "accept": (
            "La armadura refleja dos versiones de cada viajero. Seyra reconoce su emblema: "
            "«Era un custodio de la Hermandad. Su escudo conserva el sello de acceso. "
            "Prepárate para una respuesta violenta cada vez que complete su guardia»."
        ),
        "objective": "Derrota al Caballero del espejo.",
        "report": "La armadura se apaga. El sello abre el paso hacia las terrazas de marea.",
        "xp": 1420, "gold": 360, "items": ["mirror_knight_plate"],
    },
    "tide_watcher_32": {
        "title": "Los mojones del mar seco", "level": 28, "type": "hunt",
        "prerequisites": ["mirror_knight_31"], "enemy_id": "tide_watcher", "count": 2,
        "summary": "Los vigías de marea protegen los mojones que aún conservan la ruta original.",
        "accept": (
            "Seyra necesita dos marcas intactas para orientar los mapas. «Los vigías "
            "las protegen. Derriba a dos y podré reconstruir el recorrido que el mar "
            "seguía antes de desaparecer»."
        ),
        "objective": "Derrota a 2 vigías de mareas.",
        "report": "Las marcas muestran que el agua fue desviada hacia una estación subterránea.",
        "xp": 1350, "gold": 345, "items": ["tide_watcher_helm"],
    },
    "tide_cantor_33": {
        "title": "La voz de la marea", "level": 29, "type": "hunt",
        "prerequisites": ["tide_watcher_32"], "enemy_id": "tide_cantor", "count": 1,
        "summary": "El Cantor controla el pulso de la estación que desvió el agua.",
        "accept": (
            "El canto hace temblar la sal bajo tus pies. Seyra te entrega tapones de cera "
            "y señala la torre. «Ese élite controla las resonancias. Detén su voz para "
            "que el último guardián deje de ocultarse»."
        ),
        "objective": "Derrota al Cantor de la marea.",
        "report": "La torre queda en silencio. El guardarrutas velado aparece junto al acceso al archivo.",
        "xp": 1700, "gold": 430, "items": ["cantor_resonance_robe"],
    },
    "veiled_waykeeper_34": {
        "title": "El guardarrutas del último paso", "level": 30, "type": "hunt",
        "prerequisites": ["tide_cantor_33"], "enemy_id": "veiled_waykeeper", "count": 1,
        "summary": "El guardarrutas velado custodia el sello que permite entrar al archivo inverso.",
        "accept": (
            "El velo cambia de forma cuando la brújula se acerca. Seyra advierte: "
            "«No persigue a quienes entran; impide que salgan con el registro. Si cae, "
            "podremos alcanzar al Archivista»."
        ),
        "objective": "Derrota al Guardarrutas velado.",
        "report": "El sello se desprende de su máscara y abre la cámara interior. El Archivista ya conoce tu nombre.",
        "xp": 1900, "gold": 480, "items": ["veiled_waykeeper_hood"],
    },
    "inverse_archivist_35": {
        "title": "El archivo de la ruta inversa", "level": 30, "type": "hunt",
        "prerequisites": ["veiled_waykeeper_34"], "enemy_id": "inverse_archivist", "count": 1,
        "summary": "El Archivista conserva el documento que explica cómo fue invertido el camino de Orveth.",
        "accept": (
            "La cámara parece más grande por dentro. El Archivista abre un libro y cada "
            "página muestra una ruta distinta. Seyra se queda tras la puerta: «No dejes "
            "que destruya ese registro. Es la primera prueba de que alguien alteró las "
            "rutas de Alderyn, no solo las señales»."
        ),
        "objective": "Derrota al Archivista de la ruta inversa.",
        "report": (
            "El Archivista cae y el libro queda abierto. El documento confirma que la "
            "Hermandad invirtió una ruta para ocultar algo al otro lado de Ankara. No "
            "revela qué hay allí, pero nombra una tercera señal que apunta hacia tierras "
            "que todavía no figuran en ningún mapa."
        ),
        "xp": 3100, "gold": 820, "items": ["heart_of_reverse_route"],
    },
}
