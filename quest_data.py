"""Primer arco de misiones. Recompensas y XP son valores de prototipo sujetos a balance."""
QUESTS = {
    "caravana_01": {
        "title": "La caravana que no llegó",
        "level": 1,
        "summary": "Una caravana debía llegar al Refugio de los Caminos antes del anochecer. Sus señales se detuvieron junto al viejo camino de Aster.",
        "accept": (
            "El encargado del refugio, una mujer llamada Ilyra Sen, extiende un mapa "
            "sobre una mesa marcada por cuchillos. Hay tres marcas de carbón en la ruta.\n\n"
            "«La caravana de Saren transportaba harina, herramientas y medicinas. No "
            "llegó. No quiero que juegues al héroe: averigua qué ocurrió y vuelve con "
            "algo que podamos comprobar».\n\n"
            "Al salir, notas que el viento trae un olor metálico desde el camino."
        ),
        "investigate": (
            "La ruta se divide junto a un mojón partido. A un lado hay huellas de ruedas "
            "que abandonan el camino; al otro, una caja abierta con marcas azuladas. "
            "No parece un saqueo corriente. Las marcas no están quemadas: la madera "
            "se ha vuelto fría y quebradiza, como si hubiera envejecido décadas."
        ),
        "choices": {
            "tracks": (
                "Sigues las huellas hasta un barranco. Encuentras una rueda arrancada "
                "y pisadas que se interrumpen de golpe. Entre las piedras hay un trozo "
                "de tela con el sello de la caravana. Alguien arrastró algo pesado hacia "
                "el arroyo seco."
            ),
            "cargo": (
                "Examinas la caja. La harina está intacta, pero una de las herramientas "
                "tiene una línea azul que late al contacto con el aire. Reconoces el "
                "símbolo grabado en el metal: no pertenece a ningún gremio actual. "
                "Es una marca usada por los antiguos cartógrafos de la Hermandad."
            ),
        },
        "report": (
            "Ilyra escucha tu informe sin interrumpirte. Cuando muestras la tela o "
            "describes la marca, deja de fingir calma.\n\n"
            "«Eso no es obra de bandidos. Hace años que nadie ve una señal de la "
            "Hermandad fuera de las ruinas. Si la caravana pasó por allí, quizá sus "
            "pasajeros sigan vivos... o quizá algo los esté utilizando para dejar "
            "mensajes».\n\n"
            "Te entrega una pequeña bolsa de monedas. No es un pago por haber resuelto "
            "el misterio; es un anticipo por haber encontrado una pregunta mejor."
        ),
        "xp": 45,
        "gold": 12,
    }
}
