## Actualización 2026-12-18 — Pulido visual de pantallas (en validación)

- En la rama `feat/global-mmorpg-interface`: mejoras de jerarquía visual de Inicio, región y tarjetas de enemigos en Explorar, y zona de combate separada de sus controles.
- Se conserva el diseño vertical móvil, navegación inferior y modo horizontal/escritorio con barra lateral.
- No se han cambiado endpoints, lógica de recompensas, combate ni datos persistentes.
- Caché PWA: v20.
- **CI verde** en el commit de código `0793fdabc2c1ec141579e0eba328f01f2ad2ebcf`: compilación Python, sintaxis JS, 571 pruebas y simulación de 101.760 combates.
- Pendiente la revisión visual en equipos reales y la confirmación de Render; la PR #83 continúa abierta.



## 18-12-2026 — Marco global MMORPG

- Escritorio: navegación lateral persistente, cabecera de personaje compacta y lienzo de contenido ancho.
- Móvil vertical: navegación inferior de cinco accesos, conservando el diseño táctil.
- Móvil horizontal de poca altura: barra lateral compacta con iconos y área de juego ampliada.
- Rutas de comunidad y aventura quedan accesibles desde navegación lateral; no se crean rutas nuevas ni se altera la API.
- Validar tamaños 320/360/390/430, horizontal corto, tablet y escritorio antes de dar el rediseño por terminado.


## Actualización 2026-12-18 — Preparación de habilidades y barra de cuatro espacios

- El ataque básico es una acción permanente independiente de la barra.
- Cada personaje prepara cuatro habilidades desbloqueadas en su barra de combate; puede cambiarlas sin perder habilidades aprendidas. Defender y huir son acciones auxiliares, no ocupan ranuras.
- La selección se almacena en el navegador por personaje. El servidor continúa siendo la autoridad para desbloqueos, efectos y recargas.
- El repertorio actual es provisional: cinco técnicas por clase. Próximo trabajo de sistema: ampliarlo a 15–16 por clase y añadir efectos persistentes (sangrado, veneno, daño periódico), curaciones y defensas diferenciadas por rol (tanque, healer, DPS e híbrido), con pruebas y simulación de balance.
## Actualización 2026-12-18 — Combate y experiencia móvil

- El propietario solicita una reconstrucción profunda de la interfaz, no un simple cambio de colores. Vertical sigue disponible; horizontal tendrá una navegación lateral opcional.
- Referencias: Giang Hồ (HUD + hotbar), RealmForge (barra de habilidades y controles móviles), Helbreath (paneles clásicos) y RPGJS (GUI móvil).
- Combate debe priorizar objetivo, salud enemiga, salud del héroe, avisos de amenaza, habilidades y registro plegable; controles táctiles grandes.
- Se incorpora Defender: consume la acción ofensiva y reduce un 55% el daño de la respuesta, incluidos ataques especiales y furia.
- Próxima expansión aprobada para diseñar: casa personal y castillo/sede de gremio. Casa = propiedad individual con decoración, almacenamiento y trofeos; castillo = propiedad colectiva con banco/servicios compartidos, salas, trofeos y mejoras. Beneficios moderados de descanso, oficios y eventos con costes, requisitos y permisos visibles. No implementarlo en esta fase ni dar bonificaciones antes de persistencia y pruebas.
- Mantener nivel jugable 40 y no tocar GAME-ANK-DATA ni el progreso de producción.

# ARCHIVO MAESTRO — MMORPG DE TELEGRAM

> Documento central del proyecto. Toda decisión, regla, contenido y avance aprobado del juego debe quedar registrado aquí. Antes de implementar una función, actualizar este archivo; después de implementarla, marcar su estado y anotar cómo se probó.

## Actualización 2026-12-18 — Mazmorras con contenido propio por nivel (PR #80)

- PR #80 fusionada en `main` mediante squash (commit `848aa000a324da3e94a7364f60b84cf2d3cf46df`).
- Se conserva el máximo jugable 40 y el contenido 41–60 permanece oculto.
- Cada uno de los 40 niveles tiene una mazmorra con nombre, descripción, guardia, élite y jefe propios (120 encuentros con IDs independientes).
- Los jefes tienen identidad y texto narrativo diferenciados, además de parámetros de ataque especial y enfurecimiento que varían por nivel.
- La Cámara Cartográfica mantiene su identificador histórico para no romper referencias guardadas.
- Se reutilizan tablas de botín ya existentes; no se cambia economía, inventario ni esquema SQLite.
- Pruebas nuevas: cobertura de niveles 1–40, tres encuentros por mazmorra, identidad única de los 40 jefes y desbloqueos limitados a 40.
- **Estado:** integrada en `main`. CI del PR aprobada (compilación, sintaxis JavaScript, pruebas pytest y simulación de balance). Render todavía pendiente de confirmar.

## Estado reconciliado — 2026-12-16

Esta sección resume el estado vigente y prevalece sobre cualquier referencia histórica posterior que diga que un sistema sigue “en rama”, “pendiente de implementación” o “sin simulador”. Las secciones antiguas se conservan como historial de decisiones y entregas, no como foto actual.

