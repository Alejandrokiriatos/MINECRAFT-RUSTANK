# GAME ANK — prototipo jugable en desarrollo

Bot MMORPG de Telegram en Python + aiogram 3.34.0. La versión actual de `main` implementa el prólogo, creación de personajes, 46 misiones entre los niveles 1 y 40, contratos diarios, combate por turnos, equipo, talentos, primera mazmorra automática, mercado por lotes, amigos, referidos, grupos, gremios y agenda de eventos, con persistencia en SQLite. Que un sistema esté en `main` y pase pruebas automáticas no significa todavía que esté confirmado en Render o validado con cuentas reales en Telegram; el estado detallado está en `ARCHIVO_MAESTRO.md` y `ARREGLOS.md`.

## Arranque

1. Usa Python 3.11 o superior.
2. Instala dependencias: `pip install -r requirements.txt`.
3. Configura `BOT_TOKEN` como variable de entorno o en un `.env` local copiado de `.env.example`.
4. Ejecuta `python main.py`.

El proceso usa long polling; el hosting debe permitir un worker persistente y almacenamiento persistente para `DATA_DIR` (por defecto `data`). Si el proveedor borra el disco al reiniciar o redeplegar, SQLite no podrá conservar los personajes: para eso está el respaldo en GitHub.

## Aplicación web (PWA)

GAME ANK también se juega fuera de Telegram, en el mismo servidor y con la
misma cuenta y personajes: abre `/app` en el teléfono (en producción,
https://game-ank.onrender.com/app). Cada paso tiene su página: **inicio**
(portada e historia), **entrar** y **crear cuenta** con Gmail, verificación
por código, y la **creación de personaje por páginas** —1) facción con su
explicación, 2) raza con su historia y talento, 3) clase con su explicación
y rol en grupo, 4) nombre y resumen—, con botón atrás sin perder lo
elegido. La app se puede instalar en la pantalla de inicio y está pensada
para conexión mala: cáscara ligera con caché, reintentos y páginas propias
por pantalla (personaje, mochila, equipo, banco, explorar/combate,
misiones, mercado, mazmorra, grupo, gremio, amigos, eventos, configuración
y administración para rangos). Las cuentas suspendidas no entran.

### Registro con Gmail y Configuración

La app también acepta cuentas propias con **Gmail verificado**: en
«Crear cuenta» escribes tu Gmail y una contraseña, te llega un código de
6 números al correo y al escribirlo la cuenta queda activa (una cuenta
por Gmail: las variantes con puntos o `+algo` cuentan como el mismo
correo). Después entras con correo y contraseña, sin Telegram. Si ya
jugabas con el bot, en **Más → Configuración** puedes enlazar tu Gmail a
tu misma cuenta (sin duplicar personajes), cambiar correo y contraseña,
recuperar la contraseña por código, ver y cerrar sesiones, y
enlazar/desvincular Telegram y Gmail. El comando `/configuracion` del
bot te lleva a esa página con un código de entrada.

Para activar el envío de correos, el propietario configura en Render →
servicio GAME ANK → **Environment** estas variables privadas (nunca en el
chat ni en el repositorio):

| Variable | Valor |
| --- | --- |
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | el Gmail del propietario |
| `SMTP_PASSWORD` | contraseña de aplicación de Google (cuenta Google → Seguridad → Verificación en 2 pasos → Contraseñas de aplicaciones); **no** la contraseña normal |
| `SMTP_FROM` | opcional; por defecto `SMTP_USER` |
| `OWNER_EMAIL` | el Gmail del propietario: solo esa cuenta verificada actúa como Owner |

Sin las variables SMTP, el registro por correo se anuncia «se está
activando» con aviso claro en su página; entrar con una cuenta existente
sigue funcionando.

### Entrar con Google (sin código por correo)

