"""Criaturas, élites, jefes y técnicas de clase de GAME ANK."""
from __future__ import annotations

ENEMIES = {
    "road_wolf": {"name":"Lobo del camino","icon":"🐺","level":1,"rank":"normal",
        "description":"Un depredador hambriento que merodea junto a los carros abandonados.",
        "hp":34,"attack":6,"defense":1,"xp":22,"gold":4,
        "drops":[("wolf_pelt_boots",0.24),("leather_gloves",0.12)]},
    "caravan_thief": {"name":"Saqueador de la caravana","icon":"🗡️","level":1,"rank":"normal",
        "description":"Un ladrón nervioso que conoce los senderos secundarios.",
        "hp":42,"attack":8,"defense":2,"xp":30,"gold":7,
        "drops":[("bandit_sabre",0.20),("traveler_hood",0.14),("copper_ring",0.08),("scout_hood",0.06)]},
    "ruin_beetle": {"name":"Escarabajo de las ruinas","icon":"🪲","level":2,"rank":"normal",
        "description":"Su caparazón está atravesado por vetas minerales azuladas.",
        "hp":56,"attack":9,"defense":4,"xp":42,"gold":10,
        "drops":[("beetle_shell_vest",0.22),("amber_ring",0.10),("river_amulet",0.08),("blue_wand",0.08)]},
    "ash_goblin": {"name":"Goblin de ceniza","icon":"👺","level":3,"rank":"normal",
        "description":"Un saqueador pequeño que aprendió a usar fragmentos calientes como armas.",
        "hp":68,"attack":11,"defense":3,"xp":56,"gold":14,
        "drops":[("goblin_spark_knife",0.20),("swift_boots",0.12),("grip_gloves",0.10),("iron_axe",0.06)]},
    "hollow_warden": {"name":"Vigilante hueco","icon":"🗿","level":4,"rank":"normal",
        "description":"Una antigua armadura que todavía obedece una orden olvidada.",
        "hp":92,"attack":14,"defense":5,"xp":82,"gold":23,
        "drops":[("warden_signet",0.16),("aster_blade",0.08),("hermandad_amulet",0.08),("warden_leggings",0.08),("iron_buckler",0.07)]},
    "cinder_hound": {"name":"Sabueso de escoria","icon":"🔥","level":5,"rank":"normal",
        "description":"Una bestia de las laderas de Aster cuya piel conserva brasas bajo las cicatrices.",
        "hp":112,"attack":15,"defense":5,"xp":96,"gold":27,
        "drops":[("cinder_maul",0.14),("ember_guard",0.12),("shale_hood",0.10),("claw_wristband",0.07),("reinforced_coat",0.05)]},
    "chamber_sentinel": {"name":"Centinela de la Cámara","icon":"👑","level":5,"min_player_level":5,"rank":"boss",
        "description":"El último guardián de la cámara cartográfica. Sus placas se encienden cuando detectan un fragmento de Ankara.",
        "hp":188,"attack":17,"defense":6,"xp":190,"gold":64,
        "enrage_below":0.40,"enrage_bonus":5,"special_attack_every":3,"special_attack_bonus":4,
        "drops":[("archivist_diadem",0.16),("treaty_sentinel_plate",0.12),("mapkeeper_mantle",0.11),("gem_of_first_route",0.035),("sentinel_helm",0.05)]},
    "shard_burrower": {"name":"Excavador de esquirlas","icon":"🦂","level":6,"rank":"normal",
        "description":"Se desplaza bajo las piedras y deja túneles llenos de polvo cristalino.",
        "hp":138,"attack":18,"defense":6,"xp":116,"gold":31,
        "drops":[("burrower_greaves",0.15),("crystal_recurve",0.12),("mapkeeper_mantle",0.08),("shard_ring",0.07),("stoneguard_legs",0.06)]},
    "broken_herald": {"name":"Heraldo quebrado","icon":"🕯️","level":7,"rank":"elite",
        "description":"Un antiguo mensajero de la Hermandad, torcido por una señal que ya no comprende.",
        "hp":158,"attack":20,"defense":7,"xp":142,"gold":39,
        "special_attack_every":3,"special_attack_bonus":4,
        "drops":[("herald_scepter",0.13),("hollow_cuirass",0.11),("shard_ring",0.10),("rune_gloves",0.06),("herald_amulet",0.06)]},
    "amber_wyvern": {"name":"Guiverno de ámbar","icon":"🐉","level":8,"rank":"elite",
        "description":"Una criatura alada que anida sobre las vetas cálidas de las ruinas altas.",
        "hp":184,"attack":23,"defense":8,"xp":174,"gold":48,
        "special_attack_every":3,"special_attack_bonus":5,
        "drops":[("wyvern_scale_helm",0.13),("storm_treads",0.12),("sunspun_cape",0.10),("windrunner_boots",0.05),("deepwood_bow",0.06)]},
    "storm_howler": {"name":"Aullador de tormenta","icon":"🌩️","level":9,"rank":"elite",
        "description":"Su rugido atrae corrientes violentas que barren los pasos montañosos.",
        "hp":208,"attack":25,"defense":9,"xp":205,"gold":56,
        "special_attack_every":3,"special_attack_bonus":6,
        "drops":[("howler_bow",0.13),("thunder_girdle",0.12),("north_star_cloak",0.10),("moon_ring",0.06),("storm_staff",0.05)]},
    "ancient_cartographer": {"name":"Cartógrafo del Primer Umbral","icon":"🌌","level":10,"min_player_level":10,"rank":"boss","zone":"aster",
        "description":"Una figura de piedra y luz conserva el mapa anterior a la división de Ankara. Cada paso suyo altera las rutas de la cámara.",
        "hp":310,"attack":27,"defense":10,"xp":360,"gold":110,
        "enrage_below":0.35,"enrage_bonus":8,"special_attack_every":3,"special_attack_bonus":7,
        "drops":[("cartographer_staff",0.14),("fractured_ankara_ring",0.12),("treaty_sentinel_plate",0.11),("gem_of_first_route",0.06),("rune_buckler",0.04)]},

    "rift_leaper": {"name":"Saltador de grieta","icon":"🌀","level":11,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Una criatura que aparece y desaparece entre pliegues de luz, atraída por las señales de la Cuenca.",
        "hp":242,"attack":29,"defense":11,"xp":260,"gold":70,
        "drops":[("riftglass_blade",0.16),("cuenca_scout_hood",0.14),("echo_compass",0.08)]},
    "dust_watchman": {"name":"Vigía del polvo","icon":"🏺","level":12,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Una figura de barro endurecido que patrulla las antiguas acequias del valle.",
        "hp":270,"attack":31,"defense":12,"xp":285,"gold":78,
        "drops":[("dustweave_coat",0.17),("tunnel_claws",0.13),("echo_compass",0.07)]},
    "echo_raider": {"name":"Saqueador del eco","icon":"🗡️","level":13,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Un saqueador que imita movimientos que escucha en las paredes de piedra.",
        "hp":300,"attack":33,"defense":13,"xp":320,"gold":86,
        "drops":[("tunnel_claws",0.16),("echo_compass",0.12),("riftglass_blade",0.08)]},
    "obsidian_spider": {"name":"Arácnido de obsidiana","icon":"🕷️","level":14,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Teje filamentos negros entre las columnas del antiguo sistema de señales.",
        "hp":335,"attack":36,"defense":14,"xp":355,"gold":95,
        "drops":[("obsidian_legguards",0.17),("dustweave_coat",0.11),("chime_ring",0.06)]},
    "mist_sentinel": {"name":"Centinela de bruma","icon":"🌫️","level":15,"rank":"elite","zone":"cuenca_nhalor",
        "description":"Un guardián de la Hermandad que se oculta y reaparece dentro de una niebla azul.",
        "hp":440,"attack":40,"defense":16,"xp":500,"gold":130,
        "special_attack_every":3,"special_attack_bonus":8,
        "drops":[("mist_sentinel_crest",0.16),("signal_buckler",0.13),("obsidian_legguards",0.09)]},
    "faceless_halberdier": {"name":"Alabardero sin rostro","icon":"🛡️","level":16,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Una armadura vacía conserva la postura de guardia de los antiguos vigías.",
        "hp":390,"attack":41,"defense":16,"xp":420,"gold":110,
        "drops":[("faceless_glaive",0.17),("signal_buckler",0.11),("crystal_hide_vest",0.08)]},
    "crystal_wolf": {"name":"Lobo de cristal","icon":"🐺","level":17,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Un depredador de las terrazas altas con placas cristalinas que reflejan los pulsos del valle.",
        "hp":430,"attack":43,"defense":17,"xp":450,"gold":118,
        "drops":[("crystal_hide_vest",0.17),("faceless_glaive",0.10),("bellkeeper_cloak",0.07)]},
    "bell_warden": {"name":"Custodio de las campanas","icon":"🔔","level":18,"rank":"elite","zone":"cuenca_nhalor",
        "description":"Una criatura de bronce despierta cada vez que una campana olvidada repite el nombre de Ankara.",
        "hp":550,"attack":48,"defense":19,"xp":620,"gold":155,
        "special_attack_every":3,"special_attack_bonus":9,
        "drops":[("bellkeeper_cloak",0.15),("resonance_staff",0.14),("chime_ring",0.10)]},
    "glass_serpent": {"name":"Serpiente de vidrio","icon":"🐍","level":19,"rank":"elite","zone":"cuenca_nhalor",
        "description":"Se desliza entre las láminas de cristal y golpea desde ángulos imposibles.",
        "hp":610,"attack":51,"defense":20,"xp":680,"gold":170,
        "special_attack_every":3,"special_attack_bonus":10,
        "drops":[("glass_serpent_diadem",0.15),("chime_ring",0.14),("chronicle_cape",0.07)]},
    "cuenca_chronicler": {"name":"Cronista de la Cuenca","icon":"📜","level":20,"min_player_level":20,"rank":"boss","zone":"cuenca_nhalor",
        "description":"Una entidad de piedra y tinta conserva los registros que la Hermandad decidió ocultar bajo Nhalor. Sus páginas se agitan antes de cada golpe.",
        "hp":850,"attack":57,"defense":22,"xp":1100,"gold":300,
        "enrage_below":0.40,"enrage_bonus":12,"special_attack_every":3,"special_attack_bonus":12,
        "drops":[("chronicle_cape",0.16),("resonance_staff",0.14),("glass_serpent_diadem",0.12),("inverse_route_seal",0.055)]},

    "saltcrawler": {"name":"Reptador de sal","icon":"🦎","level":21,"rank":"normal","zone":"salinas_orveth",
        "description":"Un reptil de placas blancas que se entierra en la costra salina y emerge bajo los pasos del viajero.",
        "hp":930,"attack":60,"defense":23,"xp":780,"gold":210,
        "drops":[("saltglass_sabre",0.16),("orveth_traveler_wrap",0.13),("mirror_shard_ring",0.07)]},
    "mirror_jackal": {"name":"Chacal de espejo","icon":"🐕","level":22,"rank":"normal","zone":"salinas_orveth",
        "description":"Su pelaje refleja siluetas que no están presentes y confunde a las caravanas que cruzan las salinas.",
        "hp":1010,"attack":63,"defense":24,"xp":830,"gold":225,
        "drops":[("orveth_traveler_wrap",0.16),("saltglass_sabre",0.12),("sunken_signal_amulet",0.06)]},
    "brine_acolyte": {"name":"Acólito salobre","icon":"🧂","level":23,"rank":"normal","zone":"salinas_orveth",
        "description":"Un guardián errante cubierto de cristales de sal que repite una oración de la Hermandad.",
        "hp":1090,"attack":66,"defense":25,"xp":890,"gold":238,
        "drops":[("brineweave_chest",0.16),("salt_prayer_gloves",0.13),("mirror_shard_ring",0.07)]},
    "glass_scorpion": {"name":"Escorpión de vidrio","icon":"🦂","level":24,"rank":"normal","zone":"salinas_orveth",
        "description":"Un escorpión translúcido que utiliza el reflejo del suelo para ocultar su aguijón.",
        "hp":1170,"attack":69,"defense":26,"xp":950,"gold":252,
        "drops":[("glassbarb_leggings",0.16),("sunken_signal_amulet",0.12),("salt_prayer_gloves",0.08)]},
    "drowned_echo": {"name":"Eco sumergido","icon":"🌊","level":25,"rank":"normal","zone":"salinas_orveth",
        "description":"Una memoria atrapada en una bolsa de agua salada que adopta la forma de viajeros perdidos.",
        "hp":1260,"attack":72,"defense":27,"xp":1020,"gold":270,
        "drops":[("drowned_echo_cloak",0.16),("brineweave_chest",0.12),("tideglass_staff",0.07)]},
    "mirror_knight": {"name":"Caballero del espejo","icon":"🪞","level":26,"rank":"elite","zone":"salinas_orveth",
        "description":"Una armadura pulida devuelve cada golpe con un destello y conserva el juramento de proteger la ruta inversa.",
        "hp":1510,"attack":77,"defense":30,"xp":1280,"gold":330,
        "special_attack_every":3,"special_attack_bonus":14,
        "drops":[("mirror_knight_plate",0.16),("tideglass_staff",0.13),("drowned_echo_cloak",0.09)]},
    "tide_watcher": {"name":"Vigía de mareas","icon":"🧭","level":27,"rank":"normal","zone":"salinas_orveth",
        "description":"Una criatura de piedra salina custodia los mojones que indican cuándo el mar desapareció del valle.",
        "hp":1430,"attack":78,"defense":29,"xp":1160,"gold":305,
        "drops":[("tide_watcher_helm",0.16),("brineweave_chest",0.11),("saltglass_sabre",0.08)]},
    "tide_cantor": {"name":"Cantor de la marea","icon":"🎼","level":28,"rank":"elite","zone":"salinas_orveth",
        "description":"Su canto hace vibrar las costras de sal y despierta recuerdos que no pertenecen a los vivos.",
        "hp":1780,"attack":84,"defense":33,"xp":1580,"gold":405,
        "special_attack_every":3,"special_attack_bonus":16,
        "drops":[("cantor_resonance_robe",0.16),("tide_watcher_helm",0.12),("inverse_tide_ring",0.08)]},
    "veiled_waykeeper": {"name":"Guardarrutas velado","icon":"🧿","level":29,"rank":"elite","zone":"salinas_orveth",
        "description":"El último vigilante de la ruta inversa esconde su rostro tras un velo de cristal y cambia la orientación de las señales.",
        "hp":2040,"attack":89,"defense":36,"xp":1850,"gold":470,
        "special_attack_every":3,"special_attack_bonus":18,
        "drops":[("veiled_waykeeper_hood",0.16),("inverse_tide_ring",0.12),("cantor_resonance_robe",0.08)]},
    "inverse_archivist": {"name":"Archivista de la ruta inversa","icon":"📚","level":30,"min_player_level":30,"rank":"boss","zone":"salinas_orveth",
        "description":"La figura que custodió el registro final de Orveth escribe rutas que invierten el espacio. Cada página que abre altera el campo de batalla.",
        "hp":2680,"attack":96,"defense":40,"xp":2850,"gold":760,
        "enrage_below":0.38,"enrage_bonus":20,"special_attack_every":3,"special_attack_bonus":22,
        "drops":[("inverse_archivist_mantle",0.16),("veiled_waykeeper_hood",0.13),("cantor_resonance_robe",0.12),("heart_of_reverse_route",0.05)]},

    "briarling": {"name":"Brotante de zarza","icon":"🌿","level":31,"rank":"normal","zone":"bosque_vaelora",
        "description":"Una criatura de espinas que se desprende de las raíces cuando alguien pisa los senderos olvidados.",
        "hp":1850,"attack":101,"defense":41,"xp":2050,"gold":520,
        "drops":[("briar_thorn_blade",0.16),("vaelora_walker_cloak",0.13),("runeheart_ring",0.07)]},
    "runehart_stag": {"name":"Ciervo de corazón rúnico","icon":"🦌","level":32,"rank":"normal","zone":"bosque_vaelora",
        "description":"Sus astas guardan marcas luminosas que cambian de forma cuando escucha un nombre verdadero.",
        "hp":1980,"attack":104,"defense":42,"xp":2150,"gold":545,
        "drops":[("runeheart_ring",0.16),("barkweave_armor",0.13),("vaelora_walker_cloak",0.07)]},
    "bark_wraith": {"name":"Espectro de corteza","icon":"👻","level":33,"rank":"normal","zone":"bosque_vaelora",
        "description":"Un eco atrapado en un tronco hueco que conserva fragmentos de conversaciones de la antigua Hermandad.",
        "hp":2100,"attack":107,"defense":43,"xp":2250,"gold":570,
        "drops":[("wisp_gloves",0.16),("rootbound_leggings",0.12),("echo_bark_hood",0.07)]},
    "morrow_leaf_eater": {"name":"Devorahojas del alba gris","icon":"🐛","level":34,"rank":"normal","zone":"bosque_vaelora",
        "description":"Un insecto de alas opacas que consume las hojas marcadas con tinta de ruta.",
        "hp":2220,"attack":110,"defense":44,"xp":2380,"gold":595,
        "drops":[("rootbound_leggings",0.16),("deepwood_cuirass",0.11),("mycelium_shield",0.07)]},
    "fractured_grovekeeper": {"name":"Guardabosques fracturado","icon":"🪵","level":35,"rank":"elite","zone":"bosque_vaelora",
        "description":"Un guardián de la Hermandad dividido entre dos órdenes contradictorias; protege el primer archivo de corteza.",
        "hp":2850,"attack":116,"defense":48,"xp":3050,"gold":780,
        "special_attack_every":3,"special_attack_bonus":18,
        "drops":[("grovekeeper_helm",0.16),("sap_resonance_staff",0.13),("deepwood_cuirass",0.09)]},
    "root_maw": {"name":"Bocarraíz","icon":"🪴","level":36,"rank":"normal","zone":"bosque_vaelora",
        "description":"Una masa de raíces que se desplaza bajo el suelo y atrapa a quienes siguen las luces falsas.",
        "hp":2450,"attack":114,"defense":46,"xp":2550,"gold":640,
        "drops":[("mycelium_shield",0.16),("moss_colossus_boots",0.11),("wisp_gloves",0.08)]},
    "moss_colossus": {"name":"Coloso de musgo","icon":"🗿","level":37,"rank":"normal","zone":"bosque_vaelora",
        "description":"Un gigante cubierto de musgo que camina al ritmo de una melodía que nadie recuerda completa.",
        "hp":2650,"attack":119,"defense":49,"xp":2750,"gold":680,
        "drops":[("moss_colossus_boots",0.16),("namekeeper_amulet",0.11),("barkweave_armor",0.08)]},
    "sap_centipede": {"name":"Ciempiés de savia","icon":"🐛","level":38,"rank":"elite","zone":"bosque_vaelora",
        "description":"Una criatura larga y blindada que recoge savia luminosa de los árboles donde se grababan los nombres.",
        "hp":3300,"attack":125,"defense":52,"xp":3500,"gold":880,
        "special_attack_every":3,"special_attack_bonus":20,
        "drops":[("sap_resonance_staff",0.16),("namekeeper_amulet",0.13),("echo_bark_hood",0.09)]},
    "ancient_rootkeeper": {"name":"Custodio de raíces antiguas","icon":"🌳","level":39,"rank":"elite","zone":"bosque_vaelora",
        "description":"Una figura de raíces y piedra guarda el acceso a la cámara donde se conservan los nombres borrados.",
        "hp":3700,"attack":131,"defense":55,"xp":3900,"gold":980,
        "special_attack_every":3,"special_attack_bonus":22,
        "drops":[("ancient_root_staff",0.16),("veil_of_names",0.12),("grovekeeper_helm",0.09)]},
    "heart_of_names": {"name":"Corazón de los nombres","icon":"💠","level":40,"min_player_level":40,"rank":"boss","zone":"bosque_vaelora",
        "description":"Un núcleo vivo de raíces, tinta y memoria conserva el registro de las rutas que la Hermandad quiso borrar. Sus pulsos alteran el campo de batalla.",
        "hp":4850,"attack":139,"defense":59,"xp":6100,"gold":1580,
        "enrage_below":0.38,"enrage_bonus":26,"special_attack_every":3,"special_attack_bonus":25,
        "drops":[("heartwood_crown",0.16),("veil_of_names",0.13),("ancient_root_staff",0.12),("name_without_shadow",0.045)]},
    # Bestias despellejables añadidas 2026-12-17 (orden del propietario):
    # más animales por región para Desuello desde el principio.
    "river_fox": {"name":"Zorro de ribera","icon":"🦊","level":1,"rank":"normal","zone":"aster",
        "description":"Un zorro de patas mojadas que caza entre los juncos del camino de Aster.",
        "hp":30,"attack":5,"defense":1,"xp":20,"gold":3,
        "drops":[("leather_gloves",0.22),("traveler_hood",0.14)]},
    "caravan_boar": {"name":"Jabalí de caravana","icon":"🐗","level":3,"rank":"normal","zone":"aster",
        "description":"Revuelve los restos de las caravanas buscando grano y ataca si lo acorralan.",
        "hp":64,"attack":10,"defense":3,"xp":52,"gold":12,
        "drops":[("grip_gloves",0.20),("swift_boots",0.16)]},
    "ruin_hawk": {"name":"Halcón de las ruinas","icon":"🦅","level":6,"rank":"normal","zone":"aster",
        "description":"Anida en las torres caídas y se lanza sobre quien cruza el patio de piedra.",
        "hp":124,"attack":17,"defense":5,"xp":108,"gold":28,
        "drops":[("swift_boots",0.18),("scout_hood",0.18)]},
    "quarry_bear": {"name":"Oso de cantera","icon":"🐻","level":9,"rank":"normal","zone":"aster",
        "description":"Un oso viejo que duerme entre los bloques cortados de la cantera de Aster.",
        "hp":196,"attack":24,"defense":8,"xp":190,"gold":50,
        "drops":[("reinforced_coat",0.18),("claw_wristband",0.18)]},
    "dust_hare": {"name":"Liebre de polvo","icon":"🐇","level":11,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Corre entre las acequias secas levantando nubes que ciegan a los viajeros.",
        "hp":232,"attack":28,"defense":10,"xp":250,"gold":66,
        "drops":[("dustweave_coat",0.20),("cuenca_scout_hood",0.16)]},
    "echo_bat": {"name":"Murciélago del eco","icon":"🦇","level":14,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Duerme en los túneles de señales y despierta con cualquier ruido metálico.",
        "hp":318,"attack":35,"defense":13,"xp":340,"gold":90,
        "drops":[("echo_compass",0.16),("tunnel_claws",0.20)]},
    "terrace_puma": {"name":"Puma de las terrazas","icon":"🐆","level":17,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Caza en las terrazas altas de la Cuenca y salta desde las columnas rotas.",
        "hp":418,"attack":42,"defense":16,"xp":438,"gold":114,
        "drops":[("crystal_hide_vest",0.20),("bellkeeper_cloak",0.16)]},
    "signal_crocodile": {"name":"Cocodrilo de señales","icon":"🐊","level":19,"rank":"normal","zone":"cuenca_nhalor",
        "description":"Espera inmóvil en los canales de la Cuenca, confundido con una viga de piedra.",
        "hp":560,"attack":49,"defense":19,"xp":610,"gold":150,
        "drops":[("obsidian_legguards",0.20),("signal_buckler",0.16)]},
    "salt_fox": {"name":"Zorro de sal","icon":"🦊","level":21,"rank":"normal","zone":"salinas_orveth",
        "description":"Su pelaje blanco se confunde con la costra salina hasta que ya está encima.",
        "hp":900,"attack":58,"defense":22,"xp":755,"gold":202,
        "drops":[("orveth_traveler_wrap",0.20),("saltglass_sabre",0.16)]},
    "brine_turtle": {"name":"Tortuga salobre","icon":"🐢","level":24,"rank":"normal","zone":"salinas_orveth",
        "description":"Una tortuga enorme cuyo caparazón guarda cristales de sal de las mareas antiguas.",
        "hp":1140,"attack":67,"defense":27,"xp":925,"gold":245,
        "drops":[("brineweave_chest",0.20),("salt_prayer_gloves",0.16)]},
    "mirror_vulture": {"name":"Buitre espejo","icon":"🦅","level":27,"rank":"normal","zone":"salinas_orveth",
        "description":"Planea sobre las salinas y sus plumas devuelven el sol a los ojos del viajero.",
        "hp":1400,"attack":76,"defense":28,"xp":1135,"gold":298,
        "drops":[("drowned_echo_cloak",0.18),("mirror_shard_ring",0.18)]},
    "tide_serpent": {"name":"Serpiente de marea","icon":"🐍","level":29,"rank":"normal","zone":"salinas_orveth",
        "description":"Se desliza por los canales salobres siguiendo el ritmo de una marea que ya no existe.",
        "hp":1650,"attack":85,"defense":32,"xp":1400,"gold":380,
        "drops":[("salt_prayer_gloves",0.18),("sunken_signal_amulet",0.18)]},
    "thorn_rabbit": {"name":"Conejo de zarza","icon":"🐇","level":31,"rank":"normal","zone":"bosque_vaelora",
        "description":"Vive entre las zarzas de Vaelora y defiende su madriguera a mordiscos.",
        "hp":1800,"attack":99,"defense":40,"xp":2000,"gold":505,
        "drops":[("vaelora_walker_cloak",0.20),("briar_thorn_blade",0.16)]},
    "sap_owl": {"name":"Búho de savia","icon":"🦉","level":34,"rank":"normal","zone":"bosque_vaelora",
        "description":"Un búho grande que bebe savia luminosa y caza de noche entre las copas.",
        "hp":2160,"attack":108,"defense":43,"xp":2320,"gold":580,
        "drops":[("echo_bark_hood",0.18),("wisp_gloves",0.18)]},
    "moss_boar": {"name":"Jabalí de musgo","icon":"🐗","level":37,"rank":"normal","zone":"bosque_vaelora",
        "description":"Su lomo cubierto de musgo lo hace parecer una piedra hasta que carga.",
        "hp":2580,"attack":117,"defense":48,"xp":2650,"gold":665,
        "drops":[("barkweave_armor",0.20),("moss_colossus_boots",0.16)]},
    "veil_panther": {"name":"Pantera del velo","icon":"🐆","level":39,"rank":"normal","zone":"bosque_vaelora",
        "description":"La cazadora silenciosa del Bosque de Vaelora; solo se la oye cuando ya atacó.",
        "hp":3050,"attack":128,"defense":53,"xp":3300,"gold":900,
        "drops":[("veil_of_names",0.14),("vaelora_walker_cloak",0.22)]},
}


