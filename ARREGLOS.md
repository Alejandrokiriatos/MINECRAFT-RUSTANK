## 18-12-2026 — Pase visual por pantalla (en validación)

- Rama vigente: `feat/global-mmorpg-interface`; PR #83.
- Inicio: panel principal del héroe, salud/experiencia y atajos reorganizados con mayor separación visual.
- Explorar: región y recuperación destacadas; enemigos presentados en tarjetas comparables y adaptables a dos columnas en pantallas amplias.
- Combate: escenario/versus y controles se separan visualmente; las cuatro ranuras de habilidades y las reglas de combate se conservan.
- Ajustes de pruebas: caché PWA v20 y orden de la navegación lateral.
- **CI verde** en el commit de código `0793fdabc2c1ec141579e0eba328f01f2ad2ebcf`: 571 pruebas superadas, compilación Python, sintaxis JavaScript y simulación de 101.760 combates. La rama sigue sin fusionar y Render no está confirmado.
- Falta comprobación visual en teléfono Android, tablet y escritorio.
- No se modifica la base de producción ni el progreso de jugadores.



## 18-12-2026 — Segunda fase de interfaz global

- Añadida navegación lateral para escritorio y móvil horizontal corto; móvil vertical conserva navegación inferior.
- La navegación lateral agrupa Mundo, Aventura y Comunidad y abre rutas existentes sin modificar contratos de API.
- Cabecera de personaje organizada en identidad/nivel y métricas de salud/oro.
- El lienzo de escritorio amplía el ancho disponible y mantiene la columna móvil en vertical.
- Caché PWA actualizada a v20.
- Pendiente: inspección visual real en teléfono, tablet y escritorio; corregir desbordes específicos que aparezcan en capturas.


## Actualización 2026-12-18 — Barra de combate configurable (en revisión)

- Se separa el ataque básico de las habilidades equipadas.
- El jugador puede preparar exactamente cuatro habilidades desbloqueadas y cambiar la selección desde «Configurar» durante el encuentro; la selección se guarda localmente por personaje y no altera el aprendizaje ni el progreso del servidor.
- La barra muestra recargas y efectos curativos/escudos cuando el servidor los informa. Defender y huir quedan fuera de los cuatro espacios de poder.
- Se conserva la validación del servidor: solo se pueden ejecutar habilidades que el personaje tenga desbloqueadas.
- **Limitación pendiente:** el catálogo actual tiene cinco técnicas por clase (desbloqueos en niveles 1, 5, 10, 20 y 30). La expansión a un repertorio de aproximadamente 15–16 habilidades por clase, con sangrado/veneno/daño periódico, curación y mitigación según rol, requiere ampliar el motor de combate y balancear cada efecto. No se considera completada con esta primera barra.
- No se cambia la base de datos ni los datos de producción. Caché PWA actualizada a v20.
# ACTUALIZACIÓN 2026-12-18 — Reestructuración del combate e interfaz móvil (en desarrollo)

- Rama: feat/combat-rework-landscape-ui, basada en main.
- Referencias investigadas: Giang Hồ (HUD separado y barra de habilidades), RealmForge (hotbar y adaptación móvil), Helbreath (paneles clásicos de MMORPG) y RPGJS (GUI y controles móviles).
- Diagnóstico: el rediseño anterior seguía mostrando combate como dos retratos pequeños, botones genéricos y registro compitiendo con las acciones. La jerarquía no era suficientemente cómoda.
- Dirección: conservar vertical y añadir distribución horizontal opcional con navegación lateral. Combate prioriza héroe/enemigo, vitales, aviso de amenaza, acciones táctiles y registro.
- Nueva acción táctica Defender: renuncia al daño de ese turno y reduce un 55% el daño de la respuesta enemiga, incluso ataques especiales y furia. No altera recompensas.
- Caché PWA elevada a v18.
- Pendiente: suite completa, sintaxis JS, simulación de combate, CI y revisión real en teléfonos vertical/horizontal. No fusionar hasta superar validaciones.
- Próxima fase solicitada: diseñar casa personal y castillo/sede del gremio con costes, construcción, permisos y beneficios separados. No se implementa todavía ni se modifican datos de producción.

# ACTUALIZACIÓN 2026-12-18 — Contenido propio para mazmorras 1–40 (PR #80)

- **Estado:** PR #80 fusionada mediante squash en `main` (commit `848aa000a324da3e94a7364f60b84cf2d3cf46df`). Integrado en el repositorio; despliegue de Render aún no confirmado.
- Cada nivel del 1 al 40 tiene una mazmorra con nombre y descripción propios, tres encuentros diferenciados (guardia, élite y jefe) y un jefe con identidad narrativa propia.
- Los 40 jefes tienen parámetros individuales de ataque especial y enfurecimiento; los encuentros usan IDs independientes por nivel.
- La Cámara Cartográfica conserva el ID histórico `camera_cartografica`.
- El botín continúa usando IDs regionales existentes; no se crean referencias a objetos inexistentes ni se modifican inventarios o economía.
- Se añadió `tests/test_dungeon_content_levels.py` para comprobar los 40 niveles, los 120 encuentros, identidad de jefes y desbloqueos hasta nivel 40.
- **Validación:** CI del PR completada correctamente: compilación Python, sintaxis JavaScript, `pytest -q` y simulación de balance de combate aprobados. Mantener el límite 40. No tocar SQLite, personajes, oro, inventarios ni progreso.

---

# ACTUALIZACIÓN 2026-12-18 — Límite jugable restaurado a nivel 40

- El propietario indicó expresamente que el juego debe quedarse en nivel 40 por ahora. No se debe habilitar la progresión 41–60.
- Se conserva el contenido futuro 41–60 en los catálogos, pero no se genera en el catálogo activo de mazmorras, no se muestra en el tablón ni se permite aceptar esas misiones.
- Se mantienen 40 mazmorras, una por nivel, con grupo obligatorio de cinco y roles de clase.
- Se añaden dos jefes de mundo jugables para el contenido actual: nivel 30 y nivel 40. Los jefes de nivel 50 y 60 permanecen ocultos.
- No se cambia el esquema SQLite ni se rebajan personajes existentes por encima del límite. Los personajes legados superiores a 40 conservan su nivel, pero usan la región y el contenido de nivel 40 y no progresan más.

---

# ARREGLOS — GAME ANK


## Actualización: referido durante el registro web (2026-12-18)

- El código de referido se solicita una sola vez en el formulario de creación de cuenta y es opcional.
- La API valida el código y asocia al nuevo usuario dentro de la misma transacción que crea la cuenta. Un código incorrecto no crea una cuenta ni deja relaciones parciales.
- Se eliminó el campo para introducir códigos de la pantalla interna de Amigos y se retiró el endpoint web de registro posterior. El código propio para compartir permanece visible.
- Se conserva la recompensa económica vigente: 100 monedas para quien invita y 100 para el nuevo jugador cuando el referido alcanza el nivel 5. La recompensa se acredita una sola vez; no se paga por el simple registro.
- Se añadieron pruebas del servicio y del endpoint HTTP, incluyendo código inválido y pago único.
- Pendiente de CI y despliegue/validación en Render. Sin migraciones destructivas ni alteración de relaciones existentes.

**Repositorio:** `Alejandrokiriatos/MINECRAFT-RUSTANK`  
**Rama de trabajo:** `main`  
**Objetivo de este documento:** servir como registro permanente de correcciones, validación y estado real del juego.
**Regla principal:** proteger personajes y progreso; validar datos, despliegue y Telegram real antes de añadir grandes sistemas nuevos.
**Estado reconciliado al 2026-12-16:** `main` en `2204de6` tras fusionar las PR #39, #40 y #41, con 354 pruebas automáticas superadas y ensayo local de staging sintético en verde. Faltan staging privado real, confirmación de versión/esquema en Render y pruebas completas con cuentas reales en Telegram.

---

## 1. Cómo se actualizará este documento

Cada vez que se continúe el trabajo, se debe:

1. Leer este documento completo antes de tocar el código.
2. Revisar el estado real de la rama `main`; no asumir que el repositorio sigue igual que en la última sesión.
3. Trabajar sobre los elementos pendientes, respetando el orden de prioridad y sin borrar personajes, progreso ni datos.
4. Añadir pruebas para cada corrección importante.
5. Después de cada implementación, actualizar aquí el estado, anotar qué cambió, el commit y el resultado de las pruebas.
6. Marcar algo como **COMPLETADO** solo cuando esté implementado y las pruebas correspondientes pasen. Para el comportamiento de Telegram, separar la prueba automatizada de la prueba real dentro del bot.
7. No marcar un despliegue como completado sin comprobar que Render está ejecutando esa versión.

**Protección de datos:** no reiniciar, vaciar, reemplazar con una copia antigua ni borrar la base de datos de `GAME-ANK-DATA`. Las migraciones deben conservar todos los personajes, inventarios, misiones, oro, experiencia y demás progreso.

### Estados

- **COMPLETADO:** implementado y comprobado mediante las pruebas indicadas.
- **COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL:** el cambio está en el repositorio, pero falta comprobarlo dentro de Telegram o en el servicio desplegado.
- **PENDIENTE:** todavía necesita implementación o revisión.
- **PARA DESPUÉS:** mejora o sistema nuevo que no forma parte de la fase de arreglos actual.
- **INTEGRADO EN `main` / DESPLIEGUE NO CONFIRMADO:** el código ya entró en la rama principal, pero no hay evidencia suficiente de que Render ejecute esa versión.
- **VALIDADO EN TELEGRAM:** comprobado con cuentas reales en el bot, no solo con pruebas automáticas.

## Estado reconciliado — 2026-12-16

Esta sección es la foto vigente. Las secciones históricas se conservan para no perder el registro de decisiones, pruebas y correcciones, pero cualquier texto antiguo que diga “en rama”, “pendiente de implementación”, “sin simulador” o “sin tienda/mercado” queda reemplazado por este resumen cuando contradiga el estado actual de `main`.