La vía recomendada para registrarse sin depender del correo: botón
**«Entrar con Google»** en inicio, entrar y crear cuenta. Google verifica
el Gmail; una cuenta por Gmail, y si ese Gmail ya tiene cuenta entra en
esa cuenta sin duplicar ni tocar personajes. La cuenta creada con Google
puede crear una contraseña después en Configuración.

Activación, paso único del propietario desde el teléfono:

1. Entra en [Google Cloud Console](https://console.cloud.google.com/) con
   tu Gmail y crea un proyecto (por ejemplo `GAME ANK`).
2. **APIs y servicios → Pantalla de consentimiento de OAuth**: tipo
   *Externo*, nombre `GAME ANK`, tu correo de asistencia; guarda y
   publica la app (sin publicar solo entran cuentas de prueba).
3. **APIs y servicios → Credenciales → Crear credenciales → ID de
   cliente de OAuth → Aplicación web**. En *URI de redirección
   autorizados* pega exactamente:
   `https://game-ank.onrender.com/api/auth/google/callback`
4. Copia el *ID de cliente* y el *secreto de cliente* y pégalos en
   **Render → servicio GAME ANK → Environment** como
   `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` (nunca en el chat ni en
   el repositorio). Añade también `OWNER_EMAIL` con tu Gmail.
5. Render redespliega solo; entra en la app y toca **Entrar con
   Google** con tu Gmail: constas como Owner.

La llave API de Render conectada a Muse no puede leer ni escribir
variables de entorno (403 comprobado), por eso este paso lo pega el
propietario. Mientras falte, la app lo dice claro y entrar con una
cuenta existente sigue funcionando.

### Reinicio total y salida de Telegram (decisión del propietario)

Orden seguro acordado el 2026-12-16: (1) registro Gmail + Configuración
en vivo; (2) el propietario configura SMTP y `OWNER_EMAIL`, se registra
con su Gmail y consta como Owner; (3) archivo privado de la base actual
en el repositorio privado de datos (`archive/pre-reset-*.sqlite3`, fuera
del juego); (4) base limpia conservando solo la credencial del
propietario como Owner, sin personajes de nadie; (5) despliegue con
`GAME_ANK_TELEGRAM_DISABLED=1`, con lo que el proceso sirve solo la
app/API y el bot deja de responder. La herramienta es
`reset_preparation.py` (probada con bases sintéticas; la fase de
producción exige la frase de confirmación exacta y se niega si el Gmail
del propietario no está verificado). **El borrado no se ejecuta hasta
completar el paso 2.**

## Registro de cuentas e informes

La base SQLite conserva el registro de cada cuenta de Telegram y, desde el esquema v3, mantiene un historial de eventos. El código de la PR #46 trabaja con esquema v6 aditivo (orden del propietario del 2026-12-16 de desplegar la administración); el esquema real de producción se verifica en `/health` tras el despliegue para altas, actividad, creación y progreso de personajes, estadísticas, inventario, banco, equipo, misiones, talentos y combates. `GameDatabase.get_accounts_report()` genera un informe completo de todas las cuentas y sus personajes; `get_account_activity(telegram_id)` consulta el historial reciente. La migración es automática y conserva los datos anteriores.

## Administración y consultas protegidas

Las funciones administrativas se autorizan exclusivamente por el ID numérico de Telegram, nunca por el username (que puede cambiar). Configura la variable secreta de entorno `ADMIN_TELEGRAM_IDS` con uno o varios IDs separados por comas. No escribas esos IDs en el código ni en este repositorio.

Ejemplo de configuración del propietario en el entorno privado del hosting: `ADMIN_TELEGRAM_IDS=ID_NUMERICO_DEL_PROPIETARIO`. Este valor es una instrucción para la configuración del servicio, no está guardado en GitHub.

Comandos según rango (moderador: consulta y suspensión; admin: + recompensas/retiros; superadmin: + rangos y auditoría; owner: rango máximo del propietario, único que puede conceder `owner`). Los IDs de `ADMIN_TELEGRAM_IDS` actúan como owner de arranque y no se guardan en la base. Las cuentas con rango ven además el botón «🛡️ Administración» en el menú principal:
- `/admin`: panel según tu rango.
- `/cuentas`: lista los IDs de Telegram, nombres de usuario y personajes.
- `/cuenta ID_TELEGRAM`: resumen, rango, estado y actividad reciente.
- `/suspender ID_TELEGRAM | motivo` y `/reactivar ID_TELEGRAM | motivo`: la cuenta suspendida no puede jugar; sus ofertas de mercado activas se retiran y los objetos vuelven a su mochila.
- `/recompensa ID_PERSONAJE oro|xp CANTIDAD | motivo`, `/recompensa ID_PERSONAJE objeto ID_OBJETO CANTIDAD | motivo` y equivalentes con `/retiro` para oro/objetos.
- `/rango ID_TELEGRAM moderador|admin|superadmin|owner|ninguno | motivo` (superadmin/owner; `owner` solo lo concede un owner).
- `/auditoria`: últimas acciones con actor, objetivo, motivo y antes/después.

Toda acción exige motivo, es transaccional e idempotente y queda auditada. El 2026-12-16 el propietario ordenó expresamente implementar ya este sistema en producción y que su cuenta **Nando** quede como superadmin/propietario: la PR #46 (esquema v6 aditivo, probado con bases sintéticas v1–v6) se fusiona a `main` y se despliega en Render por esa orden, aunque el staging privado real y la validación completa en Telegram siguen pendientes. Nando entra como owner de arranque si su ID numérico está en `ADMIN_TELEGRAM_IDS`; para persistir el rango en la base, desde `/cuentas` localiza su cuenta y ejecuta `/rango <su ID> owner | propietario`. No se asignan rangos a ninguna otra cuenta sin orden del propietario. La palabra **ANK** está reservada: solo la cuenta owner puede usarla en nombres de personaje y de gremio, y sus personajes muestran la etiqueta «👑 Owner».

Los comandos administrativos solo funcionan en el chat privado con el bot. En grupos y supergrupos se rechazan incluso para administradores, para evitar publicar IDs o datos de jugadores ante otros miembros. Los demás usuarios reciben una respuesta de acceso denegado. Cambiar el username no concede permisos. Para añadir o revocar administradores, modifica la variable en el hosting y reinicia/redespliega el servicio.

## Persistencia y alojamiento en Render

El despliegue reportado utiliza Render. Como el almacenamiento local puede ser efímero, el proyecto mantiene un respaldo periódico de la base SQLite en el repositorio privado GAME-ANK-DATA. El respaldo reduce el riesgo de pérdida, pero no equivale a una base de datos multiusuario administrada y puede existir una ventana de datos aún no sincronizados. El bot:

- **Auto-ping**: el proceso consulta su propio `/health` cada `KEEPALIVE_INTERVAL_SECONDS` (600 s por defecto), usando `RENDER_EXTERNAL_URL`. El workflow `.github/workflows/keepalive.yml` también realiza pings periódicos. Esto puede reducir el riesgo de suspensión por inactividad, pero no garantiza uptime ni evita todos los reinicios de Render.
- **Respaldo en GitHub**: al arrancar descarga `kame_ank.sqlite3` desde un repositorio **privado** y, cada `SYNC_INTERVAL_SECONDS` (300 s por defecto), publica una copia consistente (API de backup de SQLite, segura con WAL) solo si cambió. Al detenerse hace una copia final.

El `Procfile` declara solo el proceso `web` (`python main.py`), que sirve `/health` y hace long polling en el mismo proceso; no debe existir un segundo proceso `worker` con el mismo comando o habría doble polling. `/health` expone además `commit` (si el entorno define `RENDER_GIT_COMMIT`) y `schema_version` del código, sin secretos, para verificar qué versión responde. Mantén una sola instancia.

Variables necesarias en Render:

| Variable | Valor |
| --- | --- |
| `ADMIN_TELEGRAM_IDS` | IDs numéricos de administradores, separados por comas; nunca usernames |
| `GH_TOKEN` | Token con permiso **Contents: Read and write** |
| `GH_DATA_REPO` | `Alejandrokiriatos/GAME-ANK-DATA` (privado) |
| `GH_DATA_PATH` | `kame_ank.sqlite3` |
| `GH_DATA_BRANCH` | `main` |
| `SYNC_INTERVAL_SECONDS` | `300` |
| `KEEPALIVE_INTERVAL_SECONDS` | `600` |

La base **no** se guarda en el repositorio del código: el código puede ser público, mientras que el repositorio de datos debe permanecer privado. El bot debe ejecutarse con una sola instancia de long polling para evitar conflictos entre procesos.

## Comandos

- `/start`: prólogo y acceso a personajes / creación.
- `/ayuda`: comandos agrupados. El menú del personaje también enlaza Mazmorras, Mercado, Grupo, Comunidad y Ayuda con botones.
- `/personajes`: lista de personajes de la cuenta.
- `/personaje` o `/menu`: acceso equivalente.
- `/lore`: vuelve a leer la historia pública.
- `/cancelar`: cancela una creación en curso.
- Desde el menú del personaje, abre **Misiones** para consultar el tablón, aceptar encargos, seguir el progreso de caza y entregar recompensas.
- Desde **Árbol de talentos** o `/talentos`, consulta e invierte puntos en dos ramas independientes por clase: combate y expediciones automáticas. Las bonificaciones de expedición ya se aplican en el simulador de mazmorras; su balance sigue siendo provisional.
- **Encargo diario**: ofrece una cacería rotativa por personaje y día UTC, con progreso automático al vencer al enemigo indicado y una recompensa reclamable de XP/oro y, cuando la tabla lo determina, un objeto. La cadena principal contiene 46 misiones (cinco investigaciones y 41 cacerías) entre los niveles 1 y 40, repartidas entre Aster, la Cuenca de Nhalor, las Salinas de Orveth y el Bosque de Vaelora.
- `/mochila`: consulta el inventario del primer personaje de la cuenta; desde ahí puedes equipar objetos y abrir el equipo.
- `/combatir` o `/explorar`: abre los encuentros disponibles por nivel. También está en el menú del personaje.
- `/mazmorras`: muestra las instancias desbloqueadas por nivel y dificultad; la Cámara Cartográfica abre desde nivel 5. Cada personaje recibe como máximo dos recompensas diarias de progreso (XP/oro) de mazmorras; después puede repetir por botín.
- `/reclamarmazmorra`: recupera recompensas de expediciones que quedaron pendientes.
- `/amigos`, `/amigo @usuario`, `/aceptaramigo ID`: lista y gestiona amistades entre cuentas registradas.
- `/referido` o `/referido CODIGO`: muestra tu código o registra quién te invitó. La recompensa inicial se entrega cuando el referido llega al nivel 5.
- `/grupo`, `/invitar @usuario`, `/aceptargrupo ID`, `/salirgrupo`: gestiona un grupo de hasta cinco personajes; solo se invita a amigos.
- `/rolgrupo tanque|sanador|daño|apoyo`: configura tu función de combate en el grupo.
- `/chatgrupo mensaje`, `/historialgrupo`: chat privado del grupo e historial reciente; máximo cinco mensajes por minuto.
- `/mercado`: consulta ofertas activas.
- `/vender ID_OBJETO CANTIDAD PRECIO_TOTAL`: publica un lote de tu mochila durante 72 horas.
- `/retirarventa ID_OFERTA`: retira una oferta propia y devuelve el objeto.
- `/creargremio Nombre`: crea un gremio de hasta 30 miembros.
- `/gremio`: muestra miembros, rangos e invitaciones.
- `/invitar_gremio @usuario`, `/aceptargremio ID`: invita amigos y acepta invitaciones.
- `/rango_gremio Nombre oficial|miembro`, `/expulsar_gremio Nombre`: gestiona rangos y miembros con permisos.
- `/gchat mensaje`, `/historialgremio`: chat privado del gremio e historial reciente; máximo cinco mensajes por minuto.
- `/salirgremio`: abandona el gremio actual.
- `/evento`: consulta la agenda de eventos; la publicación y el cierre están restringidos a administradores autorizados.


## Seguridad

El token nunca se guarda en el repositorio. Configúralo como secreto `BOT_TOKEN` en el proveedor. Como el token de prueba compartido anteriormente apareció en el chat, lo prudente es revocarlo con BotFather y crear uno nuevo antes de conectar el bot definitivo.

## Estado del contenido

Las 14 razas y las 10 clases incluidas son propuestas originales para probar la creación de personaje, no una aprobación definitiva del catálogo. Cada raza tiene una lista provisional de cinco clases compatibles; la interfaz solo muestra esas clases y el servidor/base de datos vuelve a validar la selección. La matriz de compatibilidad raza-clase y los valores raciales siguen siendo provisionales. Seis de las catorce pasivas raciales ya se aplican en el combate; las otras ocho esperan a que existan sus mecánicas asociadas. Hay 42 criaturas distribuidas en cuatro regiones (Aster 1–10, Cuenca de Nhalor 11–20, Salinas de Orveth 21–30 y Bosque de Vaelora 31–40), y cinco técnicas activas provisionales por clase. El tablón contiene 46 misiones entre los niveles 1 y 40. Los contratos diarios se asignan una sola vez por día UTC y su progreso se guarda al vencer al enemigo objetivo; la primera mazmorra, el mercado por lotes y la rama de talentos de expedición ya están integrados en `main`. Todavía faltan profesiones, subasta avanzada, PvP/arena, más mazmorras, ocho pasivas raciales y contenido 41–60, además de validar despliegue y uso real en Telegram.

## Próxima etapa técnica

El tablón contiene 46 misiones: cinco investigaciones narrativas y 41 encargos de caza encadenados, con recompensas de equipo específicas entre los niveles 1 y 40. Las victorias actualizan los contadores de caza de forma transaccional, sin contar dos veces una misma batalla. El catálogo de equipo ahora supera las cincuenta piezas, con capas, equipo épico y una pieza legendaria de jefe; los jefes tienen ataques especiales y fases de furia. Las cinco habilidades activas por clase se desbloquean provisionalmente en los niveles 1, 5, 10, 20 y 30. Sus nombres, efectos y valores están sujetos a aprobación y balance. El contenido actual cubre Aster (niveles 1–10), Cuenca de Nhalor (11–20), Salinas de Orveth (21–30) y Bosque de Vaelora (31–40). El personaje también gana progresivamente 18 puntos de vida máxima, 2 de ataque y 1 de defensa por nivel; la migración actualiza personajes existentes sin duplicar bonificaciones. El árbol de talentos de combate y el de expedición tienen seis nodos por clase, cinco rangos por nodo y tres tiers. Con el límite jugable actual de nivel 40, cada rama dispone de hasta 16 puntos. Los puntos de combate afectan al combate manual y los de expedición se aplican en el simulador de la Cámara Cartográfica. Los contratos diarios también seleccionan enemigos normales y élite en la cuarta región. La prioridad actual es validar datos, despliegue y uso real antes de ampliar profesiones, PvP o contenido 41–60. La curva de XP y las recompensas actuales son cifras de prototipo, no balance definitivo. Con la curva vigente, alcanzar el nivel 40 requiere 202.919 XP acumulados desde nivel 1.

## Pruebas

Ejecuta `python -m compileall -q .` y `pytest -q`. GitHub Actions ejecuta compilación y pytest en las actualizaciones de `main` y en pull requests. Cada actualización debe superar esa ejecución antes de integrarse.

El ensayo local de staging con datos sintéticos se ejecuta con `python local_staging_rehearsal.py`; el runbook, el paso pendiente para staging privado real y la matriz de pruebas en Telegram están en `STAGING_Y_VALIDACION.md`.
