"""Cadena principal de misiones de GAME ANK, niveles 1–60."""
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

    "vaelora_entry_36": {
        "title": "El bosque que recuerda", "level": 31, "type": "investigate",
        "prerequisites": ["inverse_archivist_35"],
        "summary": "La tercera señal conduce a un bosque donde los caminos cambian cuando alguien pronuncia los nombres borrados.",
        "accept": (
            "El registro del Archivista termina con un símbolo de raíz y una coordenada. "
            "Seyra Orven consulta sus cartas: «La señal apunta a Vaelora. Allí trabajaba "
            "una rama de la Hermandad que guardaba rutas en la corteza de los árboles. "
            "Busca al guía Eron Valis y averigua qué quedó de aquel archivo»."
        ),
        "investigate": (
            "Eron te muestra un tronco con tres nombres raspados. En el suelo hay dos "
            "marcas: una línea de semillas negras que conduce a una arboleda cerrada y "
            "un círculo de musgo que rodea un viejo atril de piedra."
        ),
        "choices": {
            "seeds": "Sigues las semillas. Bajo la arboleda encuentras raíces que se apartan al escuchar una secuencia de nombres, como si reconocieran una contraseña.",
            "lectern": "Examinas el atril. Conserva una página de corteza con letras incompletas: «Un camino también puede vivir en quien lo recuerda».",
        },
        "choice_labels": {"seeds": "Seguir las semillas negras", "lectern": "Examinar el atril de piedra"},
        "report": (
            "Eron guarda la página. «La Hermandad no solo trazaba rutas; algunas se "
            "confiaban a personas y árboles para que nadie pudiera encontrarlas en un mapa. "
            "Las criaturas están alterando esa memoria. Si queremos llegar al corazón del "
            "archivo, tendremos que despejar los senderos»."
        ),
        "xp": 2150, "gold": 560, "items": ["vaelora_walker_cloak"],
    },
    "briarlings_37": {
        "title": "Espinas en el sendero", "level": 32, "type": "hunt",
        "prerequisites": ["vaelora_entry_36"], "enemy_id": "briarling", "count": 2,
        "summary": "Los brotantes de zarza bloquean los caminos que llevan al archivo de corteza.",
        "accept": (
            "Eron señala un sendero cubierto de espinas. «Los brotantes se levantan cuando "
            "alguien intenta cruzar. Derriba a dos y podremos llegar a los mojones rúnicos»."
        ),
        "objective": "Derrota a 2 brotantes de zarza.",
        "report": "Las zarzas se repliegan y dejan al descubierto un anillo con la marca de un corazón grabada.",
        "xp": 2350, "gold": 600, "items": ["briar_thorn_blade"],
    },
    "runehart_stags_38": {
        "title": "El ciervo de los nombres", "level": 33, "type": "hunt",
        "prerequisites": ["briarlings_37"], "enemy_id": "runehart_stag", "count": 2,
        "summary": "Los ciervos rúnicos protegen las inscripciones que quedaron en las piedras del bosque.",
        "accept": (
            "Las astas de los ciervos brillan cuando Eron pronuncia un nombre antiguo. "
            "«No sabemos si están defendiendo el archivo o tratando de avisarnos. Detén "
            "a dos y recupera una de sus marcas»."
        ),
        "objective": "Derrota a 2 ciervos de corazón rúnico.",
        "report": "La marca revela una secuencia de nombres y una ruta hacia los troncos huecos.",
        "xp": 2480, "gold": 630, "items": ["runeheart_ring"],
    },
    "bark_wraiths_39": {
        "title": "Voces dentro del tronco", "level": 34, "type": "hunt",
        "prerequisites": ["runehart_stags_38"], "enemy_id": "bark_wraith", "count": 2,
        "summary": "Los espectros de corteza repiten conversaciones que la Hermandad creyó olvidadas.",
        "accept": (
            "Una voz pronuncia tu nombre desde un árbol vacío. Eron te advierte: "
            "«No respondas. Los ecos imitan a quienes han pasado por aquí. Busca dos "
            "espectros y rompe el ciclo»."
        ),
        "objective": "Derrota a 2 espectros de corteza.",
        "report": "Las voces se apagan y una capucha de corteza cae entre las raíces.",
        "xp": 2620, "gold": 660, "items": ["wisp_gloves"],
    },
    "morrow_leaf_eaters_40": {
        "title": "La hoja que falta", "level": 35, "type": "hunt",
        "prerequisites": ["bark_wraiths_39"], "enemy_id": "morrow_leaf_eater", "count": 2,
        "summary": "Los devorahojas consumen las marcas vivas que mantienen legibles los senderos.",
        "accept": (
            "Los árboles del claro han perdido todas sus hojas marcadas. «Los devorahojas "
            "están borrando las señales», explica Eron. «Derriba a dos antes de que "
            "desaparezca la ruta completa»."
        ),
        "objective": "Derrota a 2 devorahojas del alba gris.",
        "report": "Las hojas dejan de caer. Entre ellas aparece una inscripción que señala al guardabosques fracturado.",
        "xp": 2780, "gold": 690, "items": ["rootbound_leggings"],
    },
    "fractured_grovekeeper_41": {
        "title": "El juramento dividido", "level": 36, "type": "hunt",
        "prerequisites": ["morrow_leaf_eaters_40"], "enemy_id": "fractured_grovekeeper", "count": 1,
        "summary": "El guardabosques fracturado guarda el primer archivo de corteza.",
        "accept": (
            "Eron reconoce el emblema del guardián. «Fue uno de los últimos custodios "
            "de Vaelora. Dos órdenes incompatibles lo mantienen activo. No podremos "
            "leer el archivo mientras siga protegiéndolo»."
        ),
        "objective": "Derrota al Guardabosques fracturado.",
        "report": "El guardián cae y deja una placa con dos juramentos. Eron descubre que uno fue añadido mucho después de la Noche de las Dos Auroras.",
        "xp": 3250, "gold": 820, "items": ["grovekeeper_helm"],
    },
    "root_maws_42": {
        "title": "La tierra que muerde", "level": 37, "type": "hunt",
        "prerequisites": ["fractured_grovekeeper_41"], "enemy_id": "root_maw", "count": 2,
        "summary": "Las bocarraíces se desplazan bajo la tierra y atacan desde senderos que parecen seguros.",
        "accept": (
            "La placa del guardián vibra cerca de una zona de tierra blanda. «Las raíces "
            "han empezado a cazar», dice Eron. «Derriba a dos y podremos acercarnos al "
            "coloso que bloquea la garganta del bosque»."
        ),
        "objective": "Derrota a 2 bocarraíces.",
        "report": "La tierra deja de moverse. El sendero hacia la garganta queda libre.",
        "xp": 2900, "gold": 720, "items": ["mycelium_shield"],
    },
    "moss_colossus_43": {
        "title": "La melodía del coloso", "level": 38, "type": "hunt",
        "prerequisites": ["root_maws_42"], "enemy_id": "moss_colossus", "count": 1,
        "summary": "El coloso de musgo sostiene una melodía que abre la siguiente cámara.",
        "accept": (
            "El coloso repite tres notas cada vez que la corteza vibra. Eron cree que "
            "la melodía es una llave. «Detén sus pasos y trata de conservar el patrón»."
        ),
        "objective": "Derrota al Coloso de musgo.",
        "report": "La melodía queda grabada en una piedra. Al reproducirla, una puerta de raíces se abre al este.",
        "xp": 3100, "gold": 780, "items": ["moss_colossus_boots"],
    },
    "sap_centipede_44": {
        "title": "El río bajo la corteza", "level": 39, "type": "hunt",
        "prerequisites": ["moss_colossus_43"], "enemy_id": "sap_centipede", "count": 1,
        "summary": "El ciempiés de savia se alimenta del flujo que mantiene vivo el archivo.",
        "accept": (
            "La puerta conduce a un canal de savia luminosa. «Ese ciempiés está drenando "
            "el corazón del bosque», advierte Eron. «Si lo dejamos, las rutas vivas "
            "perderán sus recuerdos»."
        ),
        "objective": "Derrota al Ciempiés de savia.",
        "report": "El canal recupera su pulso. Al fondo aparece el Custodio de raíces antiguas.",
        "xp": 3900, "gold": 980, "items": ["sap_resonance_staff"],
    },
    "ancient_rootkeeper_45": {
        "title": "El último guardián del nombre", "level": 40, "type": "hunt",
        "prerequisites": ["sap_centipede_44"], "enemy_id": "ancient_rootkeeper", "count": 1,
        "summary": "El Custodio de raíces antiguas protege el acceso al corazón del archivo.",
        "accept": (
            "El custodio se alza frente a una puerta cubierta de nombres raspados. "
            "Eron baja la voz: «No sabemos qué conserva. Si cae, la cámara quedará "
            "expuesta. Mantente alerta: sus raíces responden a cada campanada»."
        ),
        "objective": "Derrota al Custodio de raíces antiguas.",
        "report": "El guardián se desploma y las inscripciones vuelven a brillar. La puerta se abre, pero el bosque entero pronuncia una sola frase: «Recuerda el nombre que falta»."
        ,
        "xp": 4200, "gold": 1080, "items": ["veil_of_names"],
    },
    "heart_of_names_46": {
        "title": "El corazón de los nombres", "level": 40, "type": "hunt",
        "prerequisites": ["ancient_rootkeeper_45"], "enemy_id": "heart_of_names", "count": 1,
        "summary": "El núcleo del archivo guarda los nombres borrados y la razón de la tercera señal.",
        "accept": (
            "La cámara parece un árbol visto desde dentro. En el centro late un núcleo "
            "cubierto de escritura. Eron se queda fuera: «No rompas el registro si "
            "puedes evitarlo. Necesitamos saber quién ordenó borrar estos nombres»."
        ),
        "objective": "Derrota al Corazón de los nombres.",
        "report": (
            "El núcleo cae y las raíces dejan ver una página intacta. La Hermandad "
            "guardaba aquí los nombres de quienes sabían abrir las rutas inversas. "
            "La última línea no nombra un lugar: registra a alguien que todavía vive."
        ),
        "xp": 6400, "gold": 1680, "items": ["name_without_shadow"],
    },
    "ash_hounds_47": {
        "title":"Los colmillos de la fragua","level":41,"type":"hunt","prerequisites":["heart_of_names_46"],"enemy_id":"ash_hound","count":2,
        "summary":"Los sabuesos de brasa han salido de las galerías y persiguen a los obreros que intentan reconstruir la ciudadela.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los sabuesos de brasa han salido de las galerías y persiguen a los obreros que intentan reconstruir la ciudadela. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Mata a 2 sabuesos de brasa.","report":"La entrada a la fragua queda despejada. Una hoja ennegrecida conserva el calor del primer horno.",
        "xp":5600,"gold":1500,"items":["ashfang_blade"],
    },
    "soot_wraith_48": {
        "title":"Voces bajo el hollín","level":42,"type":"hunt","prerequisites":["ash_hounds_47"],"enemy_id":"soot_wraith","count":2,
        "summary":"Los espectros repiten nombres de herreros desaparecidos y bloquean el camino al crisol.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los espectros repiten nombres de herreros desaparecidos y bloquean el camino al crisol. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 espectros de hollín.","report":"Las voces se apagan y una capa de ceniza aparece entre los restos.",
        "xp":6100,"gold":1620,"items":["cinderweave_cloak"],
    },
    "ember_knight_49": {
        "title":"El juramento incandescente","level":43,"type":"hunt","prerequisites":["soot_wraith_48"],"enemy_id":"ember_knight","count":1,
        "summary":"Un caballero de ceniza mantiene cerrada la puerta de los talleres reales.","accept":"Los exploradores de la frontera te entregan un informe urgente. Un caballero de ceniza mantiene cerrada la puerta de los talleres reales. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota al Caballero de ceniza.","report":"La puerta cede y se descubre una placa de la antigua guardia ígnea.",
        "xp":6800,"gold":1800,"items":["emberguard_plate"],
    },
    "slag_golem_50": {
        "title":"La marcha de la escoria","level":44,"type":"hunt","prerequisites":["ember_knight_49"],"enemy_id":"slag_golem","count":2,
        "summary":"Los gólems bloquean los conductos que alimentan el corazón de la ciudad.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los gólems bloquean los conductos que alimentan el corazón de la ciudad. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Destruye 2 gólems de escoria.","report":"Los conductos vuelven a respirar. Entre los fragmentos encuentras grebas templadas.",
        "xp":7200,"gold":1920,"items":["slagforged_greaves"],
    },
    "cinder_colossus_51": {
        "title":"El corazón del crisol","level":45,"type":"hunt","prerequisites":["slag_golem_50"],"enemy_id":"ember_knight","count":2,
        "summary":"El Coloso del crisol ha despertado. Los caballeros de ceniza custodian los accesos al corazón de la ciudadela.","accept":"Los exploradores de la frontera te entregan un informe urgente. El Coloso del crisol ha despertado y amenaza con fundir los cimientos de la ciudadela. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 caballeros de ceniza para abrir el acceso al crisol.","report":"La guardia se retira y el camino al crisol queda libre. El Coloso espera dentro de la mazmorra.",
        "xp":9800,"gold":2650,"items":["slagforged_greaves"],
    },
    "aurora_herald_52": {
        "title":"La señal del alba","level":46,"type":"hunt","prerequisites":["cinder_colossus_51"],"enemy_id":"aurora_herald","count":2,
        "summary":"Una señal de luz recorre las torres del norte y atrae criaturas que no deberían existir bajo tierra.","accept":"Los exploradores de la frontera te entregan un informe urgente. Una señal de luz recorre las torres del norte y atrae criaturas que no deberían existir bajo tierra. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 heraldos aurorales.","report":"La señal deja de atraer criaturas y un arco queda suspendido entre dos columnas.",
        "xp":7800,"gold":2050,"items":["aurora_bow"],
    },
    "crystal_stag_53": {
        "title":"Astas de cristal","level":47,"type":"hunt","prerequisites":["aurora_herald_52"],"enemy_id":"crystal_stag","count":2,
        "summary":"Los ciervos de cristal están rompiendo los puentes elevados con sus embestidas.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los ciervos de cristal están rompiendo los puentes elevados con sus embestidas. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 ciervos de cristal.","report":"Los puentes vuelven a ser transitables y recuperas un anillo de luz estelar.",
        "xp":8200,"gold":2140,"items":["starlit_ring"],
    },
    "boreal_serpent_54": {
        "title":"La corriente helada","level":48,"type":"hunt","prerequisites":["crystal_stag_53"],"enemy_id":"boreal_serpent","count":1,
        "summary":"Una serpiente boreal ha anidado en la corriente que alimenta la bóveda.","accept":"Los exploradores de la frontera te entregan un informe urgente. Una serpiente boreal ha anidado en la corriente que alimenta la bóveda. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a la Serpiente boreal.","report":"La corriente recupera su curso y aparece una túnica cubierta de escarcha.",
        "xp":8900,"gold":2320,"items":["boreal_robe"],
    },
    "sky_watchman_55": {
        "title":"El vigía sin rostro","level":49,"type":"hunt","prerequisites":["boreal_serpent_54"],"enemy_id":"sky_watchman","count":2,
        "summary":"Los vigías celestes confunden a los viajeros con intrusos y los arrojan desde las alturas.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los vigías celestes confunden a los viajeros con intrusos y los arrojan desde las alturas. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 vigías del firmamento.","report":"La ruta al cenit queda libre. Su yelmo conserva el mapa de las constelaciones.",
        "xp":9300,"gold":2420,"items":["skywarden_helm"],
    },
    "zenith_guardian_56": {
        "title":"La puerta del cenit","level":50,"type":"hunt","prerequisites":["sky_watchman_55"],"enemy_id":"sky_watchman","count":2,
        "summary":"Los vigías del firmamento han sellado el paso hacia la bóveda del cenit.","accept":"Los exploradores de la frontera te entregan un informe urgente. El Guardián del cenit ha sellado el paso hacia el Firmamento de Ankara. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 vigías del firmamento para despejar la entrada.","report":"La entrada queda despejada. El Guardián del cenit espera en el templo.",
        "xp":12500,"gold":3200,"items":["skywarden_helm"],
    },
    "void_stalker_57": {
        "title":"Huellas en el vacío","level":51,"type":"hunt","prerequisites":["zenith_guardian_56"],"enemy_id":"void_stalker","count":2,
        "summary":"Los acechadores del vacío siguen a los exploradores a través de grietas que aparecen y desaparecen.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los acechadores del vacío siguen a los exploradores a través de grietas que aparecen y desaparecen. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 acechadores del vacío.","report":"Las grietas se estabilizan y encuentras un arma capaz de atravesar su borde.",
        "xp":10300,"gold":2600,"items":["voidpiercer"],
    },
    "star_weaver_58": {
        "title":"La trama de las estrellas","level":52,"type":"hunt","prerequisites":["void_stalker_57"],"enemy_id":"star_weaver","count":2,
        "summary":"Los tejedores de estrellas están deshaciendo las constelaciones que sirven de guía.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los tejedores de estrellas están deshaciendo las constelaciones que sirven de guía. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 tejedores de estrellas.","report":"El mapa celeste recupera su forma y unos guantes brillan entre los hilos.",
        "xp":10900,"gold":2760,"items":["starweave_gloves"],
    },
    "astral_devourer_59": {
        "title":"El hambre del firmamento","level":53,"type":"hunt","prerequisites":["star_weaver_58"],"enemy_id":"astral_devourer","count":1,
        "summary":"Un devorador astral consume la energía de las islas suspendidas.","accept":"Los exploradores de la frontera te entregan un informe urgente. Un devorador astral consume la energía de las islas suspendidas. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota al Devorador astral.","report":"La isla deja de hundirse y recuperas un amuleto todavía caliente.",
        "xp":11800,"gold":3000,"items":["astral_amulet"],
    },
    "eclipse_knight_60": {
        "title":"La espada que apaga el sol","level":54,"type":"hunt","prerequisites":["astral_devourer_59"],"enemy_id":"eclipse_knight","count":2,
        "summary":"Los caballeros del eclipse preparan una noche permanente sobre el firmamento.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los caballeros del eclipse preparan una noche permanente sobre el firmamento. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 caballeros del eclipse.","report":"La luz vuelve a las torres y unas botas quedan junto al altar.",
        "xp":12400,"gold":3140,"items":["eclipse_boots"],
    },
    "eclipse_harbinger_61": {
        "title":"La última noche","level":55,"type":"hunt","prerequisites":["eclipse_knight_60"],"enemy_id":"eclipse_knight","count":2,
        "summary":"Los caballeros del eclipse preparan el ritual que borrará las rutas del cielo.","accept":"Los exploradores de la frontera te entregan un informe urgente. El Heraldo del eclipse ha comenzado el ritual que borrará las rutas del cielo. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 caballeros del eclipse para alcanzar la Espira del Abismo.","report":"El círculo pierde su guardia. El Heraldo del eclipse aguarda en la mazmorra.",
        "xp":15500,"gold":3950,"items":["eclipse_boots"],
    },
    "rift_reaver_62": {
        "title":"Saqueadores de grietas","level":56,"type":"hunt","prerequisites":["eclipse_harbinger_61"],"enemy_id":"rift_reaver","count":2,
        "summary":"Los saqueadores roban fragmentos de tiempo para abrir rutas prohibidas.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los saqueadores roban fragmentos de tiempo para abrir rutas prohibidas. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 saqueadores de grietas.","report":"Las grietas se cierran y una hoja capaz de cortarlas queda a tu alcance.",
        "xp":14500,"gold":3650,"items":["riftbreaker"],
    },
    "hour_warden_63": {
        "title":"La campana de las horas","level":57,"type":"hunt","prerequisites":["rift_reaver_62"],"enemy_id":"hour_warden","count":2,
        "summary":"Los guardianes de las horas han detenido el tiempo en los puentes del firmamento.","accept":"Los exploradores de la frontera te entregan un informe urgente. Los guardianes de las horas han detenido el tiempo en los puentes del firmamento. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 guardianes de las horas.","report":"El tiempo vuelve a fluir y recuperas un manto que conserva los segundos robados.",
        "xp":15100,"gold":3820,"items":["chronal_mantle"],
    },
    "chronal_drake_64": {
        "title":"El aliento de los siglos","level":58,"type":"hunt","prerequisites":["hour_warden_63"],"enemy_id":"chronal_drake","count":1,
        "summary":"Un draco cronario guarda el paso hacia el último centinela.","accept":"Los exploradores de la frontera te entregan un informe urgente. Un draco cronario guarda el paso hacia el último centinela. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota al Draco cronario.","report":"El camino queda libre y una coraza de hueso azul cae de sus escamas.",
        "xp":16200,"gold":4140,"items":["drakebone_plate"],
    },
    "end_sentinel_65": {
        "title":"El último umbral","level":59,"type":"hunt","prerequisites":["chronal_drake_64"],"enemy_id":"end_sentinel","count":2,
        "summary":"El Centinela del final protege la entrada al trono y no reconoce a ningún viajero.","accept":"Los exploradores de la frontera te entregan un informe urgente. El Centinela del final protege la entrada al trono y no reconoce a ningún viajero. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 centinelas del final.","report":"La puerta se abre. El silencio que sale de ella pronuncia tu nombre.",
        "xp":17400,"gold":4400,"items":["endwatcher_shield"],
    },
    "fragment_echo_66": {
        "title":"El destino del fragmento","level":60,"type":"hunt","prerequisites":["end_sentinel_65"],"enemy_id":"end_sentinel","count":2,
        "summary":"Los centinelas del final protegen el Trono del Umbral. Debes abrirte paso hasta la última cámara.","accept":"Los exploradores de la frontera te entregan un informe urgente. El Eco del Fragmento ha despertado. Si alcanza las rutas exteriores, podría alterar caminos que la Hermandad selló hace siglos. «No podemos avanzar mientras esa amenaza siga viva. Enfréntala y regresa con una prueba».","objective":"Derrota a 2 centinelas del final y abre el último umbral.","report":"La última puerta se abre. El Eco del Fragmento aguarda en el Trono del Umbral.",
        "xp":22000,"gold":5600,"items":["endwatcher_shield"],
    },
}
