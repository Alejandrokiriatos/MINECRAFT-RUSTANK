# GAME ANK — primera entrega funcional

Bot MMORPG de Telegram en Python + aiogram 3.34.0. Esta entrega implementa creación de personajes y el primer recorrido de misiones: prólogo, facción, raza, clase, nombre, diario de misiones, investigación con una elección narrativa y recompensa persistente en SQLite. Los personajes y el avance de la misión sobreviven al reinicio siempre que el proveedor conserve el directorio de datos.

## Arranque

1. Usa Python 3.11 o superior.
2. Instala dependencias: `pip install -r requirements.txt`.
3. Configura `BOT_TOKEN` como variable de entorno o en un `.env` local copiado de `.env.example`.
4. Ejecuta `python main.py`.

El proceso usa long polling; el hosting debe permitir un worker persistente y almacenamiento persistente para `DATA_DIR` (por defecto `data`). Si el proveedor borra el disco al reiniciar o redeplegar, SQLite no podrá conservar los personajes.

## Comandos

- `/start`: prólogo y acceso a personajes / creación.
- `/personajes`: lista de personajes de la cuenta.
- `/personaje` o `/menu`: acceso equivalente.
- `/lore`: vuelve a leer la historia pública.
- `/cancelar`: cancela una creación en curso.
- Desde el menú del personaje, abre **Misiones** para aceptar y completar «La caravana que no llegó».

## Seguridad

El token nunca se guarda en el repositorio. Configúralo como secreto `BOT_TOKEN` en el proveedor. Como el token de prueba compartido anteriormente apareció en el chat, lo prudente es revocarlo con BotFather y crear uno nuevo antes de conectar el bot definitivo.

## Estado del contenido

Las 14 razas y las 10 clases incluidas son propuestas originales para probar la creación de personaje, no una aprobación definitiva del catálogo. Los talentos raciales usan valores iniciales simbólicos del 0,5–1% y requieren simulaciones. Todavía no están implementados combate, misiones activas, profesiones, subastas, mazmorras ni las dos ramas de talentos; se incorporarán siguiendo `ARCHIVO_MAESTRO.md`.

## Próxima etapa técnica

La primera misión narrativa ya tiene progreso persistente y pago único de recompensa. Los siguientes pasos son construir el combate por turnos con enemigos y botín, ampliar la cadena de misiones hasta nivel 5 y añadir estadísticas/habilidades de clase. Después se abordarán profesiones, economía y mazmorras automáticas. La curva de XP y las recompensas actuales son cifras de prototipo, no balance definitivo.


## Pruebas

Ejecuta `python -m compileall -q .` y `pytest -q`. GitHub Actions ejecuta ambos pasos en cada push y pull request. La última ejecución verificada de esta entrega superó la compilación y las 8 pruebas automáticas.
