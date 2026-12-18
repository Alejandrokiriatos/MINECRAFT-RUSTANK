"""Contenido narrativo y encuentros propios para las 40 mazmorras activas.

Cada nivel tiene tres encuentros distintos: guardia, élite y jefe final.
Los identificadores de botín se heredan de enemigos regionales existentes para
no introducir objetos inexistentes ni alterar inventarios.
"""
from __future__ import annotations

# name, normal, elite, boss, description, boss_description
DUNGEON_LEVEL_CONTENT = (
    (1, "Galería del Camino", "Lobo de la ruta", "Lobo alfa de la ruta", "Acechador del mojón", "Las caravanas dejaron ofrendas en los mojones para mantener abierta la ruta. Algo ha aprendido a reclamar ese tributo."),
    (2, "Cripta del Caparazón", "Escarabajo de las losas", "Escarabajo acorazado", "Matriarca de caparazón", "La matriarca protege una cámara de fragmentos azules. Sus placas se cierran cuando recibe daño y solo deja expuesto su núcleo al atacar."),
    (3, "Foso de Ceniza", "Goblin de ceniza", "Capataz de ceniza", "Devorafuegos", "El Devorafuegos alimenta sus brasas con las herramientas robadas a los mineros. Su último aliento cubre el foso de ceniza ardiente."),
    (4, "Bóveda del Juramento", "Vigilante hueco", "Centinela del juramento", "Caballero sin juramento", "El caballero fue creado para proteger a la Hermandad, pero ya no distingue entre intrusos y antiguos aliados."),
    (5, "Cámara Cartográfica", "Centinela de mapas", "Cartógrafo fracturado", "Guardián de la Cámara", "La Cámara conserva rutas que fueron borradas del mundo. El guardián altera sus marcas para confundir a la expedición."),
    (6, "Foso de Esquirlas", "Excavador de esquirlas", "Excavador veterano", "Quebrantapiedras", "El Quebrantapiedras abre grietas bajo los pies del grupo y se fortalece cuando las esquirlas quedan sin recoger."),
    (7, "Santuario del Heraldo", "Heraldo menor", "Heraldo de la bruma", "Voz del Primer Umbral", "La Voz repite órdenes de un ejército desaparecido. Cada campanada anuncia un golpe que el tanque debe contener."),
    (8, "Nido del Guiverno", "Guiverno joven", "Guiverno de tormenta", "Madre de las Alas Vítreas", "La criatura protege huevos cristalizados y concentra sus descargas contra quien sostiene la primera línea cuando sus alas se iluminan."),
    (9, "Torre del Aullido", "Aullador del risco", "Aullador veterano", "Señor de la Tormenta", "El Señor convoca ráfagas que desgastan al grupo. Sus pausas permiten al sanador recuperar a los aliados."),
    (10, "Observatorio del Primer Umbral", "Vigía del observatorio", "Vigía astral", "Astrónomo sin rostro", "El astrónomo observa futuros posibles y concentra un golpe reforzado cuando las lentes se alinean."),
    (11, "Falla del Saltador", "Saltador de grietas", "Saltador de grietas mayor", "Acechador del Desgarro", "El Acechador rompe el ritmo de la expedición con golpes inesperados que ponen a prueba la defensa del tanque."),
    (12, "Acuífero de Polvo", "Vigía de polvo", "Guardián del acuífero", "Custodio de la Arena", "El Custodio levanta nubes que ocultan sus movimientos y concentra sus ataques en el objetivo marcado."),
    (13, "Galería del Eco", "Saqueador resonante", "Saqueador resonante mayor", "Devorador de Voces", "El Devorador devuelve los ataques como ecos debilitados y prepara una descarga cada tercera ronda."),
    (14, "Nido de Obsidiana", "Araña de obsidiana", "Tejedora de obsidiana", "Reina de las Ocho Sombras", "La Reina domina la cámara con sus redes y obliga al tanque a sostener una defensa constante."),
    (15, "Santuario de la Bruma", "Guardián de niebla", "Guardián de niebla antiguo", "Abad de la Bruma", "El Abad alterna golpes pesados con pausas de concentración. La expedición debe aprovecharlas para sanar y atacar."),
    (16, "Bastión sin Rostro", "Lancero sin rostro", "Lancero de élite", "Mariscal de los Sin Rostro", "El Mariscal prepara ataques reforzados que el tanque debe contener para mantener a salvo a la expedición."),
    (17, "Terraza de Cristal", "Lobo cristalino", "Lobo de cristal mayor", "Coloso de Alas Vítreas", "El Coloso usa los fragmentos del suelo para reforzar sus golpes y se enfurece al quedar debilitado."),
    (18, "Campanario Hundido", "Guardián de campana", "Custodio de campana", "Custodio de la Campana Sepulcral", "La campana despierta recuerdos hostiles. Cada tercer turno el Custodio libera una onda de daño aumentado."),
    (19, "Serpentario de Vidrio", "Serpiente de vidrio", "Serpiente prismática", "Oráculo sin Luna", "El Oráculo anticipa los movimientos repetidos y castiga a la formación con ataques precisos."),
    (20, "Archivo de la Cuenca", "Cronista errante", "Cronista de la Cuenca", "Devorador de Ecos", "El Devorador absorbe recuerdos de Nhalor. Su furia aumenta cuando su esencia cae por debajo de un tercio."),
    (21, "Cripta Salobre", "Rastreador salino", "Rastreador de sal mayor", "Behemot de la Corona Salina", "El Behemot endurece su cuerpo con cada herida y golpea con fuerza creciente."),
    (22, "Espejo del Chacal", "Chacal de espejo", "Chacal de espejo alfa", "Doble de la Expedición", "El Doble imita la fuerza de los aventureros y responde con golpes cada vez más pesados."),
    (23, "Capilla de la Sal", "Acólito de sal", "Acólito del santuario", "Sacerdotisa de la Marea", "La Sacerdotisa convierte la humedad del aire en lanzas de sal y obliga al sanador a mantener al grupo estable."),
    (24, "Foso del Escorpión", "Escorpión de vidrio", "Escorpión cristalino", "Rey del Aguijón", "El Rey carga su aguijón antes de cada descarga. El tanque debe resistir el impacto mientras el grupo aprovecha la apertura."),
    (25, "Cámara del Eco Ahogado", "Eco ahogado", "Eco abisal", "Cantor de las Profundidades", "El Cantor inunda la cámara con una resonancia que acompaña sus golpes más pesados."),
    (26, "Fortaleza del Espejo", "Reflejo salino", "Caballero de reflejo", "Reina de los Espejos", "La Reina crea reflejos que desvían los ataques. Su furia rompe la defensa de quien no conserve salud."),
    (27, "Faro de Mareas", "Vigía de marea", "Vigía de marea mayor", "Quebrantamareas", "El Quebrantamareas cambia el ritmo del combate y concentra golpes pesados en el tanque."),
    (28, "Coro de la Marea", "Cantor de marea", "Cantor abisal", "Arconte de las Mareas", "El Arconte alterna golpes reforzados con pausas de preparación que permiten al sanador responder."),
    (29, "Paso Velado", "Caminante velado", "Caminante del umbral", "Guardián de la Ruta Inversa", "El Guardián invierte las rutas de la cámara y castiga cada avance con golpes reforzados."),
    (30, "Archivo Inverso", "Archivista inverso", "Archivista de élite", "Bibliotecario Ahogado", "El Bibliotecario protege los volúmenes sumergidos y borra las marcas de quienes intentan robarlos."),
    (31, "Raíz de Zarza", "Brote de zarza", "Zarza despierta", "Heraldo de la Raíz Negra", "El Heraldo llama a las raíces del bosque y aumenta su daño cuando la expedición pierde el control del combate."),
    (32, "Santuario del Corazón Rúnico", "Ciervo rúnico", "Ciervo rúnico antiguo", "Custodio del Corazón Rúnico", "El Custodio protege una runa que absorbe energía y concentra sus golpes más peligrosos tras un breve periodo de preparación."),
    (33, "Cripta de Corteza", "Espectro de corteza", "Espectro de corteza mayor", "Rey de la Corteza", "El Rey despierta armaduras vegetales y se vuelve más resistente al acercarse a su final."),
    (34, "Nido Devorahojas", "Devorahojas", "Devorahojas colosal", "Madre de las Hojas Negras", "La Madre golpea con fuerza creciente y exige que el sanador mantenga la salud del tanque."),
    (35, "Bastión Fracturado", "Guardián fracturado", "Guardián fracturado veterano", "General de Vaelora", "El General cambia de objetivo y rompe la línea defensiva si el tanque no conserva el control."),
    (36, "Fauces de Raíz", "Raíz mordiente", "Raíz colmilluda", "Heraldo del Bosque Profundo", "El Heraldo atrapa a sus víctimas bajo raíces y concentra su fuerza en el objetivo principal."),
    (37, "Coliseo del Musgo", "Coloso de musgo", "Coloso de musgo antiguo", "Titán del Musgo", "El Titán absorbe golpes y responde con una onda pesada cada tercer turno."),
    (38, "Canal de Savia", "Ciempiés de savia", "Ciempiés de savia mayor", "Coloso de la Sima", "El Coloso sacude la sima y sus golpes se vuelven más violentos cuando entra en furia."),
    (39, "Santuario de Raíces", "Guardián de raíces", "Guardián ancestral", "Ancestro de Vaelora", "El Ancestro defiende el último sello y castiga a la expedición cuando baja su salud."),
    (40, "Corazón de los Nombres", "Fragmento sin nombre", "Eco del nombre perdido", "Corazón de los Nombres", "El núcleo de Vaelora conserva los nombres borrados. Su descarga final pone a prueba la defensa, el daño y la sanación de los cinco aventureros."),
)

DUNGEON_CONTENT_BY_LEVEL = {row[0]: row[1:] for row in DUNGEON_LEVEL_CONTENT}
