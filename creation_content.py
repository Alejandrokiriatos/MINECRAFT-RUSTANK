"""Textos largos de creación para la app: historia de razas y clases.

Contenido provisional, en el tono de ``LORE_DEL_MUNDO.md``. No cambia
nombres, compatibilidades ni valores del catálogo de ``game_data.py``;
solo añade la información que la pantalla del teléfono puede mostrar y
que en Telegram no cabía.
"""
from __future__ import annotations

FACTION_STORIES = {
    "pacto": {
        "story": (
            "El Pacto nació de los supervivientes de la Hermandad del Umbral "
            "que vieron la Noche de las Dos Auroras y juraron que aquello no "
            "se repetiría. Sus guardianes protegen el fragmento de Ankara, "
            "estudian sus efectos y buscan una forma de apagar su influencia "
            "sin condenar a los pueblos que dependen de ella. Dentro del "
            "Pacto también hay discusión: unos quieren sellar el fragmento "
            "para siempre, otros investigarlo y algunos aceptarían usar una "
            "chispa de su poder para salvar vidas en una emergencia. Su mayor "
            "temor es que la necesidad termine justificando cualquier abuso."
        ),
        "path": "Para quien prefiere proteger, contener y pensar antes de usar el poder.",
    },
    "legion": {
        "story": (
            "La Legión nació de los supervivientes de la Hermandad del Umbral "
            "que concluyeron que esconder Ankara solo entrega la iniciativa a "
            "quien esté dispuesto a usarla sin escrúpulos. Sus compañías "
            "quieren comprender la gema, dirigir su energía, reparar defensas "
            "y recuperar territorios para que los pueblos débiles no dependan "
            "de poderes externos. También está dividida: hay quien busca "
            "proteger a su gente, quien sueña con reconstruir las regiones "
            "devastadas y quien desea poder y prestigio. Su mayor temor es "
            "que la prudencia deje indefensos a los suyos."
        ),
        "path": "Para quien prefiere actuar, dominar el poder y defender a los suyos con él.",
    },
}