def _make_dungeon_boss(template_id, name, level, zone, description,
                       hp, attack, defense, xp, gold):
    """Crea un jefe de instancia con botín válido de su región."""
    template = ENEMIES[template_id]
    template_drops = list(template.get("drops", []))
    drop_total = sum(float(chance) for _item_id, chance in template_drops)
    boss_drops = [
        (item_id, round(float(chance) * 0.45 / drop_total, 6))
        for item_id, chance in template_drops
    ] if drop_total > 0 else []
    return {
        **template,
        "drops": boss_drops,
        "name": name,
        "level": level,
        "rank": "boss",
        "instance_only": True,
        "zone": zone,
        "description": description,
        "hp": hp,
        "attack": attack,
        "defense": defense,
        "xp": xp,
        "gold": gold,
    }


# Jefes propios de las doce nuevas instancias. Cada uno conserva una tabla
# de botín regional válida, pero tiene identidad, estadísticas y nivel propios.
ENEMIES.update({
    "stormbound_warden": _make_dungeon_boss(
        "storm_howler", "Guardián de la Tormenta", 8, "aster",
        "Un centinela encadenado al observatorio que descarga relámpagos sobre quien cruza sus dominios.",
        410, 31, 12, 360, 92),
    "ashforge_matriarch": _make_dungeon_boss(
        "broken_herald", "Matriarca de la Forja de Ceniza", 10, "aster",
        "La última maestra de los hornos de Aster funde el metal y la piedra para reconstruir su ejército.",
        520, 36, 15, 470, 120),
    "glasswing_colossus": _make_dungeon_boss(
        "amber_wyvern", "Coloso de Alas Vítreas", 14, "cuenca_nhalor",
        "Una criatura cristalina que convierte cada golpe recibido en fragmentos cortantes.",
        790, 48, 21, 690, 185),
    "gravebell_keeper": _make_dungeon_boss(
        "bell_warden", "Custodio de la Campana Sepulcral", 17, "cuenca_nhalor",
        "Su campana llama a los nombres borrados y los obliga a luchar una última vez.",
        980, 57, 25, 860, 230),
    "moonless_oracle": _make_dungeon_boss(
        "glass_serpent", "Oráculo sin Luna", 19, "cuenca_nhalor",
        "Predice los movimientos de la expedición y castiga a quien repita una estrategia.",
        1120, 64, 28, 980, 270),
    "echo_devourer": _make_dungeon_boss(
        "cuenca_chronicler", "Devorador de Ecos", 22, "cuenca_nhalor",
        "Una masa de recuerdos robados que absorbe la voz de sus víctimas y la devuelve como daño.",
        1430, 76, 33, 1280, 350),
    "saltcrown_behemoth": _make_dungeon_boss(
        "mirror_knight", "Behemot de la Corona Salina", 25, "salinas_orveth",
        "El guardián de las salinas endurece su cuerpo con cada herida y golpea como una marea.",
        1780, 88, 38, 1580, 430),
    "mirror_queen": _make_dungeon_boss(
        "tide_cantor", "Reina de los Espejos", 28, "salinas_orveth",
        "Sus reflejos atacan desde ángulos distintos y confunden incluso a los aventureros veteranos.",
        2110, 101, 43, 1920, 520),
    "tidebreaker": _make_dungeon_boss(
        "veiled_waykeeper", "Quebrantamareas", 31, "salinas_orveth",
        "El antiguo comandante controla las compuertas y convierte la arena en una trampa inundada.",
        2490, 112, 47, 2280, 610),
    "drowned_librarian": _make_dungeon_boss(
        "inverse_archivist", "Bibliotecario Ahogado", 33, "salinas_orveth",
        "Protege los volúmenes sumergidos y borra del mapa a quien intenta robar sus páginas.",
        2780, 120, 50, 2550, 690),
    "blackroot_harbinger": _make_dungeon_boss(
        "fractured_grovekeeper", "Heraldo de la Raíz Negra", 36, "bosque_vaelora",
        "Una raíz consciente que infecta el bosque y llama a sus criaturas para protegerla.",
        3250, 132, 55, 3050, 820),
    "rift_colossus": _make_dungeon_boss(
        "ancient_rootkeeper", "Coloso de la Sima", 38, "bosque_vaelora",
        "El gigante dormido bajo Vaelora despierta y hace temblar todo el santuario.",
        3620, 143, 59, 3400, 940),
    "alpha_road_wolf": _make_dungeon_boss(
        "road_wolf", "Alfa del Camino", 1, "aster",
        "El depredador que dirige a los lobos de los caminos y no abandona su guarida.",
        105, 10, 2, 42, 10),
    "caravan_captain": _make_dungeon_boss(
        "caravan_thief", "Capitán de los Saqueadores", 2, "aster",
        "Un veterano que organiza emboscadas y protege el botín de las caravanas.",
        145, 12, 3, 60, 15),
    "ash_goblin_chieftain": _make_dungeon_boss(
        "ash_goblin", "Cabecilla de Ceniza", 3, "aster",
        "El goblin que controla los túneles de ceniza y utiliza fragmentos calientes como trampas.",
        190, 15, 4, 82, 21),
    "hollow_warden_captain": _make_dungeon_boss(
        "hollow_warden", "Capitán de los Vigilantes Huecos", 4, "aster",
        "La armadura que conserva la orden más antigua del vado y despierta a los guardianes dormidos.",
        250, 18, 6, 112, 30),
})