- **Referencia revisada:** `main` en el commit `2204de6` (PR #41).
- **Pruebas automáticas:** 354 pruebas superadas localmente (340 hasta la PR #41, CI verde en #39–#41) (2026-12-16).
- **`main` actual:** PR #77 ya está integrado, pero el límite jugable vuelve a 40 por instrucción del propietario. Se conservan las misiones y enemigos 41–60 como expansión futura oculta. La rama `fix/keep-current-cap-40` limita el catálogo activo a 40 mazmorras y dos jefes de mundo de nivel 30/40.
- **No confirmado todavía:** que Render esté ejecutando exactamente este `main`, qué esquema tiene hoy la base de producción, que `ADMIN_TELEGRAM_IDS` esté configurado en producción y el comportamiento completo con cuentas reales en Telegram.
- **Pendiente crítico antes de ampliar sistemas:** verificar producción sin tocar datos, ejecutar sincronización/migración en un staging privado con credenciales separadas y hacer una ronda formal de pruebas reales en Telegram.
- **PR #39, #40 y #41 fusionadas** el 2026-12-16; las antiguas #17 y #22 quedaron cerradas como sustituidas tras rescatar lo que faltaba. Sin PR abiertas al cerrar esa fase.
- **Mejoras de cara al jugador (2026-12-16):** botones de Mazmorras/Mercado/Grupo/Ayuda en el personaje y Comunidad, `/ayuda`, comando desconocido con respuesta, textos de Comunidad sin `\n` literales, compra de mercado con confirmación y retiro de oferta propia, grupo sin autocreación con líder correcto y salida confirmada, mazmorra con resumen previo y navegación al terminar, `/cancelar` limpia entradas sociales y menús no editables se reemplazan. Probado automáticamente; falta validación Telegram real.
- **Resumen del trabajo del 2026-12-16:** PR #39 reconciliación documental, #40 corrección de simulación (rescate de #22), #41 crecimiento/XP (rescate de #17), #42 ensayo local de staging sintético y #43 mejoras de cara al jugador, todas fusionadas con CI verde. `main` quedó en `763b509` con 354 pruebas. Health público de Render OK, sin confirmar versión desplegada, esquema de producción ni validación Telegram real.
- **Administración de cuentas/rangos (rama, sin fusionar):** rangos moderador/admin/superadmin con permisos mínimos, consulta, recompensas/retiros de oro/objetos/XP, suspensión/reactivación que bloquea el juego y retira ofertas activas, gestión de rangos y auditoría completa con idempotencia; esquema v6 aditivo probado con bases sintéticas v1–v6 (revisión posterior: jerarquía economía/rangos/reactivación, idempotencia por payload, actor suspendido sin permisos, auditoría del ya-aplicado; rama actualizada con `main` de la PR #45). No se asignó ningún rango a cuentas reales. **No fusionar** hasta staging privado real y confirmar despliegue: fusionar a `main` podría desplegar en Render y migrar producción a v6, y una vuelta atrás a código v5 rechazaría el respaldo v6.
- **Ensayo local de staging:** bases sintéticas v1–v5, migración, respaldo/restauración, conflicto y recuperación en verde (`local_staging_rehearsal.py`). Ver `STAGING_Y_VALIDACION.md`. No equivale a staging privado real.
- **Render:** el health público respondió OK el 2026-12-16 en formato antiguo, sin identificar commit; no confirma versión, esquema de producción ni validación Telegram. El código pasa a exponer `commit`/`schema_version` en `/health` y el `Procfile` queda solo con proceso `web` para evitar doble polling.
- **Administración actualizada (2026-12-16):** la PR #44 quedó cerrada como sustituida por la **PR #46** (`feat/admin-accounts-ranks-v2`, sobre `main` de la #45, CI verde, 369 pruebas locales). No fusionar #46 hasta staging privado real con credencial separada, confirmar despliegue Render y validación Telegram; sin rangos asignados a cuentas reales.
- **Orden del propietario (2026-12-16):** implementar ya los rangos en producción; su cuenta se llama **Nando** y debe quedar como superadmin/propietario. Por esa orden expresa la PR #46 se fusiona a `main` y se despliega en Render (migración aditiva a esquema v6) sin esperar al staging privado real, que sigue pendiente como validación junto a la matriz Telegram. Nando entra como superadmin de arranque si su ID numérico está en `ADMIN_TELEGRAM_IDS` de Render; el rango persistido se fija con `/rango <su ID> superadmin | propietario` desde su propio `/admin`. Ninguna otra cuenta recibe rangos sin orden del propietario. El estado desplegado se confirma en `/health` (commit nuevo, `schema_version: 6`) y se registra en el GOAL; hasta esa confirmación no se afirma «en vivo».
- **Menú siempre como mensaje más actual (orden del propietario, 2026-12-16):** en el chat privado, tras procesar cada mensaje de texto del jugador (comando o respuesta a una entrada pedida: nombre, precio, mensaje social), el bot repone el menú justo debajo como mensaje más reciente enviando un menú nuevo con botones y borrando el anterior (la primera versión copiaba la pantalla con `copy_message`, que no copia el teclado inline y dejaba el menú sin botones; corregido el 2026-12-16 tras detectarlo el propietario con `/start`). No actúa en grupos, sin personaje ni durante la creación; una entrada pendiente no se cancela y su pantalla padre sigue al menú nuevo. Implementado con `MenuRefreshMiddleware` y probado automáticamente (379 pruebas); el despliegue se confirma en `/health` tras fusionar y falta validación con cuentas reales en Telegram.
- **Rango owner, palabra ANK reservada y botón Administración (orden del propietario, 2026-12-16):** nuevo rango máximo `owner` por encima de superadmin, solo para la cuenta del propietario (Nando) por ahora; los IDs de `ADMIN_TELEGRAM_IDS` actúan como owner de arranque y el rango se persiste con `/rango <su ID> owner | propietario`. Solo un owner concede `owner` y nadie por debajo puede tocar a un owner (rango, suspensión ni economía). La palabra **ANK** queda reservada: ningún otro jugador puede usarla en nombres de personaje ni de gremio (detección insensible a mayúsculas/acentos, como palabra o token con separadores/números y variantes A.N.K; nombres inocentes como Frank, Tank o Ankara no se bloquean; la excepción se ata al rango owner por ID numérico, nunca al nombre «Nando»; no se renombra nada ya existente). Los personajes de la cuenta owner muestran la etiqueta «👑 Owner» en la selección y en la ficha, y el menú principal/selección muestra el botón «🛡️ Administración» solo a cuentas con rango, abriendo el mismo panel que `/admin` con revalidación de rango y chat privado. Esquema v7 aditivo: solo se amplía el CHECK de rangos reconstruyendo `account_admin_state` conservando sus filas; respaldos v6 se aceptan y migran. **Arreglo del menú sin botones:** el propietario detectó en Telegram real que tras `/start` el menú repuesto quedaba sin botones, porque `copy_message` copia el texto sin el teclado inline; ahora la reposición envía siempre un menú nuevo con botones y borra el anterior por su ID capturado antes de registrar el nuevo. Implementado y probado automáticamente (414 pruebas, con regresión específica de `/start`); despliegue a confirmar en `/health` (commit nuevo, `schema_version: 7`) y falta validación con cuentas reales en Telegram.
- **Aplicación web externa (orden del propietario, 2026-12-16):** para tener más usuarios probando sin depender de Telegram (problemas de conexión en Cuba), GAME ANK se juega también en una app web instalable (PWA) servida por el mismo proceso y la misma base en Render, en `/app`: HTML/CSS/JS propios y ligeros, páginas propias por pantalla pensadas para teléfono (inicio/personaje, mochila con fichas desplegables, equipo, banco, explorar/combate por turnos, misiones y contrato diario, mercado, mazmorra con informe y recompensas, grupo, gremio, amigos/referidos, eventos y panel de administración solo para rangos), navegación inferior y caché de la cáscara. Entrada enlazando la cuenta existente: comando `/app` en el bot (solo chat privado) genera un código de un solo uso de 10 minutos; la sesión web caduca a los 30 días, se guarda hasheada y las cuentas suspendidas no entran. La lógica vive en `game_service.py` (sin Telegram ni HTTP) sobre las mismas funciones de base/comunidad/administración; el bot sigue funcionando igual. Esquema v8 aditivo: tablas `web_link_codes` y `web_sessions`. Arte: registro por ID en `art_data.py` y archivos ligeros en `assets/`; primera imagen, el Centinela de la Cámara comprimida (~65 KB), visible en su combate. Probado automáticamente (431 pruebas); primera entrega desplegada en Render (`/health` esquema 8) y falta validación con usuarios reales en el teléfono y prueba de carga.
- **Registro por Gmail y reinicio total (órdenes del propietario, 2026-12-16):** primero, la app gana registro de cuenta con **Gmail verificado** (correo + contraseña, código de 6 números por correo de 15 minutos y un solo uso; una cuenta por Gmail con forma canónica que ignora puntos y sufijos `+algo`, dominios desechables y no-Gmail rechazados, límites antiabuso por IP/correo, contraseñas con scrypt y sal, bloqueo tras intentos fallidos) y página de **Configuración** (ver/enlazar/cambiar correo con verificación, cambiar contraseña cerrando las demás sesiones, recuperar contraseña por código, ver/cerrar sesiones, enlazar/desvincular Telegram y Gmail con confirmación; sin borrado de cuenta en esta entrega). Una cuenta nueva solo-Gmail juega en la app sin Telegram (ID interno negativo invisible); una cuenta de Telegram enlaza su Gmail sin duplicar personajes; enlazar Telegram a una cuenta Gmail solo fusiona si ese Telegram está vacío (sin personajes/rango/social), y desvincular Telegram exige Gmail verificado. Esquema v9 aditivo (`account_credentials`, `email_codes`, `web_sessions.user_agent`), probado con bases sintéticas v1–v9 y SMTP simulado (443 pruebas). El envío usa SMTP por variables privadas de Render (`SMTP_HOST/PORT/USER/PASSWORD/FROM`, contraseña de aplicación de Google del propietario, nunca su contraseña normal ni en el chat/repo); sin esas variables el registro se anuncia «en preparación» y la entrada por código del bot sigue igual. **Decisión mayor confirmada por el propietario tras explicarle que no tiene vuelta atrás: reinicio total y fuera Telegram**, en orden seguro: (1) Gmail + Configuración en vivo, (2) el propietario configura SMTP, se registra con su Gmail y consta como Owner (variable privada `OWNER_EMAIL`: solo la cuenta con ese Gmail verificado actúa como owner, con etiqueta y excepción ANK; también rango persistido en la base nueva), (3) archivo privado de la base actual en el repo privado de datos (`archive/pre-reset-*.sqlite3`, fuera del juego), (4) base limpia conservando solo la credencial del propietario como Owner, sin personajes de nadie, (5) despliegue con `GAME_ANK_TELEGRAM_DISABLED=1` (el proceso sirve solo app/API, sin polling; el bot deja de responder). Herramienta preparada y probada con bases sintéticas en `reset_preparation.py` (exige frase de confirmación exacta y se niega si el Gmail del propietario no está verificado). **El borrado de producción NO se ejecuta hasta completar el paso 2.**
- **Registro abierto beta (decisión del propietario, 2026-12-16):** «ponle para que cualquier gente se pueda crear con un correo aleatorio sin la verificación de Google, como es versión beta tampoco importa mucho». Cualquiera se crea cuenta con cualquier correo y contraseña y entra a jugar sin código ni Google; fuera el botón «Entrar con Google» y el paso de verificar de la pantalla de acceso, con aviso «versión beta». Protecciones que quedan: una cuenta por correo canónico (Gmail/Googlemail sin puntos ni `+algo`; resto sin `+algo`), re-registrar un correo existente se rechaza 409 sin tocar contraseña/personajes/sesiones, scrypt, bloqueo por intentos y límites por IP generosos (IPs compartidas en Cuba). Cuentas pendientes del sistema anterior se activan al entrar con su contraseña. Configuración sin códigos: enlazar/cambiar correo con la contraseña actual; recuperación por correo marcada no disponible en beta sin SMTP. Owner sin Google: reclamación con código privado `OWNER_CLAIM_CODE` en Configuración (persistido y auditado; si está `OWNER_EMAIL`, solo esa cuenta puede reclamarlo). No se ejecutó el reinicio ni se borró nada.
- **PR #45 fusionada** el 2026-12-16 (`46b7d98`, CI verde, 361 pruebas): `/health` con commit/esquema, `Procfile` solo `web`, enemigo normal en nivel 10, nombre de creación prioritario, `/evento` agenda para jugadores y handler global de errores. Tras la fusión, el `/health` público siguió en formato antiguo: Render no despliega `main` automáticamente o aún no desplegó; versión en producción sin confirmar.
- **Arreglos de fiabilidad (2026-12-16):** el nombre de un personaje en creación ya no lo captura una entrada social pendiente; `/evento` sin argumentos muestra la agenda a cualquier jugador (crear/cerrar sigue siendo de administración); handler global de errores que registra el fallo y responde al jugador en vez de dejar silencio. 361 pruebas locales superadas.
- **Staging privado real:** intento de crear `GAME-ANK-STAGING-DATA` privado con el conector rechazado por GitHub con 403 (la App no puede crear repositorios); no existe aún y `GAME-ANK-DATA` no se tocó. La ruta del bot seguirá exigiendo `GH_STAGING_TOKEN` separado creado por el propietario por flujo seguro.
- **Balance medido (simulación, sin cambiar valores):** 28.800 combates, victoria global sin equipo 43,46%, kit inicial 48,90%, recompensas de misión 100%, 3 mejores piezas 92,25%. XP a nivel 40: 202.919; las 46 misiones aportan 60.455 XP (29,79%). Nivel 10 sin enemigos normales disponibles. Sin datos reales no se ajustan valores provisionales.
- **Provisional, aunque esté implementado:** nombres y catálogo de razas/clases, matriz raza-clase, técnicas, talentos, curva XP, valores de combate, recompensas y balance. El límite jugable actual es 40; el contenido 41–60 está guardado pero no se ofrece al jugador.

Estados que deben distinguirse siempre: **implementado**, **probado automáticamente**, **integrado en `main`**, **desplegado en Render** y **validado con cuentas reales en Telegram**.

## 1. Identidad y visión

- **Nombre oficial del proyecto:** GAME ANK.
- **Tipo:** MMORPG de texto e interfaz interactiva dentro de Telegram.
- **Inspiración:** estructura de progresión, clases, mazmorras, equipo, talentos, facciones y mundo persistente de los MMORPG clásicos, tomando como referencia WoW 3.3.5a y estudiando también clases de versiones posteriores.
- **Originalidad:** crear universo, nombres, personajes, mapas, textos, iconos, razas, habilidades y contenido propios. No copiar archivos, recursos, marcas ni contenido protegido de World of Warcraft.
- **Objetivo:** que los jugadores creen un héroe, exploren un mundo compartido, suban de nivel, consigan equipo, formen grupos y gremios, completen misiones y se enfrenten a jefes.
- **Plataforma inicial:** bot de Telegram. No requiere instalar un cliente de juego.
- **Idioma inicial:** español.

## 2. Principios de diseño

1. El mundo y los personajes son persistentes: cerrar Telegram o reiniciar el bot no borra el progreso.
2. El servidor valida todas las acciones; nunca confiar en datos enviados por el cliente.
3. La experiencia debe ser cómoda en teléfonos modestos y conexiones lentas.
4. Las acciones frecuentes deben poder hacerse con botones inline, evitando escribir comandos constantemente.
5. Las reglas de combate, recompensas y economía deben ser reproducibles y comprobables.
6. No introducir sistemas a medias como si estuvieran terminados.
7. Mantener el proyecto modular para poder ampliar el mundo sin reescribirlo entero.
8. Las dos facciones tendrán motivaciones e ideales propios; la narrativa no presentará automáticamente a una como buena y a la otra como malvada.

## 3. Historia y universo

### 3.1 La antigua Hermandad

Antes de la guerra existía una sola hermandad que reunía a los pueblos del mundo. Sus miembros descubrieron una gema de poder extraordinario, conocida provisionalmente como **Ankara, la Gema Primordial**.

La gema podía amplificar capacidades, alimentar magia y crear artefactos de enorme poder, pero su energía también podía consumir y destruir aquello que la rodeaba. La hermandad se dividió por el destino que debía darse a la gema.

### 3.2 Nacimiento de las facciones

- **El Pacto:** sostiene que el poder de la gema debe ser contenido y protegido porque utilizarlo sin control podría destruir el mundo.
- **La Legión:** considera que la gema debe utilizarse para fortalecer a su pueblo, defenderlo de amenazas y expandir su influencia y territorio.
- Ambas facciones nacieron de la misma hermandad. Ninguna debe escribirse como inherentemente buena o malvada: sus miembros pueden tener héroes, villanos, dudas, disidentes y conflictos internos.

### 3.3 La fractura de Ankara

Los dos grandes líderes de la antigua hermandad se enfrentaron por el control de la gema. Ambos murieron durante el enfrentamiento y la gema se partió en dos. El Pacto consiguió una mitad y la Legión la otra.

Desde entonces, cada facción busca el fragmento contrario: el Pacto pretende reunirlos para sellar o contener su poder; la Legión quiere reunirlos para liberar y aprovechar toda su energía.

### 3.4 Misterio de fondo

Se propone que los fragmentos formen parte de un sello que mantiene encerrada una entidad antigua, llamada provisionalmente **el Devorador**. El uso de la energía de los fragmentos podría debilitar ese sello. Este misterio se revelará gradualmente mediante misiones, ruinas, personajes y acontecimientos del mundo. **Pendiente:** aprobar el nombre, naturaleza, historia y papel definitivo de esta entidad.

### 3.5 Regla narrativa

La introducción inicial debe explicar el origen de la hermandad, el descubrimiento de la gema, la división y la guerra de manera breve y neutral. No debe revelar todos los secretos ni decirle al jugador qué facción tiene razón. La historia completa se descubrirá progresivamente durante el juego.

## 4. Inicio del jugador y creación de personaje

Flujo aprobado para la primera entrada:

1. El jugador envía **/start** al bot.
2. El bot presenta una introducción breve y neutral al universo y al conflicto entre el Pacto y la Legión.
3. El bot muestra las dos facciones y permite que el jugador elija libremente a cuál pertenecer.
4. Después de elegir facción, el jugador selecciona una raza entre las siete exclusivas de esa facción.
5. El jugador selecciona una clase de la lista compatible con la raza elegida. No todas las razas pueden aprender todas las clases.
6. El jugador completa los datos de su personaje (por ejemplo, nombre) y confirma la creación.
7. El bot guarda la elección y presenta al personaje y su primera misión.

La selección de facción, raza y clase debe explicarse con textos breves, ventajas, trasfondo y botones de Telegram. No se debe asignar automáticamente una facción. La lista de clases se filtra por raza y el servidor vuelve a validar la combinación antes de crear el personaje.

**Pendiente de diseño:** definir si la elección de facción será permanente, si habrá cambios de facción y bajo qué condiciones; definir límites de personajes por cuenta y reglas para evitar ventajas entre facciones.

## 5. Facciones y razas

### 5.1 Estructura aprobada

- Existirán exactamente **dos facciones jugables**: el Pacto y la Legión.
- Cada facción tendrá **siete razas propias y exclusivas**: 7 para el Pacto y 7 para la Legión, 14 razas en total.
- No se repetirá una misma raza en ambas facciones.
- Las razas serán originales. Se permite tomar inspiración general de arquetipos de fantasía conocidos, pero no copiar literalmente razas, nombres, diseños ni trasfondos de World of Warcraft.
- Cada raza tendrá identidad visual y cultural, historia, descripción y rasgos propios.
- Cada raza tendrá al menos un **talento racial especial** que otorgue una ventaja pequeña y concreta en combate (un buff o efecto racial).
- Los talentos raciales deben ser útiles sin hacer que una raza sea claramente superior. El balance debe considerar frecuencia, duración, enfriamiento, condiciones y utilidad en PvE y PvP.

### 5.2 Catálogo de razas

Los nombres y características de las 14 razas todavía no están aprobados. Se diseñarán siete para cada facción y se registrarán aquí con:
- Nombre y descripción.
- Apariencia, cultura y trasfondo.
- Zona o lugar de origen.
- Talento racial y efecto exacto.
- Límites, duración y enfriamiento del talento.
- Justificación de balance frente a las otras razas.

**Estado:** estructura de 7 + 7 aprobada; nombres y talentos pendientes.

## 6. Clases y habilidades

### 6.1 Dirección aprobada

- El juego utilizará arquetipos de clases reconocibles de los MMORPG de fantasía, tomando como referencia el repertorio de clases de World of Warcraft, incluidas sus clases incorporadas en expansiones posteriores.
- La lista definitiva se verificará y aprobará antes de implementarla. Los nombres, lore, habilidades, textos y funcionamiento se adaptarán al universo original de GAME ANK.
- Las clases no deben confundirse con las razas: cada raza solo puede elegir clases de su lista de compatibilidad.
- En la primera versión jugable, cada clase tendrá **un máximo inicial de cinco poderes/habilidades**.
- Esas cinco habilidades deberán ofrecer decisiones y funciones distintas; no serán cinco ataques casi idénticos.
- Las habilidades tendrán costes, daño o curación, efectos, duración y enfriamiento definidos en datos configurables.
- Se podrán añadir más habilidades en futuras actualizaciones sin romper personajes existentes.

### 6.1.1 Compatibilidad inicial entre razas y clases

Cada raza tendrá un subconjunto de clases compatibles por su cultura, tradiciones, entorno y formación. No todas las razas podrán aprender todas las clases. La primera matriz de prueba utiliza cinco opciones por raza para ofrecer diversidad sin hacer universal el catálogo.

**Estado:** matriz provisional aplicada en código. Las combinaciones son una propuesta de diseño, no canon definitivo; deben revisarse y aprobarse antes de cerrar el catálogo de lanzamiento.

| Facción | Raza | Clases disponibles en la matriz provisional |
|---|---|---|
| Pacto | Auralis | Bastión, Juramentado, Luminar, Arcanista, Guardaverde |
| Pacto | Brumarios | Rastreador, Duelista, Vinculador, Sepulcral, Arcanista |
| Pacto | Keldran | Bastión, Juramentado, Rastreador, Tempestario, Sepulcral |
| Pacto | Nymari | Luminar, Tempestario, Arcanista, Guardaverde, Duelista |
| Pacto | Odrakai | Rastreador, Duelista, Bastión, Tempestario, Arcanista |
| Pacto | Silvar | Guardaverde, Rastreador, Luminar, Tempestario, Vinculador |
| Pacto | Thaleri | Tempestario, Rastreador, Duelista, Guardaverde, Luminar |
| Legión | Varkh | Bastión, Duelista, Juramentado, Sepulcral, Vinculador |
| Legión | Dravari | Bastión, Tempestario, Arcanista, Vinculador, Juramentado |
| Legión | Umbríos de Khar | Duelista, Sepulcral, Vinculador, Arcanista, Rastreador |
| Legión | Xelkar | Juramentado, Bastión, Luminar, Arcanista, Tempestario |
| Legión | Morvani | Guardaverde, Sepulcral, Luminar, Tempestario, Vinculador |
| Legión | Zhurai | Rastreador, Duelista, Tempestario, Arcanista, Guardaverde |
| Legión | Kharvek | Bastión, Juramentado, Sepulcral, Arcanista, Vinculador |

La matriz debe tener pruebas automáticas que garanticen que cada raza dispone de opciones, que ninguna puede elegir todas las clases y que cada clase candidata sigue siendo accesible para varias razas.

### 6.2 Clases candidatas iniciales

Como punto de partida, evaluar:
- Guerrero
- Paladín
- Cazador
- Pícaro
- Sacerdote
- Chamán
- Mago
- Brujo
- Druida
- Caballero de la Muerte
- Otras clases de versiones posteriores, si se confirma que encajan en el alcance y el balance.

Esta lista es una **lista de investigación**, no una aprobación definitiva ni una promesa de que todas estarán disponibles en la primera versión.

### 6.3 Ficha obligatoria por clase

Antes de implementarla, documentar:
- Fantasía y papel de la clase.
- Roles posibles (daño, tanque, sanación o híbrido).
- Recurso de clase, si corresponde.
- Estadísticas principales.
- Las cinco habilidades iniciales: nombre original, descripción, objetivo, efecto, coste, enfriamiento y restricciones.
- Sinergias y debilidades.
- Balance en PvE y PvP.


## 6.4 Árboles de talentos de clase

Cada clase contará con **dos ramas de talentos independientes**, que el jugador podrá desarrollar:

1. **Rama de combate (talentos normales):** mejora el desempeño del personaje cuando participa directamente en el combate y utiliza sus habilidades de clase. Sus mejoras, especializaciones y progresión se diseñarán para cada clase.
2. **Rama de expediciones automáticas (mazmorras automáticas):** mejora la capacidad del personaje para desenvolverse en mazmorras que el sistema resuelve automáticamente. Invertir puntos en esta rama hará que el personaje tome mejores decisiones simuladas, aproveche mejor sus capacidades y tenga un rendimiento superior durante la expedición automática.

La rama de expediciones automáticas no sustituye ni aumenta automáticamente el poder del personaje en el combate manual. Es una progresión especializada en el modo automático. Del mismo modo, los talentos normales de combate no deben hacer que la rama automática resulte innecesaria.

**Principio de diseño aprobado:** el resultado de una mazmorra automática dependerá, entre otros factores, del nivel y equipo del personaje, su clase y la inversión realizada en la rama de expediciones automáticas. Dos personajes similares podrán obtener resultados distintos por sus talentos.

**Pendiente de diseño:** concretar los atributos de la simulación automática que mejorará cada talento (por ejemplo, selección de objetivos, uso de habilidades, supervivencia, gestión de recursos, coordinación/roles y respuesta a mecánicas de jefes); definir puntos, rangos, requisitos, costes, límites y reinicio de talentos. Evitar que la rama garantice victorias o botín sin importar la dificultad y el equipo.

## 6.5 Relación entre talentos y mazmorras automáticas

- La expedición automática será un modo de resolución de mazmorras y no un simple premio por pulsar un botón.
- El motor simulará el comportamiento del grupo y los encuentros conforme a reglas reproducibles.
- La inversión en la rama automática afectará la calidad de las decisiones y la eficacia del personaje durante esa simulación.
- La rama automática y la rama normal de combate deberán tener progresiones y efectos diferenciados, con balance para que ambas sean elecciones valiosas.
- **Diseño detallado pendiente:** el flujo de entrada, formación de grupo, duración/tiempo simulado, intervención opcional del jugador, informes de combate, derrotas, consumibles, botín y reglas de repetición se definirán con el usuario antes de implementarse.

## 7. Bucle principal de juego

1. El jugador abre el bot y envía /start.
2. Lee la introducción y elige facción.
3. Elige una de las siete razas exclusivas de esa facción.
4. Elige clase y crea su personaje.
5. Recibe una misión inicial y conoce la zona de comienzo.
6. Combate criaturas, gana experiencia y obtiene botín.
7. Sube de nivel, aprende habilidades y mejora su equipo.
8. Explora nuevas zonas, completa cadenas de misiones y entra en mazmorras.
9. Se une a grupos y gremios, participa en eventos y PvP cuando esté desbloqueado.

## 8. Sistemas previstos

### 8.1 Cuenta y personajes
- Vincular la cuenta al identificador numérico de Telegram.
- Permitir varios personajes por cuenta si el balance y el almacenamiento lo permiten.
- Nombre único de personaje, clase, raza, facción, nivel, experiencia y ubicación.
- Estado de salud, recursos de clase, atributos y fecha de última actividad.
- Protección frente a duplicados y creación repetida por doble pulsación.

### 8.2 Atributos y progresión
- **Nivel máximo del personaje: 60.** La experiencia y las recompensas deberán escalar hasta ese límite.
- La curva de experiencia debe hacer que los primeros niveles sean relativamente rápidos y accesibles, mientras que subir de nivel se vuelve progresivamente más exigente.
- Alcanzar el nivel 60 debe requerir dedicación y juego sostenido; no debe ser posible en aproximadamente media hora.
- Antes de fijar cifras, estudiar la curva y los requisitos de experiencia del World of Warcraft oficial como referencia de ritmo, y diseñar una curva propia equilibrada para este juego. No copiar sin adaptación sus tablas ni asumir que el ritmo será idéntico.
- Definir experiencia por nivel, experiencia otorgada por misiones, enemigos, mazmorras y actividades, y comprobar el tiempo estimado de progresión con pruebas y simulaciones.
- Nivel, experiencia actual y experiencia necesaria para el siguiente nivel.
- Atributos primarios y secundarios definidos en una tabla de balance.
- Puntos de talento o progresión, si se aprueban.
- Fórmulas centralizadas en módulos de reglas, nunca dispersas por los comandos.
- Límites y recompensas configurables.

### 8.3 Combate
- Combate por turnos, adaptado a Telegram.
- Acciones: atacar, usar habilidad, usar objeto, defenderse y huir cuando proceda.
- Turnos, enfriamientos, costes de recursos, efectos, estados y duración.
- Enemigos con estadísticas, habilidades, dificultad y tablas de botín.
- El servidor comprueba cada acción y evita que un jugador actúe dos veces en el mismo turno.
- Registro resumido del combate para que el jugador entienda qué ocurrió.
- Los talentos raciales y las habilidades de clase se aplican mediante reglas centralizadas y comprobables.

### 8.4 Equipo e inventario
- Ranuras de equipo definidas por el diseño.
- Objetos con identificador estable, nombre, calidad, nivel requerido, estadísticas y descripción.
- El juego tendrá dos espacios diferenciados: mochila/inventario personal para llevar objetos y banco/almacenamiento para guardar los que no se llevan encima. La mochila será mejorable. Capacidad inicial, ampliaciones, costes y capacidad del banco quedan pendientes.
- Equipar, desequipar y comparar con confirmación. La mochila abre una pantalla de inspección que muestra rareza, ranura, nivel requerido, ataque y defensa, y compara la pieza con la que ocupa la misma ranura antes de confirmar el cambio.
- La ficha del personaje y la pantalla de equipo muestran los atributos reales de combate desglosados en base, bonificación de equipo y talento defensivo. Los atributos del equipo se calculan desde las piezas equipadas en el perfil de combate; no se duplican ni se escriben como valores base en SQLite.
- Venta, comercio y destrucción siguen pendientes de reglas y confirmación específicas.
- Evitar pérdida accidental de objetos valiosos.
- Botín generado en servidor y registrado en una transacción persistente.
- En el futuro, los fragmentos o residuos de energía de Ankara podrán utilizarse en la fabricación de equipo, sujeto a reglas de historia y balance todavía pendientes.

### 8.5 Misiones y mundo
- Las misiones estarán organizadas por zonas: cada región tendrá un conjunto suficiente de misiones para apoyar la progresión prevista en sus niveles.
- La primera zona deberá ofrecer contenido suficiente para avanzar aproximadamente hasta el nivel 5, antes de dirigir al jugador a nuevas actividades y zonas según el diseño de progresión.
- Habrá misiones diarias como una de las vías para obtener objetos y recompensas; sus límites, rotación y recompensas se definirán más adelante.
- Zonas conectadas mediante rutas y requisitos de nivel.
- NPC, criaturas, puntos de interés y vendedores.
- Misiones de historia, exploración, recolección y derrota de enemigos.
- Objetivos, progreso, requisitos, recompensas y estados de misión.
- El contenido se guardará en archivos de datos para añadir zonas sin modificar el motor.

### 8.6 Mazmorras, grupos y jefes
- **Desbloqueo de mazmorras desde el nivel 5.** El acceso a cada instancia podrá exigir además nivel, misión, grupo u otros requisitos concretos que se definirán por mazmorra.
- Las mazmorras tendrán distintos niveles de dificultad, instancias, encuentros y jefes de varias fases.
- Grupos con líder, invitaciones, roles y salida segura; el grupo inicial admite hasta cinco personajes.
- El bot debe simular la expedición con atributos, equipo, clase y talentos de expedición, y guardar un informe reproducible.
- Las recompensas deben liquidarse una sola vez y sobrevivir a desconexiones o reinicios.
- **Estado técnico integrado en `main`:** primera instancia `camera_cartografica` (Cámara Cartográfica) con encuentros de Aster, tres dificultades (Normal nivel 5, Heroica nivel 10 y Mítica nivel 15), simulador automático, uso de equipo/habilidades/talentos de expedición e informe por combate. La expedición se puede realizar en solitario o con un grupo de hasta cinco personajes.
- La liquidación se guarda en SQLite v5 y cada miembro reclama sus recompensas una sola vez; la migración v5 es aditiva y el validador de respaldos reconoce los esquemas v1–v5. Para evitar que repetir una instancia acelere la progresión, cada personaje recibe como máximo dos recompensas diarias de XP/oro de mazmorras; después puede repetir por botín.
- **Pendiente:** calibrar dificultad y botín con simulaciones amplias, ampliar el catálogo de instancias y probar el flujo real de Telegram. El despliegue de esta versión en Render no está confirmado.

### 8.7 Gremios, economía y PvP
- **La arena se desbloqueará a partir del nivel 15.** Quedan pendientes las modalidades, reglas de emparejamiento, temporadas, recompensas y restricciones de nivel/equipo.
- Gremios con nombre, miembros, rangos, permisos, invitaciones de amigos, límite de 30 integrantes y transferencia de liderazgo; chat privado persistente. Los grupos cooperativos incluyen roles tanque/sanador/daño/apoyo y chat privado.
- La primera versión del mercado de jugadores usa ofertas por lote, precio total, expiración a las 72 horas y comisión de venta del 5%. La compra debe transferir oro y objetos en una sola transacción.
- **Estado técnico integrado en `main`:** mercado, amigos, referidos, grupos y primera versión de gremios con rangos, invitaciones y chat privado entre miembros. El código usa SQLite v5; el despliegue en Render y la validación real en Telegram siguen pendientes de confirmar. La subasta avanzada, moderación ampliada y PvP siguen pendientes.
- Registrar las operaciones económicas y aplicar controles contra duplicación, auto-compra, doble compra y abuso.
- PvP, arenas y campos de batalla como fases posteriores.


## 8.8 Progresión de personaje y experiencia

El personaje tendrá un nivel independiente de las habilidades profesionales. El máximo de diseño previsto sigue siendo 60, pero el límite jugable del prototipo permanece en 40 hasta que existan regiones, enemigos, misiones y recompensas para 41–60. No se debe subir el límite técnico antes de crear ese contenido.

- La experiencia procede de misiones, combate, mazmorras, exploración y eventos; la recolección ordinaria no concede XP de personaje.
- La curva anterior del prototipo era `100 + 45 × (nivel - 1) + 8 × (nivel - 1)²`.
- **Ajuste provisional integrado en `main`:** los requisitos de XP de los niveles 5–15 se multiplican por 1,70 respecto a la curva anterior. El multiplicador desciende gradualmente entre los niveles 16–20 hasta volver a 1,00. Los niveles 1–4 conservan la curva rápida.
- La fórmula se centraliza en `progression.py` y se utiliza para recompensas de combate, misiones y contratos diarios. Las futuras mazmorras deben llamar al mismo servicio, nunca duplicar la fórmula.
- Este multiplicador es un primer ajuste para probar; debe calibrarse con simulaciones de tiempo real de progresión y datos de jugadores antes de considerarlo definitivo.
- La referencia clásica aproximada de 4,084,700 XP hasta nivel 60 sirve solo para estudiar el ritmo; no se copia su tabla ni se usa para alterar el límite actual.

## 8.9 Profesiones de recolección y experiencia profesional (propuesta en estudio)

Las profesiones tendrán progresión propia, separada del nivel del personaje. Como primera selección de profesiones recolectoras se estudiarán:

- Minería: minerales, piedras y gemas.
- Herboristería: plantas y componentes naturales.
- Desuello: pieles, escamas y materiales de criaturas.

Se utilizará como referencia inicial una escala de habilidad de 1 a 300, inspirada en la progresión clásica. No se copiarán nombres, recursos ni tablas del juego de referencia: el contenido final será original.

Cada profesión tendrá:
- Experiencia profesional y barra independiente.
- Requisitos de habilidad para recolectar cada recurso.
- Herramientas y rangos de entrenamiento cuando correspondan.
- Materiales comunes, poco comunes y raros.
- Zonas donde puede progresar y un techo de habilidad por región.
- Fórmulas de experiencia y cantidad recolectada configurables desde datos.

### 8.9.5 Límite y combinación de profesiones (decisión aprobada)

- Cada personaje podrá aprender **como máximo dos profesiones**.
- El jugador podrá elegir **cualquier combinación de dos profesiones**, sin restricciones por categoría: dos de recolección, dos normales o una de cada tipo.
- Quien no aprenda profesiones de recolección podrá conseguir los materiales que necesite comprándolos a otros jugadores mediante la subasta.
- La subasta será una vía importante para que los jugadores intercambien materiales y productos, y para que cada especialización tenga valor económico.
- Las profesiones normales (de fabricación o transformación) y sus recetas todavía deben definirse. Sus materiales, costes, requisitos y productos deberán equilibrarse con la economía y la disponibilidad de recursos.

Esta regla busca que ningún jugador esté obligado a recolectar para desarrollar profesiones de fabricación, y que la especialización y el comercio entre jugadores tengan valor.

### 8.9.1 Techo de profesión por región

Propuesta inicial para probar:
- Zonas iniciales: permiten progresar hasta habilidad 75.
- Zonas intermedias de primer tramo: hasta 150.
- Zonas intermedias de segundo tramo: hasta 225.
- Zonas avanzadas: hasta 300.

El techo será específico por zona y profesión, no necesariamente idéntico en todas las regiones. Al llegar al techo local, el jugador podrá seguir recolectando recursos que ya conoce si el diseño lo permite, pero no podrá seguir aumentando esa profesión allí. Tendrá que explorar regiones nuevas para progresar.

### 8.9.2 Ritmo y control de recolección

Principios propuestos para evitar una economía inundada:
- Los puntos de recolección tendrán existencias o cargas limitadas por ciclo.
- Los puntos reaparecerán mediante temporizadores controlados por el servidor.
- Cada región tendrá una densidad y un presupuesto de aparición de recursos, con cantidades ajustadas a su población y nivel.
- Cada intento tendrá rendimiento limitado y variable; los materiales raros serán escasos.
- Recolectar materiales por debajo del nivel útil de la profesión dejará de conceder experiencia profesional.
- Las herramientas y los requisitos de habilidad se comprobarán en el servidor.
- Las operaciones de recolección serán atómicas e idempotentes para impedir duplicados por doble pulsación, reintentos o concurrencia.
- El mundo compartido tendrá existencias comunes por punto o región; el jugador no podrá generar recursos ilimitados repitiendo botones.
- El diseño deberá evitar que una única ruta o zona sea la mejor fuente de todos los materiales.

### 8.9.3 Rangos de entrenamiento

Se estudiará una división de habilidad en cuatro rangos: 1–75, 76–150, 151–225 y 226–300. Los nombres, costes, requisitos de personaje y lugares de entrenamiento están pendientes. Alcanzar el límite de un rango requerirá aprender el siguiente rango con un instructor.

### 8.9.4 Experiencia profesional

La experiencia profesional se calculará según la dificultad y adecuación del recurso a la habilidad actual, y será distinta de la experiencia del personaje. Se estudiará una escala de ganancias por acción y requisitos crecientes para cada punto de habilidad. Los valores exactos, probabilidades, cantidades por nodo y tiempos de reaparición no están aprobados y deberán calibrarse con simulaciones.

**Estado (2026-12-17):** diseño aprobado por el propietario e implementado por fases (recolección, fabricación, Cocina y pulido): 7 profesiones (Minería, Herboristería, Desuello, Herrería, Peletería, Alquimia, Joyería) + Cocina secundaria gratuita, máximo 2 por personaje, habilidad 1–300 en rangos 75/150/225/300 con instructor, nodos por región con cargas compartidas y reaparición 8–15 min, tirada con manos vacías y raro ~4,5 %, enfriamiento 25 s, recetas por colores que dejan de dar puntos, consumibles con beneficio temporal, pieza ligada al fabricante en tramo Maestro y venta en mercado (ligadas no vendibles). Esquema 10 aditivo. Curva simulada (`profession_simulation.py`): ~645 acciones, ~9 h activas hasta Maestro. Encantamiento y Sastrería quedan para una fase posterior si la población lo sostiene.

## 9. Interfaz de Telegram

- Comando /start para entrada y registro.
- Introducción narrativa breve, seguida de selección de facción, raza y clase.
- Menú principal con botones: Personaje, Inventario, Habilidades, Misiones, Mundo, Grupo y Ayuda.
- Mensajes editables cuando sea posible para reducir spam.
- Paginación para inventario, misiones y listas largas.
- Confirmación para acciones irreversibles.
- Respuestas claras ante botones caducados, acciones inválidas y errores.
- Comandos administrativos separados y protegidos por una lista de administradores.
- No publicar tokens, claves ni datos privados en mensajes o repositorio.

## 10. Arquitectura técnica inicial

### Stack propuesto
- **Lenguaje:** Python 3.
- **Bot:** aiogram 3.x (confirmar compatibilidad con el entorno de despliegue).
- **Persistencia inicial:** SQLite, con transacciones y copias de seguridad.
- **Configuración:** variables de entorno.
- **Pruebas:** pytest.
- **Despliegue actual reportado:** Render, conectado al repositorio GitHub. Incluye endpoint de salud, pings periódicos y respaldo de SQLite en el repositorio privado GAME-ANK-DATA. Los pings no garantizan disponibilidad continua y la copia periódica puede dejar una pequeña ventana de datos aún no sincronizados.
- **Ejecución:** empezar con long polling si el proveedor permite proceso persistente; usar webhook si el proveedor ofrece HTTPS y el diseño lo requiere.

### Estructura de código objetivo
```
bot/
  main.py
  config.py
  handlers/
  keyboards/
  services/
  game/
    combat/
    progression/
    items/
    quests/
    world/
    dungeons/
    guilds/
  database/
    connection.py
    migrations/
    repositories/
  data/
    races/
    classes/
    items/
    enemies/
    quests/
    zones/
tests/
  unit/
  integration/
.env.example
.gitignore
requirements.txt
README.md
ARCHIVO_MAESTRO.md
```

La estructura es una propuesta, no significa que todos esos módulos ya existan.

## 11. Modelo de datos inicial

Entidades previstas:
- users: identidad de Telegram y fechas de registro.
- characters: propietario, nombre, facción, raza, clase, nivel, experiencia, ubicación y estado.
- character_stats: atributos y recursos.
- inventory_items: objetos y cantidades por personaje.
- equipment: objeto equipado por ranura.
- skills: habilidades aprendidas y rangos.
- quests / character_quests: misiones y progreso.
- combat_sessions: encuentros activos y estado de turnos.
- groups / group_members: grupos e integrantes.
- guilds / guild_members: gremios y rangos.
- transactions: movimientos de moneda y objetos.
- world_state: eventos y estado global necesario.

Usar claves foráneas, restricciones únicas e índices. Las operaciones que entregan recompensas deben ser atómicas e idempotentes.

## 12. Seguridad y fiabilidad

- Token de Telegram solo en variables secretas del proveedor.
- No guardar secretos en GitHub, logs, capturas ni mensajes.
- Validar tipos, límites y permisos de cada entrada.
- Controlar frecuencia de acciones y comandos.
- Proteger operaciones económicas contra repetición y concurrencia.
- Registrar errores sin filtrar tokens ni datos sensibles.
- Copias de seguridad periódicas y procedimiento probado de restauración.
- La base de datos debe sobrevivir a reinicios y despliegues; confirmar que el almacenamiento del proveedor es persistente antes de confiarle datos reales.

## 13. Plan de desarrollo y criterios de aceptación

### Fase 0 — Preparación del alojamiento
- [ ] Crear cuenta y comprobar que el usuario puede acceder al proveedor desde su ubicación.
- [ ] Conectar GitHub y seleccionar este repositorio.
- [ ] Verificar comando de inicio, variables secretas y logs.
- [ ] Comprobar si el proceso permanece activo y si el disco es persistente.
- [ ] No introducir el token real en el repositorio.

**Aceptación:** un bot de prueba responde a /start después de desplegarse y sobrevive a un reinicio sin perder los datos de prueba.

### Fase 1 — Diseño y esqueleto funcional
- [ ] Aprobar nombres y trasfondo definitivo de las 14 razas.
- [ ] Aprobar talentos raciales y comprobar su balance.
- [ ] Verificar y aprobar la lista definitiva de clases.
- [ ] Diseñar las cinco habilidades iniciales de cada clase incluida en la primera versión.
- [ ] Definir atributos, recursos, fórmulas y límites iniciales.
- [ ] Configuración y arranque.
- [ ] Conexión a Telegram.
- [ ] Base de datos y migraciones.
- [ ] Registro de usuario y flujo /start.
- [ ] Menú principal.
- [ ] Pruebas automatizadas básicas.

**Aceptación:** un usuario puede abrir el bot, leer la introducción, elegir facción, raza y clase, crear su personaje y volver a entrar conservando su cuenta.

### Fase 2 — Primer personaje jugable
- [ ] Estadísticas y progresión.
- [ ] Inventario inicial.
- [ ] Una zona inicial por facción y NPC.
- [ ] Primeras misiones.
- [ ] Enemigos y combate por turnos.

**Aceptación:** un jugador completa el ciclo de misión, combate, recompensa y subida de nivel; el progreso permanece tras reiniciar.

### Fase 3 — Contenido y profundidad
- [ ] Habilidades y especializaciones ampliadas.
- [ ] Equipo, calidades y botín.
- [ ] Nuevas zonas y cadenas de misiones.
- [ ] Vendedores y economía básica.

### Fase 4 — Multijugador
- [ ] Invitaciones y grupos.
- [ ] Mazmorra cooperativa.
- [ ] Jefes con varias fases.
- [ ] Gremios.
- [ ] Controles contra exploits y pruebas de concurrencia.

### Fase 5 — Mundo avanzado
- [ ] Eventos globales.
- [ ] PvP y arenas.
- [ ] Subastas y comercio avanzado.
- [ ] Nuevas regiones y temporadas.
- [ ] Herramientas de administración y moderación.



## 13.1 Primera entrega funcional — creación de personaje

**Estado: implementado en código; despliegue en Render reportado como operativo. La verificación funcional de flujos y reinicios debe repetirse tras cambios relevantes.**

Se creó una primera versión ejecutable del bot con Python 3.11+ y aiogram 3.34.0. La versión actual cubre el inicio narrativo y el registro persistente de personajes:

- `main.py`: inicializa la base de datos, crea el bot y ejecuta long polling.
- `config.py`: lee `BOT_TOKEN`, `DATA_DIR` y `LOG_LEVEL` del entorno. El token no se almacena en el repositorio.
- `database.py`: SQLite con WAL, claves foráneas y operaciones transaccionales. Guarda usuarios, personajes, sesiones de creación y eventos básicos de auditoría.
- `handlers.py` y `keyboards.py`: flujo de /start → prólogo → facción → raza → clase → nombre; permite listar personajes, reanudar la selección y cancelar.
- `game_data.py`: contiene siete razas por facción, diez clases candidatas, iconos visuales y una matriz provisional de clases compatibles por raza.
- `story.py` y `LORE_DEL_MUNDO.md`: prólogo público y crónica ampliada de Alderyn, la Hermandad del Umbral, Ankara, la Noche de las Dos Auroras y los motivos del Pacto y la Legión.
- `requirements.txt`, `Procfile`, `.env.example`, `.gitignore` y `README.md`: configuración de arranque y documentación.

### Borradores narrativos y de catálogo (pendientes de aprobación)

- Mundo de trabajo: **Alderyn**.
- Orden antigua: **Hermandad del Umbral**.
- Lugar del descubrimiento de Ankara: **Cicatriz de Aster**.
- Nombre del acontecimiento de la fractura: **Noche de las Dos Auroras**.
- Antiguos dirigentes propuestos: **Edran Vael** y **Maelor Korr**.
- Refugio neutral provisional: **Refugio de los Caminos**. Las zonas de inicio definitivas deberán seguir siendo propias de cada facción, como establece el diseño del mundo.
- Razas del Pacto propuestas: Auralis, Brumarios, Keldran, Nymari, Odrakai, Silvar y Thaleri.
- Razas de la Legión propuestas: Varkh, Dravari, Umbríos de Khar, Xelkar, Morvani, Zhurai y Kharvek.
- Clases candidatas de esta prueba: Bastión, Juramentado, Rastreador, Duelista, Luminar, Tempestario, Arcanista, Vinculador, Guardaverde y Sepulcral.
- Los talentos raciales usan valores de prueba pequeños (0,5–1%); no están balanceados ni aprobados. Los poderes iniciales de cada clase todavía no están definidos.

Todos los nombres y detalles añadidos en esta lista son borradores de trabajo y no sustituyen la aprobación del propietario. El misterio del Devorador se mantiene oculto y pendiente de aprobación; no se revela en el prólogo.

### Verificación de esta entrega

- [x] Compilación de sintaxis Python (`compileall`).
- [x] Seis pruebas locales: estructura de facciones/razas/clases, lectura de catálogos y persistencia de sesiones/personajes.
- [x] Instalar dependencias en el entorno de CI.
- [x] Compilar los módulos Python en CI.
- [x] Ejecutar 8 pruebas automáticas: 2 de base de datos, 4 de catálogo y 2 de misiones.
- [ ] Instalar dependencias en el hosting.
- [ ] Configurar un token nuevo como secreto `BOT_TOKEN`.
- [ ] Probar el intercambio real con Telegram.
- [ ] Confirmar almacenamiento persistente del proveedor y reinicio sin pérdida de personajes.

**Límite actual tras la segunda entrega:** la primera misión narrativa ya está implementada con XP/oro de prueba y progreso persistente. Todavía no están implementados combate, profesiones, subastas, equipo, grupos, mazmorras ni talentos funcionales. La primera entrega no debe presentarse como MMORPG completo hasta implementar y probar esos sistemas.


## 13.2 Segunda entrega — primer arco de misiones

**Estado: implementado en código; compilación y 8 pruebas automáticas superadas en GitHub Actions. Prueba real en Telegram pendiente.**

Se añadió el primer encargo persistente del Refugio de los Caminos:

- **Misión:** «La caravana que no llegó», recomendada para nivel 1.
- **NPC:** Ilyra Sen, encargada del refugio.
- **Contexto:** una caravana de medicinas, herramientas y alimentos desaparece junto al viejo camino de Aster. Las señales encontradas muestran rastros relacionados con la antigua Hermandad.
- **Desarrollo:** aceptar el encargo, investigar el camino, escoger entre seguir las huellas o examinar la mercancía y regresar a informar a Ilyra.
- **Consecuencias narrativas:** ambas pistas permiten completar la misión, pero revelan detalles distintos. La elección prepara futuras variantes de diálogo y pistas; todavía no cambia reputación ni la historia global.
- **Recompensa de prueba:** 45 XP y 12 monedas. Son cifras experimentales y no constituyen la curva definitiva.
- **Persistencia:** la tabla `quest_progress` guarda etapa y estado. La entrega de recompensa se realiza en una transacción que impide cobrar dos veces.
- **Estadísticas iniciales:** se crea una fila de atributos básicos por personaje para preparar el sistema de combate.
- **Migración:** se incorpora el campo `gold` de forma compatible con bases SQLite anteriores.

Archivos modificados o añadidos:
- `database.py`: estadísticas, progreso de misiones, oro y pago transaccional.
- `quest_data.py`: texto y configuración del primer encargo.
- `keyboards.py`: botones de tablón, investigación, elección e informe.
- `handlers.py`: flujo de misión y validación de propiedad del personaje.
- `tests/test_quests.py`: pruebas de persistencia, recompensa única y límite de nivel.
- `.github/workflows/tests.yml`: compilación Python y pytest automáticos en cada push y pull request.

### Próxima fase

1. Implementar combate por turnos con enemigo, vida, ataque, defensa y registro de resultados.
2. Completar el primer arco de misiones de cada facción y el contenido de zona inicial hasta nivel 5.
3. Definir y probar la curva de experiencia del 1 al 60 antes de aprobar valores definitivos.
4. Añadir inventario, equipo y botín.
5. Construir profesiones y subasta respetando la elección libre de dos profesiones por personaje.
6. Diseñar y probar la simulación de mazmorras automáticas y sus talentos específicos.

**Límite actual:** la primera misión es narrativa y no contiene todavía combate. El bot aún no está conectado a un token nuevo ni se ha validado en un despliegue real.

## 13.3 Tercera entrega — presentación narrativa y compatibilidad raza-clase

**Estado: implementado en la rama de trabajo; pendiente de CI y revisión antes de integrar.**

- Se incorporaron emojis temáticos discretos al prólogo público, a la selección de facción, a la presentación de razas y clases y a los botones principales.
- Se añadieron iconos identificativos a las 14 razas y a las diez clases candidatas.
- Se creó una matriz provisional de cinco clases compatibles por raza, centralizada en game_data.py.
- La pantalla de selección muestra exclusivamente las clases compatibles con la raza elegida.
- El callback vuelve a validar que la clase pertenezca a la raza y facción seleccionadas.
- La base de datos valida la misma regla al crear el personaje, evitando saltarse las restricciones mediante botones antiguos o llamadas directas.
- Se añadieron pruebas para comprobar cobertura, límites de opciones y rechazo de combinaciones incompatibles.
- Se corrigió el título de la crónica ampliada de KAME ANK a GAME ANK y se añadieron emojis a los encabezados.

**Pendiente de aprobación:** revisar cada combinación de la matriz raza-clase. Los nombres de razas, clases y talentos continúan siendo candidatos. Los emojis son presentación y no alteran reglas ni balance.

### 13.4 Cuarta entrega — combate, objetos y botín

**Estado: integrado en main; compileall y pytest superados en GitHub Actions. La verificación funcional en Telegram sigue pendiente.**

- Se implementó combate por turnos con persistencia SQLite, ataque básico, técnica inicial de clase, victoria, derrota y huida.
- Las victorias entregan XP y monedas y pueden añadir objetos a la mochila. La liquidación del combate usa una transacción que impide recompensas duplicadas por pulsaciones repetidas.
- El equipo equipado modifica ataque y defensa. Se amplió el catálogo de objetos con piezas específicas de enemigos, diferentes ranuras y calidades.
- Se añadieron doce criaturas para niveles 1–10, incluyendo tres élites y dos jefes. Los élites tienen ataques especiales; los jefes combinan ataques especiales y fase de furia.
- Cada criatura tiene su propia tabla de botín con probabilidades y posibilidad de no obtener objeto.
- Los valores de daño, XP, oro, rarezas y probabilidades siguen siendo cifras de prototipo pendientes de balance.

### 13.5 Quinta entrega — cadena principal de misiones hasta nivel 10

**Estado: integrado en main; compileall y pytest superados en GitHub Actions.**

- El tablón pasó de una misión a trece misiones principales encadenadas entre niveles 1 y 10.
- La cadena combina dos investigaciones narrativas con decisiones y once objetivos de caza, incluidos encargos para élites y jefes.
- Las victorias contra el enemigo objetivo actualizan el progreso en la misma transacción que liquida el combate.
- Las misiones tienen requisitos de nivel y prerrequisitos; sus recompensas pueden incluir piezas concretas del catálogo.
- La experiencia otorgada y la curva actual son provisionales. Se necesita una simulación global antes de aprobar el ritmo de avance.

### 13.6 Sexta entrega — contratos diarios

**Estado: integrado en main; compileall y pytest superados en GitHub Actions.**

- Cada personaje puede recibir un contrato diario rotativo, asignado por fecha UTC.
- La misión se mantiene igual durante ese día aunque el proceso se reinicie.
- El objetivo se elige entre enemigos normales o élite disponibles para el nivel del personaje; el contenido diario actual está calibrado para niveles 1–10.
- Solo vencer al enemigo asignado suma progreso. El contador se actualiza dentro de la misma transacción que la victoria.
- Al completar el objetivo, el jugador reclama una vez XP, monedas y, cuando la tirada asignada lo concede, un objeto del botín asociado.
- Un nuevo contrato se genera al cambiar el día UTC. Los límites y recompensas siguen sujetos a balance.

**Pendiente inmediato:** ampliar los poderes activos de las clases (máximo inicial aprobado de cinco por clase), después concretar el árbol de talentos de combate. La rama de talentos para mazmorras automáticas se mantendrá separada y no se implementará la simulación definitiva hasta cerrar su flujo de juego con el propietario.
 
### 13.7 Séptima entrega — cinco técnicas activas por clase

**Estado: integrado en main; compileall y pytest superados en GitHub Actions.**

- Cada una de las diez clases dispone de cinco técnicas activas originales.
- Las técnicas se desbloquean provisionalmente en niveles 1, 5, 10, 20 y 30.
- El jugador puede abrir el selector de habilidades durante el combate y elegir una técnica desbloqueada.
- Las técnicas usan recargas por rondas y pueden especializarse en daño, curación, escudos temporales o penetración de armadura.
- El selector muestra las técnicas futuras y el nivel necesario para desbloquearlas.
- Esta entrega no implementa todavía los árboles de talentos. La rama normal de combate y la rama de expediciones automáticas se mantienen como progresiones distintas, según la decisión aprobada.
- Nombres, efectos, niveles de desbloqueo y valores de las habilidades son provisionales y necesitan balance y aprobación.

### 13.9 Novena entrega — árbol provisional de talentos de combate

**Estado: integrado en `main`; GitHub Actions pasó compilación y pruebas.**

- Cada una de las diez clases dispone de seis nodos de talentos de combate: dos por tier, con cinco rangos máximos por nodo.
- Los puntos se obtienen desde nivel 10: uno al nivel 10 y otro cada dos niveles. El límite jugable actual es nivel 40, por lo que cada rama dispone de hasta 16 puntos.
- Los tiers 2 y 3 exigen inversión acumulada previa de 5 y 10 puntos respectivamente, además de sus requisitos de nivel.
- Los rangos se guardan en SQLite por personaje y por rama. La inversión valida clase, nivel, puntos disponibles, rango máximo y prerrequisitos dentro de una transacción.
- Los efectos de combate se aplican al combate manual: daño de ataques básicos y técnicas, defensa, curación, escudos y penetración.
- El jugador accede desde el menú del personaje o con `/talentos`.
- La rama de expediciones automáticas también tiene seis nodos para cada una de las diez clases. Ya permite invertir puntos y guardarlos en una reserva separada de la rama de combate.
- **Pendiente:** construir el simulador de mazmorras y conectar los efectos de expedición a sus resultados. Por ahora el menú avisa que esas bonificaciones están guardadas, pero aún no modifican una expedición.
- Los puntos no se pueden reiniciar todavía. Los valores por rango, efectos y requisitos siguen siendo provisionales y requieren balance y aprobación.

### 13.10 Décima entrega — cuarta región: Bosque de Vaelora

**Estado: integrado en `main`; las pruebas de contenido y progresión pasan.**

- Amplía el contenido jugable hasta nivel 40 con el Bosque de Vaelora.
- Añade diez criaturas nuevas, incluidas tres élites y un jefe de región, con ataques especiales, furia y tablas de botín propias.
- Añade 17 piezas de equipo de nivel 31–40, con objetos épicos y tres recompensas legendarias posibles.
- Añade once misiones enlazadas a la derrota del Archivista de la ruta inversa: una investigación con dos caminos narrativos y diez objetivos de caza.
- Los menús de exploración y tablón cambian al puesto de raíces de Vaelora desde nivel 31.
- Los contratos diarios seleccionan objetivos normales o élite de la cuarta región.
- Los valores de vida, daño, experiencia, oro y botín son provisionales y requieren balance.

### 13.11 — Persistencia de la pantalla de creación y lectura del lore

**Estado: integrado en `main` y con pruebas automatizadas superadas; falta prueba funcional real en Telegram.**

- Volver a leer la historia es una consulta narrativa: no borra personajes ni modifica la sesión de creación. La pantalla de historia conserva un botón de regreso al personaje o a la lista.
- La navegación con botones inline actualiza el mensaje del menú en lugar de enviar una pantalla nueva.
- La sesión de creación guarda el identificador del mensaje del bot que muestra el campo del nombre. Al recibir el nombre, el bot actualiza ese mismo mensaje con el resultado o con el error, en vez de publicar otra pantalla.
- Las bases SQLite existentes reciben una migración compatible para guardar el identificador de pantalla; no se eliminan ni reinician personajes.
- Al recibir el nombre, el bot también intenta borrar el mensaje del jugador para mantener la pantalla de menú visible y evitar saltos del historial.
- Los mensajes de nombre ya procesados se intentan borrar para evitar que el historial se llene con entradas de formulario.
- **Pendiente:** el código actual no contiene módulos ni handlers de chat global, chat de facción o chat de amigos. No se debe presentar esa función como implementada ni atribuirle el comportamiento del menú hasta construir y probar esos sistemas.

### 13.12 — Correcciones de combate, pasivas raciales y equipo inicial

**Estado: integrado en `main`; CI superada.**

- Se corrigió el manejo de callbacks para que habilidad, personaje y tipo de acción se interpreten por separado. Se añadieron pruebas del turno real y de la validación de propiedad del personaje.
- Se aplican seis pasivas raciales compatibles con el motor actual: Auralis (sanación), Brumarios (evasión), Keldran (resistencia física), Varkh (daño con salud baja), Umbríos de Khar (crítico) y Kharvek (robo de vida).
- Las otras ocho pasivas siguen pendientes de sus mecánicas: recursos de clase, precisión, resistencias por tipo, controles, sangrado e iniciativa.
- Los nuevos personajes reciben nueve objetos iniciales: un arma adecuada a su clase y ocho piezas básicas. La entrega ocurre en la misma transacción que crea al personaje.
- El kit inicial no se regala a personajes ya existentes y no se ha reiniciado ni sustituido la base de datos real.

### 13.13 — Límite jugable actual y ramas de expedición

**Estado: integrado parcialmente; CI superada.**

- El límite jugable de progresión queda en nivel 40, que coincide con la última región y los enemigos disponibles.
- Combate, misiones y encargos diarios dejan de subir niveles después del 40. Los personajes existentes no se rebajan si ya superaban ese nivel.
- El esquema SQLite conserva provisionalmente su límite técnico de 60 para evitar una migración destructiva; el código de progresión aplica el límite jugable 40.
- La segunda rama de talentos ya permite inversión independiente para las diez clases. Los efectos se calcularán y guardarán, pero aún falta el simulador para que influyan en las mazmorras.
- El detalle de tareas, commits, pruebas y estados de Telegram se mantiene en `ARREGLOS.md`.

### 13.14 — Auditoría de sincronización y cobertura del equipo (2026-12-12)

**Estado: CONTROLES AUTOMÁTICOS AÑADIDOS; PRUEBA EXTERNA DE STAGING PENDIENTE.**

- Se incorporó `verify_sync_staging.py` para probar el `GitHubStore` real contra un repositorio privado aislado. La herramienta exige credenciales `GH_STAGING_*` separadas, rechaza reutilizar `GH_DATA_REPO` o `GH_TOKEN`, verifica que el repositorio remoto sea privado y crea un archivo de prueba con nombre único.
- La prueba de staging publica y restaura datos ficticios de personaje, inventario y misión; también comprueba que una segunda instancia con una copia antigua no sobrescriba el respaldo más reciente. El archivo temporal se elimina al terminar. No se debe ejecutar contra `GAME-ANK-DATA`.
- Se añadió `tests/test_sync_staging.py` para comprobar que la configuración de staging falla de forma segura ante credenciales ausentes, repositorio/token de producción o rutas inválidas.
- Se añadió `tests/test_balance_audit.py` para vigilar la cobertura del catálogo: 107 objetos, **107 con fuente actual y ninguno sin fuente**; 99 IDs en botín, 45 como recompensas de misión y 11 en el kit inicial. Las referencias desconocidas y los cambios inesperados de cobertura hacen fallar las pruebas.
- Los doce objetos que no tenían fuente (niveles 4 y 8) se asignaron el 2026-12-13 como botín de nueve criaturas de Aster, repartiendo las mismas ventanas de probabilidad ya auditadas.
- Las pruebas también registran las ventanas actuales de botín y los huecos de equipo por región: faltan botas en Nhalor y botas/mano secundaria en Orveth. Esos huecos no se cubrieron porque el catálogo no contiene piezas de esos niveles y crearlas queda fuera de la fase de reparación.
- GitHub Actions pasó compilación y **234 pruebas** en el commit `1dfc28e20364e19c04f7608a4b1f3ed1342b8dc3` (run `48978990151`).
- **Pendiente:** ejecutar la prueba contra un repositorio privado de staging con una credencial separada, y completar la verificación funcional en Telegram/Render. El resultado de GitHub Actions no sustituye esas pruebas reales.

### 13.15 — Auditoría de mitigación defensiva (2026-12-12)

**Estado: HALLAZGO REPRODUCIDO POR PRUEBA AUTOMÁTICA; REBALANCE PENDIENTE.**

- En el diagnóstico inicial el motor restaba la defensa como valor plano y varios golpes quedaban en 1 punto. Esa fórmula fue sustituida después por mitigación de rendimientos decrecientes; el comportamiento vigente se describe en 13.17.
- Se simuló una pieza de mayor defensa por ranura, usando únicamente objetos con fuente actual y requisito de nivel alcanzado. Se comparó la defensa base más equipo con el peor golpe disponible en cada nivel, incluyendo la coincidencia de ataque especial y furia.
- Resultados: nivel 1, 14 de defensa frente a 11 de golpe máximo; nivel 5, 35 frente a 28; nivel 10, 83 frente a 44; nivel 15, 121 frente a 50; nivel 20, 161 frente a 83; nivel 25, 202 frente a 93; nivel 30, 267 frente a 140; nivel 35, 290 frente a 136; nivel 40, 380 frente a 192.
- Con una configuración completa de ese techo teórico, el jugador recibe el mínimo de 1 punto por contraataque. En niveles 10–35 bastan tres ranuras con las mejores piezas disponibles para alcanzar el umbral; en niveles 5 y 40 bastan cuatro, y en nivel 1 cinco.
- Es una simulación de techo de equipo alcanzable, no una predicción del equipo medio de cada jugador. Señala una posible trivialización de los encuentros cuando se completa parte del equipo.
- Se añadió una prueba de caracterización en `tests/test_balance_audit.py`. GitHub Actions pasó compilación y **235 pruebas** en el commit `9573357ecf5fc4c383ad9816c3f5278416e6ae51` (run `48979409861`).
- En esta revisión inicial no se cambiaron estadísticas de objetos; la fórmula se corrigió posteriormente en la sección 13.17 sin reducir los valores del catálogo. Sigue pendiente medir combates completos por clase, región y equipo.

### 13.16 — Inspección del equipo y visualización de atributos (2026-12-12)

**Estado: IMPLEMENTADO EN CÓDIGO Y PRUEBAS; VALIDACIÓN MANUAL EN TELEGRAM PENDIENTE.**

- Los botones de la mochila muestran el nombre de la pieza y sus bonificaciones de ataque/defensa. Pulsarlos abre primero una ficha de inspección; ya no equipa automáticamente.
- La ficha muestra rareza, ranura, nivel requerido, ataque y defensa de la pieza; identifica la pieza equipada actualmente en esa ranura y calcula el cambio de atributos y los totales previstos si se sustituye.
- Una pieza bloqueada por nivel no ofrece el botón de equipar. La operación final sigue validándose en el servidor y en la transacción de la base de datos.
- La pantalla de equipo enumera las piezas puestas y muestra el ataque y defensa finales que se usan en combate. La ficha principal también presenta base + equipo + talentos defensivos.
- Se comprobó que `player_profile` ya sumaba correctamente el ataque y defensa del equipo. El vacío principal estaba en la información que veía el jugador: no aparecían esos totales en la ficha y el flujo de mochila no tenía una comparación previa.
- Se añadieron pruebas para la inspección, comparación de una espada con la pieza actual, bloqueo por nivel, pantalla de equipo y actualización de los atributos del perfil.
- GitHub Actions pasó compilación y **240 pruebas** en el commit `0443948f7406a9960003eaa31c394d5a0bfe3a54` (run `48980665699`).

### 13.17 — Mitigación defensiva con rendimientos decrecientes (2026-12-12)

**Estado: FÓRMULA CORREGIDA Y PRUEBAS AUTOMÁTICAS SUPERADAS; BALANCE COMPLETO DE ENCUENTROS PENDIENTE.**

- La defensa ya no se resta punto por punto del ataque. El daño bruto se escala con `redondear(daño × 200 / (200 + defensa))`, con mínimo 1. El escudo se descuenta después de aplicar la mitigación.
- Los valores de los objetos y los atributos base no se modificaron. La fórmula mantiene la mejora defensiva de las piezas, pero evita que acumular defensa anule por completo los ataques.
- En los nueve controles del nivel 1 al 40, el peor golpe de referencia con defensa base y con el mejor conjunto completo queda así: nivel 1, 11→10; nivel 5, 27→24; nivel 10, 42→31; nivel 15, 46→31; nivel 20, 75→46; nivel 25, 82→46; nivel 30, 121→60; nivel 35, 115→56; nivel 40, 159→66.
- El golpe de referencia de 192 puntos frente a 380 de defensa ahora produce 66 de daño, en vez de 1. El efecto del equipo sigue siendo importante sin volver invulnerable al personaje.
- Se actualizaron las pruebas de escudos y navegación que reflejaban la antigua resta plana y se añadieron pruebas de la fórmula en el motor y en los nueve tramos de nivel.
- GitHub Actions pasó compilación y **240 pruebas** en el commit `0443948f7406a9960003eaa31c394d5a0bfe3a54` (run `48980665699`).
- **Pendiente:** validar las conclusiones con adquisición real del equipo, partidas de jugadores y el comportamiento de Telegram/Render. No retocar estadísticas por la simulación automática sin comprobar antes fuentes, probabilidades, accesibilidad y ritmo normal de progreso.

### 13.18 — Regeneración a 0 HP, guía del equipo inicial y simulación real del combate (2026-12-12)

**Estado: CORRECCIONES DE REGENERACIÓN Y ORIENTACIÓN IMPLEMENTADAS; AUDITORÍA DE BALANCE REPRODUCIBLE INTEGRADA; VALIDACIÓN MANUAL PENDIENTE.**

- Si un personaje termina un combate con 0 HP, ya no recibe salud completa gratis al intentar iniciar otro. El inicio se bloquea hasta que la regeneración por tiempo le devuelva al menos 1 punto. La prueba cubre el estado antes del intervalo y después de un minuto completo.
- El menú Explorar comunica salud actual, cantidad regenerada por minuto, que el tiempo desconectado cuenta y que la recuperación se pausa en combate. La pantalla de combate recuerda esa pausa.
- El perfil de combate expone el número de piezas equipadas. Cuando el personaje no lleva ninguna, la ficha indica que el kit inicial está en la mochila y explica cómo inspeccionarlo y equiparlo.
- Se añadió `combat_balance_simulation.py`, ejecutado automáticamente en GitHub Actions. Llama a `player_profile` y `resolve_turn`, no modifica SQLite y compara diez clases, nueve niveles de control, todos los encuentros disponibles y seis perfiles de equipo: sin equipo, kit inicial específico de clase, solo recompensas garantizadas de misiones, tres mejores piezas, seis mejores piezas y conjunto teórico completo.
- La ejecución de 32 repeticiones por encuentro produjo **76.800 combates**. Victorias globales: sin equipo 43,50%; kit inicial 48,45%; recompensas garantizadas de misiones 100%; tres mejores piezas 93,23%; seis mejores piezas 100%; conjunto completo 100%.
- Con kit inicial, la tasa global por rango es 56,48% contra normales, 37,34% contra élites y 38,19% contra jefes. Por nivel, el kit inicial pasa de 57,42% en nivel 20 a 0% en 25, 30, 35 y 40.
- **Hallazgo principal:** equipando las mejores piezas que ya se habrían recibido al completar las misiones principales desbloqueadas, la tasa de victoria es 100% en los nueve puntos de control, incluidos élites y jefes. El perfil no usa drops aleatorios, pero supone completar la cadena principal y equipar las recompensas.
- Con tres mejores piezas de cualquier fuente, las victorias por nivel 25/30/35/40 son 100%/75%/95,88%/62,50%; con seis piezas son 100% en todos los puntos de control. Los perfiles de tres y seis piezas siguen siendo conjuntos teóricos elegidos por suma de ataque+defensa, no una estimación de la posesión media de los jugadores.
- La herramienta informa también curación acumulada. Con kit inicial, los valores medios de muestra son Juramentado 26,1, Luminar 49,7, Guardaverde 53,56 y Vinculador 56,5 puntos por combate. La política de acción es heurística, se desactivan talentos y pasivas raciales, y cada encuentro empieza con salud completa; los resultados sirven para localizar riesgos, no para declarar el balance terminado.
- No se cambiaron los atributos de enemigos, habilidades, objetos, XP, oro ni botín. Se prioriza mejorar la claridad de las recompensas y comprobar la progresión con jugadores antes de alterar valores.
- Las recompensas de misiones y los drops ahora presentan estadísticas de la pieza y una instrucción para abrir Mochila, inspeccionar y equipar. La ficha del personaje también advierte cuando el kit inicial sigue sin equipar.
- GitHub Actions pasó compilación, **250 pruebas** y el simulador en el run `48986873153`, commit `d915483e2b6568bb7d051027fe521e1428a3fcdf`.

## 14. Reglas de trabajo del proyecto

1. Este archivo es la referencia principal del alcance y las decisiones.
2. No borrar ni reemplazar este archivo sin autorización expresa del propietario.
3. Antes de cambiar una regla de juego, actualizar aquí la decisión.
4. No marcar una función como terminada hasta que exista implementación y prueba.
5. Cada fase debe quedar ejecutable antes de añadir complejidad innecesaria.
6. Mantener compatibilidad con los recursos limitados del alojamiento gratuito.
7. Si una limitación del proveedor obliga a cambiar arquitectura, documentar el motivo y las consecuencias.
8. Priorizar primero una experiencia pequeña, estable y divertida; después ampliar el mundo.
9. Distinguir siempre las decisiones aprobadas de las ideas provisionales y las tareas pendientes.

## 15. Registro de decisiones y estado

| Elemento | Estado |
|---|---|
| Repositorio elegido: MINECRAFT-RUSTANK | Confirmado |
| Rama de trabajo: main | Confirmada |
| Plataforma: bot de Telegram | Confirmada |
| Nombre del proyecto: GAME ANK | Oficial según §1; el catálogo y los nombres internos del mundo siguen provisionales |
| Inspiración: MMORPG clásico estilo WotLK 3.3.5a y clases posteriores | Confirmada como referencia |
| Universo y contenido originales | Regla del proyecto |
| Dos facciones: Pacto y Legión | Confirmadas |
| Historia: antigua hermandad dividida por el destino de una gema | Confirmada como base narrativa |
| Gema partida en dos; cada facción conserva un fragmento | Confirmado |
| /start presenta introducción neutral y elección de facción | Confirmado |
| Siete razas exclusivas para cada facción (14 en total) | Confirmado |
| Clases compatibles por raza; no todas las razas pueden acceder a todas las clases | Matriz provisional implementada; revisión y aprobación pendiente |
| Emojis discretos para mejorar la lectura del prólogo y la crónica | Implementado en story.py y LORE_DEL_MUNDO.md |
| Cada raza tendrá un talento racial con ventaja pequeña en combate | Confirmado |
| Clases inspiradas en el repertorio de WoW, incluidas posteriores | Dirección confirmada; lista final pendiente |
| Máximo inicial de cinco poderes por clase | Confirmado |
| Cada clase tendrá dos ramas de talentos: combate normal y expediciones/mazmorras automáticas | Confirmado como estructura |
| La rama automática mejora el rendimiento del personaje en la simulación de mazmorras | Árboles para diez clases, inversión independiente y simulador integrados en `main`; faltan calibración y validación real |
| Nivel máximo del personaje | Límite jugable actual 40; nivel 60 queda como objetivo de expansión futura, pendiente de contenido y balance |
| Acceso a mazmorras desde nivel 5 | Confirmado como nivel mínimo de desbloqueo |
| Mazmorras repetibles con distintas dificultades y mejor botín en dificultades superiores | Confirmado; escalones, requisitos y recompensas pendientes |
| Desbloqueo de arena desde nivel 15 | Confirmado como nivel mínimo de desbloqueo |
| Mochila mejorable y banco separado | Confirmado como dirección; capacidades, mejoras y costes pendientes |
| Misiones organizadas por zona, suficientes para la progresión de cada región | Cuatro regiones con 46 misiones principales hasta nivel 40 implementadas; ampliar hacia el nivel 60 |
| Misiones diarias y mazmorras como vías para obtener objetos | Contratos diarios 1–40 y primera mazmorra integrados en `main`; faltan más instancias, calibración y validación real |
| Curva de experiencia progresiva hasta nivel 60, primeros niveles más fáciles y niveles posteriores más exigentes | Confirmado; estudio y cifras pendientes |
| Separar experiencia de personaje y experiencia profesional | Propuesta de diseño en estudio |
| Profesiones recolectoras con techos de habilidad por zona | Propuesta de diseño en estudio |
| Máximo de dos profesiones por personaje | Confirmado |
| Libertad para elegir cualquier combinación de dos profesiones: dos recolectoras, dos normales o una de cada tipo | Confirmada |
| Comprar materiales en la subasta si el personaje no tiene profesión recolectora | Confirmado |
| Control de existencias, reaparición y rendimiento de recursos para evitar farmeo abusivo | Propuesta de diseño en estudio |
| Nombres y talentos de las razas | Borradores creados para probar el flujo; pendientes de aprobación y balance |
| Clases de lanzamiento y cinco poderes de cada una | Diez clases candidatas; cinco técnicas activas provisionales implementadas por clase, pendientes de aprobación y balance |
| Balance de combate, atributos y progresión | Auditoría reproducible integrada; las recompensas garantizadas de misiones al empezar cada nivel ganan el 100% de la muestra corregida al equiparse; falta comprobar uso real, drops y ritmo de adquisición antes de ajustar valores |
| Entidad del Devorador y secreto de los fragmentos | Propuesta narrativa pendiente de aprobación |
| Python 3.11+ + aiogram 3.34.0 + SQLite | Implementado; CI de main superada; despliegue en Render reportado como operativo, pero este último código aún requiere verificación funcional en Telegram |
| Alojamiento Render | Configuración y estado saludable reportados el 11 de diciembre de 2026; no implica garantía de uptime |
| Cadena principal de misiones niveles 1–40 | 46 misiones implementadas (5 investigaciones y 41 cacerías), con prerrequisitos encadenados, recompensas y pruebas; CI superada |
| Combate por turnos | 42 criaturas, cinco técnicas activas por clase, cuatro regiones, botín y recompensas; callbacks, visualización de estadísticas y mitigación de defensa corregidos; simulación de 64.000 combates integrada; balance final y validación manual pendientes |
| Kit inicial y recompensas de equipo | Se entrega en la mochila con arma adaptada a clase; ficha, recompensa de misión y botín muestran estadísticas y guían al jugador para inspeccionar y equipar antes de luchar |

### Historial
- Se creó la primera base funcional del bot: inicio narrativo, selección de facción/raza/clase, creación de personajes y persistencia SQLite. El despliegue en Render y el polling de Telegram fueron reportados como operativos el 11 de diciembre de 2026; quedan pruebas funcionales recurrentes y verificación de recuperación de datos.
- Se amplió la historia en `LORE_DEL_MUNDO.md` con una crónica de Alderyn y el origen de la fractura. Los nombres y acontecimientos nuevos se mantienen como borradores pendientes de aprobación.
- Se implementó la primera misión narrativa persistente, con dos pistas alternativas, registro de etapa y recompensa transaccional de prueba. Se añadieron pruebas automáticas para impedir el doble cobro.
- Se configuró GitHub Actions para compilar y ejecutar las pruebas en cada cambio. La primera ejecución de esta fase terminó con compilación y 8 pruebas superadas; las pruebas actuales vuelven a ejecutarse en cada actualización.
- El 12 de diciembre de 2026 se corrigió el caso de 0 HP para que la regeneración tenga que recuperar al menos 1 punto antes de iniciar otro combate; se aclaró visualmente el uso del kit inicial sin equipar.
- Se añadió una simulación reproducible que utiliza el motor real de combate y compara clases, enemigos, rangos y cinco perfiles de equipo. El CI de run `48986277892` completó 64.000 combates y 248 pruebas; se documentó una caída de victorias con kit inicial en los niveles altos, sin cambiar todavía valores de combate.

- Se confirmó que cada personaje podrá elegir libremente dos profesiones de cualquier tipo: dos recolectoras, dos normales o una de cada tipo. Quien no elija recolección podrá comprar materiales a otros jugadores mediante la subasta.
- Inicio del proyecto: se seleccionó el repositorio MINECRAFT-RUSTANK para reutilizarlo como base vacía del MMORPG de Telegram.
- Se creó este archivo como documento maestro de alcance, arquitectura, decisiones y progreso.
- Se registró la visión de GAME ANK: dos facciones nacidas de una antigua hermandad, enfrentadas por los dos fragmentos de una gema primordial.
- Se aprobó el flujo inicial /start → introducción neutral → elección de facción → elección de raza → elección de clase → creación del personaje.
- Se aprobó que cada facción tenga siete razas exclusivas (14 en total), cada una con un talento racial de ventaja pequeña en combate.
- El 11 de diciembre de 2026 se integró la tercera entrega: emojis temáticos para el prólogo y la crónica; matriz provisional de cinco clases compatibles por raza; filtrado visual y validación en callback y SQLite. GitHub Actions completó compileall y pytest correctamente. La matriz sigue pendiente de aprobación final.
- Se aprobó comenzar con un máximo de cinco poderes por clase y estudiar clases de distintas etapas de World of Warcraft para definir la lista original de lanzamiento.

- Se estableció un nivel máximo de 60 para los personajes.
- Se estableció que las mazmorras comiencen a desbloquearse desde el nivel 5.
- Se estableció que la arena se desbloquee desde el nivel 15.
- Se confirmó que el juego tendrá almacenamiento de objetos; queda por definir su organización, capacidad y funcionamiento (inventario personal y posible banco).

- Se confirmó separar la mochila personal del banco de almacenamiento, y que la mochila pueda mejorarse.
- Se estableció que las misiones estarán organizadas por zonas y que cada zona tendrá contenido suficiente para la progresión prevista; la zona inicial deberá permitir avanzar aproximadamente hasta nivel 5.
- Se definieron las misiones diarias y las mazmorras como vías para conseguir objetos y equipo.
- Se estableció que la progresión hasta el nivel 60 requiera dedicación: los primeros niveles serán más fáciles y el requisito de experiencia aumentará progresivamente. Se estudiará la curva oficial de WoW como referencia, pero se diseñará y balanceará una curva propia; las cifras aún no están definidas.

- Se confirmó que las mazmorras tendrán varias dificultades y podrán repetirse al avanzar de nivel; las dificultades superiores ofrecerán retos mayores y posibilidad de obtener equipo de mayor calidad. El número de dificultades, requisitos y botín exacto quedan pendientes de diseño y balance.

- Se aprobaron dos ramas de talentos por clase: una rama normal de combate y otra especializada en el desempeño de las mazmorras automáticas. La inversión en la rama automática mejorará la calidad del desempeño del personaje en la simulación; los talentos concretos, rangos y reglas de esa simulación quedan pendientes de diseño.

- Se inició el diseño de la progresión hasta nivel 60 y de las profesiones de recolección. Se documentó como propuesta en estudio separar XP del personaje y XP profesional, limitar la progresión profesional por zona y controlar la disponibilidad, reaparición y rendimiento de los recursos. No se fijaron cifras definitivas; quedan sujetas a simulaciones y aprobación.


## Registro histórico de cuentas e informes (implementación técnica v3)

La tabla `users` sigue siendo la identidad maestra vinculada al ID numérico de Telegram. La versión 3 añade `account_activity` y triggers transaccionales para conservar eventos de cuenta y progreso: alta/actividad, creación y evolución de personajes, estadísticas, mochila, banco, equipo, misiones, encargos diarios, talentos y combates. El informe de base de datos debe poder reconstruir el estado actual de cada cuenta y consultar su historial. La migración es aditiva: no sustituye ni elimina el progreso existente. La API interna es `GameDatabase.get_accounts_report()` y `GameDatabase.get_account_activity(telegram_id)`.


## Administración y control de cuentas (acceso privado)

El bot valida los permisos de administración por el ID numérico de Telegram mediante la variable privada de entorno `ADMIN_TELEGRAM_IDS`, separada por comas. Los usernames no conceden permisos. Los comandos protegidos son `/admin`, `/cuentas` y `/cuenta ID_TELEGRAM`. La lista de administradores no se almacena en el repositorio público ni se puede modificar desde el propio bot; su gestión se hace en el entorno privado del hosting. La activación del ID propietario en producción requiere configurar `ADMIN_TELEGRAM_IDS` en Render y probar el acceso real.


## 8.7.1 — Comunidad social y eventos (actualización 2026-12-16)

- La integración de gremios en `main` incluye directorio, búsqueda/unión por botones, invitaciones de amigos, roles, permisos, transferencia de liderazgo, chat e historial. El límite permanece en 30 miembros.
- Los servicios de amigos y referidos ya existen. La PR #38 integró estos sistemas en el menú Comunidad con solicitudes/aceptación y registro de código mediante respuestas guiadas, sin obligar a usar comandos.
- El programa de referidos conserva una recompensa única de 100 monedas para el invitador y el nuevo jugador cuando el primer personaje del referido alcanza nivel 5. El código no debe poder cambiarse después de registrarlo.
- Se incorpora una primera agenda de eventos: título, descripción, fecha/hora con zona horaria convertida a UTC, rango de nivel, aforo y registro de participantes. La inscripción se valida por cuenta/personaje, nivel y plazas disponibles.
- La publicación y cierre de eventos se restringe al ID numérico autorizado en `ADMIN_TELEGRAM_IDS`; si la variable no está configurada, el acceso falla de forma segura.
- Esta primera fase no incluye todavía recordatorios automáticos, control de asistencia ni distribución de recompensas de evento. Esas funciones quedan como siguiente iteración tras probar el registro de eventos.
- **Estado de implementación:** PR #38 integrada en `main` mediante commit `7b2823a`; GitHub Actions run `49793718560` aprobó compilación, 337 pruebas y simulación de balance. No está confirmado que Render haya recogido este commit desde `main`. La validación funcional real en Telegram sigue pendiente.

- **Corrección de momento de recompensas (rescate de PR #22, 2026-12-16):** el perfil `recompensas_mision` ya no incluye equipo de misiones desbloqueadas en el mismo nivel; representa el equipo garantizado al empezar el nivel. Nueva corrida de 76.800 combates: sin equipo 43,50%; kit inicial 48,95%; recompensas de misión 100%; tres mejores piezas 92,24%; seis mejores piezas 100%; conjunto completo 100%. El 100% persiste incluso con la cota conservadora, pero sigue siendo un perfil teórico que supone completar y equipar la cadena; no sustituye medición con jugadores. Las cifras anteriores a esta corrección quedan como historial.

- **Auditoría XP reconciliada (2026-12-16):** con el multiplicador provisional vigente, la XP acumulada para alcanzar los niveles 5/10/15/20/30/40 es 782 / 6.512 / 19.933 / 39.989 / 96.404 / 202.919. Son cifras de auditoría del límite jugable 40, no aprobación del balance ni apertura de niveles 41–60.

## 2026-12-16 — Correcciones de acceso a la app (orden del propietario)

- Se retira de la app la entrada «Código del bot»: la pantalla de acceso queda solo con **Entrar** y **Crear cuenta** por Gmail. En Configuración ya no se puede enlazar Telegram; solo se ofrece desvincularlo si la cuenta lo tuviera enlazado. El bot en sí no se apaga todavía: eso va en la fase final del reinicio, tras el registro del propietario.
- «Crear cuenta» y «Entrar» ya no parecen muertos: los formularios se muestran siempre (entrar con una cuenta existente funciona aunque el correo aún no esté configurado), cada botón valida y responde con un aviso grande y claro en pantalla, con indicador de carga. Sin SMTP, el aviso dice «El registro por correo se está activando. Vuelve en un rato».
- **Cuenta existente protegida:** intentar crear de nuevo un Gmail ya registrado (verificado, enlazado a Telegram o con registro pendiente, incluidas variantes con puntos/+sufijo/googlemail) se rechaza con «Esa cuenta ya existe» y no toca contraseña, personajes ni sesiones. Antes, un registro pendiente sí sobrescribía la contraseña al reintentar; eso quedó eliminado con prueba de regresión.

## 2026-12-16 — Paginación completa de la app (orden del propietario)

- Orden: «paginación completa en la aplicación: el inicio, el registro de cuenta tiene que ser página, la creación de personajes, la facción, elegir la raza y la clase; la raza tendrá una historia y las clases tendrán una explicación, como es una pantalla de un teléfono y podemos meter más información».
- **Cada paso, su página** en la PWA: `#/bienvenida` (portada: qué es GAME ANK, historia de Ankara, facciones y accesos), `#/entrar` y `#/registro` como páginas propias (con `#/verificar` y `#/recuperar` para los códigos), y creación de personaje en 4 páginas: `#/crear` facción (lema, descripción, historia y camino de cada una), `#/crear/raza` (solo razas de la facción, cada una con **historia**, talento y clases compatibles), `#/crear/clase` (solo clases compatibles, cada una con **explicación**, cómo se juega y rol en grupo) y `#/crear/nombre` (nombre y resumen antes de crear). Indicador «Paso N de 4», tarjetas tocables con selección visible y botón atrás en cada paso sin perder lo elegido (selección en memoria + `sessionStorage` si la página se recarga; entrar a un paso sin el anterior redirige al paso que falta).
- **Contenido:** `creation_content.py` añade historia de las 2 facciones y las 14 razas y explicación de las 10 clases, en el tono de `LORE_DEL_MUNDO.md`, sin cambiar nombres, compatibilidades ni valores del catálogo provisional; `creation_catalog()` los sirve sin mutar `game_data`. Sin arte de raza/clase todavía: icono y tarjeta cuidada, sin huecos rotos (el arte por ID sigue preparado).
- **Sin romper nada:** el servidor sigue validando facción/raza/clase compatibles, nombre y ANK reservado solo para la cuenta owner (Frank no se bloquea); cuentas y personajes intactos; sin cambio de esquema; no se ejecutó el reinicio ni se borraron datos; sin vía de código del bot en la app; entrar/crear cuenta responden siempre con aviso claro aunque falte SMTP y una cuenta existente no se puede recrear ni se toca.
- **Pruebas:** 7 nuevas en `tests/test_creation_pages.py` (historia/explicación completas, páginas por paso servidas, incompatibilidad rechazada, ANK reservado, flujo HTTP de catálogo y creación); suite completa **452 en verde**. Estado: implementado y probado automáticamente; integración en `main`, despliegue en Render y validación real en teléfono se confirman al fusionar y comprobar `/health` y `/app`.

## 2026-12-16 — Ficha de objeto y página Mi equipo (orden del propietario)

- Orden: «para cada ítem como en el WoW 3.3.5: cuando tocas un ítem te sale abajo un container con toda la información del ítem, bien bonito; algo similar pero diferente, para los ítems de nosotros. Y una parte de equipamiento o mi equipo, con ítems a mano derecha e izquierda y en el centro una imagen de cada clase, con fondo blanco».
- **Investigación y originalidad:** se tomó solo el patrón de usabilidad clásico (orden de información, color por rareza, atributos, requisito, descripción); diseño propio de GAME ANK (oscuro fantasía, dorados), sin arte, iconos, textos ni marco de Blizzard.
- **Ficha desplegable:** al tocar un objeto en mochila, banco, mercado o equipo puesto, sube desde abajo una hoja con nombre en color de rareza, rareza y tipo, ranura, ataque/defensa, atributos en verde, nivel requerido (en rojo si aún no llegas), comparación frente a la pieza equipada, historia breve, valor en oro y acciones según contexto (equipar, quitar, vender, banco, comprar/retirar con su confirmación). Cierre con ✕, fondo o tirador.
- **Página «Mi equipo» (`#/equipo`):** columna de ranuras a la izquierda (cabeza, amuleto, capa, pecho, manos), columna a la derecha (arma, mano secundaria, piernas, pies, anillo) y en el centro el retrato de la clase sobre fondo blanco, con nombre, raza, clase, facción y nivel; debajo, atributos con desglose base + equipo. Hueco vacío elegante con icono que lleva a la mochila; pieza puesta abre su ficha. Sin scroll horizontal en teléfono.
- **Arte de clases:** generadas las **10 imágenes de clase** (Bastión, Juramentado, Rastreador, Duelista, Luminar, Tempestario, Arcanista, Vinculador, Guardaverde, Sepulcral), retrato de cuerpo entero con fondo blanco y estilo consistente, originales y sin texto; WebP ligero de 34–63 KB en `assets/classes/<id>.webp.b64`, registradas en `art_data.CLASS_ART` y visibles en Mi equipo y en la ficha de clase al crear personaje.
- **Sin romper nada:** cuentas y personajes intactos, sin cambio de esquema, no se ejecutó el reinicio, ANK reservado igual. `item_view` añade `kind_name` y `description`; el resumen de personaje y el catálogo de creación exponen `class_art`.
- **Pruebas:** 4 nuevas en `tests/test_item_card_equipment.py`; suite completa en verde (ver ARREGLOS). Estado: implementado y probado automáticamente; integración, despliegue y validación en teléfono se confirman al fusionar y comprobar `/health` y `/app`.

## 2026-12-16 — Retratos de clase como nivel 1 (corrección del propietario)

- Al ver el retrato del Duelista, el propietario corrigió: «parece un player level 60, la idea es que parezca un lvl 1».
- Nueva dirección de arte: aventureros de nivel 1 recién creados — ropa sencilla y gastada de principiante, arma básica y humilde de su clase, sin armaduras épicas, sin capas dramáticas, sin joyas ni brillos mágicos, sin pose de héroe legendario. Fondo blanco y estilo consistente entre las 10 clases; la clase se reconoce por el arma y la ropa básica.
- Regenerados los 10 retratos en `assets/classes/<id>.webp.b64` con esa dirección, ligeros para Cuba. Sin cambio de código ni de esquema.

## 2026-12-16 — Terminar el registro: «Entrar con Google» (orden del propietario)

- Orden: «Termina el registro de cuenta que no he podido entrar porque dice que le falta». Causa: faltan las variables SMTP en Render y la llave API de Render conectada no puede leer ni escribir variables de entorno (403 comprobado el 2026-12-16, también al intentar escribir `SMTP_HOST`/`SMTP_PORT`, valores no secretos).
- Decisión: añadir **«Entrar con Google»** (OAuth 2.0, flujo de código en servidor con PKCE y `state`) como vía que convive con correo+contraseña+código SMTP. Google verifica el Gmail, así que no hace falta enviar correo para registrarse por esta vía.
- Reglas que se mantienen: una cuenta por Gmail con forma canónica (puntos/`+sufijo`/googlemail = mismo correo); solo Gmail; si el Gmail ya tiene cuenta, Google entra en **esa** cuenta sin duplicar ni tocar personajes (si estaba pendiente de verificar, Google la activa y la contraseña puesta en el registro pendiente se invalida); suspendidas no entran; sesión de 30 días hasheada; secretos solo en variables privadas de Render (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` opcional).
- Cuenta creada con Google: Gmail verificado sin contraseña local al principio; en Configuración puede crear una contraseña para entrar también con correo. El registro con Google cuenta como Gmail verificado a todos los efectos (Owner por `OWNER_EMAIL`, excepción ANK, paso 2 del reinicio seguro).
- La app debe decir con claridad qué vía funciona ya y qué paso único falta del propietario (crear la credencial OAuth en Google Cloud y pegar las dos variables en Render, o configurar SMTP), en pasos cortos para el teléfono. Nada de «se está activando» sin explicar qué falta y a quién.
- Estado: decisión registrada antes de implementar; implementación, pruebas, integración y despliegue se confirman en esta misma entrega. No se ejecuta el reinicio ni se borran datos.
- **Estado de esta entrega:** implementado y probado automáticamente (8 pruebas nuevas en `tests/test_google_login.py`: registro Google verificado y juego sin Telegram, cuenta existente intacta, pendiente activado invalidando su contraseña, no-Gmail y suspendida rechazados, Owner por `OWNER_EMAIL`, flujo HTTP completo con Google simulado y aviso claro sin configurar; suite completa **464 en verde**). Integración en `main` y despliegue en Render se confirman al fusionar y comprobar `/health` y `/app`; la validación real queda pendiente del paso del propietario (credencial OAuth + variables en Render) y su entrada con Google en el teléfono. El paso 2 del reinicio seguro puede cumplirse entrando con Google y `OWNER_EMAIL`, sin necesidad de SMTP.

## 2026-12-16 — Arreglo: «loadAccount is not defined» al entrar/registrarse

- El propietario detectó en su teléfono que tras registrarse y al entrar salía «loadAccount is not defined» y no pasaba nada. Causa raíz: la paginación completa (PR #53) borró la definición de `loadAccount()` en `web_static/app.js` pero dejó sus llamadas en entrar/registro/inicio y demás vistas; el registro sí creaba la cuenta y la sesión, pero `enterApp()` moría antes de navegar.
- Arreglo: restaurada `loadAccount()` (carga `/api/me` y fija el personaje), errores técnicos traducidos a aviso claro en español (`friendlyError`) para que ningún mensaje en inglés llegue al jugador, y caché del service worker subida a `game-ank-shell-v5` para que el teléfono reciba el arreglo sin borrar datos a mano.
- Regresión: `tests/test_app_js_functions.py` comprueba que toda función llamada en `app.js` está definida (habría cazado este error), que `loadAccount` existe y que los errores técnicos no llegan a pantalla. Suite completa en verde. Despliegue y prueba real de registro/entrada en producción se confirman en esta misma entrega; no se ejecutó el reinicio ni se borraron datos.

## 2026-12-16 — Owner concedido por huella del correo (orden del propietario)

- El propietario pidió que se le dé el rango Owner directamente a su correo: quería ponerse un nombre con ANK y la reserva funcionaba, pero su cuenta aún no constaba como Owner, y no puede poner variables en Render fácilmente.
- Solución sin variables y sin exponer su correo: el código guarda solo la huella SHA-256 con sal de aplicación del correo canónico del propietario (`OWNER_EMAIL_HASH` en `admin_system.py`); el correo en claro nunca va en el repositorio. Al entrar o al cargar la cuenta en la app, si el correo canónico coincide con la huella, `ensure_owner_grant` persiste el rango `owner` una sola vez, auditado e idempotente (volver a entrar no duplica la auditoría). Las variantes con puntos/+sufijo/googlemail son el mismo buzón canónico y el registro único impide que otra persona las use; un correo distinto no coincide y no recibe nada.
- Con el rango, su cuenta usa la palabra ANK en personaje y gremio, muestra la etiqueta 👑 Owner y ve el panel de administración. La reclamación con `OWNER_CLAIM_CODE` y la variable `OWNER_EMAIL` siguen como vías alternativas.
- Pruebas: 3 nuevas en `tests/test_owner_email_grant.py` (concesión única auditada con cuenta ya creada, correo distinto sin rango, ANK solo tras owner con etiqueta); suite completa **473 en verde**. Sin cambio de esquema; no se ejecutó el reinicio ni se borraron datos. La concesión se materializa cuando el propietario vuelva a entrar en la app.

## 2026-12-16 — Mejoras visuales de prioridad alta, bloque 1 (orden del propietario)

- El propietario aprobó implementar primero la prioridad alta de la planilla visual (recorrido página por página de ese día). Bloque 1: barra inferior alineada con la columna de contenido (máx. 640 px) y oculta antes de tener personaje (portada, entrar, registro y creación); iconografía propia SVG de un solo estilo (`ICON_PATHS` en `app.js`, sin emojis mezclados ni glifos ausentes; raza/clase/facción/ranura por ID); retratos con degradado oscuro, proporción 3/4 reservada y carga sin saltos (el fondo blanco de los retratos se funde con el degradado); cabecera con una sola fuente de estado (`updateCharacterState`); portada con arte del mundo de fondo, sin logo duplicado y cada facción con su color (Pacto dorado, Legión morado/rosa); creación con historia plegable «Leer su historia», razas en tarjetas compactas comparables con talento y clases en primer plano, clases con retrato lateral y barras de perfil cualitativo (Defensa/Daño/Apoyo desde el rol, sin valores de juego nuevos) y botón Continuar fijo. Caché del service worker a `game-ank-shell-v6`.
- Sin cambio de esquema ni de valores; no se ejecutó el reinicio ni se borraron datos. Pruebas nuevas en `tests/test_visual_high_priority.py`; integración, despliegue y validación en teléfono se confirman al fusionar y comprobar `/health` y `/app`.

## 2026-12-16 — Mejoras visuales de prioridad alta, bloque 2

- Personaje/Inicio: retrato de clase en la tarjeta principal, barra de XP visible con números, rejilla de accesos sin huecos (Mercado a ancho completo) e iconos propios; habilidades sin duplicar la técnica básica.
- Mochila: icono por tipo/ranura de objeto con marco de rareza, filtros por categoría (Todo/Armas/Armadura/Accesorios), contador de objetos y piezas, y banco explicado con su contador.
- Explorar: cabecera de zona, enemigos con miniatura (arte o icono consistente), nivel recomendado explicado y recompensas XP/oro y salud con iconos (`enemy_view` expone `xp_reward`/`gold_reward`, sin cambiar valores).
- Combate: retratos enfrentados héroe/enemigo con barras, daño flotante y sacudida ligera (respeta `prefers-reduced-motion`), habilidades en rejilla sin duplicar la técnica básica e historial visible desplazable; la cabecera se sincroniza con la salud real del combate.
- Mi equipo usa el mismo retrato con degradado e iconos de ranura propios. Caché `game-ank-shell-v7`. Sin esquema ni valores tocados; no se ejecutó el reinicio. Pruebas en `tests/test_visual_high_priority.py` y humo local de registro→personaje→explorar→combate.

## 2026-12-16 — Navegación, atajos e insignias (orden del propietario)

- El propietario pidió distribuir mejor botones y atajos y hacer todo más sencillo, estudiando juegos web similares. Patrones tomados (sin copiar diseños ni textos): pocas acciones frecuentes siempre a mano, panel de lo diario al entrar, accesos agrupados por uso e insignias de aviso sobre lo pendiente.
- Barra inferior por frecuencia: Inicio · Misiones (insignia) · **Explorar** en el centro destacado · Mochila · Más (insignia). Las páginas de Más (mercado, mazmorra, grupo, gremio, amigos, eventos, configuración, administración) marcan activa la pestaña Más; equipo sigue marcando Mochila.
- Inicio: panel «Hoy» (combate activo, contrato diario con progreso, misiones listas para entregar o invitación a explorar), fila de 4 atajos (Combatir, Diario, Mazmorra, Mercado) y accesos agrupados en Jugar / Tu héroe / Comunidad. Inicio sin personaje muestra los 4 pasos de creación.
- Insignias: misiones listas (diario + entregables) en la barra y en el atajo Diario; solicitudes de amistad, eventos sin apuntar e invitaciones de grupo/gremio suman en Más y se ven por tarjeta dentro de Más. Se guardan en el teléfono y se refrescan cuando cada página carga sus datos, sin llamadas extra salvo las misiones en Inicio (en paralelo con el detalle).
- Más agrupado en Aventura / Comunidad / Tu cuenta con iconos propios y cerrar sesión discreto. De la prioridad media encajaron: carga con esqueleto de tarjetas, estados vacíos diseñados (mercado, grupo, eventos), ojo para ver la contraseña y validación en vivo en registro, aviso beta pequeño, código de referido con botón Copiar, bloque Propietario plegado y oculto a cuentas con rango, contraste y tamaños mínimos, espacio inferior para la barra.
- Caché `game-ank-shell-v8`. Sin cambio de esquema ni de valores; no se ejecutó el reinicio (cancelado por el propietario) ni se borraron datos. Pruebas en `tests/test_navigation_shortcuts.py`.

## 2026-12-17 — Profesiones desde nivel 1 y bestias de Desuello (orden del propietario)

- Las dos profesiones principales se aprenden **desde nivel 1** y sin coste de oro (antes nivel 5/10 y 10 de oro); Cocina sigue secundaria gratuita. Rangos, herramientas y recetas no cambian.
- **16 bestias despellejables nuevas** (4 por región, normales, repartidas por nivel): Aster — Zorro de ribera (1), Jabalí de caravana (3), Halcón de las ruinas (6), Oso de cantera (9); Cuenca de Nhalor — Liebre de polvo (11), Murciélago del eco (14), Puma de las terrazas (17), Cocodrilo de señales (19); Salinas de Orveth — Zorro de sal (21), Tortuga salobre (24), Buitre espejo (27), Serpiente de marea (29); Bosque de Vaelora — Conejo de zarza (31), Búho de savia (34), Jabalí de musgo (37), Pantera del velo (39). Estadísticas y botín en el rango normal de su nivel; sin tocar misiones ni la ventana de enemigos.
- **Qué animal da qué:** cada bestia despellejable (31 en total, incluidas las de siempre como el Lobo del camino) da su recurso principal claro — piel/cuero/plumas/escamas/caparazón propio en las nuevas, poco común regional en las antiguas — más el común de la región, a veces el raro (~4,5 %) y carne para Cocina si es comestible. Solo se despellejan bestias (humanoides y jefes no). La habilidad pedida crece con la bestia dentro de la región (1 en la primera, 57 en la de fin de región, por tramo de 75).
- Visible en el juego: **guía de Desuello** en Más → Profesiones (animal, nivel, recurso, común, raro, carne y habilidad pedida), chip «🐾 Desuello» en cada bestia de Explorar y tarjeta de cadáver con animal y recurso.
- Peletería y Cocina aprovechan los recursos de bestia: una receta extra por tramo en cada una (manto de pieles/plumas/escamas y asado de bestia), sin cambiar las recetas existentes.
- Sin cambio de esquema (sigue el 10); caché `game-ank-shell-v13`. Suite completa en verde con pruebas nuevas de nivel 1, guía, recurso por animal y habilidad por bestia.

## 2026-12-18 - Mercado NPC y gremios con niveles, banco y eventos (orden del propietario)

- **Mercado NPC:** comerciantes que compran cualquier objeto vendible de la mochila al instante, con tasa base, bonus por rareza favorita y pedidos diarios especiales que pagan más; límite de 100 unidades por personaje y día UTC. En la app (Mercado) y en Telegram (`/npc`, `/vender_npc`).
- **Gremios ampliados:** nivel y XP de gremio por donaciones de oro y objetos, bonos por nivel (plazas 30 + 5/nivel hasta 60, +5% oro de eventos por nivel desde nivel 2, +5% ventas NPC desde nivel 4), aviso, banco de oro e ítems con historial y retiro para líder/oficial, aportes por miembro y ranking de gremios.
- **Eventos de gremio:** eventos de donación o de mazmorras creados por líder/oficial (hasta 3 activos, 1-168 h), inscripción de miembros, progreso por donaciones o mazmorras completadas y reparto automático de recompensas (oro con bonus de nivel + XP de gremio). En la app y en Telegram (`/eventos_gremio`, `/evento_gremio`, `/apuntar_evento`, etc.).
- **Esquema v11 aditivo** (columnas nuevas en `game_guilds` y tablas de mercado NPC, banco, contribuciones y eventos de gremio), respaldos v10 aceptados y v1-v10 migrables. Caché `game-ank-shell-v15`. Commit `51dff11`; CI «Tests» en verde y `/health` de Render confirmado con `schema_version: 11`.


## Contenido 1–60 preparado; límite jugable activo 40 (2026-12-18)

- PR #77 preparó contenido 1–60, pero el propietario confirmó que el límite jugable debe permanecer en 40. `MAX_CHARACTER_LEVEL` y `MAX_DUNGEON_LEVEL` vuelven a 40; no se migra el esquema ni se rebaja ningún personaje.
- Cumbres de Ceniza (41–50), Trono del Eclipse (51–60), sus enemigos, objetos y misiones quedan almacenados como expansión futura oculta.
- El tablón muestra 40 misiones jugables; las 26 misiones 41–60 permanecen ocultas y no se pueden aceptar.
- El catálogo activo genera 40 mazmorras, una por nivel, con tres encuentros; la Cámara Cartográfica conserva su identificador.
- Los jefes de mundo actuales son Varkh (nivel 30) y Eldra (nivel 40); Azhur (50) y Nhar-Zul (60) quedan futuros y ocultos.
- Las mazmorras y jefes de mundo requieren exactamente cinco personajes; tanque y sanador son obligatorios, al menos un DPS es necesario y tres DPS son la composición recomendada. Los grupos con menos DPS reciben una penalización de daño.
- El simulador dirige los ataques al tanque, aplica mitigación de tanque y permite al sanador curar al aliado más herido.
- La pantalla de amigos consulta de nuevo la lista cada 15 segundos mientras está visible, además de ofrecer actualización manual; las lecturas API usan `cache: no-store`.
- La corrección del límite se desarrolla en `fix/keep-current-cap-40`; debe superar CI antes de integrarse y desplegarse.