- **Referencia revisada:** `main` en el commit `2204de6`.
- **Pruebas:** 354 pruebas automáticas superadas localmente (340 hasta la PR #41; CI verde en #39–#41).
- **Integrado en `main`:** estabilización del núcleo 1–40, curva XP centralizada, Cámara Cartográfica con simulador, mercado por lotes, amigos, referidos, grupos, gremios, chats privados y agenda de eventos. El código actual usa SQLite v5.
- **No confirmado:** despliegue exacto en Render, esquema actual de la base de producción, configuración real de `ADMIN_TELEGRAM_IDS` y validación completa con cuentas reales en Telegram.
- **Prioridad inmediata:** 1) verificar producción sin modificar datos; 2) staging privado para sincronización, restauración y migración; 3) ronda formal de pruebas reales en Telegram; 4) medir progresión/balance antes de cambiar valores; 5) resolver las PR antiguas #17 y #22 comparándolas con lo ya integrado.
- **PR #39, #40 y #41 fusionadas** el 2026-12-16 con CI verde (354 pruebas locales tras el ensayo). Las antiguas #17 y #22 quedaron cerradas como sustituidas.
- **Mejoras de cara al jugador** integradas en código y probadas automáticamente (ayuda, botones visibles, confirmaciones de mercado/mazmorra, grupo correcto, navegación); falta validación Telegram real.
- **Resumen del trabajo del 2026-12-16:** PR #39 reconciliación documental, #40 corrección de simulación (rescate de #22), #41 crecimiento/XP (rescate de #17), #42 ensayo local de staging sintético y #43 mejoras de cara al jugador, todas fusionadas con CI verde. `main` quedó en `763b509` con 354 pruebas. Health público de Render OK, sin confirmar versión desplegada, esquema de producción ni validación Telegram real.
- **Administración de cuentas/rangos (rama, sin fusionar):** rangos moderador/admin/superadmin con permisos mínimos, consulta, recompensas/retiros de oro/objetos/XP, suspensión/reactivación que bloquea el juego y retira ofertas activas, gestión de rangos y auditoría completa con idempotencia; esquema v6 aditivo probado con bases sintéticas v1–v6 (revisión posterior: jerarquía economía/rangos/reactivación, idempotencia por payload, actor suspendido sin permisos, auditoría del ya-aplicado; rama actualizada con `main` de la PR #45). No se asignó ningún rango a cuentas reales. **No fusionar** hasta staging privado real y confirmar despliegue: fusionar a `main` podría desplegar en Render y migrar producción a v6, y una vuelta atrás a código v5 rechazaría el respaldo v6.
- **Ensayo local de staging en verde** con datos sintéticos v1–v5 (`local_staging_rehearsal.py`); runbook y matriz real en `STAGING_Y_VALIDACION.md`. Staging privado real sigue pendiente de credencial separada del propietario.
- **Render:** health público OK el 2026-12-16 en formato antiguo, sin identificar commit; el código pasa a exponer `commit`/`schema_version` en `/health` y `Procfile` queda solo `web` (sin doble polling).
- **Administración actualizada (2026-12-16):** la PR #44 quedó cerrada como sustituida por la **PR #46** (`feat/admin-accounts-ranks-v2`, sobre `main` de la #45, CI verde, 369 pruebas locales). No fusionar #46 hasta staging privado real con credencial separada, confirmar despliegue Render y validación Telegram; sin rangos asignados a cuentas reales.
- **Orden del propietario (2026-12-16):** implementar ya los rangos en producción; su cuenta **Nando** debe quedar superadmin/propietario. La PR #46 se fusiona y despliega por orden expresa sin esperar al staging privado real (sigue pendiente como validación, igual que la matriz Telegram). Superadmin de arranque por `ADMIN_TELEGRAM_IDS`; rango persistido con `/rango <su ID> superadmin | propietario`. Sin rangos para otras cuentas. Confirmación de despliegue: `/health` con commit nuevo y `schema_version: 6`.
- **Menú siempre como mensaje más actual (orden del propietario, 2026-12-16):** en el chat privado, tras procesar cada mensaje de texto del jugador (comando o respuesta a una entrada pedida: nombre, precio, mensaje social), el bot repone el menú justo debajo como mensaje más reciente enviando un menú nuevo con botones y borrando el anterior (la primera versión copiaba la pantalla con `copy_message`, que no copia el teclado inline y dejaba el menú sin botones; corregido el 2026-12-16 tras detectarlo el propietario con `/start`). No actúa en grupos, sin personaje ni durante la creación; una entrada pendiente no se cancela y su pantalla padre sigue al menú nuevo. Implementado con `MenuRefreshMiddleware` y probado automáticamente (379 pruebas); el despliegue se confirma en `/health` tras fusionar y falta validación con cuentas reales en Telegram.
- **Rango owner, palabra ANK reservada y botón Administración (orden del propietario, 2026-12-16):** nuevo rango máximo `owner` por encima de superadmin, solo para la cuenta del propietario (Nando) por ahora; los IDs de `ADMIN_TELEGRAM_IDS` actúan como owner de arranque y el rango se persiste con `/rango <su ID> owner | propietario`. Solo un owner concede `owner` y nadie por debajo puede tocar a un owner (rango, suspensión ni economía). La palabra **ANK** queda reservada: ningún otro jugador puede usarla en nombres de personaje ni de gremio (detección insensible a mayúsculas/acentos, como palabra o token con separadores/números y variantes A.N.K; nombres inocentes como Frank, Tank o Ankara no se bloquean; la excepción se ata al rango owner por ID numérico, nunca al nombre «Nando»; no se renombra nada ya existente). Los personajes de la cuenta owner muestran la etiqueta «👑 Owner» en la selección y en la ficha, y el menú principal/selección muestra el botón «🛡️ Administración» solo a cuentas con rango, abriendo el mismo panel que `/admin` con revalidación de rango y chat privado. Esquema v7 aditivo: solo se amplía el CHECK de rangos reconstruyendo `account_admin_state` conservando sus filas; respaldos v6 se aceptan y migran. **Arreglo del menú sin botones:** el propietario detectó en Telegram real que tras `/start` el menú repuesto quedaba sin botones, porque `copy_message` copia el texto sin el teclado inline; ahora la reposición envía siempre un menú nuevo con botones y borra el anterior por su ID capturado antes de registrar el nuevo. Implementado y probado automáticamente (414 pruebas, con regresión específica de `/start`); despliegue a confirmar en `/health` (commit nuevo, `schema_version: 7`) y falta validación con cuentas reales en Telegram.
- **Aplicación web externa (orden del propietario, 2026-12-16):** para tener más usuarios probando sin depender de Telegram (problemas de conexión en Cuba), GAME ANK se juega también en una app web instalable (PWA) servida por el mismo proceso y la misma base en Render, en `/app`: HTML/CSS/JS propios y ligeros, páginas propias por pantalla pensadas para teléfono (inicio/personaje, mochila con fichas desplegables, equipo, banco, explorar/combate por turnos, misiones y contrato diario, mercado, mazmorra con informe y recompensas, grupo, gremio, amigos/referidos, eventos y panel de administración solo para rangos), navegación inferior y caché de la cáscara. Entrada enlazando la cuenta existente: comando `/app` en el bot (solo chat privado) genera un código de un solo uso de 10 minutos; la sesión web caduca a los 30 días, se guarda hasheada y las cuentas suspendidas no entran. La lógica vive en `game_service.py` (sin Telegram ni HTTP) sobre las mismas funciones de base/comunidad/administración; el bot sigue funcionando igual. Esquema v8 aditivo: tablas `web_link_codes` y `web_sessions`. Arte: registro por ID en `art_data.py` y archivos ligeros en `assets/`; primera imagen, el Centinela de la Cámara comprimida (~65 KB), visible en su combate. Probado automáticamente (431 pruebas); primera entrega desplegada en Render (`/health` esquema 8) y falta validación con usuarios reales en el teléfono y prueba de carga.
- **Registro abierto beta (decisión del propietario, 2026-12-16):** «ponle para que cualquier gente se pueda crear con un correo aleatorio sin la verificación de Google, como es versión beta tampoco importa mucho». Cualquiera se crea cuenta con cualquier correo y contraseña y entra a jugar sin código ni Google; fuera el botón «Entrar con Google» y el paso de verificar de la pantalla de acceso, con aviso «versión beta». Protecciones que quedan: una cuenta por correo canónico (Gmail/Googlemail sin puntos ni `+algo`; resto sin `+algo`), re-registrar un correo existente se rechaza 409 sin tocar contraseña/personajes/sesiones, scrypt, bloqueo por intentos y límites por IP generosos (IPs compartidas en Cuba). Cuentas pendientes del sistema anterior se activan al entrar con su contraseña. Configuración sin códigos: enlazar/cambiar correo con la contraseña actual; recuperación por correo marcada no disponible en beta sin SMTP. Owner sin Google: reclamación con código privado `OWNER_CLAIM_CODE` en Configuración (persistido y auditado; si está `OWNER_EMAIL`, solo esa cuenta puede reclamarlo). No se ejecutó el reinicio ni se borró nada.
- **PR #45 fusionada** el 2026-12-16 (`46b7d98`, CI verde, 361 pruebas): `/health` con commit/esquema, `Procfile` solo `web`, enemigo normal en nivel 10, nombre de creación prioritario, `/evento` agenda para jugadores y handler global de errores. Tras la fusión, el `/health` público siguió en formato antiguo: Render no despliega `main` automáticamente o aún no desplegó; versión en producción sin confirmar.
- **Arreglos de fiabilidad (2026-12-16):** el nombre de un personaje en creación ya no lo captura una entrada social pendiente; `/evento` sin argumentos muestra la agenda a cualquier jugador (crear/cerrar sigue siendo de administración); handler global de errores que registra el fallo y responde al jugador en vez de dejar silencio. 361 pruebas locales superadas.
- **Staging privado real:** crear `GAME-ANK-STAGING-DATA` con el conector fue rechazado por GitHub con 403 (la App no puede crear repositorios); sigue pendiente del propietario por flujo seguro, con `GH_STAGING_TOKEN` separado. `GAME-ANK-DATA` intacto.
- **Balance medido (sin cambiar valores):** 28.800 combates; sin equipo 43,46%, kit inicial 48,90%, recompensas de misión 100%, 3 mejores piezas 92,25%; XP nivel 40 = 202.919, misiones = 60.455 XP (29,79%); nivel 10 sin enemigos normales.
- **No activar todavía** contenido 41–60, profesiones avanzadas, PvP/arena ni subasta avanzada hasta nueva autorización del propietario y validación de balance.

---

## 2. Completado hasta ahora

### 2.1 Lectura de la historia sin reiniciar los personajes
**Estado: COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL**

- El callback de lectura de historia comprueba el personaje solicitado y que pertenezca al usuario.
- La consulta narrativa muestra la historia y no inicia, cancela ni modifica la sesión de creación.
- La pantalla se actualiza editando el mensaje actual.
- En el código actual, esta ruta no borra personajes ni cambia sus datos.

**Prueba pendiente:** entrar con un personaje ya creado, abrir «volver a leer la historia», regresar y confirmar que siguen apareciendo todos los personajes con el mismo nivel, inventario y progreso.

### 2.2 Menú de creación persistente
**Estado: COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL**

- Se implementó la edición del mensaje de creación que ya existe, en lugar de enviar uno nuevo en cada paso.
- Si Telegram ya no permite editar el mensaje anterior, el código puede crear uno de reemplazo.
- Se guarda la referencia del mensaje de reemplazo en el caso de nombre duplicado.

**Prueba pendiente:** recorrer toda la creación de un personaje y comprobar que el menú se mantiene en un solo mensaje, salvo cuando Telegram obligue a sustituirlo.

### 2.3 Eliminar el texto enviado al escribir el nombre
**Estado: COMPLETADO EN CÓDIGO / PRUEBA AUTOMATIZADA AÑADIDA**

- Se añadió una función para intentar borrar el mensaje de texto enviado por el usuario.
- Esto evita que el chat salte al último mensaje cada vez que se escribe el nombre.
- Se añadió una prueba unitaria que comprueba que se intenta eliminar ese mensaje.

**Prueba pendiente:** comprobar el comportamiento real en Telegram, incluidos los casos en que el bot no tenga permiso para borrar el mensaje.

### 2.4 Pruebas automáticas
**Estado: COMPLETADO PARA EL COMMIT REGISTRADO**

- La ejecución de GitHub Actions asociada al commit `62b28ea19833e260738f6442bf4e4b15244ebb2e` terminó correctamente.
- Ejecución: https://github.com/Alejandrokiriatos/MINECRAFT-RUSTANK/actions/runs/48888404955

**Nota:** que GitHub Actions pase no demuestra por sí solo que Render esté desplegado ni que todas las funciones se comporten correctamente en Telegram.

### 2.9 Reutilizar el mismo menú al ejecutar /start y /personajes
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA PRUEBA REAL EN TELEGRAM**

- La referencia del menú se conserva en `creation_sessions` como un estado `idle` después de cancelar o terminar la creación. Los campos de facción, raza y clase se limpian, pero no se pierde el chat ni el mensaje que contiene el menú.
- `set_session_menu_message()` puede crear la referencia inicial incluso cuando el jugador todavía no tiene una sesión de creación.
- Los comandos `/start` y `/personajes` comprueban si existe una pantalla guardada en el mismo chat y la editan mediante el bot. Si la pantalla ya no existe o corresponde a otro chat, envían una nueva y guardan esa referencia.
- La respuesta “message is not modified” no genera un mensaje duplicado.
- Si el menú guardado está en otro chat, se envía uno para el chat actual y se guarda su nueva referencia. Si Telegram indica que el mensaje ya no existe o no se puede editar, se crea un reemplazo y se actualiza el identificador. Si Telegram indica que el contenido no cambió, no se envía otro mensaje.
- `/personajes` registra también a un usuario nuevo antes de crear la referencia del menú, para que no falle la clave foránea de `creation_sessions` en el primer uso.
- Se añadieron pruebas para guardar la primera referencia, conservarla al cancelar, reutilizarla desde ambos comandos y editar en lugar de enviar otra pantalla.
- GitHub Actions pasó compilación y **190 pruebas** en el commit `4bed5208278b59354362f535ae120a27074995e2` (run `48908225838`). La prueba adicional simula el error de Telegram «message can't be edited» y confirma que el bot crea un reemplazo y guarda la nueva referencia.

**Prueba pendiente:** ejecutar varias veces `/start` y `/personajes` en el mismo chat de Telegram y comprobar que la pantalla conserva el mismo identificador de mensaje.

---

### 2.8 Cerrar una creación incompleta al abrir un héroe existente
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA PRUEBA REAL EN TELEGRAM**

- Al abrir un personaje propio desde una lista antigua o un menú existente, se cancela cualquier asistente de creación que hubiera quedado a medio completar. Así, un mensaje posterior no se captura accidentalmente como nombre de un personaje nuevo.
- Si el callback apunta a un personaje que no pertenece al usuario, se rechaza antes de cancelar su sesión; tampoco se modifica el menú ni se expone información del otro personaje.
- Se añadieron pruebas para ambos casos, usando una base SQLite temporal persistente.
- GitHub Actions pasó compilación y **181 pruebas** en el commit `5dadfbc3ce8e713810a56e7f43b42604bee68cb1` (run `48906974676`).

---

### 2.7 Vincular cada paso de creación al mensaje actual del menú
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA PRUEBA REAL EN TELEGRAM**

- Al iniciar la creación desde el prólogo o desde «Crear otro personaje», se guarda el chat y el identificador del mensaje que contiene el menú de facción.
- Al elegir facción o raza, se actualiza esa misma referencia para que el siguiente paso quede vinculado al mismo mensaje.
- Los callbacks de facción, raza y clase ahora deben proceder del chat y mensaje guardados para la sesión actual. Un botón antiguo en otro mensaje, aunque pertenezca al mismo chat y siga teniendo un dato válido, no puede modificar la selección.
- Las sesiones antiguas sin referencia de mensaje conservan compatibilidad; si la referencia está parcialmente guardada o no coincide, el callback se rechaza.
- Se añadieron pruebas para rechazar botones antiguos de las tres etapas, incluso cuando el chat coincide, y para comprobar que el comienzo del asistente guarda la referencia del menú.
- Se añadieron pruebas positivas para las tres transiciones válidas: facción → raza → clase → nombre. Comprueban que el asistente avanza y conserva el mismo chat y mensaje del menú.
- GitHub Actions pasó compilación y **179 pruebas** en el commit `7a8c223f42a7087f5f044fb77981c007ead4210b` (run `48906774119`).
- GitHub Actions pasó compilación y **179 pruebas** en el commit `7a8c223f42a7087f5f044fb77981c007ead4210b` (run `48906774119`).

**Prueba pendiente:** abrir una creación en Telegram, iniciar otra en el mismo chat y pulsar botones del mensaje anterior para comprobar visualmente que se rechazan.

---

### 2.6 Reiniciar correctamente una creación y rechazar botones de facción caducados
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA PRUEBA REAL EN TELEGRAM**

- Se añadió `begin_character_creation()`, que inicia una sesión en el paso de facción y limpia las selecciones anteriores de facción/raza/clase y la referencia del menú.
- Tanto `/start` (al continuar desde el prólogo) como «Crear otro personaje» usan ese inicio limpio, evitando que una sesión incompleta anterior contamine la nueva.
- `choose_faction` ahora exige que exista una sesión en el paso `faction`; un botón de facción que quedó en el chat después de cancelar o abandonar la creación no puede volver a crear una sesión por sí solo.
- Se añadieron pruebas para el reinicio de los campos, el inicio desde prólogo, el botón de nuevo personaje y el rechazo de un callback de facción sin sesión activa.
- GitHub Actions pasó compilación y **173 pruebas** en el commit `da7a90d0a8ab2c294513886ea4ecb8e867b062bc` (run `48906336314`).

**Prueba pendiente:** repetir el flujo en Telegram: empezar una creación, retroceder/cancelarla, comenzar otra y pulsar un botón antiguo de la creación anterior.

---

### 2.5 Evitar personajes duplicados por mensajes repetidos
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA PRUEBA REAL EN TELEGRAM**

- La creación desde el asistente ahora requiere que la sesión siga activa en el paso de nombre y que facción, raza y clase coincidan con la selección guardada.
- La comprobación, inserción del personaje, entrega del equipo inicial y eliminación de la sesión ocurren dentro de una sola transacción SQLite con bloqueo de escritura.
- Si llegan dos o más mensajes de nombre a la vez, solo la primera petición puede consumir la sesión. Las demás no crean personajes ni sobrescriben la pantalla final.
- Los nombres enviados desde otro chat se ignoran; la sesión queda vinculada al chat que contiene el menú de creación.
- Los comandos `/start` y `/personajes` cierran una creación incompleta para que los mensajes posteriores no se interpreten accidentalmente como un nombre.
- Se añadieron pruebas para ocho peticiones concurrentes, sesión ausente o con selección diferente, salida del asistente y entrada desde un chat ajeno.
- GitHub Actions pasó compilación y **152 pruebas** en el commit `52538b9e18be429d4fe6f03348328affcf4c3977` (run `48904344048`).

**Prueba pendiente:** iniciar una creación real en Telegram, enviar dos mensajes de nombre rápidamente, probar `/start` antes de terminar y comprobar que ningún personaje previo se modifica.

---

## 3. Arreglos de prioridad alta — registro histórico y validación pendiente

### 3.1 Reparar los botones de habilidades en combate
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA PRUEBA REAL EN TELEGRAM**

**Corrección realizada:**
- El manejador común de combate ya no intenta extraer el ID del personaje del último segmento del callback.
- Ahora cada ruta separa explícitamente el ID del personaje de la acción solicitada.
- El callback de habilidad entrega el ID del personaje y el ID de la habilidad como valores separados.
- Los callbacks de ataque básico y técnica básica también validan su formato y pasan el ID del personaje por separado.
- Se mantiene la validación de propiedad del personaje, combate activo, habilidad desbloqueada y recarga.
- No se modificó el cálculo de daño, las recompensas ni la base de datos.

**Pruebas añadidas:**
- Se comprueba que una habilidad como `bastion_wallbreak` llega al motor con el ID de personaje correcto.
- Se comprueba que ataque básico y técnica básica conservan el ID de personaje.
- Se comprueba que un callback de habilidad mal formado se rechaza.
- El motor ya tenía una prueba de ejecución por ID de habilidad, incluyendo daño, escudo y recarga.

**Resultado:** GitHub Actions pasó compilación y toda la suite de pruebas en el commit `c7a6ff9f7d677790a23a513a7a756310050ca694`.
Ejecución: https://github.com/Alejandrokiriatos/MINECRAFT-RUSTANK/actions/runs/48890151737

**Prueba todavía pendiente:** entrar en un combate real desde Telegram y pulsar una habilidad desbloqueada. También debe comprobarse que una habilidad bloqueada o en recarga muestra el aviso correcto y no consume el turno.
 
### 3.2 Verificar y aplicar las ventajas raciales
**Estado: PARCIALMENTE COMPLETADO — 6 DE 14 PASIVAS APLICADAS**

Se han conectado seis pasivas que el motor de combate actual ya puede representar sin inventar sistemas nuevos:

- **Auralis:** 1% más de sanación, con redondeo probabilístico para que el porcentaje se conserve a largo plazo.
- **Brumarios:** 1% de posibilidad de esquivar el contraataque.
- **Keldran:** 1% de reducción del daño físico recibido.
- **Varkh:** 1% más de daño cuando la salud está al 30% o menos.
- **Umbríos de Khar:** 1% de probabilidad de golpe crítico; el crítico causa 50% más de daño.
- **Kharvek:** roba 0,5% del daño infligido como salud, con redondeo probabilístico.

Las pasivas están conectadas al perfil del personaje y se aplican en el motor de combate. Se añadieron pruebas para comprobar que cada perfil recibe su efecto y que los seis efectos funcionan.

**Pendientes para las otras ocho razas:** Nymari (recurso de clase), Odrakai (precisión a distancia), Silvar (resistencia natural), Thaleri (resistencia mágica), Dravari (resistencia al fuego), Xelkar (duración de controles), Morvani (sangrado) y Zhurai (velocidad de acción). El combate todavía no tiene esos recursos, tipos de daño, estados o iniciativa; no se les asignará un efecto ficticio. Se implementarán cuando exista la mecánica que deben modificar.

**Pruebas:** GitHub Actions pasó en el commit `df987855c7c86ddd259c714696d0037eae2ca306`, con compilación y suite completa.
### 3.3 Entregar el equipo inicial al crear personajes
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA PRUEBA REAL**

- Se definió un arma inicial según la clase: espada, arco o bastón.
- Cada personaje nuevo recibe esa arma y las ocho piezas básicas de viaje (cabeza, pecho, manos, piernas, pies, mano secundaria, anillo y amuleto).
- El kit se agrega al inventario dentro de la misma transacción que crea al personaje; si algo falla, no queda un personaje creado a medias.
- No se entregan las tres armas a la vez ni se duplican los objetos del kit.
- No se han modificado ni regalado objetos a personajes antiguos; no se tocó la base de datos real.

**Pruebas:** se comprueba el kit, sus nueve objetos únicos y las asignaciones para las diez clases. Los tests de botín se ajustaron para convivir con el equipo inicial. GitHub Actions pasó compilación y suite completa en el commit `6fcfbd6baede3823b011c352fd20291af3ab4485`.

**Prueba pendiente:** crear un personaje nuevo en Telegram, abrir su mochila, comprobar que aparecen los nueve objetos y equipar varias piezas. Los personajes existentes mantienen su inventario.
### 3.4 Implementar la segunda rama de talentos: expediciones
**Estado: COMPLETADO PARA LA ESTABILIZACIÓN ACTUAL / SIMULADOR DIFERIDO A LA SIGUIENTE FASE**

**Implementado:**
- Se crearon árboles de expedición independientes para las diez clases.
- Cada clase tiene seis talentos: dos en cada uno de los tres niveles de desbloqueo (10, 20 y 30), con cinco rangos por talento.
- Los talentos están enfocados al rol de cada clase: supervivencia, apoyo, sanación, exploración, botín, daño, jefes, velocidad, control y eficiencia de recursos.
- Se habilitó la inversión de puntos en `combat` y `expedition`.
- Cada rama tiene su propio reparto de puntos; invertir en una no consume los puntos disponibles de la otra.
- Los puntos y rangos se guardan en la tabla existente `character_talents`, separados por rama, sin borrar datos previos.
- El menú de talentos tiene botones para alternar entre Combate y Expedición y muestra los puntos, rangos y efectos de la rama seleccionada.
- Se conserva el callback anterior de talentos de combate para que los botones antiguos sigan funcionando.
- Se añadieron pruebas para los diez árboles, niveles, rangos, inversión, persistencia, independencia de puntos y navegación de Telegram.

**Límite actual importante:** los efectos de expedición se pueden calcular y se guardan correctamente, pero todavía no cambian el resultado de ninguna mazmorra. No existe aún el simulador automático que consuma esas estadísticas. El menú lo indica expresamente para no presentar una bonificación como funcional antes de tiempo.

**Pruebas:** GitHub Actions pasó compilación y toda la suite en el commit `c8bf1d7d2e99c6045290273230a76c15e9644913`.
Ejecución: https://github.com/Alejandrokiriatos/MINECRAFT-RUSTANK/actions/runs/48891803803

**Alcance de esta fase:** los árboles, puntos, persistencia y menús están implementados y probados. No se presenta el efecto de expedición como funcional dentro de una mazmorra porque ese simulador aún no existe. El simulador, sus informes, pruebas de grupo y recompensas se conservan como trabajo de la siguiente fase (sección 5), tal como establece el orden de trabajo; no bloquean la estabilización del juego actual.
 
### 3.5 Revisar la progresión de niveles y el contenido disponible
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA REVISIÓN EN JUEGO**

- Se fijó el límite jugable actual en nivel 40, que coincide con el último nivel de enemigos disponible.
- La obtención de experiencia en combate, misiones principales y encargos diarios ya no sube personajes por encima de nivel 40.
- Los puntos de talento también se calculan con ese límite: 16 puntos máximos por rama.
- El menú del personaje ahora indica expresamente cuando se alcanzó el límite actual y explica que la XP que siga acumulándose se reserva para futuras expansiones.
- Los personajes que ya estuvieran por encima de nivel 40 no se rebajaron ni se modificaron.
- Se conservó la restricción antigua de la tabla SQLite hasta nivel 60 para evitar una migración destructiva; las rutas de progresión del código aplican el límite 40.

**Pruebas:** se añadieron pruebas de progresión de XP y presentación del límite en el menú. GitHub Actions pasó compilación y suite completa en el commit `c93135b99a8b6ed750786af538647461fd29f55e`.

**Pendiente:** confirmar en Telegram que la curva y el límite se muestran de forma clara. El contenido 41–60 ya está almacenado como expansión futura; no debe mostrarse ni activarse mientras el límite solicitado siga en 40.
---

### 3.6 Regeneración periódica de salud
**Estado: CORREGIDA EN CÓDIGO Y PRUEBAS; VALIDACIÓN REAL EN TELEGRAM/RENDER PENDIENTE**

- Se corrigió el problema reportado por el tester: ahora el personaje recupera automáticamente **el 5% de su salud máxima por cada minuto completo** fuera de combate (se redondea hacia arriba, con un mínimo de 1 punto).
- El tiempo desconectado también cuenta. La recuperación se liquida al consultar las estadísticas/ficha o al iniciar un nuevo combate, por lo que no depende de que el jugador permanezca conectado ni de mantener un temporizador individual activo.
- La recuperación no supera `max_hp`, puede levantar la salud desde 0 y conserva los segundos sobrantes entre intervalos.
- **Corrección del caso de 0 salud (2026-12-12):** si termina un combate con 0 HP, no puede comenzar otro ni recibe una restauración gratuita a toda la salud. Debe esperar los intervalos de regeneración hasta recuperar al menos 1 punto. Se añadió una prueba que verifica el bloqueo antes del minuto completo y el inicio permitido después de recuperar 5/100 HP.
- La pantalla Explorar muestra la salud actual, cuánto recupera por minuto, que el tiempo desconectado cuenta y que la regeneración se pausa mientras el combate está activo. La pantalla de combate también recuerda esa pausa.
- Mientras hay un combate activo, la regeneración se pausa. Al huir, vencer o ser derrotado se reinicia el reloj de descanso; el tiempo pasado dentro del encuentro no se acumula como regeneración.
- Las consultas y actualizaciones usan una transacción SQLite con bloqueo, para que dos peticiones simultáneas no cobren dos veces el mismo intervalo.
- La ficha del personaje muestra la salud actual/máxima y el ritmo de recuperación: por ejemplo, `+5 salud/minuto` para un personaje con 100 de salud máxima.
- Se añadió `health_regen_at` a `character_stats`. El esquema sube a versión 2; una base versión 1 sigue siendo aceptada, recibe la migración de forma segura y conserva salud, inventario y demás progreso. A los personajes existentes se les empieza a contar el tiempo desde la migración, sin regalar salud retroactiva.
- Se añadieron pruebas para intervalos completos y sobrantes, límite máximo, salud cero, pausa durante combate, reanudación tras huida, concurrencia, migración desde esquema v1 y presentación de la recuperación en la ficha.
- La prueba de integración abre la ficha del personaje, deja que la base liquide el tiempo acumulado y comprueba que se muestra la salud actualizada; también se indica al jugador que vuelva a abrir la ficha para refrescar el valor.
- **Validación automática más reciente:** GitHub Actions pasó compilación y **222 pruebas** en el commit `3f1df6adb08375f93761113078d8debd4c25bd02` (run `48969787342`).
- **Pendiente:** comprobar en Telegram con el tester que el indicador se entiende y que la salud se recupera como se espera tras esperar/desconectarse; confirmar el despliegue de Render. Hasta esa prueba no se declara verificado en producción.

### 3.7 Acceso administrativo y consulta protegida de cuentas
**Estado: IMPLEMENTADO EN `main` / 273 PRUEBAS EN CI / CONFIGURACIÓN EN RENDER Y PRUEBA REAL PENDIENTES**

- Se añadió una comprobación central de permisos basada únicamente en IDs numéricos de Telegram leídos desde la variable de entorno `ADMIN_TELEGRAM_IDS`. No se confía en usernames y no se guarda el ID del propietario en el repositorio público.
- `/admin` muestra el panel administrativo; `/cuentas` lista las cuentas registradas y sus personajes; `/cuenta ID_TELEGRAM` muestra el resumen de una cuenta y hasta 20 eventos recientes.
- Las consultas están protegidas individualmente. Un usuario sin permiso no recibe datos de cuentas ni historial. Los informes se dividen en mensajes para respetar el límite de Telegram.
- Desde PR #28, `/admin`, `/cuentas` y `/cuenta` solo se aceptan en el chat privado con el bot. En grupos y supergrupos se rechazan incluso cuando el remitente figura como administrador; las pruebas comprueban que no se filtran IDs ni nombres de personajes.
- Para habilitar al propietario en producción, el entorno privado de Render debe tener `ADMIN_TELEGRAM_IDS=ID_NUMERICO_DEL_PROPIETARIO`. No se ha podido cambiar ni verificar esa variable desde GitHub; hasta que Render la tenga configurada, el ID no obtiene acceso administrativo real.
- La función no permite que un administrador se otorgue permisos desde Telegram ni añade usuarios por username. La lista se cambia solo desde el entorno privado del hosting.
- **Validación automática inicial:** GitHub Actions ejecutó `compileall`, **265 pruebas** y la simulación de combate (run `48995120763`). **Validación combinada más reciente:** main commit `3704a493d4ec1e07447ff337c6d946b2c80cf162`, run `49010532171`, terminó correctamente con `compileall`, **273 pruebas** y simulación de **76.800 combates**. **Pendiente:** configurar `ADMIN_TELEGRAM_IDS` en el servicio privado de Render y verificar en Telegram que la cuenta propietaria accede desde un chat privado a `/admin`, `/cuentas` y `/cuenta ID_PROPIETARIO_CONFIGURADO`, mientras una cuenta normal y un administrador en un grupo reciben acceso denegado.

## 4. Sistemas existentes — auditorías, correcciones y validación pendiente

### 4.1 Misiones y encargos
**Estado: AUDITORÍA Y PRUEBAS DE CONTENIDO COMPLETADAS; BALANCE Y PRUEBA REAL PENDIENTES**

- Se verificó el tablón actual: 46 misiones, cinco investigaciones narrativas y 41 objetivos de caza.
- Hay al menos una misión asignada a cada nivel jugable del 1 al 40.
- Se comprobó que todos los prerrequisitos apuntan a misiones existentes y que no hay ciclos en la cadena que bloqueen la progresión.
- Cada misión de caza apunta a un enemigo existente de su región y tiene cantidad positiva; todas las recompensas de objetos están en el catálogo.
- La base de datos paga las recompensas de misión dentro de una transacción e impide cobrar dos veces una misma misión.
- Se añadieron pruebas para verificar cantidad de misiones, cobertura de niveles, prerrequisitos, ausencia de ciclos, enemigos y objetos.
- Los contratos diarios tienen candidatos para todos los niveles 1–40 y seleccionan enemigos de la región adecuada.

**Hallazgo de balance (estimación con las recompensas actuales):** las 46 misiones aportan 60.455 XP; las 63 derrotas exigidas por sus objetivos aportan aproximadamente 69.645 XP adicionales. En total son unos 130.100 XP de los 202.919 necesarios para alcanzar el nivel 40 con la curva vigente (64,1%), antes de contratos diarios y combates opcionales.

**Revisión de contratos diarios:**
- El contrato normal pide 2 bajas y paga una recompensa XP equivalente aproximadamente a una de esas bajas (50% de la XP de sus objetivos); en oro, paga una cantidad equivalente al oro de las dos bajas (100% adicional respecto a esas bajas).
- En un escenario ilustrativo de un contrato completado en cada uno de los 40 niveles, el promedio de los enemigos disponibles daría unos 34.536 XP y 17.701 de oro adicionales por reclamar contratos. No es un resultado garantizado: el contrato es determinista por personaje/fecha y el jugador puede pasar varios niveles en un mismo día o quedarse en uno durante varios días.
- Las bajas del contrato también pagan XP y oro de combate. Algunas pueden coincidir con enemigos que pide la campaña, por lo que no se deben sumar todas como si fueran combates independientes.
- **Auditoría adicional de las bajas diarias:** promediando los enemigos no-jefe disponibles para cada nivel 1–40 y aplicando la reducción de recompensas cuando el personaje supera al enemigo por 3 niveles o más, un contrato por nivel produciría aproximadamente **63.341 XP y 16.230 de oro** en recompensas de combate por sus bajas. Es una estimación media de candidatos, no una promesa para cada personaje.
- En el escenario hipotético de un contrato terminado en cada nivel y sin que ninguna de sus bajas coincida con las 63 bajas de campaña, el total teórico sería aproximadamente **227.977 XP** (112,3% de los 202.919 necesarios para el nivel 40 con la curva vigente) y **67.299 de oro**. Si algunas bajas coinciden con objetivos de campaña, el extra real baja; si el personaje permanece varios días en un mismo nivel y completa más contratos, puede subir.
- Sumando solo la recompensa de campaña y la reclamación diaria hipotética, el total sería aproximadamente 164.636 XP (81,1% del objetivo 1–40 con la curva vigente), antes de contabilizar las bajas adicionales de los contratos. La progresión real necesita medición con jugadores.
- Las misiones y bajas obligatorias entregan unos 33.368 de oro; las reclamaciones diarias hipotéticas añaden alrededor de 17.701 y las bajas diarias modeladas, hasta unos 16.230 más si no se solapan con la campaña. Como todavía no hay un sistema que consuma oro, no se suben recompensas ni se ajusta la economía sin observar primero la acumulación real.

**Decisión de esta auditoría:** no cambiar todavía los valores de XP/oro. Primero medir el avance por día, las derrotas por nivel y el saldo acumulado con personajes reales. La tienda y los sumideros de oro siguen fuera de esta fase.

**Corrección adicional de estabilidad en investigaciones (2026-12-11):**
- El avance de una investigación ahora exige una transición exacta: etapa 0→1 al investigar y etapa 1→2 al registrar una elección.
- La actualización se realiza con una condición SQL sobre la etapa esperada. Si el jugador pulsa dos veces, reutiliza un botón antiguo o dos callbacks compiten, solo el primero puede avanzar.
- Los manejadores comprueban el resultado y avisan cuando la etapa ya cambió, en lugar de mostrar una confirmación falsa.
- Se añadieron pruebas para impedir saltos de etapa, retrocesos, etapas inválidas y repetición de botones antiguos.
- Commits: `e9d5a785b370bc870ae9039aa3f173e03b498261` (base de datos), `04b91d4a5b8a7000959802819b0c292067c06976` (manejadores), `734a956684700577173e86f55e252afb5f80dc6c` (pruebas). La ejecución de GitHub Actions quedó confirmada como exitosa (run `48897504477`, compilación y suite completa).

**Mejora de navegación del diario de misiones (2026-12-11):**
- El tablón ahora muestra 8 misiones por página, en lugar de cargar todo el diario en una sola pantalla.
- Añadida navegación anterior/siguiente y compatibilidad con los botones antiguos que abren la primera página.
- Se limita el número de botones mostrados por pantalla y se valida el número de página.
- Se añadieron pruebas para navegación entre páginas y compatibilidad del callback.
- Commits: `a8f5d1e` (handler), `ecdd501` (teclado), `affe85f` (pruebas). GitHub Actions terminó correctamente (run `48898094332`, compilación y suite completa).

**Prueba automática de balance diario:** se comprueba en los 40 niveles que el contrato seleccionado exige 2 bajas normales o 1 élite y que la recompensa adicional sigue siendo la mitad de la XP base de sus objetivos y el oro completo de esas bajas. GitHub Actions pasó compilación y suite completa con **225 pruebas** en el commit `cf0a052e7f0c295ab50bf3ff7a15c464fbfe6e4e` (run `48973692258`).

**Pendiente:** comprobar el ritmo real, revisar el balance de XP/oro y verificar manualmente la secuencia en Telegram. La variedad nueva de misiones (escolta, rescate, acertijos, etc.) queda para después.
### 4.2 Objetos, equipo y botín
**Estado: TODOS LOS OBJETOS TIENEN FUENTE; REVISIÓN DE EFECTOS Y BALANCE PENDIENTE**

- Se comprobó que el perfil de combate suma las estadísticas del equipo equipado.
- La base de datos rechaza identificadores de objetos inexistentes al añadirlos al inventario, equiparlos o procesarlos como recompensa.
- Las recompensas de misiones y contratos diarios se validan antes de marcar una tarea como completada o pagada; si contienen un objeto desconocido o cantidades negativas de XP/oro, no alteran el saldo ni el inventario.
- Las victorias de combate rechazan drops que no existan en el catálogo.
- Equipar exige que la ranura indicada coincida con la ranura real del objeto.
- El nivel requerido se lee del catálogo de objetos y no puede rebajarse manipulando el callback.
- Se añadieron pruebas para impedir equipar una espada como casco, saltarse un nivel requerido y pagar recompensas con objetos inválidos o moneda negativa.

**Auditoría de fuentes de objetos (2026-12-11):**
- El catálogo contiene 107 objetos. Se encontraron 87 IDs diferentes en las tablas de botín, 45 IDs como recompensas de misión y 11 objetos del equipo inicial. En conjunto, 95 de los 107 tienen al menos una fuente actual.
- **12 objetos no tienen fuente de obtención activa** en el juego actual: Hacha de hierro de cantera (`iron_axe`), Vara de vidrio azulado (`blue_wand`), Capucha del explorador gris (`scout_hood`), Coraza ligera reforzada (`reinforced_coat`), Grebas del guardián (`warden_leggings`), Broquel de hierro martillado (`iron_buckler`), Amuleto del heraldo (`herald_amulet`), Báculo de tormenta menor (`storm_staff`), Arco de madera profunda (`deepwood_bow`), Yelmo del centinela (`sentinel_helm`), Grebas de piedra guardiana (`stoneguard_legs`) y Broquel de runa antigua (`rune_buckler`).
- Estos objetos se concentran en niveles 4 y 8 y son de rareza poco común o rara. No se asignan a enemigos al azar: falta decidir si serán objetos de vendedor, fabricación o recompensas de encuentros concretos.
- Las 42 criaturas tienen tablas de botín válidas. La probabilidad acumulada de obtener cualquier objeto por combate se sitúa aproximadamente entre 32% y 50% para enemigos normales, 36%–47% para élites y 42%–48% para jefes. Los objetos especiales de jefe conservan probabilidades individuales bajas, aproximadamente 3,5%–6%.
- No se cambiaron probabilidades ni se añadieron fuentes durante esta auditoría porque el sistema de compra/fabricación todavía no existe y faltan datos de partida real.
- **Cobertura de equipo por región (objetos con fuente actual):** Aster 1–10: 58 objetos y los 10 espacios representados; Cuenca de Nhalor 11–20: 16 objetos, sin botas; Salinas de Orveth 21–30: 16 objetos, sin botas ni mano secundaria; Bosque de Vaelora 31–40: 17 objetos, pero solo una alternativa de botas, anillo y mano secundaria. Esto puede dejar piezas equipadas durante demasiados niveles.
- Los huecos de Nhalor y Orveth no se rellenaron: el catálogo no contiene botas entre los niveles 8 y 37 ni otro broquel entre 15 y 36. Cubrirlos obliga a crear objetos nuevos, y eso queda fuera de esta fase de reparación.

**Guardas automáticas de la auditoría (2026-12-12):**
- Se añadió `tests/test_balance_audit.py` para que la revisión no dependa solo de notas manuales: verifica que el catálogo conserva 107 objetos, los 99 IDs distintos usados en botín, 45 IDs como recompensas de misión y 11 IDs de equipo inicial; en total, los 107 objetos con al menos una fuente.
- La prueba exige que el conjunto de objetos sin fuente esté **vacío**. También falla si aparece un identificador de objeto desconocido en botín, misiones o equipo inicial.
- Las 42 tablas de botín dejan una ventana sin objeto: normales 32–50%, élites 36–47% y jefes 42,5–47,5%. Ninguna tabla supera el 100% ni tiene probabilidades individuales fuera de 0–100%.
- La prueba conserva visibles las lagunas por región: Nhalor no tiene botas; Orveth no tiene botas ni mano secundaria. Aster y Vaelora cubren los diez espacios.
- Esto completa la comprobación estática de consistencia de fuentes, no el balance final: no se cambiaron estadísticas ni precios de los objetos; las decisiones sobre cómo cubrir los huecos de ranura siguen pendientes.

**Fuentes asignadas a los doce objetos huérfanos (2026-12-13):**
- Se decidió que los doce objetos de nivel 4 y 8 se obtengan como **botín de criaturas de Aster**, la región a la que pertenece su nivel y su temática. No se añadieron vendedores, fabricación ni objetos nuevos.
- Nivel 4: `scout_hood` y `reinforced_coat` en el Sabueso de escoria; `iron_buckler` y `warden_leggings` en el Vigilante hueco; `iron_axe` en el Goblin de ceniza; `blue_wand` en el Escarabajo de las ruinas; `herald_amulet` en el Heraldo quebrado; `sentinel_helm` en el Centinela de la Cámara.
- Nivel 8: `stoneguard_legs` en el Excavador de esquirlas; `deepwood_bow` en el Guiverno de ámbar; `storm_staff` en el Aullador de tormenta; `rune_buckler` en el Cartógrafo del Primer Umbral.
- Para no subir la probabilidad total de las tablas afectadas, se repartieron las mismas ventanas ya auditadas: se ajustaron ligeramente las probabilidades individuales de esos nueve enemigos. Todas las tablas siguen dentro de los rangos por rango (normales 32–50%, élites 36–47%, jefes 42,5–47,5%) y ninguna llega al 100%.
- Las probabilidades individuales de los doce objetos nuevos en botín quedan entre 4% y 8%; no hay duplicados dentro de una misma tabla.
- No se tocaron las estadísticas, los niveles requeridos ni los precios de los objetos, ni el botín de las otras 33 criaturas.

**Inspección y comparación del equipo (2026-12-12):**
- La mochila ya no equipa una pieza al tocar directamente su nombre: abre primero una pantalla de inspección con rareza, ranura, nivel requerido, ataque y defensa. Los botones de la mochila también muestran las dos bonificaciones para reconocer rápidamente cada pieza.
- La inspección compara la pieza con la que ocupa actualmente esa ranura y calcula el cambio de ataque/defensa y los totales previstos en combate. Si no se alcanza el nivel requerido, se explica el requisito y no se muestra el botón de equipar.
- **Mejora de visibilidad para testers:** la mochila muestra la comparación antes de abrir la ficha individual. Cada objeto indica cuánto cambian el ataque y la defensa frente a la pieza equipada en esa ranura; si está vacía, indica la bonificación que se añade. Se explica también que el botón 🔎 abre la inspección completa.
- La pantalla de equipo lista nombre, ranura, rareza, nivel y bonificaciones de cada objeto, y muestra los atributos finales de combate: base + equipo + talento defensivo.
- La ficha principal del personaje ahora también enseña ataque y defensa reales, desglosados en base, equipo y talento. Esto evita que el jugador tenga que deducir los atributos revisando varias pantallas.
- Se confirmó en el motor que los objetos equipados ya aportaban ataque y defensa al perfil usado por el combate; el problema principal era que la ficha principal no mostraba esos valores y la mochila no permitía inspeccionar/comparar antes de equipar. Se añadieron pruebas para el perfil, la vista previa de sustitución, los requisitos de nivel y los totales de la pantalla de equipo.
- Archivos: `keyboards.py`, `handlers.py`, `combat_engine.py`, `tests/test_items.py`, `tests/test_combat.py`, `tests/test_navigation.py`.
- **Presentación de recompensas (2026-12-12):** al entregar una misión o recibir un drop, el mensaje enseña nombre, rareza, ranura, nivel, ataque y defensa; también indica abrir Mochila, inspeccionar la pieza y pulsar «Equipar». El texto usa la misma línea informativa que la mochila y tiene una prueba automática.
- **Validación más reciente:** GitHub Actions pasó compilación y **250 pruebas** en el commit `d915483e2b6568bb7d051027fe521e1428a3fcdf` (run `48986873153`).

**Pendiente en esta fase:**
- Revisar en Telegram que las recompensas de misiones y enemigos se entreguen y se presenten correctamente al jugador.
- Comprobar equipar/desequipar desde Telegram y que las estadísticas visibles coincidan con el perfil de combate.
- Confirmar en una partida real que los objetos obtenidos no desaparezcan y que una recompensa no se duplique; persistencia e idempotencia ya tienen pruebas automatizadas.
- Balancear estadísticas, niveles requeridos y valor de venta de los objetos.

**Mejoras posteriores:** más variedad de rarezas, objetos únicos, conjuntos con bonificaciones, equipo distintivo de jefes y consumibles útiles.

### 4.3 Inventario
**Estado: MOCHILA Y BANCO PAGINADOS; TRANSFERENCIAS ATÓMICAS PROBADAS / FALTA PRUEBA REAL EN TELEGRAM**

- La mochila muestra hasta 12 objetos distintos por página.
- El banco también permite recorrer páginas tanto para depositar como para retirar; ya no oculta los objetos posteriores al número 12.
- Al equipar desde una página, la mochila vuelve a esa página; si queda fuera de rango por haber equipado el último objeto, se ajusta a la última página disponible.
- El banco revalida la cantidad dentro de una transacción, por lo que un botón antiguo o pulsado repetidamente no duplica ni pierde objetos.
- Los botones del banco muestran el nombre legible del objeto, conservando el ID interno solo en la acción.
- Se añadió una prueba con ocho operaciones simultáneas de depósito y ocho de retiro: solo una operación válida se completa en cada dirección y la cantidad total permanece intacta.
- Los 107 objetos del catálogo pasan una prueba de integridad de ranura, nivel, estadísticas no negativas y precio de referencia; la base rechaza identificadores desconocidos, ranuras incorrectas y niveles manipulados.

**Pruebas:** GitHub Actions pasó compilación y suite completa:
- `42f77d7efea92534d0f4c15f6931ff64aeff3399` (paginación y concurrencia).
- `3d826696889da51500632e159cf015f635e31afb` (nombres legibles e integridad del catálogo).
- `771cbd2c7496a52f3e8a391636e7c5100d78d0c6` (flujo de los callbacks de depósito, retiro y rechazo de botones antiguos).
Ejecución final: https://github.com/Alejandrokiriatos/MINECRAFT-RUSTANK/actions/runs/48895416583 — 124 pruebas superadas.

**Pendiente:** probar el flujo real en Telegram. Los filtros y la comparación de objetos siguen para después.
### 4.4 Economía
**Estado: AUDITORÍA BÁSICA COMPLETADA; ORO VISIBLE; FALTA UN SISTEMA PARA GASTARLO**

- El oro se entrega por victorias, misiones y contratos diarios. La liquidación de recompensas de combate, misión y contrato diario se realiza dentro de transacciones y tiene pruebas contra cobros duplicados, incluso con ocho peticiones simultáneas.
- El saldo de oro ya aparece en la pantalla del personaje.
- Los 107 objetos del catálogo tienen un precio de referencia positivo, entre 4 y 4.900 de oro.
- Estimación de una campaña completa: las misiones entregan 15.422 de oro y las 63 derrotas requeridas por sus objetivos aportan unos 17.946 adicionales. Total estimado: 33.368 de oro, antes de contratos diarios y combates opcionales.
- **Hallazgo principal:** actualmente no hay código de compra, venta, reparación ni fabricación que consuma oro. El banco solo guarda objetos, no divisas. Por eso los precios del catálogo aún no funcionan como costes reales y el oro se acumula sin un uso económico.

**No se añadirá una tienda improvisada en esta fase de reparación.** Primero debe definirse qué servicios habrá, qué objetos estarán disponibles, qué parte del catálogo se compra y cuál solo se consigue jugando, y qué proporción del oro debe salir de la economía.

**Pendiente para esta fase:** verificar en Telegram que el saldo mostrado coincide con las recompensas y revisar que no haya operaciones que puedan reducir el oro por debajo de cero.

**Para una fase posterior:** vendedor con compra/venta, reparación de equipo y otros sumideros de oro. Fabricación, comercio entre jugadores y subastas seguirán después de definir las reglas de economía.

### 4.5 Combate y diferencias entre clases
**Estado: AUDITORÍA AUTOMÁTICA Y PRIMER AJUSTE DE BALANCE COMPLETADOS; VALIDACIÓN REAL CON TESTERS PENDIENTE**

Ya existe combate por turnos, enemigos, élites, jefes, habilidades y talentos. Primero se deben reparar y equilibrar esas funciones.

**Protección de región y objetivos (2026-12-11):**
- Antes, el servidor validaba el nivel del enemigo, pero no que perteneciera a la región actual. Un botón antiguo podía iniciar un jefe de la región anterior si su nivel seguía dentro del margen permitido.
- Ahora el servidor valida el identificador contra los encuentros disponibles para el nivel y región actuales.
- Se conserva una excepción controlada para que el jugador pueda terminar una misión de caza o contrato diario que ya tenía activo aunque haya subido varios niveles desde que lo aceptó.
- Se añadieron pruebas para rechazar un jefe de una región anterior y permitir terminar objetivos de caza/diarios válidos.
- GitHub Actions pasó compilación y suite completa en el commit `ea8616a3451833bb1c5d119fb04340f64549bb79` (run `48901962971`): **146 pruebas superadas**.

**Recuperación de combates con enemigos retirados (2026-12-12):**
- Si un personaje tenía un combate activo contra un enemigo que ya no existe en el catálogo actual, el menú de exploración ahora muestra una pantalla de recuperación en vez de ofrecer encuentros nuevos que luego no se pueden iniciar.
- La pantalla permite cerrar el combate antiguo mediante la acción de huida ya existente. Se conserva la salud restante y no se entregan recompensas.
- Se añadieron pruebas para comprobar que se muestra la opción de recuperación, que no aparecen botones para iniciar otro combate y que el botón cierra el combate guardado.
- GitHub Actions pasó compilación y **154 pruebas** en el commit `42ddcfd4ca7dfd6948df6f10731d91f5b1399057` (run `48904511553`).
- Si el jugador pulsa un botón de ataque que quedó en el mensaje antiguo, el handler ahora abre también la misma pantalla de recuperación y ofrece cerrar el encuentro en lugar de limitarse a mostrar un error.
- GitHub Actions pasó compilación y **169 pruebas** en el commit `dc2bfe279ecedaed01a452ea69afce34d8145241` (run `48906049265`), incluyendo la regresión del botón antiguo.

**Validación de estados de combate en la base de datos (2026-12-12):**
- La base ya no acepta una victoria si el enemigo conserva salud ni una derrota si el jugador todavía tiene salud.
- Un turno marcado como activo requiere que ambos sigan vivos; el jugador no puede guardar más salud que su máximo y el enemigo no puede recuperar salud al guardar una ronda anterior.
- Se añadieron seis casos de prueba para estos estados imposibles. En todos se comprueba que no cambia la ronda ni el combate y que no se entregan XP, oro o botín.
- GitHub Actions pasó compilación y **168 pruebas** en el commit `dc2bfe279ecedaed01a452ea69afce34d8145241` (run `48905855847`).

**Información de curación visible en las habilidades (2026-12-12):**
- El menú «Habilidades de clase» muestra la curación base de cada habilidad desbloqueada que restaura salud, además de su descripción y tiempo de recarga.
- Las **20 habilidades activas** que restauran salud ahora lo indican expresamente en su descripción; se aclararon 15 descripciones que antes hablaban solo de escudos, vínculos, vigor o daño.
- Las pruebas parametrizadas verifican que las 20 habilidades recuperan salud sin dejar de causar daño al enemigo y que todas explican la recuperación de salud al jugador.
- Se comprueba que el valor base aparece en el menú, por ejemplo, «Curación base: +18 de salud». La salud final del turno también refleja el daño del contraataque enemigo.
- Archivos: `ability_data.py`, `handlers.py`, `tests/test_combat.py`, `tests/test_navigation.py`.
- **Validación automática más reciente:** GitHub Actions pasó compilación y **222 pruebas** en el commit `3f1df6adb08375f93761113078d8debd4c25bd02` (run `48969787342`).
- Las curaciones actuales restauran la salud del personaje que usa la habilidad. La curación de aliados/grupo queda para cuando exista un sistema de grupos y objetivos.

**Corrección de cálculo (2026-12-11):**
- El robo de vida de Kharvek ahora se calcula con el daño que realmente recibió el enemigo, limitado a su salud restante; el exceso de daño de un golpe final no produce curación adicional.
- Se añadió una prueba de regresión con un enemigo a 1 HP y un golpe de 100 de daño. Comprueba que solo se considera 1 punto efectivo para el robo de vida.
- GitHub Actions pasó compilación y suite completa en el commit de prueba `e7c145740f644e76abda5e0cf9a59145f7096e82` (run `48899674573`).

**Auditoría de escala defensiva (2026-12-12) — hallazgo que requiere corrección de balance:**
- El combate calcula el daño entrante como `max(1, ataque enemigo + variación + ataque especial + furia - defensa del jugador - escudo)`. El perfil suma la defensa base y toda la defensa de las piezas equipadas.
- Se simuló una configuración teórica: una pieza de mayor defensa por ranura, limitada a objetos con fuente actual y requisito de nivel alcanzado; se comparó con el peor golpe disponible en cada nivel, sumando ataque especial y furia cuando ambos coinciden.
- Resultado (defensa base + equipo frente al peor golpe): nivel 1, **14 vs 11**; nivel 5, **35 vs 28**; nivel 10, **83 vs 44**; nivel 15, **121 vs 50**; nivel 20, **161 vs 83**; nivel 25, **202 vs 93**; nivel 30, **267 vs 140**; nivel 35, **290 vs 136**; nivel 40, **380 vs 192**.
- Con ese conjunto, los contraataques quedan en el mínimo de **1 punto**. En la misma simulación bastan cinco ranuras con las mejores piezas disponibles en nivel 1, cuatro en niveles 5 y 40, y tres en niveles 10–35 para alcanzar ese umbral.
- Es un techo teórico de equipo obtenible, no la media ni una garantía de que cada jugador tenga esas piezas. Aun así, demuestra que la defensa del catálogo puede superar demasiado pronto el daño de los encuentros y trivializar la supervivencia cuando se completa parte del equipo.
- Se añadió una prueba de caracterización en `tests/test_balance_audit.py` para reproducir la medición en los nueve puntos de control. GitHub Actions pasó compilación y **235 pruebas** en el commit `9573357ecf5fc4c383ad9816c3f5278416e6ae51` (run `48979409861`).
- **No se cambiaron todavía las estadísticas del equipo ni las fórmulas:** hace falta una pasada de balance integral para conservar diferencias entre clases, progresión de las cuatro regiones, utilidad de escudos y tiempos de combate. Esta es ahora una tarea prioritaria de la sección.

**Corrección de la mitigación defensiva (2026-12-12):**
- La auditoría anterior encontró que la resta plana `ataque enemigo - defensa` convertía demasiados contraataques en el mínimo de 1 punto cuando el jugador llevaba varias piezas de alto nivel.
- Se sustituyó esa resta por mitigación con rendimientos decrecientes: `daño = max(1, redondear(daño_bruto × 200 / (200 + defensa)))`. El redondeo es al entero más cercano y el escudo se resta después de aplicar la armadura.
- Las estadísticas de los 107 objetos no se redujeron ni se cambiaron. La defensa sigue siendo útil, pero cada punto adicional protege menos que el anterior; el golpe no se anula por acumular mucha armadura.
- **Auditoría de nueve niveles con el mejor conjunto defensivo obtenible por nivel:** el daño del peor golpe de referencia pasa de defensa base a conjunto completo así: nivel 1, 11→10; 5, 27→24; 10, 42→31; 15, 46→31; 20, 75→46; 25, 82→46; 30, 121→60; 35, 115→56; 40, 159→66. Incluye ataque especial y bonificación de furia en el peor caso disponible.
- La mitigación se probó también con un golpe de 192 y defensa 380: ahora causa 66 de daño, no 1. Se mantuvo el escudo como reducción adicional tras la armadura.
- Se actualizaron las expectativas del escudo del Bastión y las pruebas de combate/navegación que dependían del daño plano anterior. Se añadieron pruebas de mitigación, aplicación de los atributos de equipo y verificación de la fórmula en todos los tramos de nivel.
- **Validación automática:** GitHub Actions pasó compilación y **240 pruebas** en el commit `0443948f7406a9960003eaa31c394d5a0bfe3a54` (run `48980665699`).
- **Estado actualizado (2026-12-15):** ya se midieron combates completos y duración por clase contra normales, élites y jefes con equipo parcial y completo mediante 76.800 simulaciones reproducibles. Se corrigieron las fuentes de botín por región y se ajustó el Juramentado, que era el valor atípico más débil contra jefes. **Pendiente:** contrastar estas tendencias con combates reales de los testers y continuar el ajuste solo si los resultados reales confirman diferencias importantes; la simulación es una heurística y no sustituye el juego real.

**Ajuste de balance del Juramentado (2026-12-15):**
- La simulación inicial con kit mostraba 22,50% de victorias contra jefes y 26,11 puntos de curación media por combate, por debajo de las otras clases de apoyo.
- Se elevaron moderadamente los multiplicadores de sus cinco habilidades y sus curaciones/escudos; también se ajustó su técnica básica a 1,40 de multiplicador y 12 puntos de curación.
- En la nueva simulación con kit inicial: normales 56,52%, élites 41,67%, jefes 40,00%; curación media 33,20 por combate. Se aproxima al resto de clases sin quitarle su identidad de apoyo.
- Se añadió una prueba de regresión que exige al menos 35% de victorias contra jefes y 30 puntos de curación media en ese escenario. La simulación sigue siendo heurística y requiere validación con jugadores reales.

**Simulación reproducible del combate (2026-12-12):**
- Se añadió `combat_balance_simulation.py`, que usa el motor real `player_profile`/`resolve_turn`; no escribe en ninguna base de datos. GitHub Actions la ejecuta con 32 repeticiones por encuentro.
- Se comparan diez clases en los nueve niveles de control (1, 5, 10, 15, 20, 25, 30, 35 y 40), con **seis perfiles**: sin equipo, kit inicial propio de cada clase, solo recompensas de misiones principales, mejores 3 piezas disponibles, mejores 6 piezas y mejor conjunto teórico disponible.
- En la última ejecución se simularon **76.800 combates**. Victoria global: sin equipo 43,50%; kit inicial 48,45%; solo recompensas garantizadas de misiones 100%; 3 mejores piezas 91,75%; 6 mejores piezas 100%; conjunto completo 100%.
- Con el kit inicial, los normales quedan en 56,48% de victorias, los élites en 37,34% y los jefes en 38,19%. Por nivel, el kit inicial cae de 57,42% en nivel 20 a 0% en los niveles 25, 30, 35 y 40.
- **Hallazgo que cambia la interpretación:** usando únicamente las mejores piezas obtenidas como recompensas garantizadas de las misiones que ya se podrían completar, la simulación gana el 100% de los combates de los nueve niveles, también el 100% de los élites y jefes. Esto no depende de drops aleatorios, pero sí supone que se completa la cadena principal y se equipan las piezas recibidas.
- Con tres mejores piezas de cualquier fuente, los niveles 25, 30, 35 y 40 registran 100%, 75%, 95,88% y 62,50%; con seis, todos los puntos de control llegan al 100%. Son conjuntos parciales teóricos elegidos por suma de ataque+defensa, no una estimación de la cantidad que el jugador promedio posee.
- La auditoría separa también el resultado por clase y rango de enemigo, así como la curación total acumulada por combate. Muestra diferencias entre las clases de apoyo: por ejemplo, con kit inicial, Juramentado cura de media 26,1 puntos por encuentro, Luminar 49,7 y Guardaverde 53,56. Estos valores dependen de la estrategia heurística de la simulación.
- **Limitaciones:** la política de decisión es automática y heurística; se aíslan las pasivas raciales y los talentos; cada combate empieza con salud completa; el mejor equipo depende de las fuentes declaradas y se equipa como techo teórico. No sustituye una prueba con jugadores ni confirma el comportamiento real en Telegram. No se cambiaron todavía estadísticas, daño, XP, oro ni botín por estos resultados.
- La ficha del personaje detecta cuando el kit inicial sigue en la mochila sin equipar. Las recompensas de misión y los drops ahora muestran nombre, rareza, ranura, nivel, ataque y defensa, además de indicar que hay que abrir Mochila, inspeccionar y pulsar «Equipar».
- La simulación separa las recompensas de misión de las tablas de botín. Para calcular el perfil de misiones, respeta prerrequisitos y el primer nivel en que aparece el enemigo de cada misión; sigue suponiendo que el jugador completa todas las misiones desbloqueadas y equipa las piezas.
- GitHub Actions pasó compilación, **250 pruebas** y la simulación de 76.800 combates en el run `48986873153` (commit `d915483e2b6568bb7d051027fe521e1428a3fcdf`).

**Revisión de fuentes de equipo de la simulación (2026-12-15):**
- Se detectó que la versión anterior incluía drops de cualquier enemigo cuyo nivel fuera inferior al del jugador, aunque perteneciera a una región a la que ya no tiene acceso libre.
- `_reachable_item_ids()` ahora solo incorpora drops de `available_enemies(level)`, además del equipo inicial y las recompensas de misiones desbloqueadas.
- Se añadió una prueba para los niveles 11, 21 y 31 que compara exactamente las fuentes con los encuentros de la región vigente.
- La nueva ejecución de 76.800 combates mantiene 48,45% de victoria con kit inicial; las recompensas de misión siguen dando 100% en el modelo, pero el mejor equipo y el parcial se calculan ahora sin drops de regiones antiguas. No usar cifras de simulaciones anteriores a esta corrección.

**Medición de duración por clase y rango de enemigo (2026-12-13):**
- La simulación ahora guarda los turnos de **todas** las batallas resueltas, no solo de las victorias, y calcula `avg_turns` junto a `avg_turns_on_wins` para cada clase, equipo y rango de enemigo.
- El informe imprime una tabla nueva, «Duración media por clase y tipo de enemigo», con los turnos medios contra normales, élites y jefes y, aparte, los turnos medios de las victorias en cada rango.
- Medición con `--trials 32` (76.800 combates): con el kit inicial los combates duran 5,8 turnos contra normales, 7,33 contra élites y 9,75 contra jefes; con el mejor conjunto disponible bajan a 3,9, 4,58 y 5,99. Sin equipo suben a 6,33, 7,37 y 10,44.
- El desglose por clase muestra diferencias reales de ritmo: con kit inicial, el Bastión gasta 7,33 turnos por combate normal frente a 7,14 del Arcanista, y las clases de apoyo alargan los jefes por encima de 9 turnos.
- Se añadió una prueba que exige duración positiva para las diez clases en cada escenario de equipo y que los turnos medios totales no sean inferiores a los turnos medios de las victorias.
- **Límite:** la duración medida depende de la política heurística de la simulación y del orden de las semillas; sirve para comparar clases y rangos entre sí, no para prometer una duración exacta en Telegram.

**Trabajo necesario en esta fase:**
- Probar ataques, habilidades, defensa, victoria, derrota y huida.
- Comprobar que la salud y los recursos se actualicen y persistan.
- Comprobar que las recompensas se procesen una sola vez.
- Revisar que las habilidades de cada clase funcionen como están descritas.
- Evitar que una clase tenga habilidades que no aporten nada o que otra sea claramente superior por errores de cálculo.

**Mejoras posteriores de profundidad:** sangrado, veneno, quemadura, congelación, aturdimiento, maldiciones, mejoras y debilitamientos, interrupciones, vulnerabilidades, recursos propios de clase y jefes con fases y ataques anunciados.

**Identidad que se quiere conservar para las clases:**
- Bastión: protección, resistencia y provocación.
- Rastreador: trampas, marcas y precisión.
- Luminar: curación, protección y daño sagrado.
- Vinculador: sacrificio, drenaje y pactos.
- Arcanista: acumular y liberar energía.

---

### 4.6 Auditoría integral de comandos, creación y simulación (2026-12-15)
**Estado: CORRECCIONES EN CÓDIGO Y CI SUPERADOS / VALIDACIÓN REAL PENDIENTE**

La revisión completa de los manejadores encontró defectos que no estaban registrados:

1. **Los comandos podían quedar interceptados por el receptor del nombre.** `receive_character_name` estaba registrado con `F.text` antes de `/mochila`, `/inventario`, `/combatir` y `/explorar`. Como el filtro aceptaba también los textos que comienzan por `/`, podía consumir esos mensajes y evitar que llegaran a sus manejadores. Se cambió el filtro para aceptar solo texto normal y excluir comandos. Se añadió una prueba que comprueba los cuatro comandos y un nombre normal.
2. **La derrota restauraba toda la salud inmediatamente.** `resolve_battle_round` guardaba 0 HP en el combate, pero escribía `hp=max_hp` en las estadísticas del personaje. Eso contradecía la regla de regeneración gradual tras quedar a 0 HP. Ahora la derrota conserva 0 HP y fija el inicio de la regeneración; la prueba verifica que no recupera nada antes del minuto y que recupera el 5% al completar el primer intervalo. No se conceden XP, oro ni botín por la derrota.
3. **La simulación contaba botín de regiones inaccesibles.** `_reachable_item_ids` recorría todos los enemigos del catálogo por nivel, aunque el juego solo permite encontrar libremente los encuentros de la región y rango actuales. Ahora toma las criaturas de `available_enemies(level)`. Se añadió una prueba para los límites de las cuatro regiones. Las cifras históricas de los informes de equipo y victoria deben recalcularse con esta corrección antes de usarse para tomar decisiones de balance.
4. **La recuperación de /start era demasiado estricta ante errores de edición.** Si Telegram devolvía un `TelegramBadRequest` cuyo texto no coincidía con tres mensajes concretos, el error se propagaba y el comando podía quedarse sin respuesta. Ahora cualquier error de edición de ese tipo provoca el envío de un menú nuevo (salvo «message is not modified») y se guarda su nueva referencia. Se añadió una prueba con un mensaje de error no previsto. El usuario confirmó que borrar el chat y volver a enviar /start recuperó el acceso; la prueba en producción sigue pendiente.
5. **La creación no guardaba siempre la referencia de un menú de reemplazo.** Si Telegram no permitía editar el menú al terminar la creación (o al mostrar un estado incompleto/incompatible), el ayudante enviaba otro mensaje, pero algunas rutas no guardaban su nuevo ID. Ahora todas esas rutas persisten la referencia devuelta. Se añadió una prueba de creación completada con reemplazo del menú.
6. **Los informes administrativos podían superar el límite de Telegram.** `/cuentas` construía un bloque completo por usuario; si una cuenta acumulaba muchos personajes, el bloque individual podía ser mayor que el límite y el separador no lo dividía. `_admin_chunks()` ahora separa por líneas y conserva las etiquetas HTML cerradas. Se añadió una prueba con una cuenta que contiene 29 personajes.
7. **Las transiciones de facción/raza/clase no eran atómicas.** Dos pulsaciones rápidas podían leer el mismo paso antes de que la primera lo cambiara y competir por actualizar la selección. Se añadió `advance_creation_session()`, que cambia de paso con una única actualización SQL condicionada por el paso y por el mensaje actual; solo una pulsación puede ganar. La referencia del menú también se guarda antes del primer `await` al iniciar una creación, para cerrar la ventana en que un botón antiguo podía confundirse con una sesión nueva. Los botones antiguos de cancelar y volver ahora se rechazan sin alterar la sesión actual. Se añadieron pruebas de concurrencia y de botones obsoletos.


8. **El keepalive externo ocultaba fallos de Render.** El workflow usaba `|| true`, por lo que GitHub Actions podía marcar como correcto un ping fallido. Se quitó esa supresión y se añadieron reintentos de conexión; si Render no responde, el workflow deja un fallo visible.
9. **El informe podía mostrar una última actividad antigua.** `last_seen_at` solo se actualizaba al usar /start o /personajes y no siempre reflejaba los cambios de juego. El informe ahora calcula la fecha más reciente entre la visita al menú y el historial `account_activity`. Se añadieron pruebas para ambas fuentes.


10. **El asistente podía quedarse sin menú si Telegram rechazaba editar una pantalla de creación.** Las transiciones ahora usan un editor de creación con fallback: si el mensaje ya no se puede editar, envía otro, guarda la nueva referencia y los botones del mensaje anterior quedan obsoletos. Se aplica al inicio, facción, raza y clase; se añadió una prueba de reemplazo.
11. **El Procfile solo declaraba un proceso worker.** El bot también levanta un endpoint HTTP `/health` y el keepalive externo necesita un servicio web accesible. El Procfile ahora declara tanto `web` como `worker`; la instancia de Render debe usar el tipo adecuado para disponer de URL pública. La configuración real del servicio no se puede confirmar desde el repositorio.


12. **El texto de derrota seguía diciendo que el jugador recuperaba toda la salud.** Después de corregir la base para dejar al personaje en 0 HP, el mensaje de Telegram seguía anunciando una curación completa. Ahora explica el 0 HP y la recuperación de +5% por minuto completo; se añadió una prueba del texto mostrado.
13. **Un contrato diario podía provocar una excepción si su enemigo había sido retirado.** El tablón accedía directamente a `ENEMIES[id]`. Ahora detecta que el objetivo ya no está en el catálogo, informa al jugador y sale por una pantalla de recuperación sin alterar personaje, progreso ni recompensas. Se añadió una prueba de regresión.


14. **La lista de personajes no tenía paginación.** Como no existía límite de personajes por cuenta, una lista grande podía crear un teclado enorme y superar los límites de Telegram. Ahora muestra 10 personajes por página, permite avanzar/retroceder editando el mismo mensaje y actualiza la referencia del menú vigente. Se añadieron pruebas con 25 personajes y navegación.

**Archivos modificados:** `handlers.py`, `database.py`, `keyboards.py`, `combat_balance_simulation.py`, `tests/test_navigation.py`, `tests/test_combat.py`, `tests/test_combat_balance_simulation.py`, `tests/test_admin_handlers.py`, `tests/test_database.py`, `.github/workflows/keepalive.yml`, `Procfile`, `ability_data.py`, `combat_data.py`, `README.md`, `.env.example`.

**Validación automática más reciente:** GitHub Actions run `49533424800`, commit `9eb64b006066466df300cbdd1cd00eca549cb741`: `compileall`, **290 pruebas superadas** y simulación de **76.800 combates** completada. La simulación corregida registra 48,45% de victorias con el kit inicial, 91,75% con las tres mejores piezas parciales, 100% con seis piezas, 100% con las recompensas garantizadas de misiones y 100% con el mejor equipo disponible. El Juramentado con kit inicial alcanza 40% contra jefes y 33,2 puntos de curación media por combate. El kit inicial general sigue cayendo a 0% en los puntos de control 25–40; los tres mejores objetos parciales solo alcanzan 60% contra jefes. Estos datos son comparativos y heurísticos, no una prueba de jugadores reales.

**Pendiente:** probar en Telegram el flujo de elección de facción/raza/clase, los comandos, la derrota/regeneración y la recuperación de menús antiguos y la paginación de personajes; confirmar el comportamiento de /start cuando el mensaje guardado fue borrado; revisar el recorrido real de adquisición/equipamiento y comparar con la simulación. Confirmar que Render usa un servicio web con URL pública para que funcionen `/health` y el keepalive externo. No se ha tocado la SQLite de producción.

---

## 5. Mazmorras automáticas — diseño original e historial

**Estado reconciliado: PRIMERA MAZMORRA Y SIMULADOR INTEGRADOS EN `main`; FALTAN CALIBRACIÓN, MÁS INSTANCIAS Y VALIDACIÓN REAL.** El texto siguiente conserva los requisitos de diseño que motivaron la implementación.

Las mazmorras automáticas son una de las características centrales del proyecto. No basta con mostrar un resultado aleatorio: el resultado debe depender de los personajes, sus roles, su equipo, sus habilidades y sus talentos de expedición.

**Objetivo funcional:**
- Formar un grupo de personajes.
- Comprobar roles y requisitos del grupo.
- Simular encuentros y decisiones de combate.
- Incluir enemigos, élites y jefes.
- Aplicar habilidades, equipo, estadísticas y talentos de expedición.
- Calcular supervivencia, éxito, derrotas y consumo de recursos.
- Entregar experiencia, oro y botín de forma segura.
- Guardar un informe que explique qué ocurrió durante la expedición.

**Pruebas necesarias:**
- Un grupo equilibrado debe comportarse de forma distinta a uno mal formado.
- Los talentos de expedición deben modificar resultados medibles.
- El botín no debe duplicarse aunque se repita un callback o una petición.
- Una interrupción del servicio no debe dejar la expedición en un estado imposible.

---


## 5.1 Nueva fase — progresión, mazmorras, economía y multijugador

**Estado general reconciliado: INTEGRADA EN `main`; DESPLIEGUE EN RENDER Y VALIDACIÓN REAL EN TELEGRAM PENDIENTES DE CONFIRMAR.** Las referencias a “rama” en los apartados siguientes describen el momento en que se implementó cada sistema.

### 5.1.1 Curva de experiencia de niveles 5–15
**Estado: INTEGRADA EN `main`; CI VERDE; CALIBRACIÓN CON JUGADORES PENDIENTE.**

- Se creó `progression.py` como fuente única para calcular los requisitos y aplicar XP.
- Niveles 1–4 conservan la curva anterior.
- Niveles 5–15 requieren provisionalmente 1,70 veces la XP anterior.
- El multiplicador desciende de forma gradual entre niveles 16–20 para evitar un salto brusco al terminar el tramo lento.
- Combate, misiones y contratos diarios ya usan el mismo servicio; la XP sobrante se conserva y el límite jugable actual sigue en nivel 40.
- Se añadieron pruebas para la curva, el arrastre de XP, el límite y valores negativos.
- El máximo de diseño 60 del documento maestro no se activa todavía: el propietario pidió mantener el límite jugable en 40.

**Validación:** GitHub Actions run `49780013773` (commit `b2e7b94`): 320 pruebas aprobadas, compilación y simulación de balance correctas. **Pendiente:** calibrar tiempo de progresión con datos reales de testers.

### 5.1.2 Mazmorras desde nivel 5
**Estado: PRIMERA MAZMORRA Y SIMULADOR INTEGRADOS EN `main`; CI VERDE; VALIDACIÓN REAL PENDIENTE.**

- Se creó la Cámara Cartográfica, desbloqueada desde nivel 5, con tres encuentros y un jefe final.
- Dificultades: Normal (nivel 5), Heroica (10) y Mítica (15), con escalado propio de salud, ataque, defensa y recompensas.
- El simulador usa el perfil real de combate, equipo, habilidades y talentos de expedición; calcula supervivencia, rondas, daño, XP, oro y botín.
- La expedición puede realizarse solo o en grupo de hasta cinco personajes. El grupo debe estar fuera de combate y el líder inicia la instancia.
- El informe y las recompensas se guardan en SQLite v5. Cada integrante reclama una sola vez; los callbacks repetidos no pueden duplicar monedas ni objetos. Se limita la repetición inmediata del mismo grupo/mazmorra y hay dos recompensas de progreso (XP/oro) por personaje al día; después se puede repetir por botín.
- Comandos: `/mazmorras` y `/reclamarmazmorra`.
- Validación automatizada aprobada; pendiente simular y ajustar por separado las tres dificultades, probar en Telegram y crear más mazmorras.

### 5.1.3 Mercado y subasta
**Estado: BACKEND Y COMANDOS INICIALES INTEGRADOS EN `main`; CI VERDE; VALIDACIÓN REAL PENDIENTE.**

- Se creó un mercado de ofertas completas por lote con precio total, caducidad a las 72 horas y comisión del 5%.
- Publicar retira los objetos de la mochila; comprar transfiere objeto y monedas en una transacción SQLite; cancelar o caducar devuelve el lote al vendedor.
- Se bloquea la auto-compra y una oferta solo puede liquidarse una vez. Se registra el historial de ventas.
- Comandos iniciales: `/mercado`, `/vender`, `/retirarventa`.
- CI incluye pruebas de concurrencia; pendientes paginación avanzada, filtros, moderación y aprobación de la comisión final.

### 5.1.4 Sistema social y multijugador
**Estado: AMIGOS, REFERIDOS, GRUPOS, GREMIO Y CHATS INTEGRADOS EN `main`; CI V5 VERDE; VALIDACIÓN REAL PENDIENTE.**

- Solicitudes de amistad por username, aceptación y lista de amigos; se evita autorreferencia y se validan cuentas registradas.
- Código de referido único por cuenta; recompensa única de 100 monedas para ambas cuentas cuando el referido llega al nivel 5.
- Grupos de hasta cinco personajes, invitaciones solo a amigos, validación de propiedad, salida y disolución.
- Roles de grupo: tanque, sanador, daño y apoyo; cada integrante configura su función.
- Chat privado de grupo y de gremio, historial reciente y límite de cinco mensajes por minuto; el historial se mantiene acotado.
- Gremios de hasta 30 miembros, invitaciones solo a amigos, rangos líder/oficial/miembro, permisos para invitar/expulsar y transferencia automática del liderazgo al salir el líder.
- Comandos: `/amigos`, `/amigo`, `/aceptaramigo`, `/referido`, `/grupo`, `/invitar`, `/aceptargrupo`, `/salirgrupo`, `/rolgrupo`, `/chatgrupo`, `/historialgrupo`, `/creargremio`, `/gremio`, `/invitar_gremio`, `/aceptargremio`, `/rango_gremio`, `/expulsar_gremio`, `/salirgremio`, `/gchat`, `/historialgremio`.
- **Pendiente:** pruebas reales de entrega de mensajes en Telegram, balance de roles en mazmorras cooperativas y controles avanzados antiabuso.

### 5.1.5 Validación y regla de despliegue
- GitHub Actions run `49780013773`, commit `b2e7b941c0633ee2650271b9c158a31b9ce78d58`: `compileall`, **320 pruebas aprobadas** y simulación de balance correctas.
- Las pruebas cubren permisos, liderazgo, invitaciones, límites de miembros, chat, antispam, mercado, referidos y migraciones SQLite v3/v4→v5.
- **Pendiente:** probar entrega real de mensajes y comandos en Telegram, ejecutar migración/backup en staging privado y ajustar balance con jugadores.
- Reconciliación 2026-12-16: estos cambios ya están integrados en `main`. Sigue prohibido modificar `GAME-ANK-DATA` o migrar la base real sin staging y verificación previa; tampoco debe darse por confirmado el despliegue en Render sin comprobar la versión en ejecución.

## 6. Seguridad de datos y estabilidad técnica

**Estado: PROTECCIÓN DE RESPALDOS Y ARRANQUE VALIDADA AUTOMÁTICAMENTE; PRUEBA REAL PENDIENTE**

**Corregido:**
- Al arrancar, una base SQLite local válida ya no se sobrescribe automáticamente con una copia remota que pudiera estar atrasada.
- Se comprueba la integridad SQLite (`quick_check`). Las bases actuales marcadas con `schema_meta` deben conservar sus tablas y columnas según la versión declarada. El esquema v3 exige además `account_activity` y sus columnas; también mantiene obligatorias las diez tablas de progreso y `character_stats.health_regen_at`.
- Un respaldo remoto debe superar la validación antes de poder restaurar.
- La restauración escribe primero un archivo temporal y luego lo reemplaza de forma atómica.
- Si se encuentra una base local inválida, se conserva una copia con extensión `.invalid` antes de restaurar; si el respaldo remoto también es inválido, se rechaza sin reemplazar el archivo local.
- Al apartar una base inválida, su archivo `-wal` se conserva como evidencia; el `-shm` antiguo se elimina porque es una estructura temporal que SQLite puede modificar durante la comprobación.
- Los conflictos HTTP de sincronización no se reintentan con la misma copia local, para evitar sobrescribir automáticamente un respaldo que podría ser más reciente.
- Se añadieron pruebas con bases SQLite temporales para verificar que una copia remota no pisa una base local íntegra, que el WAL se conserva y que los respaldos defectuosos se rechazan.
- Se añadieron pruebas concurrentes: ocho intentos simultáneos de resolver la misma victoria, completar la misma misión, reclamar el mismo encargo diario o mover objetos del banco solo pueden completar una operación válida.
- La base de datos comprueba los objetos y valores de las recompensas de combate, misión y contrato antes de liquidarlas. Los objetos desconocidos y las cantidades negativas de XP/oro no se cobran ni se guardan.
- Al sincronizar, un conflicto HTTP 409/422 ya no provoca un reintento automático con el nuevo SHA remoto. Se guarda una marca `.sync-conflict` para bloquear la misma fotografía local y evitar que vuelva a sobrescribir una copia remota posiblemente más reciente. Si la base local cambia, solo se permite un nuevo intento cuando el SHA remoto sigue siendo exactamente el guardado en la marca; si cambió, se bloquea hasta reconciliar los datos.
- Se añadió una prueba que provoca un conflicto, confirma que no hay segundo PUT de la misma copia, cambia la base y verifica que la sincronización vuelve a permitirse.

**Pruebas:** compilación y suite completa superadas en:
- `9f0588bd314282df1c9e9f7c86a3e45f9c3ada65` (recuperación de WAL).
- `1f4fa3d991f939e7229c5db2b33aa6afe8b1b2de` (suite completa con concurrencia y validaciones de equipo).
- `be94fdfdaa60a1093a42171f14c9de0da4abb09f` (conflicto de sincronización y bloqueo de fotografía repetida).
- `42f77d7efea92534d0f4c15f6931ff64aeff3399` (transferencias concurrentes del banco).
- `5bbd84f59aeb8ddfa13711762d7e5dab2866bb83` (rechazo de recompensas malformadas y negativas).
Ejecución final: https://github.com/Alejandrokiriatos/MINECRAFT-RUSTANK/actions/runs/48895085747

**Ampliación de la auditoría (2026-12-11):**
- Antes de publicar, `push` crea una instantánea SQLite consistente y valida `quick_check` y el esquema. Si existe `schema_meta`, exige la versión 2 y las diez tablas de progreso, incluida `character_stats.health_regen_at`; una base actual a la que le falte inventario, misiones, equipo u otra columna obligatoria se rechaza antes de llamar a la API de GitHub.
- Para no bloquear migraciones antiguas, una base sin `schema_meta` se acepta solo si conserva las tres tablas históricas básicas (`users`, `characters`, `character_stats`). `GameDatabase.initialize()` crea las tablas añadidas por versiones posteriores, aplica las migraciones y escribe `schema_version=2` al terminar. La versión 1 marcada es compatible con el validador de respaldos y se migra a la versión 2 al inicializar.
- Cada instancia fija el SHA de la copia remota desde la que partió. Antes de publicar vuelve a comprobarlo y solo actualiza si sigue siendo exactamente el mismo; no adopta silenciosamente el SHA más nuevo de otra instancia.
- Cuando la base local es válida, se compara con el respaldo remoto. Si difieren, ninguna copia reemplaza a la otra: se conserva la local y se crea una marca de reconciliación manual que bloquea las publicaciones automáticas.
- Tras una publicación correcta, se adopta el SHA devuelto por GitHub como nueva base de la siguiente sincronización.
- Tras un conflicto 409/422, la marca local conserva la huella de la base y el SHA de partida. Si el remoto cambió, una nueva modificación local no autoriza sobrescribir ese respaldo.
- La marca de conflicto permanece hasta que una publicación termine correctamente; un error HTTP temporal ya no elimina la protección.
- El arranque valida la base antes de inicializar el juego. Si el repositorio remoto no se puede consultar o no contiene respaldo y tampoco hay una base local válida, el proceso se detiene en lugar de crear una base vacía.
- Si `pull` detecta que la base local y el respaldo remoto divergen, crea una marca de conflicto manual. `prepare_database()` detiene el arranque aunque exista una SQLite local aparentemente válida; así no se ejecuta el juego eligiendo una de las dos copias a ciegas.
- Si la sincronización está desactivada, una base local inválida o archivos de recuperación huérfanos (WAL, copia `.invalid`, temporal `.restore.tmp` o marca `.sync-conflict`) también detienen el arranque. Una marca `.sync-conflict` bloquea el arranque incluso si la base local parece válida; una primera instalación sin base local y sin restos de recuperación puede crear su base normalmente.
- Se añadieron reglas `.gitignore` para no subir accidentalmente las marcas de conflicto, archivos temporales y copias SQLite de recuperación.
- Se añadieron pruebas para rechazar instantáneas incompletas, impedir sobrescrituras después de que cambie el SHA remoto, mantener la protección ante fallos HTTP y comprobar el arranque con respaldo ausente, remoto inaccesible, base local válida e inválida.
- Se añadió un marcador de esquema SQLite (`schema_meta`, versión 2). Las bases actuales con marcador deben conservar las diez tablas de progreso y las columnas que utiliza cada sistema, incluida `character_stats.health_regen_at`; una tabla presente pero recortada (por ejemplo, inventario sin `quantity`) también se rechaza. Las copias marcadas con versión 1 se aceptan con su conjunto de columnas anterior únicamente para poder migrarlas de forma segura.
- La compatibilidad de migración se conserva: una base antigua sin marcador se acepta si mantiene las tres tablas históricas básicas y las columnas mínimas que permiten migrarlas. `GameDatabase.initialize()` crea las tablas nuevas, aplica las migraciones de oro/crecimiento/regeneración y escribe el marcador versión 2 después de las migraciones.
- Se añadió una prueba de migración que parte de una base antigua con un personaje, salud personalizada, misión activa y un objeto en el banco; elimina las tablas introducidas posteriormente y verifica que la migración las recrea sin perder esos datos.
- Se añadió una prueba de integración con transporte simulado: descarga una copia antigua desde un repositorio aislado, migra el esquema, verifica personaje/salud/misión/banco y publica la versión migrada usando el SHA remoto descargado. No llama al repositorio privado real ni altera datos de jugadores.
- La validación moderna comprueba las columnas requeridas de usuarios, personajes, estadísticas, misiones, inventario, banco, equipo, combates, talentos, contratos diarios y `schema_meta`. Se añadieron pruebas para rechazar un inventario actual sin `quantity` y para exigir las columnas históricas necesarias antes de aceptar una migración antigua.
- En modo sin sincronización, una marca de conflicto también detiene el arranque aunque la SQLite local sea válida; así no se continúa el juego cuando ya se sabe que las copias divergen.
- Si no existe la base principal y la sincronización está desactivada, también se rechaza el arranque cuando quedan un temporal de restauración (`.restore.tmp`) o una marca de conflicto (`.sync-conflict`), además de WAL y copias `.invalid`.
- Se añadió una prueba con dos instancias independientes: la primera publica una actualización y la segunda, que conserva el SHA anterior, queda bloqueada antes de enviar un segundo `PUT`.
- Se añadió una prueba de interrupción en la que GitHub acepta la publicación, pero se pierde la respuesta; al reintentarlo, el proceso detecta que el SHA remoto cambió y no vuelve a escribir sobre él.
- GitHub Actions terminó correctamente en el commit `7a8e197c88ac97ac4f613fc95efe4cc481b4ea3c`: compilación correcta y **143 pruebas superadas** (run `48901592621`).

**Validación automática más reciente:** GitHub Actions pasó compilación y **290 pruebas** en el commit `9eb64b006066466df300cbdd1cd00eca549cb741` (run `49533424800`), junto con la simulación reproducible de **76.800 combates**. Incluye las correcciones de comandos, sesiones de creación, recuperación de menús, salud, informes, inventario, paginación y balance del Juramentado.

**Pendiente:**
- Comprobar la sincronización real con el repositorio privado `GAME-ANK-DATA` mediante una copia aislada y credenciales de prueba, sin modificar la base real de los jugadores. La restauración, migración y publicación están cubiertas con un transporte simulado, pero todavía no se ha hecho una petición real al repositorio privado.
- Se revisaron los repositorios y ramas disponibles: `GAME-ANK-DATA` es el respaldo activo en `main` y no tiene una rama de pruebas; `prueba-test` contiene los archivos de otro proyecto web y no es un entorno aislado para GAME ANK. No se escribirá en ninguno para experimentar. Hace falta un repositorio privado o rama de staging dedicada y credenciales separadas para terminar la prueba real.
- La protección de SHA entre instancias ya está cubierta por pruebas automatizadas. Falta una prueba de extremo a extremo con dos instancias desplegadas y una copia aislada del respaldo, así como definir el procedimiento operativo de reconciliación manual.
- Se protege también el caso en que una marca de conflicto manual persiste y GitHub responde `404`: la ausencia del respaldo remoto ya no elimina el bloqueo ni permite crear uno nuevo automáticamente. Se añadió una prueba que comprueba dos consultas sin ningún `PUT`.
- Probar interrupciones durante descarga y creación de instantánea y validar la recuperación real con un repositorio de prueba. La pérdida de respuesta después de una publicación está cubierta por prueba automatizada.
- Revisar registros y alertas cuando el conflicto bloquea la sincronización para que el responsable sepa que requiere reconciliación manual.

**Herramienta preparada para la prueba real aislada (2026-12-12):**
- Se añadió `verify_sync_staging.py`. Exige `GH_STAGING_TOKEN` y `GH_STAGING_REPO` propios; rechaza reutilizar el token de producción o apuntar a `GH_DATA_REPO`. Comprueba que el repositorio de staging sea privado y que la credencial pueda escribir.
- La herramienta crea una SQLite ficticia con un personaje, inventario y misión bajo un nombre UUID dentro de `GH_STAGING_PATH_PREFIX`. Publica, restaura y comprueba esos datos; después simula dos instancias con una copia atrasada y confirma que la segunda no sobrescribe la copia remota más nueva.
- Desde PR #27, la comprobación de permisos falla de forma segura: exige `private=true` y `permissions.push=true` confirmados por GitHub. Si faltan metadatos o no se confirma la escritura, no intenta subir el archivo ficticio. La PR pasó 272 pruebas en su ejecución aislada; la validación combinada posterior de `main` pasó 273.
- Al terminar, elimina únicamente el archivo temporal que creó. Si la limpieza falla, imprime la ruta exacta que necesita limpieza manual. No lee, copia ni escribe en `GAME-ANK-DATA`.
- `tests/test_sync_staging.py` prueba que la configuración falla de forma segura cuando faltan credenciales, se repite repositorio/token de producción o se entrega una ruta inválida.
- **Estado:** herramienta y pruebas de sus barreras integradas; todavía no ejecutada contra GitHub real porque falta crear/configurar el repositorio privado aislado y sus credenciales. No se debe cambiar el bloqueo actual ni experimentar en la rama `main` de datos de jugadores.

**Regla absoluta:** nunca ejecutar una limpieza o reinicio para solucionar un error normal. La base local válida se conserva como fuente principal; el respaldo remoto se usa cuando no existe una base local válida.
## 7. Documentación del proyecto

**Estado: DOCUMENTACIÓN PRINCIPAL ACTUALIZADA; AUDITORÍA FINAL PENDIENTE**

- Se corrigió el README para reflejar las 46 misiones, cuatro regiones, cobertura de nivel 1–40, 42 criaturas, pasivas raciales aplicadas parcialmente y ambas ramas de talentos.
- Se actualizó el archivo maestro para reflejar el estado real de los árboles de talentos, el contenido de Vaelora, el menú persistente, las correcciones del combate y el límite jugable actual de nivel 40.
- Se corrigió el docstring de `quest_data.py` para que no describa la campaña como niveles 1–5.
- `ARREGLOS.md` continúa siendo la lista operativa de fallos y tareas.

**Pendiente:** seguir corrigiendo cualquier referencia histórica que se confunda con el estado actual, y registrar en estos documentos los próximos commits y pruebas.
## 8. Sistemas para después — no ampliar hasta cerrar validación

Estos sistemas se conservan como ideas de expansión. No deben desplazar los arreglos actuales:

### 8.1 Profundizar las habilidades de sanación de las clases de apoyo
**Estado: CURACIÓN PROPIA IMPLEMENTADA EN CINCO CLASES; EQUILIBRIO Y CURACIÓN DE GRUPO PENDIENTES**

- El catálogo contiene **20 habilidades activas** que restauran salud sin dejar de causar daño al enemigo. Las habilidades con curación propia aparecen en Juramentado, Luminar, Vinculador, Guardaverde y Sepulcral; las descripciones y el menú muestran la curación base y la recarga.
- La curación actual se aplica al personaje que usa la habilidad. No cura a compañeros: ya existen grupos y roles, pero todavía no hay selección de objetivo aliado ni curación de grupo en combate.
- La simulación del motor real registra curación acumulada: con el kit inicial, Juramentado promedia 33,2 por encuentro tras el ajuste del 15 de diciembre, Luminar 49,7, Guardaverde 53,54 y Vinculador 56,5. No es todavía una medida definitiva de balance, porque depende de la estrategia automática y del encuentro.
- Revisar la progresión por niveles, el daño que acompaña a cada curación, las recargas y el rendimiento contra élites/jefes. No subir las curaciones globalmente sin comprobar primero la diferencia entre clases y el peso del equipo.
- La curación de aliados/grupo se diseñará sobre el sistema actual de grupos, añadiendo selección segura de objetivo y reglas de balance.

### 8.2 Mercado de comida y consumibles restauradores
**Estado: PARA DESPUÉS DE LOS ARREGLOS — SISTEMA NUEVO**

- Crear un mercado donde los jugadores puedan comprar comida con oro y guardarla en el inventario.
- La comida debe restaurar salud y, cuando la clase utilice maná, también el maná correspondiente. Las cantidades, precios, rarezas, límites de uso y posibles tiempos de reutilización deben equilibrarse.
- Antes de vender comida que restaure maná, hay que diseñar e implementar el recurso de maná en las estadísticas, habilidades y persistencia del personaje; la auditoría actual no encontró un sistema de maná operativo.
- Las compras y el consumo deben ejecutarse en transacciones para impedir cobros duplicados, consumibles duplicados o recuperación superior al máximo permitido.
- Este mercado no se comienza hasta terminar la estabilización; no debe confundirse con la regeneración periódica gratuita de salud descrita en el arreglo 3.6.


- **Profesiones:** minería, herboristería, desuello y fabricación; definir límites de profesiones por personaje.
- **Comercio entre jugadores:** el mercado por lotes ya está integrado; quedan intercambio directo y subasta avanzada, con protección contra duplicación y registro de operaciones.
- **Gremios:** rangos, invitaciones y chat ya están integrados; quedan objetivos colectivos y comunicación ampliada.
- **Arena PvP:** enfrentamientos, clasificación, temporadas y recompensas.
- **Mundo compartido:** localizaciones, NPC, acontecimientos, reputación y actividades comunitarias.
- **Más regiones:** ampliar el contenido por encima del nivel 40 cuando la progresión actual esté estable.

---

## 9. Orden de trabajo acordado

Secuencia reconciliada el 2026-12-16:

1. Verificar sin modificar datos qué versión ejecuta Render, qué esquema tiene producción, si `ADMIN_TELEGRAM_IDS` funciona y si solo hay una instancia de polling.
2. Confirmar sincronización, restauración y migración en un repositorio privado de staging con credenciales separadas; nunca usar la base real para pruebas de escritura.
3. Ejecutar una ronda formal en Telegram con cuentas controladas: creación/menús, combate, regeneración, misiones, mochila/banco, talentos, mazmorra, mercado, amigos/referidos, grupo, gremio, chats y eventos.
4. Medir progresión, derrotas, oro, equipo realmente obtenido y duración de combates antes de ajustar XP, estadísticas o recompensas.
5. Resolver las PR antiguas #17 y #22 comparando su contenido con `main`; rescatar solo lo que siga faltando.
6. Corregir los fallos reales encontrados y registrar aquí fecha, cuenta de prueba, resultado y commit.
7. Después, calibrar mazmorras y completar huecos de equipo/pasivas cuando existan sus mecánicas.
8. Solo al cerrar lo anterior, ampliar profesiones, PvP/arena, subasta avanzada, comida/maná o contenido 41–60.

## 10. Registro de cambios

| Fecha | Cambio | Commit / prueba | Estado |
|---|---|---|---|
| 2026-12-11 | Menú de creación persistente y referencia al mensaje de reemplazo | Código en `main`; revisar en Telegram | COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL |
| 2026-12-11 | Eliminación del mensaje escrito para evitar saltos del chat | Prueba añadida en `tests/test_navigation.py`; Actions correcto en el commit registrado | COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL |
| 2026-12-11 | Lectura de historia separada de la sesión de creación | Callback actual de solo lectura; falta prueba real de regresión | COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL |
| 2026-12-11 | Corregir callbacks de habilidades, ataque y técnica básica | Código: `0fb72bf8f8ec5c4e2d9e7a0d2ceaf80e9f2da48b`; pruebas: `c7a6ff9f7d677790a23a513a7a756310050ca694`; Actions: éxito | COMPLETADO EN CÓDIGO Y PRUEBAS / FALTA PRUEBA REAL |
| 2026-12-11 | Aplicar seis pasivas raciales compatibles con el combate actual | `game_data.py`, `combat_engine.py`, pruebas de combate; Actions: éxito (`df987855c7c86ddd259c714696d0037eae2ca306`) | PARCIAL: 6/14 |
| 2026-12-11 | Entregar kit inicial por clase en la creación del personaje | `item_data.py`, `database.py`, pruebas de inventario; Actions: éxito (`6fcfbd6baede3823b011c352fd20291af3ab4485`) | COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL |
| 2026-12-11 | Limitar progresión jugable al nivel 40 | `game_data.py`, `talent_data.py`, `database.py`, prueba de XP; Actions: éxito (`e6cfe08c6f64d9a53c038ffe38a9cfedc0a8b4f8`) | COMPLETADO EN CÓDIGO Y PRUEBAS / FALTA PRUEBA REAL |
| 2026-12-11 | Verificar las 46 misiones y la cadena de prerrequisitos | `tests/test_quests.py`; cobertura 1–40 y grafo acíclico; Actions: éxito | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Corregir README, archivo maestro y referencia de campaña | `README.md`, `ARCHIVO_MAESTRO.md`, `quest_data.py`; Actions: éxito | COMPLETADO |
| 2026-12-11 | Paginar la mochila y conservar la página al equipar | `keyboards.py`, `handlers.py`, `tests/test_items.py`; Actions: éxito (`597fef2f5efba6e1dbeb814c9a909cdc476f1051`) | COMPLETADO EN CÓDIGO Y PRUEBAS / FALTA PRUEBA REAL |
| 2026-12-11 | Proteger la restauración para no sobrescribir una base local válida | `github_store.py`, `tests/test_github_store.py`; Actions: éxito (`597fef2f5efba6e1dbeb814c9a909cdc476f1051`) | COMPLETADO EN CÓDIGO Y PRUEBAS / AUDITORÍA GLOBAL PENDIENTE |
| 2026-12-11 | Proteger la recuperación de SQLite y gestionar WAL/SHM antiguos | `github_store.py`, `tests/test_github_store.py`; Actions: éxito (`9f0588bd314282df1c9e9f7c86a3e45f9c3ada65`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Probar pagos concurrentes de combate, misión y encargo diario | `tests/test_combat.py`, `tests/test_quests.py`, `tests/test_daily_quests.py`; Actions final: éxito (`1f4fa3d991f939e7229c5db2b33aa6afe8b1b2de`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Validar objetos existentes, ranura real y nivel requerido al equipar | `database.py`, `tests/test_items.py`; Actions final: éxito (`1f4fa3d991f939e7229c5db2b33aa6afe8b1b2de`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Validar globalmente objetivos, regiones y recompensas de las 46 misiones | `tests/test_quests.py`; Actions: éxito (`4a7b3a8be68c2547618c158f80c9ee812f10c92e`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Mostrar el límite de nivel 40 en la pantalla del personaje | `handlers.py`, `tests/test_navigation.py`; Actions: éxito (`c93135b99a8b6ed750786af538647461fd29f55e`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Evitar que un conflicto de GitHub sobrescriba automáticamente un respaldo más nuevo | `github_store.py`, `tests/test_github_store.py`; Actions: éxito (`be94fdfdaa60a1093a42171f14c9de0da4abb09f`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Añadir páginas de depósito y retiro al banco | `keyboards.py`, `handlers.py`; Actions: éxito (`f059e20718160529f2409efe2c7a5506249849ae`) | COMPLETADO EN CÓDIGO / PRUEBA EN TELEGRAM PENDIENTE |
| 2026-12-11 | Mostrar el saldo de oro en la pantalla del personaje | `handlers.py`, `tests/test_navigation.py`; Actions: éxito (`55b9255f09b8dac9c4a524163ab30ef35f138073`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Probar depósitos y retiros concurrentes y los 107 precios del catálogo | `tests/test_items.py`; Actions: éxito (`42f77d7efea92534d0f4c15f6931ff64aeff3399`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Rechazar recompensas con objetos inexistentes o valores negativos | `database.py`, `tests/test_combat.py`, `tests/test_quests.py`, `tests/test_daily_quests.py`; Actions: éxito (`5bbd84f59aeb8ddfa13711762d7e5dab2866bb83`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Mostrar nombres legibles en el banco y validar todas las fichas del catálogo | `keyboards.py`, `tests/test_navigation.py`, `tests/test_items.py`; Actions: éxito (`3d826696889da51500632e159cf015f635e31afb`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Probar el recorrido completo de depósito y retiro y el rechazo de botones antiguos | `tests/test_navigation.py`; Actions: éxito (`771cbd2c7496a52f3e8a391636e7c5100d78d0c6`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Proteger las transiciones de las investigaciones contra botones repetidos y antiguos | `database.py`, `handlers.py`, `tests/test_quests.py`; commits `e9d5a78`, `04b91d4`, `734a956`; Actions: éxito (run `48897504477`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Crear árboles de talentos de expedición para las diez clases | `talent_data.py`; Actions: éxito (`f461c992b530b59429884c72db9aeed587c93d64`) | COMPLETADO EN CÓDIGO |
| 2026-12-11 | Habilitar inversión independiente en las ramas de combate y expedición | `database.py`; Actions: éxito (`c15d2478758e791b7465bec9b166f0af3eca6eb0`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-11 | Añadir selector de ramas y navegación de talentos de expedición | `keyboards.py`, `handlers.py`, pruebas de navegación; Actions: éxito (`c8bf1d7d2e99c6045290273230a76c15e9644913`) | COMPLETADO EN CÓDIGO Y PRUEBAS / FALTA SIMULADOR Y PRUEBA REAL |

| 2026-12-11 | Rechazar callbacks mal formados en mochila y equipo y validar la ranura antes de retirar objetos | `handlers.py`, `tests/test_navigation.py`; Actions: éxito (runs `48899463009`, `48899473721`) | COMPLETADO EN CÓDIGO Y PRUEBAS |

| 2026-12-11 | Corregir el robo de vida para contar solo el daño efectivo y no el sobre-daño | `combat_engine.py`, `tests/test_combat.py`; commit `4e5736d`, regresión `e7c1457`; Actions: éxito (run `48899674573`) | COMPLETADO EN CÓDIGO Y PRUEBAS / FALTA PRUEBA REAL |
| 2026-12-11 | Validar instantáneas antes de publicarlas, bloquear conflictos remotos y evitar arranque con base vacía cuando falla la recuperación | `github_store.py`, `main.py`, `tests/test_github_store.py`, `tests/test_main.py`, `.gitignore`; Actions: éxito, 139 pruebas (`48901007607`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL Y MULTIINSTANCIA PENDIENTES |
| 2026-12-11 | Fijar el SHA remoto de partida y bloquear una segunda instancia que intente publicar sobre una copia desactualizada | `github_store.py`, `tests/test_github_store.py`; Actions: éxito, 142 pruebas (`48901477078`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-11 | Proteger la sincronización cuando GitHub guarda una copia pero se pierde la respuesta HTTP | `tests/test_github_store.py`; Actions: éxito, 143 pruebas (`48901592621`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-11 | Impedir combates contra jefes de otras regiones mediante botones antiguos y conservar objetivos activos | `handlers.py`, `tests/test_navigation.py`; Actions: éxito, 146 pruebas (`48901962971`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-11 | Auditar las fuentes de obtención de los 107 objetos y las probabilidades de botín de las 42 criaturas | `item_data.py`, `combat_data.py`, `quest_data.py`; revisión de fuentes: 95 objetos con fuente actual, 12 pendientes de asignar | AUDITORÍA COMPLETADA / DECISIÓN DE FUENTE PENDIENTE |
| 2026-12-11 | Evitar que restos de una restauración interrumpida o un conflicto queden ignorados en el primer arranque sin sincronización | `main.py`, `tests/test_main.py`; Actions: éxito, 147 pruebas (`48902254669`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-11 | Medir la cobertura de ranuras de equipo por región y detectar huecos de botas/mano secundaria | Catálogo y fuentes actuales: 46 objetos en Aster, 16 en Nhalor, 16 en Orveth y 17 en Vaelora | AUDITORÍA COMPLETADA / BALANCE Y FUENTES PENDIENTES |
| 2026-12-12 | Evitar personajes duplicados por mensajes repetidos y vincular el nombre al chat del menú de creación | `database.py`, `handlers.py`, `tests/test_database.py`, `tests/test_navigation.py`; Actions: éxito, 152 pruebas (`48904344048`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Recuperar combates activos que apunten a enemigos retirados del catálogo | `keyboards.py`, `handlers.py`, `tests/test_navigation.py`; Actions: éxito, 154 pruebas (`48904511553`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Versionar el esquema SQLite y rechazar bases actuales a las que les falten tablas de progreso, sin bloquear migraciones antiguas | `github_store.py`, `database.py`, `tests/test_github_store.py`, `tests/test_database.py`, `tests/test_main.py`; Actions: éxito, 158 pruebas (`48904900315`) | COMPLETADO EN CÓDIGO Y PRUEBAS / COPIA REAL AISLADA PENDIENTE |
| 2026-12-12 | Detener el arranque cuando una divergencia entre copia local y respaldo remoto requiere reconciliación manual | `main.py`, `tests/test_main.py`; Actions: éxito, 158 pruebas (`48904900315`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Mantener compatible la migración SQLite antigua y verificar que personaje, salud, inventario, banco y misiones sobrevivan | `database.py`, `github_store.py`, `tests/test_database.py`, `tests/test_github_store.py`; Actions: éxito, 160 pruebas (`48905172336`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA CON COPIA AISLADA PENDIENTE |
| 2026-12-12 | Bloquear el arranque sin sincronización si queda un conflicto entre respaldos, aunque exista una base local válida | `main.py`, `tests/test_main.py`; Actions: éxito, 160 pruebas (`48905172336`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Probar restauración, migración y republicación de una base antigua con progreso conservado mediante transporte aislado | `tests/test_github_store.py`; Actions: éxito, 161 pruebas (`48905323981`) | COMPLETADO EN CÓDIGO Y PRUEBAS / REPOSITORIO REAL PENDIENTE |
| 2026-12-12 | Verificar las columnas obligatorias del esquema versionado y rechazar tablas de progreso recortadas | `github_store.py`, `tests/test_github_store.py`; Actions: éxito, 162 pruebas (`48905637556`) | COMPLETADO EN CÓDIGO Y PRUEBAS / VALIDACIÓN REAL PENDIENTE |
| 2026-12-12 | Limpiar WAL/SHM también después de validar una base restaurada en modo WAL | `main.py`, `tests/test_main.py`; Actions: éxito, 162 pruebas (`48905637556`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Rechazar estados de combate imposibles antes de modificar ronda, salud o recompensas | `database.py`, `tests/test_combat.py`; Actions: éxito, 168 pruebas (`48905855847`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Abrir la recuperación cuando se pulsa un botón de combate antiguo cuyo enemigo fue retirado | `handlers.py`, `tests/test_navigation.py`; Actions: éxito, 169 pruebas (`48906049265`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Limpiar la sesión al comenzar otra creación y rechazar callbacks de facción sin sesión vigente | `database.py`, `handlers.py`, `tests/test_database.py`, `tests/test_navigation.py`; Actions: éxito, 173 pruebas (`48906336314`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Vincular facción, raza y clase al mensaje vigente y rechazar botones antiguos del mismo chat | `handlers.py`, `tests/test_navigation.py`; Actions: éxito, 179 pruebas (`48906774119`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Cerrar la creación incompleta al abrir un personaje propio y conservar la sesión si el callback apunta a un personaje ajeno | `handlers.py`, `tests/test_navigation.py`; Actions: éxito, 181 pruebas (`48906974676`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Reutilizar la referencia guardada al ejecutar `/start` y `/personajes` para no saturar el chat con menús nuevos | `database.py`, `handlers.py`, `tests/test_database.py`, `tests/test_navigation.py`; Actions: éxito, 186 pruebas (`48907789989`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Recuperar el menú si su mensaje fue borrado, no editable, no cambió o pertenece a otro chat | `handlers.py`, `tests/test_navigation.py`; Actions: éxito, 189 pruebas (`48908064412`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Probar el reemplazo del menú cuando Telegram ya no permite editar el mensaje guardado | `tests/test_navigation.py`; commit `4bed5208278b59354362f535ae120a27074995e2`; Actions: éxito, compilación y 190 pruebas (`48908225838`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL PENDIENTE |
| 2026-12-12 | Registrar el reporte de regeneración, las habilidades sanadoras y el mercado de comida | `ARREGLOS.md`; regeneración ya implementada en el arreglo 3.6; sanación ampliada y mercado conservados para después; maná no operativo | REGENERACIÓN: CÓDIGO/CI COMPLETADOS / TELEGRAM PENDIENTE; SANACIÓN AMPLIADA Y MERCADO: PARA DESPUÉS |
| 2026-12-12 | Mostrar la curación base, aclarar las descripciones de las 20 habilidades sanadoras y probar sus efectos | `ability_data.py`, `handlers.py`, `tests/test_combat.py`, `tests/test_navigation.py`; commits `4c1e380`, `2631856`, `8a8eb4f`, `933aa41`, `9d84b69`, `c8fc4ce`; Actions: éxito, compilación y 222 pruebas (`48969787342`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REAL EN TELEGRAM PENDIENTE |


| 2026-12-12 | Implementar regeneración de salud por tiempo transcurrido, pausarla durante combate, mostrarla en la ficha y migrar SQLite v1→v2 sin perder progreso | `database.py`, `handlers.py`, `github_store.py`, `tests/test_health_regeneration.py`, `tests/test_navigation.py`, `tests/test_database.py`; commits `93be455`, `b4f75ad`, `3804eea`, `c595d46`, `74b21fe`, `9452736`, `de660ef`, `3f1df6a`; Actions: éxito, compilación y 222 pruebas (`48969787342`) | COMPLETADO EN CÓDIGO Y PRUEBAS / VALIDACIÓN REAL TELEGRAM-RENDER PENDIENTE |
| 2026-12-12 | Conservar el bloqueo de conflicto manual si GitHub responde 404 y alinear la documentación con el esquema SQLite v2 | `github_store.py`, `tests/test_github_store.py`, `ARREGLOS.md`; commit `ccfc98f0a94e87049687d058ae49ace02171f97d`; Actions: éxito, compilación y 224 pruebas (`48973272118`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA REMOTA AISLADA REAL PENDIENTE |
| 2026-12-12 | Verificar la fórmula de recompensa de los contratos diarios en los 40 niveles y ampliar la estimación de XP/oro | `daily_quest_data.py`, `tests/test_daily_quests.py`, `ARREGLOS.md`; commit `cf0a052e7f0c295ab50bf3ff7a15c464fbfe6e4e`; Actions: éxito, compilación y 225 pruebas (`48973692258`) | AUDITORÍA Y PRUEBAS COMPLETADAS / BALANCE REAL CON JUGADORES PENDIENTE |
| 2026-12-12 | Añadir prueba real de sincronización contra un repositorio privado aislado y bloqueo de instancias atrasadas | `verify_sync_staging.py`; commit `2cf7be879af35512f703a676752ab420a46e7cd5`; Actions: éxito | HERRAMIENTA INTEGRADA / EJECUCIÓN EXTERNA PENDIENTE DE CREDENCIALES |
| 2026-12-12 | Proteger la configuración de staging para que no use el token ni el repositorio de producción | `tests/test_sync_staging.py`; commit `08de03107767051430a32a9aec9de50b391d3f77`; Actions: éxito | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-12 | Auditar automáticamente fuentes de objetos, probabilidades de botín y cobertura de ranuras por región | `tests/test_balance_audit.py`; commit `c5a4f251af5d54b4a9f8f6a198b363a82ba67049`; Actions: éxito | AUDITORÍA ESTÁTICA COMPLETADA / DECISIONES DE FUENTE Y BALANCE PENDIENTES |
| 2026-12-12 | Actualizar ambos documentos maestros con la herramienta de staging y los hallazgos de cobertura | `ARREGLOS.md`, `ARCHIVO_MAESTRO.md`; commit `1dfc28e20364e19c04f7608a4b1f3ed1342b8dc3`; Actions: éxito, compilación y 234 pruebas (`48978990151`) | COMPLETADO |
| 2026-12-12 | Caracterizar el exceso de defensa frente al daño máximo de enemigos y registrar el balance pendiente | `tests/test_balance_audit.py`; commit `9573357ecf5fc4c383ad9816c3f5278416e6ae51`; Actions: éxito, compilación y 235 pruebas (`48979409861`) | HALLAZGO REPRODUCIDO / REBALANCE PENDIENTE |
| 2026-12-12 | Añadir inspección de objetos antes de equipar, comparación con la pieza actual y totales previstos | `keyboards.py`, `handlers.py`, `tests/test_items.py`; commits `263fdf9`, `876523d`, `70d8966`; integrado y probado en la validación final | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-12 | Mostrar los atributos reales de combate en la ficha y pantalla de equipo y confirmar ataque/defensa del perfil | `combat_engine.py`, `handlers.py`, `tests/test_combat.py`, `tests/test_navigation.py`; commits `65b86c6`, `a86e222`, `5a8e985`; CI final: 240 pruebas (`48980665699`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
| 2026-12-12 | Sustituir la resta plana de defensa por mitigación decreciente y actualizar pruebas de golpes/escudos | `combat_engine.py`, `tests/test_combat.py`, `tests/test_balance_audit.py`, `tests/test_navigation.py`; commits `7cb0959`, `4080ce7`, `084ed16`, `0443948`; CI: 240 pruebas (`48980665699`) | CORREGIDO EN CÓDIGO Y PRUEBAS / BALANCE DE COMBATE COMPLETO PENDIENTE |

| 2026-12-12 | Impedir el reinicio gratuito a salud completa al iniciar combate con 0 HP y explicar la regeneración en Explorar | `database.py`, `handlers.py`, `tests/test_health_regeneration.py`, `tests/test_navigation.py`; Actions: éxito, 248 pruebas en run `48986277892` | COMPLETADO EN CÓDIGO Y PRUEBAS / TELEGRAM-RENDER PENDIENTE |
| 2026-12-12 | Crear simulación reproducible con el motor real para comparar clases, rangos de enemigos, progresión y cinco niveles de equipo | `combat_balance_simulation.py`, `tests/test_combat_balance_simulation.py`, workflow; run `48986277892`: 64.000 combates y 248 pruebas | HERRAMIENTA Y AUDITORÍA AUTOMÁTICA COMPLETADAS / BALANCE Y ADQUISICIÓN REAL DE EQUIPO PENDIENTES |
| 2026-12-12 | Explicar en la ficha que el kit inicial está en la mochila y debe equiparse antes de combatir | `combat_engine.py`, `handlers.py`, `tests/test_navigation.py`; incluido en run `48986277892` | COMPLETADO EN CÓDIGO Y PRUEBAS / VALIDACIÓN MANUAL PENDIENTE |
| 2026-12-12 | Mostrar estadísticas y guía de equipamiento al recibir una recompensa de misión o un drop | `handlers.py`, `tests/test_navigation.py`; commit `d915483e2b6568bb7d051027fe521e1428a3fcdf`; Actions: éxito, 250 pruebas (`48986873153`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA MANUAL TELEGRAM PENDIENTE |

| 2026-12-12 | Integrar el historial de cuentas y los comandos administrativos protegidos | PR #23 y PR #25 fusionadas en `main`; commit de revisión `315b7a6f9e4638152c907eaf01812daf5bac0287`; run `48995235482`: compileall, 265 pruebas y simulación de 76.800 combates | INTEGRADO EN MAIN / VALIDACIÓN AUTOMÁTICA SUPERADA / TELEGRAM-RENDER PENDIENTE |
| 2026-12-12 | Reconciliar `ARREGLOS.md` con el estado real después de PR #23 y PR #25 | Esta actualización documental en rama `docs/reconcile-arreglos-post-pr23-pr25`; CI se ejecutará en la PR | DOCUMENTACIÓN ACTUALIZADA / CI PENDIENTE |

| 2026-12-12 | Exigir confirmación explícita de `private=true` y `permissions.push=true` antes de cualquier prueba de sincronización aislada | PR #27; 272 pruebas superadas en su CI; validación integrada posterior: 273 pruebas en run `49010532171` | INTEGRADO EN MAIN / FAIL-CLOSED PROBADO |
| 2026-12-12 | Restringir los comandos administrativos al chat privado del bot para impedir fugas de datos en grupos | PR #28; prueba de regresión añadida; validación integrada de `main`: 273 pruebas en run `49010532171` | INTEGRADO EN MAIN / PROTECCIÓN PROBADA |
| 2026-12-13 | Asignar fuente de botín a los 12 objetos huérfanos y dejar la auditoría de cobertura en cero pendientes | `combat_data.py`, `tests/test_balance_audit.py`, `ARREGLOS.md`; commits `6c2d388` y `e17dfeb`; Actions: éxito, compileall, **274 pruebas** y simulación de 76.800 combates (`49166826547`) | COMPLETADO EN CÓDIGO Y PRUEBAS / PRUEBA EN TELEGRAM PENDIENTE |
| 2026-12-13 | Medir la duración de los combates de todas las batallas por clase, equipo y rango de enemigo e imprimirla en el informe | `combat_balance_simulation.py`, `tests/test_combat_balance_simulation.py`, `ARREGLOS.md`; commit `a9d6c50`; Actions: éxito (`49166826547`) | COMPLETADO EN CÓDIGO Y PRUEBAS |
**Última revisión registrada en esta tabla histórica:** 2026-12-13. La reconciliación vigente está al principio del documento y al final del registro.
**Estado general de la fase:** en curso.  
**Siguiente tarea:** las PR #23 (registro/historial), #25 (equipo y administración), #26 (documentación), #27 (permiso de escritura de staging fail-closed) y #28 (comandos administrativos solo en chat privado) ya están fusionadas en `main`. Actualización del 2026-12-13: los doce objetos que no tenían fuente ya se obtienen como botín de nueve criaturas de Aster y la simulación mide la duración de los combates por clase y rango de enemigo. Siguen pendientes las comprobaciones reales en Telegram/Render: regeneración y pausa durante combate; historia y menú persistentes; equipo inicial, mochila, banco, inspección/equipamiento y recompensas; habilidades y talentos; y los comandos administrativos desde chat privado. La variable `ADMIN_TELEGRAM_IDS` sigue pendiente de configurar y verificar en Render. También falta ejecutar `python verify_sync_staging.py` con repositorio privado y credenciales independientes, además de revisar con partidas reales el balance y las ranuras incompletas de Nhalor/Orveth (botas y mano secundaria). La simulación señala que el kit inicial cae a 0% de victorias en los perfiles de nivel 25–40, mientras que el perfil que equipa todas las recompensas de misión alcanza 100%; este último es teórico y presupone completar y equipar toda la campaña. No cambiar estadísticas ni recompensas hasta validar el recorrido real. No se ha modificado la base real ni activado ningún rol. Nota histórica superada: la tienda/mercado y el simulador de mazmorras se integraron después en `main`; ver el estado reconciliado del 2026-12-16.


---

| 2026-12-15 | Excluir comandos del receptor de nombres, evitar curación completa tras derrota, limitar drops simulados a la región actual y robustecer la recuperación de menús antiguos | `handlers.py`, `database.py`, `combat_balance_simulation.py`, pruebas de navegación/combate/simulación; commits `b25f647`, `f20a396`, `d18cee1`, `1b66191`, `249a1f7`, `137f9ad`, `4ac988d`, `50750c2`, `c248b36` | CORRECCIONES INTEGRADAS EN MAIN / CI PENDIENTE / TELEGRAM-RENDER PENDIENTE |

| 2026-12-15 | Corregir filtros de comandos, regeneración tras derrota, referencias de menús reemplazados y fuentes de botín de la simulación; añadir regresiones | Commit integrado `93a1740b659b270f571787695d4aee5892793bbe`; GitHub Actions run `49531007530`: compileall, **278 pruebas** y **76.800 combates simulados**, todo correcto | CORRECCIONES DE CÓDIGO Y CI COMPLETADAS / TELEGRAM-RENDER Y BALANCE CON JUGADORES PENDIENTES |

| 2026-12-15 | Recuperación del menú de creación ante errores de edición, ajuste de balance del Juramentado y compatibilidad del Procfile web/worker | Commit de código `85b12255d56cea356b45cb66bdd54070a174243b`; Actions run `49532609834`: compileall, **286 pruebas** y **76.800 combates simulados**, todo correcto | CÓDIGO Y CI COMPLETADOS / TELEGRAM Y RENDER REALES PENDIENTES |

## 2026-12-12 — Registro histórico e informes completos de cuentas
**Estado: INTEGRADO EN `main` MEDIANTE PR #23 / 265 PRUEBAS EN CI / DESPLIEGUE Y MIGRACIÓN DE PRODUCCIÓN PENDIENTES**

- Se conserva `users` como registro maestro de cuentas; no se crea una segunda identidad ni se duplica la información personal.
- Se añade `account_activity`, con índices por cuenta/fecha y personaje/fecha.
- Triggers SQLite registran altas y actividad de cuentas, creación y progresión de personajes, cambios de estadísticas, inventario, banco, equipo, misiones, encargos diarios, talentos y estados de combate. Los accesos se limitan a un evento por cambio de día para no guardar una fila por cada mensaje; también se registra el inicio de encargos diarios y la reapertura de un combate.
- `GameDatabase.get_accounts_report()` devuelve un informe por cuenta con sus personajes y los datos actuales de nivel, XP, oro, ubicación, salud/atributos, mochila, banco, equipo, misiones, talentos, combates e historial reciente.
- `GameDatabase.get_account_activity()` permite consultar el historial cronológico de una cuenta.
- La migración sube el esquema a v3 y no reemplaza ni reinicia la base existente. El validador exige `account_activity` para v3, y conserva conjuntos de columnas separados para aceptar copias v1/v2 antiguas y migrarlas de forma aditiva.
- Las pruebas cubren el informe y el historial, la limitación de eventos de actividad, encargos diarios, reinicio de combates y validación estricta v3 con compatibilidad de copias v2.
- GitHub Actions run `48993281455` superó `compileall`, **255 pruebas** y la simulación de balance. La validación posterior en `main`, commit `315b7a6f9e4638152c907eaf01812daf5bac0287`, run `48995235482`, volvió a superar compilación y **265 pruebas**; también completó la simulación de **76.800 combates**. La ejecución validó el rechazo de copias v3 incompletas y la migración v2→v3 en pruebas aisladas.
- La PR #23 está fusionada en `main` y la comparación de equipo/administración quedó integrada mediante PR #25. Esto confirma integración de código, no despliegue: no se ha actualizado Render ni migrado la SQLite real. El último informe inspeccionó solo una copia disponible de `GAME-ANK-DATA`; su esquema de producción observado era v2. La migración v2→v3 debe probarse primero en el repositorio privado de staging, antes de cualquier despliegue o escritura en la base real.

- Se generó el informe real de la última copia disponible: **5 cuentas y 5 personajes**. La lectura fue de solo lectura, con `quick_check=ok`; el archivo de producción sigue en esquema v2. Fuente: commit SQLite `471b8e8e00111dfa01ede9031a701f12dd4695cc`, SHA-256 `9f207d82eea23b24ccbbf613a5fd335555d7d6fb5a6afe8601e1ecc9f74e6bc3`. El informe detallado se entregó fuera del repositorio para no publicar los ID de Telegram ni el inventario de jugadores.
- Se eliminó el workflow temporal de lectura del repositorio privado después de la extracción; se verificó que el YAML ya no existe y que el archivo `kame_ank.sqlite3` conserva el mismo último commit de sincronización.
- El propietario confirmó qué cuenta le pertenece. Por privacidad, el ID exacto no se publica en este repositorio. El código de administración está integrado y usa únicamente IDs numéricos; la activación real requiere configurar el ID confirmado en `ADMIN_TELEGRAM_IDS` dentro de Render y probar el acceso desde Telegram frente a una cuenta normal. No hay evidencia de que esa variable se haya configurado, no se afirma que el rol esté activo y no se modificó la base SQLite real.


| 2026-12-16 | Implementar gremios con invitaciones de amigos, límite de 30 miembros, rangos, permisos, transferencia de liderazgo y chat persistente | Rama `feature/progression-dungeons-market-social`; `community_systems.py`, `handlers.py`, SQLite v5 y pruebas de gremios | IMPLEMENTADO EN RAMA / CI Y PRUEBAS REALES PENDIENTES |

| 2026-12-16 | Añadir chat privado y roles de grupo; acotar historial y validar tablas SQLite v5 | `community_systems.py`, `handlers.py`, `github_store.py`, `tests/test_community_systems.py`, `tests/test_github_store.py`; commit `62dd8c2` y documentación posterior | IMPLEMENTADO EN RAMA / CI V5 PENDIENTE |

| 2026-12-16 | Validación integral de gremios, chats de grupo y gremio, roles y migración SQLite v5 | GitHub Actions run `49780013773`, commit `b2e7b941c0633ee2650271b9c158a31b9ce78d58`: compileall correcto, **320 pruebas aprobadas**, simulación de balance correcta | CI COMPLETADO / PRUEBAS FUNCIONALES EN TELEGRAM Y RENDER PENDIENTES |


## 2026-12-16 — Interfaz de gremios mediante botones

- Se añadió **🤝 Comunidad** a la ficha del personaje y **🏰 Gremios** dentro de esa pantalla.
- El menú de gremio permite crear mediante una respuesta guiada, aceptar invitaciones, invitar amigos, consultar miembros, gestionar rangos y expulsiones según permisos, abrir el chat privado, consultar historial y abandonar con confirmación.
- Los menús y las pantallas de resultado se editan en el mismo mensaje siempre que la operación no requiera escribir un nombre o un mensaje; esos dos campos usan una respuesta guiada y restauran la pantalla principal.
- Las operaciones vuelven a validar propiedad del personaje y permisos mediante los servicios existentes; no se cambia el esquema SQLite ni se accede a la base de datos de producción.
- **Estado:** implementación en rama feature/guild-buttons-ui; pendiente de CI y de prueba funcional real en Telegram.


## 2026-12-16 — Corrección del flujo de búsqueda y unión a gremios

- Se añadió un directorio de gremios activos con plazas disponibles, paginación y búsqueda por nombre.
- Los jugadores sin gremio pueden abrir **Buscar gremio**, consultar miembros actuales y usar **Unirme**; el servicio valida propietario del personaje, una sola membresía por cuenta y límite de 30 miembros dentro de una transacción.
- Se corrigió el mensaje de creación/chat: los metadatos de enrutamiento ya no se envían como texto legible. El marcador se codifica con caracteres Unicode invisibles y se decodifica al recibir la respuesta.
- Se agregaron pruebas para búsqueda, unión, permisos de cuenta, teclado de directorio y ocultación del marcador.
- **Estado:** cambios aislados en `fix/guild-discovery-hidden-prompts`; CI de Pull Request pendiente. No se ha modificado `main` ni la base de datos de producción.


## 2026-12-16 — Reparación del envío del nombre del gremio

- Se detectó que el flujo dependía exclusivamente de que Telegram devolviera `reply_to_message` con el marcador oculto. Si el cliente no conservaba esa referencia, el texto del jugador no llegaba al flujo de creación y no había respuesta.
- Se añadió un estado pendiente temporal por cuenta (10 minutos) en SQLite, con acción, personaje y mensaje de menú. El nombre se procesa aunque el jugador lo envíe como mensaje normal, sin responder al prompt.
- Se conserva la ruta por respuesta guiada cuando Telegram sí entrega la referencia. El estado pendiente se consume al procesar la entrada.
- Se agregó una prueba que envía el nombre sin `reply_to_message`.
- **Estado:** parche aislado en `fix/guild-create-no-reply-fallback`; pendiente de pruebas e integración.


---

## 2026-12-16 — Reconciliación de gremios y ampliación de Comunidad

- PR #36 integró en `main` el directorio público de gremios, búsqueda, unión por botones, límite de 30 miembros y ocultación de metadatos internos.
- PR #37 integró en `main` el estado pendiente temporal para procesar el nombre del gremio aunque Telegram no entregue `reply_to_message`. La CI reportó 333 pruebas aprobadas en esa integración.
- La documentación histórica anterior que indicaba que esas dos PR seguían pendientes queda reemplazada por este registro: ambas están integradas en `main`; falta validación manual posterior en Telegram/Render.
- PR #38 integró en `main` la ampliación de **Comunidad** con menús de Amigos, Referidos y Eventos. Amigos: solicitudes y aceptación con botones; Referidos: código propio y registro sin comandos, manteniendo la recompensa existente de 100 monedas al llegar el primer personaje del referido a nivel 5.
- Se añade agenda de eventos con fecha/hora almacenada en UTC, descripción, rango de nivel, aforo, inscripción única por cuenta y cierre de inscripciones. La publicación/cierre queda restringida a `ADMIN_TELEGRAM_IDS`.
- Comando administrativo propuesto: `/evento crear | Título | Descripción | 2026-12-20T20:00:00-05:00 | nivel mínimo | nivel máximo | plazas`; cierre: `/evento cerrar | ID`. La fecha exige zona horaria explícita.
- **Estado de PR #38:** fusionada en `main` el 2026-12-16 mediante commit `7b2823a`; GitHub Actions run `49793718560` aprobó compilación, **337 pruebas** y simulación de balance.
- **Pendiente:** validar el menú social y las inscripciones con cuentas reales; comprobar que `ADMIN_TELEGRAM_IDS` esté configurado antes de publicar eventos; después añadir avisos automáticos, asistencia y recompensas de eventos. No se modificó la base privada de jugadores durante la implementación.


---

## 2026-12-16 — Reconciliación documental del estado

- Se contrastaron `ARCHIVO_MAESTRO.md`, `ARREGLOS.md`, `README.md`, el código de `main` (`267bc43`) y las PR abiertas.
- Se actualizó el encabezado: ya no se usa el avance histórico de 82% ni la cifra de 290 pruebas como estado actual. La referencia vigente es `main` con 337 pruebas automáticas superadas.
- Mazmorras, simulador, mercado, amigos, referidos, grupos, gremios, chats y eventos se registran como integrados en `main`, no como trabajo en rama.
- No se afirma despliegue en Render ni validación real en Telegram: ambos siguen pendientes de comprobar.
- Las PR #17 y #22 permanecen abiertas y con conflictos; deben compararse con `main` antes de rescatar, rebasar o cerrar cualquier parte.
- No se modificó código, base de datos de producción ni `GAME-ANK-DATA` en esta reconciliación.

- **Corrección de momento de recompensas (rescate de PR #22, 2026-12-16):** el perfil `recompensas_mision` ya no incluye equipo de misiones desbloqueadas en el mismo nivel; representa el equipo garantizado al empezar el nivel. Nueva corrida de 76.800 combates: sin equipo 43,50%; kit inicial 48,95%; recompensas de misión 100%; tres mejores piezas 92,24%; seis mejores piezas 100%; conjunto completo 100%. El 100% persiste incluso con la cota conservadora, pero sigue siendo un perfil teórico que supone completar y equipar la cadena; no sustituye medición con jugadores. Las cifras anteriores a esta corrección quedan como historial.

- **Rescate de PR #17 (2026-12-16):** la centralización XP ya estaba integrada y superada en `main`; se rescataron solo las constantes de crecimiento compartidas, `total_xp_to_reach_level()` con la curva vigente (nivel 40 = 202.919 XP acumulados), aserciones de crecimiento en contratos diarios y la preservación de personajes legados por encima del límite 40. No se adoptó el límite 60 ni la API antigua de la PR.

---

## 2026-12-16 — Registro por Gmail, Configuración y preparación del reinicio total

- **Orden del propietario:** registro de cuenta por Gmail verificado (para evitar 30–40 cuentas con correos inventados) y parte de configuraciones para gestión de cuenta (cambiar contraseña y demás). Después, decisión mayor confirmada expresamente tras explicarle que no tiene vuelta atrás: **reinicio total de la base/personajes y desvincular Telegram por completo**, en orden seguro: primero Gmail + Configuración en vivo; copia privada de la base actual; el propietario se registra con su Gmail y queda Owner en la base nueva; solo entonces reiniciar la base y apagar Telegram.
- **Implementado (esquema v9 aditivo):** `account_credentials` + `email_codes` + `web_sessions.user_agent`; registro solo Gmail/Googlemail con código de 6 números (15 min, un solo uso, 5 intentos, reenvío con espera y tope por hora), forma canónica sin puntos ni `+sufijo` para una cuenta por Gmail, desechables rechazados, contraseñas scrypt con sal, bloqueo de login tras 5 fallos, límites por IP en la API. Cuenta solo-Gmail con ID interno negativo invisible que crea personaje y juega en la app; enlace de Gmail a cuenta Telegram sin duplicar; cambio de correo verificado; recuperación por código; Configuración en la app (Más → Configuración) con sesiones activas y cierre, enlace/desvinculación de Telegram y Gmail con confirmación (fusión solo si el Telegram está vacío; desvincular Telegram exige Gmail verificado). Comando puente `/configuracion` en el bot. Sin borrado de cuenta en esta entrega.
- **Owner sin Telegram:** variable privada `OWNER_EMAIL`; solo la cuenta cuyo Gmail verificado coincide actúa como owner (etiqueta 👑 y excepción ANK), además del rango persistido. `ADMIN_TELEGRAM_IDS` sigue como puente temporal hasta el reinicio.
- **SMTP:** envío por variables privadas de Render (`SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USER`, `SMTP_PASSWORD` = contraseña de aplicación de Google, `SMTP_FROM` opcional). Sin configurar, el registro dice «en preparación» y la entrada por código del bot sigue igual; ningún código se muestra en pantalla ni en logs.
- **Reinicio preparado, no ejecutado:** `reset_preparation.py` archiva la base actual (copia consistente validada) y construye la base limpia conservando solo la credencial del propietario como Owner, probado con bases sintéticas; la fase de producción exige frase de confirmación exacta, publica primero `archive/pre-reset-*.sqlite3` en el repo privado de datos y después la base limpia, y se niega si el Gmail del propietario no está verificado. `GAME_ANK_TELEGRAM_DISABLED=1` deja el proceso sirviendo solo app/API (sin polling, sin exigir `BOT_TOKEN`, entrada por código del bot rechazada). **No se borró nada de producción en esta entrega.**
- **Pruebas:** 443 en verde (12 nuevas de correo/configuración/reinicio en `tests/test_email_accounts.py`, ensayo de staging v1–v9). Falta: paso del propietario (SMTP + `OWNER_EMAIL` en Render y registrarse), validación con usuarios reales y, solo después, ejecutar archivo → reinicio → despliegue sin Telegram verificando `/health` y `/app`.

## 2026-12-16 — Acceso a la app sin código del bot y cuenta existente intacta

- Orden del propietario: quitar el código del bot de la app; «crear cuenta» y «entrar» no hacían nada; si la cuenta ya existe, no permitir crearla ni borrar la que ya tienes.
- Causa: sin variables SMTP en Render, la app escondía los formularios de correo y solo dejaba el texto «en preparación» y la vía del bot, así que los botones parecían no hacer nada (y entrar con cuenta existente también estaba escondido). Además, re-registrar un correo con registro pendiente sobrescribía su contraseña.
- Arreglo: solo Entrar/Crear cuenta por Gmail, formularios siempre visibles, avisos grandes en pantalla con carga y validación, aviso claro de activación sin SMTP, y rechazo 409 sin tocar la cuenta existente en cualquier estado. Pruebas de regresión en `tests/test_email_accounts.py`.

## 2026-12-16 — Paginación completa de la app (orden del propietario)

- Orden: «paginación completa en la aplicación: el inicio, el registro de cuenta tiene que ser página, la creación de personajes, la facción, elegir la raza y la clase; la raza tendrá una historia y las clases tendrán una explicación, como es una pantalla de un teléfono y podemos meter más información».
- **Cada paso, su página** en la PWA: `#/bienvenida` (portada: qué es GAME ANK, historia de Ankara, facciones y accesos), `#/entrar` y `#/registro` como páginas propias (con `#/verificar` y `#/recuperar` para los códigos), y creación de personaje en 4 páginas: `#/crear` facción (lema, descripción, historia y camino de cada una), `#/crear/raza` (solo razas de la facción, cada una con **historia**, talento y clases compatibles), `#/crear/clase` (solo clases compatibles, cada una con **explicación**, cómo se juega y rol en grupo) y `#/crear/nombre` (nombre y resumen antes de crear). Indicador «Paso N de 4», tarjetas tocables con selección visible y botón atrás en cada paso sin perder lo elegido (selección en memoria + `sessionStorage` si la página se recarga; entrar a un paso sin el anterior redirige al paso que falta).
- **Contenido:** `creation_content.py` añade historia de las 2 facciones y las 14 razas y explicación de las 10 clases, en el tono de `LORE_DEL_MUNDO.md`, sin cambiar nombres, compatibilidades ni valores del catálogo provisional; `creation_catalog()` los sirve sin mutar `game_data`. Sin arte de raza/clase todavía: icono y tarjeta cuidada, sin huecos rotos (el arte por ID sigue preparado).
- **Sin romper nada:** el servidor sigue validando facción/raza/clase compatibles, nombre y ANK reservado solo para la cuenta owner (Frank no se bloquea); cuentas y personajes intactos; sin cambio de esquema; no se ejecutó el reinicio ni se borraron datos; sin vía de código del bot en la app; entrar/crear cuenta responden siempre con aviso claro aunque falte SMTP y una cuenta existente no se puede recrear ni se toca.
- **Pruebas:** 7 nuevas en `tests/test_creation_pages.py` (historia/explicación completas, páginas por paso servidas, incompatibilidad rechazada, ANK reservado, flujo HTTP de catálogo y creación); suite completa **452 en verde**. Estado: implementado y probado automáticamente; integración en `main`, despliegue en Render y validación real en teléfono se confirman al fusionar y comprobar `/health` y `/app`.

## 2026-12-16 — Ficha de objeto y página Mi equipo (orden del propietario)

- Ficha de objeto tipo hoja desplegable desde abajo al tocar cualquier ítem (mochila, banco, mercado, equipo puesto): nombre por rareza, tipo y ranura, ataque/defensa, atributos, nivel requerido, comparación con lo equipado, historia, valor y acciones con confirmación donde ya existía. Diseño propio inspirado solo en el patrón clásico de usabilidad.
- Nueva página `#/equipo`: ranuras a izquierda y derecha, retrato de clase con fondo blanco en el centro, atributos desglosados debajo, huecos vacíos que llevan a la mochila.
- Generadas y registradas las 10 imágenes de clase (`assets/classes/*.webp.b64`, 34–63 KB), visibles en Mi equipo y al elegir clase.
- Pruebas: 4 nuevas en `tests/test_item_card_equipment.py`; suite completa en verde. Sin cambio de esquema ni datos tocados; despliegue a confirmar en `/health` y `/app` tras fusionar.

## 2026-12-16 — Retratos de clase como nivel 1 (corrección del propietario)

- El Duelista parecía nivel 60; el propietario pidió que parezcan nivel 1. Regenerados los 10 retratos de clase: ropa sencilla y gastada, arma básica, sin épica ni brillos, fondo blanco, ligeros. Solo cambian los archivos de arte.

## 2026-12-16 — Owner concedido por huella del correo (orden del propietario)

- El propietario no podía usar ANK en su nombre: la reserva funcionaba pero su cuenta no constaba como Owner y no puede poner variables en Render. Ahora el código guarda solo la huella SHA-256 con sal de su correo canónico (`OWNER_EMAIL_HASH`), sin el correo en claro en el repo; al entrar o cargar la cuenta, `ensure_owner_grant` persiste `owner` una vez, auditado e idempotente. Correo distinto no recibe nada; variantes del mismo buzón son la misma cuenta protegida por registro único.
- Pruebas: 3 nuevas en `tests/test_owner_email_grant.py`; suite completa **473 en verde**. Sin esquema nuevo ni datos borrados; se materializa cuando vuelva a entrar.

## 2026-12-16 — Mejoras visuales prioridad alta, bloque 1

- Barra inferior alineada y oculta sin personaje; iconos SVG propios consistentes; retratos con degradado oscuro y hueco reservado; cabecera sincronizada por una sola fuente de estado; portada con arte y colores de facción; creación compacta (facción con «Leer su historia», razas comparables, clases con barras de perfil, Continuar fijo). Caché v6. Sin esquema ni valores tocados; pruebas en `tests/test_visual_high_priority.py`.

## 2026-12-16 — Mejoras visuales prioridad alta, bloque 2

- Inicio con retrato, XP visible y rejilla sin huecos; mochila con iconos por objeto, filtros, contador y banco explicado; explorar con zona, nivel y recompensas; combate con retratos enfrentados, daño flotante, rejilla de habilidades e historial; cabecera sincronizada con el combate. Caché v7, sin esquema ni valores tocados.

## 2026-12-16 — Navegación, atajos e insignias

- Barra inferior por frecuencia con Explorar en el centro e insignias (misiones listas; en Más, amigos/eventos/grupo/gremio pendientes). Inicio con panel «Hoy», 4 atajos y accesos agrupados Jugar/Tu héroe/Comunidad. Más agrupado Aventura/Comunidad/Tu cuenta con iconos propios y salir discreto.
- Prioridad media que encajó: esqueleto de carga, estados vacíos diseñados, ojo de contraseña y validación en vivo, aviso beta pequeño, referido con Copiar, Propietario plegado/oculto con rango, contraste y espacio inferior. Caché v8, sin esquema ni valores tocados; reinicio cancelado por el propietario, sin datos borrados.

## 2026-12-17 — Profesiones por fases (diseño aprobado por el propietario)

- Fase A recolección: Minería/Herboristería con 32 nodos (4 por profesión y región), cargas compartidas, reaparición 8–15 min, tirada con manos vacías/poco común/raro, enfriamiento 25 s; Desuello tras victoria (un cadáver, 10 min). Sin XP de personaje.
- Fase B fabricación: Herrería, Peletería, Alquimia y Joyería, 16 recetas por profesión en 4 tramos con colores de habilidad, equipo por debajo del épico de mazmorra, consumibles (pociones/elixires/afilar/parches/gemas) con beneficio temporal aplicado en combate y mazmorra, pieza ligada al fabricante en Maestro no vendible en mercado.
- Fase C Cocina gratuita (no ocupa hueco), herramientas mejores como sumidero de oro, página de Profesiones en la app (Más → Profesiones), recolección y Despellejar en Explorar, filtros Materiales/Consumibles y botón Usar en Mochila, `/profesiones` en Telegram. Caché v12.
- Esquema 10 aditivo (`character_professions`, `profession_node_state`, `character_buffs`, `character_skinning`), respaldo v10 validado y v9 migrable. Simulación de curva: ~645 acciones, ~9 h activas 1–300. Suite completa en verde con 10 pruebas nuevas de profesiones.

## 2026-12-17 — Profesiones desde nivel 1 y más bestias para Desuello

- Orden del propietario: profesión a aprender desde nivel 1 (las dos, gratis; Cocina sigue gratis) y más enemigos tipo lobo para Desuello, con qué animal da qué recurso.
- 16 bestias normales nuevas (4 por región, niveles 1–39 repartidos) con recurso propio de Desuello; en total 31 bestias despellejables con recurso principal, común y raro regionales y carne según el animal. Solo bestias: humanoides y jefes ya no se despellejan.
- Guía de Desuello en la página de Profesiones, chip de recurso en Explorar y cadáver con animal/recurso. Receta extra por tramo en Peletería y Cocina usando recursos de bestia.
- Sin migración (esquema 10), caché v13, suite completa en verde.

## 2026-12-18 — Caída de Render: respaldo de más de 1 MB no se podía descargar

- Síntoma: el servicio entraba en crash loop al arrancar con «GitHub devolvió el archivo sin contenido; no se reemplaza la base local». Causa: `kame_ank.sqlite3` superó 1 MB (1.376.256 bytes) y la Contents API de GitHub devuelve `encoding: none` y `content` vacío para archivos mayores de 1 MB.
- Arreglo en `github_store.py`: si `content` viene vacío pero el archivo remoto tiene tamaño y SHA, se descarga por Git Blobs API (`/repos/{repo}/git/blobs/{sha}`, hasta 100 MB), se valida como SQLite sano y recién entonces se restaura. Las publicaciones (`push`) no cambian. Pruebas nuevas en `tests/test_github_store.py` (blob válido > 1 MB y blob inválido que no crea base local).
- Commit `0809d9a`; CI «Tests» en verde y `/health` público responde 200 con `commit: 0809d9a…` y `schema_version: 10`. El respaldo remoto se validó manualmente (esquema 10, 53 cuentas, 47 personajes). Datos intactos.

## 2026-12-18 — Profesiones más claras de cara al jugador

- Telegram: botón «🛠️ Profesiones» en el menú del personaje (callback `prof:open`), `/profesiones` añadido a `/ayuda`, y resumen reescrito con rangos/costes, estado de los puntos de recolección, cadáver pendiente (aunque no se tenga Desuello), bonos activos y una explicación de dónde se juega (app → Más → Profesiones, consumibles en Mochila).
- App web: página Profesiones con bloque «Cómo funciona» en 3 pasos y leyenda de colores; cada receta muestra ahora su producto (ataque/defensa) y el efecto del consumible, materiales que faltan marcados con ⚠️ y habilidad requerida; los nodos muestran color de subida de habilidad, cargas y minutos de espera al agotarse; se muestra la herramienta actual (nivel/3) y la pista del coste para subir de rango; los bonos activos aparecen en Profesiones y Explorar; al derrotar una bestia sin Desuello, Explorar y Profesiones invitan a aprenderlo (botón directo).
- Vista ampliada en `profession_system.py` (`effect_summary`, `active_buff_summary`, datos de producto/nodo/herramienta) y `explore_view` con bonos activos. Caché del service worker v14. Pruebas nuevas en `tests/test_professions.py` y `tests/test_player_ux.py`; suite local 506 superadas (4 fallos preexistentes solo de Windows: bloqueo de temporales y lectura sin `encoding` en pruebas antiguas). Commit `2fc5738`; CI «Tests» en verde y `/health` público confirmado en `2ba03e3` con `schema_version: 10`.

## 2026-12-18 - Mercado NPC y gremios con niveles, banco y eventos

- **Mercado NPC:** cuatro comerciantes (`armera`, `boticario`, `joyera`, `anticuario`) compran cualquier objeto vendible de la mochila al instante; tasa base 58-62% del valor del objeto, bonus de 18-26% si coincide su rareza favorita. Los objetos ligados al creador (`bound_to_crafter`) siguen sin poder venderse. Límite diario de 100 unidades por personaje y día UTC. Pedidos diarios deterministas (4 por día, 2-6 unidades, +10-40% sobre valor base) con seguimiento de unidades vendidas y caducidad; los pedidos pagan más y el gremio nivel 4+ suma +5% en ventas NPC. Visible en la app (página Mercado: pedidos, comerciantes, venta directa desde la mochila) y en Telegram (`/npc`, `/vender_npc ID CANTIDAD [COMERCIANTE]` y botón «Mercado NPC»).
- **Gremios ampliados:** nivel y XP de gremio (contribuciones de oro: 10 de oro = 1 XP; objetos: valor/10 XP), niveles con bonos (plazas de miembro 30 + 5 por nivel hasta 60; +5% oro en eventos por nivel desde nivel 2; +5% en ventas NPC desde nivel 4), aviso del gremio, banco de oro e objetos con historial de movimientos y retiro solo para líder/oficial, y aportes por miembro. Ranking de gremios por nivel/XP/miembros.
- **Eventos de gremio:** líderes y oficiales crean hasta 3 eventos activos de tipo donación (100-1.000.000 de oro) o mazmorra (1-50 completadas en grupo), eligen duración 1-168 h y descripción; los miembros se apuntan y el progreso se reparte entre los eventos activos del tipo. Al completarse se reparte oro automáticamente a los participantes apuntados (con bonus por nivel del gremio) y se suma XP de gremio; las mazmorras completadas avanzan los eventos de tipo `dungeon` desde `save_dungeon_run`. Cancelables por líder/oficial. Visible en la app (página Gremio: nivel/XP/bonos, aviso, eventos, banco, movimientos, aportes y ranking; caché v15) y en Telegram (`/gremio` ampliado, `/banco_gremio`, `/donar_gremio`, `/donar_objeto`, `/retirar_gremio`, `/retirar_objeto`, `/aviso_gremio`, `/eventos_gremio`, `/evento_gremio`, `/apuntar_evento`, `/cancelar_evento`, `/ranking_gremios` y botones Banco/Eventos).
- **Esquema v11 aditivo:** columnas `notice`, `level`, `xp`, `bank_gold` en `game_guilds` (migradas con `PRAGMA table_info`); tablas `market_npc_orders`, `market_npc_sales`, `game_guild_contributions`, `game_guild_bank_items`, `game_guild_bank_log`, `game_guild_events`, `game_guild_event_participants`. `SCHEMA_VERSION=11` en `database.py`, `CURRENT_DB_SCHEMA_VERSION=11` y `SCHEMA_V11_REQUIRED_COLUMNS` en `github_store.py`; respaldos v1-v10 siguen validándose.
- **Pruebas:** nuevas de mercado NPC (precio, pedidos, límite diario, objetos ligados), gremio (niveles, banco, permisos, aviso), eventos de donación/mazmorra y servicios web; suite local 512 superadas y los 4 fallos preexistentes solo de Windows (bloqueo de temporales y lectura sin `encoding` en pruebas antiguas). Commit `51dff11`; CI «Tests» en verde y `/health` de Render confirmado en `ca75a6f` con `schema_version: 11`.


## 2026-12-18 — Posada y farmeo individual de profesiones

- **COMPLETADO EN main:** PR #73 fusionada en `0f315d5` (commit completo `0f315d565eb9648d88ca490cdc5664db8d0e0317`).
- Farmeo: las cargas y la reaparición de cada punto son individuales por personaje. La migración conserva el agotamiento global previo como estado inicial de personajes que ya tenían esa profesión; la tabla antigua no se elimina.
- Recolección y Desuello: nodos y cadáveres válidos entregan siempre recursos comunes; habilidad y herramienta mejoran la posibilidad de materiales poco comunes/raros.
- Gasto de oro: Posada del Refugio en Explorar, cura toda la salud fuera de combate por 5 de oro por nivel (mínimo 10). No reemplaza las pociones de Alquimia. Sin oro suficiente no se concede la cura. Las mejoras de herramienta cuestan 100/500/2.000 oro y los ascensos de rango 50/200/800 oro.
- Caché PWA elevada a v16.
- **Pruebas:** GitHub Actions «Tests» en verde: compilación, 526 pruebas y simulación de balance superadas (run 50344871145).
- **Render:** código integrado en `main` y listo para que el servicio vinculado a esa rama lo lea. Falta confirmar en Render que el despliegue terminó y que `/health` informa el commit nuevo. No se ha modificado manualmente la DB ni los datos de producción.

## 2026-12-18 — Rediseño visual medieval, bloque 1 (rama de revisión)

- Rama aislada: `ui/medieval-redesign`, creada desde `main` en `b8770c2`. No se modifica `main`, la base de datos ni los datos de jugadores.
- Se establece el lenguaje visual inicial: noche/ hierro azulado, cuero y oro envejecido, texto claro tipo pergamino; tipografía serif para títulos y sans-serif legible para el contenido; superficies con profundidad, bordes metálicos y botones con jerarquía primaria/secundaria/destructiva.
- Se refuerza la cabecera y la navegación inferior, el retrato del héroe, los paneles de Hoy, accesos, zona, enemigos, equipo, objetos, filtros, formularios, fichas emergentes y notificaciones.
- Se da tratamiento propio a contratos/misiones, ofertas y pedidos NPC, comerciantes, sala/banco de gremio, pestañas de amigos, solicitudes, referidos y chat. Se completan los iconos SVG de búsqueda, grupo de usuarios y chat que antes caían al icono genérico.
- El router añade únicamente `data-page` al documento para permitir acentos visuales específicos por módulo. No cambia rutas, peticiones API, reglas, precios, progresión ni permisos.
- El tema del navegador acompaña la nueva paleta y la caché PWA pasa a `game-ank-shell-v17` para que el teléfono pueda obtener los nuevos estilos.
- Estado: **primer bloque visual preparado en rama**, pendiente de CI y revisión visual real en tamaños de teléfono. La prueba de caché se actualizó para esperar v17. No se ha fusionado ni desplegado en Render.

### Segundo pase visual — coherencia global y móvil

- Se unifican los títulos principales de las pantallas para que compartan jerarquía, ornamento y escala.
- Se refuerzan navegación inferior, estado activo, zonas seguras de Android, áreas táctiles, foco de teclado, estados vacíos y adaptación a pantallas estrechas y a orientación horizontal.
- Se añaden acentos visuales específicos para personajes, creación, mochila, equipo, exploración, mazmorras, eventos, profesiones, administración y configuración.
- Se conserva el contenido y las acciones existentes; estos cambios son de presentación y clases CSS.
- La PR #74 sigue en borrador. No se fusiona ni se despliega hasta completar el inventario visual, revisar todos los módulos y validar el resultado en móvil.
- Se sustituye parte de la iconografía emoji de encabezados por los iconos SVG nativos del juego para mantener una sola familia visual en títulos y módulos.
- El emblema de la app instalada y los colores del manifiesto PWA se actualizan al mismo lenguaje de escudo de hierro y oro; el icono conserva la misma ruta para no romper instalaciones ni enlaces.
- **Pase de detalle por módulo:** tarjetas propias para miembros, invitaciones, roles de grupo, sala/eventos/banco/libro/ranking/creación/búsqueda de gremio, mazmorras/recompensas, eventos públicos, profesiones/recetas/zonas/nodos, secciones de cuenta, Posada y selección de personajes. Solo clases de presentación; handlers y endpoints se mantienen.
- Se añadieron pruebas `tests/test_medieval_ui_redesign.py` para iconos SVG, encabezados, tema PWA, caché, breakpoints, metadatos por pantalla y selectores específicos. La primera ejecución detectó un desajuste en el tono dorado del icono PWA; se alineó con `#dfc17e` y se vuelve a ejecutar CI.
- **Mochila y comunidad:** iconos específicos por familia de objeto, resumen de inventario sin estadísticas vacías, mensajes de chat como burbujas con emisor y resultados de búsqueda de amigos diferenciados. Pruebas visuales para esos componentes y contraste accesible añadidas.


## 2026-12-18 — Autorización de primera entrega visual a producción

- El propietario pidió terminar la primera pasada del rediseño medieval e integrarla en producción para evaluarla directamente como jugador.
- Rama: `ui/medieval-redesign`; PR #74. Se mantiene el alcance en interfaz web/PWA, estilos, icono, manifiesto, caché, documentación y pruebas.
- La paleta base quedó alineada con la paleta medieval desde la primera regla CSS. Se añadieron controles de CI para la sintaxis de `web_static/app.js` y `web_static/sw.js`.
- Se reforzaron las pruebas para verificar que el arte WebP de portada existe en Base64, se puede decodificar y coincide con la ruta de entrega del servidor; además se contrasta que la vista de inventario consume campos existentes en `game_service.item_view`.
- **CI del commit 9909c8148ff21dd37293638e316d1915d1b38c87:** 539 pruebas superadas; compilación Python, sintaxis JavaScript/service worker y simulación de combate superadas.
- La validación visual manual en teléfonos se realizará sobre la entrega de producción con el propietario. No se cambia ni migra la base de datos; se conservan cuentas, personajes y progreso.


## 2026-12-18 — Amigos, contenido 1–60 almacenado y límite jugable 40

- **Amigos:** la consulta SQL ya devolvía la amistad aceptada (cubierta por pruebas), pero la pantalla del jugador que envió la solicitud no se actualizaba cuando el otro aceptaba mientras seguía abierta. Se añade consulta automática cada 15 segundos, actualización manual y lecturas sin caché; el buscador sigue separado de la lista.
- **Límite:** PR #77 preparó contenido hasta 60, pero el propietario pidió mantener el nivel jugable en 40. La corrección fija `MAX_CHARACTER_LEVEL` y `MAX_DUNGEON_LEVEL` en 40, sin migrar ni rebajar personajes.
- **Contenido:** Cumbres de Ceniza, Trono del Eclipse, enemigos, objetos y 26 misiones 41–60 quedan guardados como expansión futura oculta. El tablón muestra 40 misiones.
- **Mazmorras:** el catálogo activo contiene 40 mazmorras, una por nivel, con encuentro normal, élite y jefe final. La Cámara Cartográfica conserva el ID anterior.
- **Jefes de mundo:** Varkh (nivel 30) y Eldra (nivel 40) son actuales; Azhur (50) y Nhar-Zul (60) quedan futuros y ocultos.
- **Roles:** exactamente cinco personajes; tanque y sanador obligatorios y al menos un DPS. La composición ideal es 1 tanque + 1 sanador + 3 DPS. Si faltan DPS, se reduce el daño total; el tanque recibe los ataques y mitigación y el sanador cura al aliado más herido.
- **Interfaz:** la página de mazmorras muestra composición, penalización por DPS insuficiente, las 40 mazmorras y los dos jefes de mundo actuales. La pantalla Grupo muestra roles reales por clase, no roles manuales que puedan fingir una clase.
- **Protección:** cambios limitados a catálogo de juego, progresión, servicios, simulador, interfaz y pruebas. No se toca economía existente, cuentas, personajes, equipo ya poseído ni progreso de jugadores.
- **Estado:** rama `fix/keep-current-cap-40`; pendiente CI completa antes de integrar y desplegar.