CLASS_SKILLS = {
    "bastion":{"name":"Golpe de muralla","multiplier":1.55,"heal":0},
    "juramentado":{"name":"Voto luminoso","multiplier":1.40,"heal":12},
    "rastreador":{"name":"Disparo preciso","multiplier":1.70,"heal":0},
    "duelista":{"name":"Estocada doble","multiplier":1.60,"heal":0},
    "luminar":{"name":"Luz restauradora","multiplier":1.20,"heal":18},
    "tempestario":{"name":"Descarga tempestuosa","multiplier":1.65,"heal":0},
    "arcanista":{"name":"Lanza arcana","multiplier":1.75,"heal":0},
    "vinculador":{"name":"Drenaje vital","multiplier":1.35,"heal":12},
    "guardaverde":{"name":"Raíz viviente","multiplier":1.25,"heal":16},
    "sepulcral":{"name":"Toque del umbral","multiplier":1.45,"heal":10},
}

RANK_LABELS = {"normal":"Normal","elite":"Élite","boss":"Jefe"}

def available_enemies(level: int) -> list[tuple[str, dict]]:
    """Muestra encuentros solo de la región correspondiente al nivel del personaje."""
    if level < 1 or level > 40:
        return []
    if level <= 10:
        zone = "aster"
    elif level <= 20:
        zone = "cuenca_nhalor"
    elif level <= 30:
        zone = "salinas_orveth"
    else:
        zone = "bosque_vaelora"
    minimum = max(1, level - 3)
    maximum = level + 1
    encounters = [
        (enemy_id, enemy) for enemy_id, enemy in ENEMIES.items()
        if enemy.get("zone", "aster") == zone
        and not enemy.get("instance_only", False)
        and minimum <= enemy["level"] <= maximum
        and level >= enemy.get("min_player_level", 1)
    ]
    if not any(enemy.get("rank", "normal") == "normal" for _, enemy in encounters):
        # Ningún nivel debe quedarse solo con élites/jefe (pasaba en el 10):
        # se ofrece también el enemigo normal más alto de la región por
        # debajo de la ventana, sin cambiar valores de combate.
        normals_below = [
            (enemy_id, enemy) for enemy_id, enemy in ENEMIES.items()
            if enemy.get("zone", "aster") == zone
            and not enemy.get("instance_only", False)
            and enemy.get("rank", "normal") == "normal"
            and enemy["level"] < minimum
            and level >= enemy.get("min_player_level", 1)
        ]
        if normals_below:
            encounters.insert(
                0, max(normals_below, key=lambda item: item[1]["level"])
            )
    return encounters