RACE_HISTORIES = {
    "auralis": (
        "Los Auralis levantaron sus ciudades en terrazas altas, donde el "
        "viento trae cambios de presión que sus vigías aprendieron a leer "
        "como otros leen cartas. Cuando la Hermandad del Umbral buscaba "
        "señales de la Cicatriz de Aster, fueron observadores auralis quienes "
        "notaron que ciertas auroras se repetían sobre las montañas. Tras la "
        "fractura de Ankara, muchos juraron el Voto del Alba: vigilar el "
        "cielo, cuidar a los heridos y no dejar que ningún poder vuelva a "
        "caer sobre Alderyn sin aviso. Son pacientes, ceremoniosos y "
        "difíciles de engañar; en el Pacto suelen ser sanadores, jueces de "
        "campaña y guardianes de torres de señal."
    ),
    "brumarios": (
        "Los Brumarios vienen de valles donde la niebla puede durar semanas "
        "y un paso en falso significa no volver. Aprendieron a moverse por "
        "el sonido del agua, el olor de la leña y la memoria de los caminos, "
        "y durante generaciones guiaron caravanas que ningún mapa podía "
        "salvar. La Hermandad los valoraba como mensajeros invisibles; tras "
        "la Noche de las Dos Auroras, muchos se unieron al Pacto para que "
        "ningún fragmento de Ankara cayera en manos de saqueadores. No "
        "presumen de sus hazañas: un Brumario prefiere que el enemigo nunca "
        "sepa que estuvo allí."
    ),
    "keldran": (
        "Los Keldran son canteros, fortificadores y defensores de pasos de "
        "montaña. Sus comunidades tallan la piedra con la misma seriedad con "
        "la que pronuncian un juramento, y se dice que una posición keldran "
        "solo se abandona cuando ya no queda nadie capaz de sostenerla. "
        "Ayudaron a construir refugios de la Hermandad y, después de la "
        "fractura, levantaron muros alrededor de asentamientos amenazados "
        "por los pulsos de Ankara. En el Pacto son la muralla: lentos para "
        "prometer, imposibles de mover cuando han decidido quedarse."
    ),
    "nymari": (
        "Los Nymari viven junto a ríos de corriente cambiante y conservan su "
        "historia en canciones, porque un río puede llevarse una biblioteca "
        "pero no una melodía aprendida por todo un pueblo. Sus archivos "
        "cantados guardan rutas, genealogías y advertencias de la antigua "
        "Hermandad que los documentos oficiales ya no recuerdan. Tras la "
        "fractura, se unieron al Pacto convencidos de que la memoria es una "
        "forma de contención: quien recuerda el precio del poder, duda antes "
        "de volver a pagarlo. Su disciplina es serena y su ritmo, constante "
        "como la corriente que los crió."
    ),
    "odrakai": (
        "Los Odrakai recorren mesetas cortadas por precipicios donde un "
        "sendero equivocado se paga con la vida. Trazan rutas con mojones, "
        "plumas y marcas que solo otro explorador sabe leer, y su vista "
        "alcanza señales que para los demás son apenas polvo en el horizonte. "
        "La Hermandad les encargaba abrir caminos nuevos; el Pacto les "
        "encarga vigilar los viejos, porque por ellos pueden llegar tanto "
        "caravanas como expediciones rivales. Un Odrakai no promete llegar "
        "rápido: promete llegar, y traer de vuelta el camino dibujado."
    ),
    "silvar": (
        "Los Silvar habitan bosques tan antiguos que algunos árboles ya eran "
        "viejos cuando se fundó la Hermandad del Umbral. No consideran el "
        "bosque una propiedad, sino un pacto: se toma lo necesario, se "
        "devuelve lo posible y nunca se corta un árbol custodio. Cuando los "
        "pulsos de Ankara empezaron a alterar criaturas y rutas, fueron los "
        "Silvar quienes notaron primero que los caminos del bosque ya no "
        "coincidían con los mapas. En el Pacto defienden que contener el "
        "poder también significa dejar que el mundo se cure a su ritmo."
    ),
    "thaleri": (
        "Los Thaleri construyeron sus hogares entre mareas que no obedecen a "
        "ningún calendario: casas sobre pilotes, puentes que se desmontan y "
        "barcas listas para salir con cualquier viento. Esa vida les enseñó "
        "que aferrarse a una sola forma de hacer las cosas es la manera más "
        "rápida de ahogarse. Sirvieron a la Hermandad como pilotos y "
        "rescatadores, y tras la fractura se unieron al Pacto para proteger "
        "las costas de artefactos arrastrados por corrientes imposibles. "
        "Cambian de plan sin perder la calma, como la marea cambia de "
        "dirección sin pedir permiso."
    ),
    "varkh": (
        "Los Varkh son clanes de frontera que convirtieron la adversidad en "
        "disciplina. Donde otros ven tierras duras, ellos ven un campo de "
        "entrenamiento: cada invierno, cada escasez y cada incursión les "
        "enseñó a pelear juntos o no pelear más. Cuando la Hermandad se "
        "rompió, los Varkh eligieron a la Legión porque no aceptaban esperar "
        "a que el peligro llegara a sus hogares para empezar a defenderse. "
        "Su furia es real, pero está atada a la manada: un Varkh solo es "
        "peligroso, un clan Varkh en formación es otra cosa."
    ),
    "dravari": (
        "Los Dravari viven en tierras volcánicas donde reconstruir no es una "
        "metáfora: cada erupción puede borrar una aldea y cada aldea vuelve "
        "a levantarse sobre la ceniza de la anterior. Esa costumbre les dio "
        "una relación distinta con Ankara: si el fuego de la tierra puede "
        "destruir y también dar calor, forja y suelo fértil, ¿por qué el "
        "poder de la gema habría de ser solo una maldición? En la Legión son "
        "forjadores, artilleros de asedio y los primeros en entrar donde el "
        "aire todavía quema."
    ),
    "umbrios": (
        "Los Umbríos de Khar moran en ciudades subterráneas donde la luz es "
        "un recurso que se administra, no un derecho. Se orientan por ecos, "
        "corrientes de aire y marcas talladas que se leen con los dedos, y "
        "conocen galerías que no aparecen en ningún mapa de la superficie. "
        "La Hermandad les pedía guía bajo las montañas; la Legión les pide "
        "algo más: encontrar lo que la fractura enterró antes de que lo "
        "encuentre otro. Son precisos, silenciosos y letales en el primer "
        "golpe, porque en la oscuridad rara vez hay un segundo aviso."
    ),
    "xelkar": (
        "Los Xelkar son peregrinos de llanuras minerales que recorren rutas "
        "de sal, hierro y piedra entre santuarios de juramento. Cada Xelkar "
        "pronuncia al menos un voto en su vida y lo lleva grabado en una "
        "placa que no se quita ni para dormir. Su voluntad es legendaria: "
        "han cruzado desiertos de escoria para cumplir una promesa que nadie "
        "más recordaba. Se unieron a la Legión porque su juramento mayor es "
        "no dejar a los suyos indefensos, y consideran que dominar Ankara "
        "con disciplina es más honesto que fingir que no existe."
    ),
    "morvani": (
        "Los Morvani viven en marismas donde el agua esconde caminos, "
        "alimento y peligro en la misma poza. Aprendieron a leer burbujas, "
        "insectos y cambios de olor para saber qué se mueve bajo la "
        "superficie, y su sangre templada resiste venenos y sangrados que "
        "tumbarían a otros. La Hermandad los buscaba como guías de zonas "
        "inundadas; la Legión los valora porque ninguna defensa es completa "
        "sin quien conozca el terreno que los mapas llaman simplemente "
        "«impracticable». Pacientes como el cocodrilo de su emblema, esperan "
        "el momento exacto."
    ),
    "zhurai": (
        "Los Zhurai navegan estepas abiertas como otros navegan mares: leen "
        "el viento en la hierba, en las nubes y en el comportamiento de las "
        "aves, y sus caravanas pueden cambiar de rumbo en minutos sin perder "
        "ni un carro. Fueron correos de la Hermandad entre regiones que no "
        "se hablaban, y tras la fractura eligieron a la Legión porque el "
        "viento no espera a los indecisos. En combate son velocidad y "
        "sorpresa; en campaña, los ojos que llegan antes que el ejército."
    ),
    "kharvek": (
        "Los Kharvek forjan fortalezas móviles: carros blindados, muros "
        "desmontables y arietes que viajan con la compañía y se plantan "
        "donde haga falta una posición. Valoran la resistencia por encima "
        "del brillo y desconfían de cualquier arma que no pueda repararse en "
        "campaña con martillo y paciencia. Se unieron a la Legión "
        "convencidos de que el poder de Ankara, bien dirigido, puede "
        "convertirse en escudo para los territorios que hoy duermen sin "
        "murallas. Un Kharvek herido sigue trabajando; dicen que su hambre "
        "de hierro se alimenta del propio combate."
    ),
}

