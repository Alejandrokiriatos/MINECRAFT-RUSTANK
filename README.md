# GAME ANK — prototipo jugable en desarrollo

Bot MMORPG de Telegram en Python + aiogram 3.34.0. La versión actual implementa el prólogo, creación de personajes, un tablón con treinta y cinco misiones encadenadas entre los niveles 1 y 30, contratos diarios rotativos, combate por turnos, equipo y recompensas persistentes en SQLite. La narración y los menús usan emojis temáticos discretos.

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
- Desde el menú del personaje, abre **Misiones** para consultar el tablón, aceptar encargos, seguir el progreso de caza y entregar recompensas.
- Desde **Árbol de talentos** o `/talentos`, consulta e invierte puntos en mejoras de combate específicas de tu clase.
- **Encargo diario**: ofrece una cacería rotativa por personaje y día UTC, con progreso automático al vencer al enemigo indicado y una recompensa reclamable de XP/oro y, cuando la tabla lo determina, un objeto. La cadena contiene treinta y cinco misiones entre los niveles 1 y 30, repartidas entre Aster, la Cuenca de Nhalor y las Salinas de Orveth, con encargos para élites y jefes.
- `/mochila`: consulta el inventario del primer personaje de la cuenta; desde ahí puedes equipar objetos y abrir el equipo.
- `/combatir` o `/explorar`: abre los encuentros disponibles por nivel. También está en el menú del personaje.

## Seguridad

El token nunca se guarda en el repositorio. Configúralo como secreto `BOT_TOKEN` en el proveedor. Como el token de prueba compartido anteriormente apareció en el chat, lo prudente es revocarlo con BotFather y crear uno nuevo antes de conectar el bot definitivo.

## Curva de experiencia provisional actual

La fórmula centralizada que usa actualmente el prototipo es:

`XP(n) = 100 + 45 × (n − 1) + 8 × (n − 1)²`

No es una curva final aprobada. Con esta fórmula se necesitan **616.727 XP acumulados** para llegar al nivel 60. Como referencia de ritmo, el documento maestro registra aproximadamente **4.084.700 XP** para la progresión clásica de WoW hasta ese nivel; la curva actual representa cerca del **15,1 %** de esa cantidad. La comparación es orientativa, no una orden de copiarla: antes de cambiar valores hay que simular las misiones, criaturas, contratos diarios y tiempo de juego real.

| Nivel alcanzado | XP acumulados requeridos |
|---:|---:|
| 5 | 782 |
| 10 | 4.152 |
| 15 | 12.047 |
| 20 | 26.467 |
| 25 | 49.412 |
| 30 | 82.882 |
| 40 | 189.397 |
| 50 | 362.012 |
| 60 | 616.727 |

## Estado del contenido

Las 14 razas y las 10 clases incluidas son propuestas originales para probar la creación de personaje, no una aprobación definitiva del catálogo. Cada raza tiene una lista provisional de cinco clases compatibles; la interfaz solo muestra esas clases y el servidor/base de datos vuelve a validar la selección. La matriz requiere revisión y aprobación. Los talentos raciales usan valores de prueba de 0,5–1% y requieren balance. Ya existe un primer combate por turnos con treinta y dos criaturas, nueve élites y cuatro jefes repartidos entre Aster, Nhalor y Orveth, y cinco técnicas activas provisionales por clase. La cadena principal contiene treinta y cinco misiones entre los niveles 1 y 30, con investigaciones, decisiones narrativas y objetivos de caza. Los contratos diarios se asignan una sola vez por día UTC y su progreso se guarda al vencer al enemigo objetivo; todavía faltan profesiones, subastas, mazmorras y la rama de talentos para expediciones automáticas; se incorporarán siguiendo `ARCHIVO_MAESTRO.md`.

## Próxima etapa técnica

El tablón contiene 35 misiones: cuatro investigaciones narrativas y 31 encargos de caza encadenados, con recompensas de equipo específicas entre los niveles 1 y 30. Las victorias actualizan los contadores de caza de forma transaccional, sin contar dos veces una misma batalla. El catálogo de equipo ahora supera las cincuenta piezas, con capas, equipo épico y una pieza legendaria de jefe; los jefes tienen ataques especiales y fases de furia. Las cinco habilidades activas por clase se desbloquean provisionalmente en los niveles 1, 5, 10, 20 y 30. Sus nombres, efectos y valores están sujetos a aprobación y balance. El contenido actual cubre Aster (niveles 1–10), Cuenca de Nhalor (11–20) y Salinas de Orveth (21–30). El personaje también gana progresivamente 18 puntos de vida máxima, 2 de ataque y 1 de defensa por nivel; la migración actualiza personajes existentes sin duplicar bonificaciones. La fórmula de XP y el crecimiento por nivel están centralizados en `progression.py`, compartidos por misiones, combates y contratos diarios. La curva actual suma 616.727 XP hasta el nivel 60 y permanece marcada como provisional frente a la referencia aproximada de 4.084.700 XP. El árbol de talentos de combate tiene seis nodos por clase, cinco rangos por nodo y tres tiers; entrega provisionalmente 26 puntos máximos al nivel 60. Los puntos se guardan por personaje y sus efectos se aplican al cálculo real del combate. La rama de expediciones automáticas sigue separada y no acepta inversiones hasta definir el flujo de mazmorras. Después se abordarán profesiones, economía y mazmorras automáticas. La curva de XP y las recompensas actuales son cifras de prototipo, no balance definitivo.

## Pruebas

Ejecuta `python -m compileall -q .` y `pytest -q`. GitHub Actions ejecuta compilación y pytest en las actualizaciones de `main` y en pull requests. Cada actualización debe superar esa ejecución antes de integrarse.
