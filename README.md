# GAME ANK — prototipo jugable en desarrollo

Bot MMORPG de Telegram en Python + aiogram 3.34.0. La versión actual implementa el prólogo, elección de facción y raza, selección filtrada de clases compatibles, creación de personajes y el primer recorrido de misiones con recompensa persistente en SQLite. La narración y los menús usan emojis temáticos discretos.

## Arranque

1. Usa Python 3.11 o superior.
2. Instala dependencias: `pip install -r requirements.txt`.
3. Configura `BOT_TOKEN` como variable de entorno o en un `.env` local copiado de `.env.example`.
4. Ejecuta `python main.py`.

El proceso usa long polling; el hosting debe permitir un worker persistente y almacenamiento persistente para `DATA_DIR` (por defecto `data`). Si el proveedor borra el disco al reiniciar o redeplegar, SQLite no podrá conservar los personajes: para eso está el respaldo en GitHub.

## Persistencia y alojamiento en Render

El despliegue reportado utiliza Render. Como el almacenamiento local puede ser efímero, el proyecto mantiene un respaldo periódico de la base SQLite en el repositorio privado GAME-ANK-DATA. El respaldo reduce el riesgo de pérdida, pero no equivale a una base de datos multiusuario administrada y puede existir una ventana de datos aún no sincronizados. El bot:

- **Auto-ping**: el proceso consulta su propio `/health` cada `KEEPALIVE_INTERVAL_SECONDS` (600 s por defecto), usando `RENDER_EXTERNAL_URL`. El workflow `.github/workflows/keepalive.yml` también realiza pings periódicos. Esto puede reducir el riesgo de suspensión por inactividad, pero no garantiza uptime ni evita todos los reinicios de Render.
- **Respaldo en GitHub**: al arrancar descarga `kame_ank.sqlite3` desde un repositorio **privado** y, cada `SYNC_INTERVAL_SECONDS` (300 s por defecto), publica una copia consistente (API de backup de SQLite, segura con WAL) solo si cambió. Al detenerse hace una copia final.

Variables necesarias en Render:

| Variable | Valor |
| --- | --- |
| `GH_TOKEN` | Token con permiso **Contents: Read and write** |
| `GH_DATA_REPO` | `Alejandrokiriatos/GAME-ANK-DATA` (privado) |
| `GH_DATA_PATH` | `kame_ank.sqlite3` |
| `GH_DATA_BRANCH` | `main` |
| `SYNC_INTERVAL_SECONDS` | `300` |
| `KEEPALIVE_INTERVAL_SECONDS` | `600` |

La base **no** se guarda en el repositorio del código: el código puede ser público, mientras que el repositorio de datos debe permanecer privado. El bot debe ejecutarse con una sola instancia de long polling para evitar conflictos entre procesos.

## Comandos

- `/start`: prólogo y acceso a personajes / creación.
- `/personajes`: lista de personajes de la cuenta.
- `/personaje` o `/menu`: acceso equivalente.
- `/lore`: vuelve a leer la historia pública.
- `/cancelar`: cancela una creación en curso.
- Desde el menú del personaje, abre **Misiones** para aceptar y completar «La caravana que no llegó».
- `/mochila`: consulta el inventario del primer personaje de la cuenta; desde ahí puedes equipar objetos y abrir el equipo.
- `/combatir` o `/explorar`: abre los encuentros disponibles por nivel. También está en el menú del personaje.

## Seguridad

El token nunca se guarda en el repositorio. Configúralo como secreto `BOT_TOKEN` en el proveedor. Como el token de prueba compartido anteriormente apareció en el chat, lo prudente es revocarlo con BotFather y crear uno nuevo antes de conectar el bot definitivo.

## Estado del contenido

Las 14 razas y las 10 clases incluidas son propuestas originales para probar la creación de personaje, no una aprobación definitiva del catálogo. Cada raza tiene una lista provisional de cinco clases compatibles; la interfaz solo muestra esas clases y el servidor/base de datos vuelve a validar la selección. La matriz requiere revisión y aprobación. Los talentos raciales usan valores de prueba de 0,5–1% y requieren balance. Ya existe un primer combate por turnos con cinco enemigos, técnicas iniciales para las diez clases, recompensas y botín; todavía faltan profesiones, subastas, mazmorras y las dos ramas de talentos; se incorporarán siguiendo `ARCHIVO_MAESTRO.md`.

## Próxima etapa técnica

La primera misión narrativa ya tiene progreso persistente y pago único de recompensa. La primera base del sistema de objetos añade un catálogo de 32 piezas, equipo por espacios, mochila y banco persistentes; los objetos iniciales se entregan al crear personaje. El combate inicial entrega experiencia, monedas y botín a la mochila; las estadísticas del equipo afectan el ataque y la defensa. Los siguientes pasos son ampliar la cadena de misiones hasta nivel 5, añadir zonas y profundizar las habilidades de clase. Después se abordarán profesiones, economía y mazmorras automáticas. La curva de XP y las recompensas actuales son cifras de prototipo, no balance definitivo.

## Pruebas

Ejecuta `python -m compileall -q .` y `pytest -q`. GitHub Actions ejecuta compilación y pytest en las actualizaciones de `main` y en pull requests. La rama de esta mejora debe superar esa ejecución antes de integrarse.