CLASS_EXPLANATIONS = {
    "bastion": {
        "explanation": (
            "El Bastión es la primera línea: se planta entre el enemigo y su "
            "grupo, controla el espacio y aguanta el castigo que tumbaría a "
            "otros. No es solo defensa; cuando el Bastión avanza, el campo de "
            "batalla se mueve con él. Si te gusta ser el muro del equipo y "
            "decidir dónde se pelea, esta es tu clase."
        ),
        "playstyle": "Aguanta, provoca y golpea desde el frente.",
        "group_role": "En grupo protege a los frágiles y mantiene al enemigo ocupado.",
    },
    "juramentado": {
        "explanation": (
            "El Juramentado es un guerrero consagrado a un voto. Combina "
            "armadura y disciplina con luz ritual que protege, sostiene y, "
            "cuando hace falta, castiga. Es una clase de equilibrio: ni el que "
            "más daño hace ni el que más cura, pero rara vez el grupo se cae "
            "mientras el Juramentado sigue en pie."
        ),
        "playstyle": "Defiende y apoya sin dejar de pelear en primera línea.",
        "group_role": "En grupo es el segundo muro y el apoyo que evita desastres.",
    },
    "rastreador": {
        "explanation": (
            "El Rastreador pelea desde lejos y piensa antes de disparar: "
            "trampas, marcas y ataques calculados que castigan cada error del "
            "enemigo. Fuera de combate es quien encuentra el camino, lee las "
            "huellas y avisa del peligro antes de que aparezca. Si te gusta "
            "la precisión y el control, elige Rastreador."
        ),
        "playstyle": "Daño a distancia, trampas y control del terreno.",
        "group_role": "En grupo debilita objetivos y cubre a los que pelean de cerca.",
    },
    "duelista": {
        "explanation": (
            "El Duelista es velocidad y filo: entra, abre una herida, sale "
            "antes de que el enemigo responda y vuelve para rematar. Vive de "
            "las aperturas y castiga a quien se descuida, pero no está hecho "
            "para aguantar golpes de frente. Si te gusta el riesgo calculado "
            "y el daño rápido, esta es tu clase."
        ),
        "playstyle": "Movilidad, sangrados y remates precisos.",
        "group_role": "En grupo elimina objetivos peligrosos antes de que actúen.",
    },
    "luminar": {
        "explanation": (
            "El Luminar canaliza fuerzas de restauración y juicio: la misma "
            "luz que cierra heridas puede quemar a quien amenaza a los suyos. "
            "Es la clase de sanación más directa, pero no es un espectador; "
            "un Luminar bien jugado sostiene al grupo y también aporta daño "
            "mágico cuando nadie está en peligro."
        ),
        "playstyle": "Sanación fuerte con daño mágico de apoyo.",
        "group_role": "En grupo mantiene vivo al equipo y decide cuándo atacar.",
    },
    "tempestario": {
        "explanation": (
            "El Tempestario interpreta las corrientes elementales del mundo "
            "y las convierte en protección o tormenta según lo que pida el "
            "momento. Es una clase versátil: escuda, apoya y desata daño en "
            "área cuando los enemigos se juntan. Si te gusta adaptarte y "
            "tener respuesta para todo, elige Tempestario."
        ),
        "playstyle": "Elementos, escudos y daño en área.",
        "group_role": "En grupo apoya con protección y castiga grupos de enemigos.",
    },
    "arcanista": {
        "explanation": (
            "El Arcanista estudia los patrones de energía que otros solo "
            "intuyen y altera el campo de batalla con precisión: controles, "
            "explosiones y efectos que cambian las reglas del combate. Es "
            "frágil si lo atrapan, pero pocos hacen tanto daño desde tan "
            "lejos. Para quien disfruta pensar cada turno."
        ),
        "playstyle": "Daño mágico alto y control del enemigo.",
        "group_role": "En grupo es la artillería: daño masivo protegido por el frente.",
    },
    "vinculador": {
        "explanation": (
            "El Vinculador establece pactos con entidades y paga un precio "
            "por cada poder prestado. Sus invocaciones y maldiciones desgastan "
            "al enemigo mientras él decide cuánto está dispuesto a entregar "
            "a cambio de ventaja. Es una clase de riesgo y recompensa, para "
            "quien disfruta jugar al borde."
        ),
        "playstyle": "Invocaciones, maldiciones y daño sostenido.",
        "group_role": "En grupo aporta presión constante y herramientas únicas.",
    },
    "guardaverde": {
        "explanation": (
            "El Guardaverde adopta aspectos de la naturaleza y cambia de "
            "función según la necesidad: puede sanar, resistir o desgastar al "
            "enemigo con raíces, savia y venenos. Es el híbrido del juego, "
            "ideal si no quieres encerrarte en un solo papel y prefieres "
            "responder a cada combate de forma distinta."
        ),
        "playstyle": "Híbrido: sanación, resistencia y daño natural.",
        "group_role": "En grupo tapa el hueco que falte en cada momento.",
    },
    "sepulcral": {
        "explanation": (
            "El Sepulcral manipula la frontera entre aliento y silencio sin "
            "servir necesariamente a la crueldad. Drena, resiste y convierte "
            "la muerte cercana en fuerza propia, peleando en primera línea "
            "con una calma que inquieta a aliados y enemigos. Si te gusta "
            "aguantar mientras el enemigo se apaga poco a poco, esta es tu "
            "clase."
        ),
        "playstyle": "Drenaje, resistencia y daño oscuro sostenido.",
        "group_role": "En grupo aguanta el frente y desgasta a los enemigos duros.",
    },
}
