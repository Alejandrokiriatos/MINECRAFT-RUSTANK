# ARREGLOS — GAME ANK

**Repositorio:** `Alejandrokiriatos/MINECRAFT-RUSTANK`  
**Rama de trabajo:** `main`  
**Objetivo de este documento:** servir como registro permanente para corregir y estabilizar el juego tal como existe hoy.  
**Regla principal:** primero arreglamos lo existente. No empezamos a añadir grandes sistemas nuevos hasta cerrar esta fase.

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

---

## 3. Arreglos pendientes — prioridad alta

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
**Estado: PENDIENTE — PRIORIDAD ALTA**

El diseño contempla dos ramas por clase:

1. **Combate:** mejora al personaje en sus enfrentamientos normales.
2. **Expedición:** mejora su rendimiento en las mazmorras automáticas.

La base de datos reconoce las ramas `combat` y `expedition`, pero el método actual de inversión de puntos rechaza cualquier rama distinta de `combat`.

**Trabajo necesario:**
- Permitir invertir puntos en la rama `expedition`.
- Crear talentos de expedición propios para cada clase, con rangos, requisitos y límites.
- Hacer que esos talentos cambien de verdad la simulación de las mazmorras: supervivencia, decisiones, eficiencia, consumo de recursos, rendimiento del rol y posibilidades de superar encuentros.
- Mostrar claramente los puntos disponibles, los puntos gastados y los efectos.
- Añadir pruebas para impedir inversiones inválidas y comprobar que los talentos sí afectan los resultados automáticos.

### 3.5 Revisar la progresión de niveles y el contenido disponible
**Estado: COMPLETADO EN CÓDIGO Y PRUEBAS AUTOMÁTICAS / FALTA REVISIÓN EN JUEGO**

- Se fijó el límite jugable actual en nivel 40, que coincide con el último nivel de enemigos disponible.
- La obtención de experiencia en combate, misiones principales y encargos diarios ya no sube personajes por encima de nivel 40.
- Los puntos de talento también se calculan con ese límite: 16 puntos máximos en la curva actual.
- Los personajes que ya estuvieran por encima de nivel 40 no se rebajaron ni se modificaron.
- Se conservó la restricción antigua de la tabla SQLite hasta nivel 60 para evitar una migración destructiva; las rutas de progresión del código aplican el límite 40.

**Pruebas:** se añadió una prueba de victoria con experiencia abundante que verifica que el personaje termina en nivel 40. GitHub Actions pasó compilación y suite completa en el commit `e6cfe08c6f64d9a53c038ffe38a9cfedc0a8b4f8`.

**Pendiente:** confirmar en Telegram que la curva y el límite se muestran de forma clara. No crear contenido 41–60 hasta que existan regiones, enemigos, misiones y recompensas para esos niveles.
---

## 4. Arreglos pendientes — sistemas que ya existen

### 4.1 Misiones y encargos
**Estado: PENDIENTE DE MEJORA**

Actualmente existe una cadena narrativa y un sistema de encargos diarios. Los encargos diarios pueden ofrecer experiencia, oro y objetos, pero la variedad debe crecer y la progresión debe ser más clara.

**Trabajo necesario en esta fase:**
- Revisar que siempre haya una misión o encargo apropiado para el nivel del personaje.
- Revisar requisitos, progreso, entrega y recompensas.
- Comprobar que las recompensas se entreguen una sola vez.
- Evitar que el jugador quede bloqueado sin una actividad adecuada para avanzar.
- Corregir misiones que no registren el enemigo, objetivo o entrega correspondiente.

**Mejoras de variedad para una siguiente etapa:** exploración, rescate, búsqueda de objetos, escoltas, defensa de asentamientos, acertijos, cadenas de varias fases, misiones de facción y encargos semanales.

### 4.2 Objetos, equipo y botín
**Estado: PENDIENTE DE REVISIÓN Y BALANCE**

Existe un catálogo de objetos y recompensas, pero hay que comprobar que el equipo tenga utilidad real y que la obtención de mejoras sea satisfactoria.

**Trabajo necesario en esta fase:**
- Confirmar que los objetos iniciales se entregan correctamente.
- Revisar que las recompensas y los drops puedan obtenerse y guardarse.
- Comprobar que equipar y desequipar actualice las estadísticas.
- Corregir objetos que se muestran pero no producen efecto.
- Revisar que los objetos obtenidos no desaparezcan y que una recompensa no se duplique.

**Mejoras posteriores:** más variedad de rarezas, objetos únicos, conjuntos con bonificaciones, equipo distintivo de jefes y consumibles útiles.

### 4.3 Inventario
**Estado: PENDIENTE DE MEJORA**

- El inventario tiene un límite de elementos mostrado y necesita una navegación más cómoda.
- Revisar qué ocurre cuando se llena.
- Evitar que un objeto obtenido se pierda silenciosamente por falta de espacio.
- Añadir paginación para inventarios grandes.
- Más adelante, añadir filtros por categoría, comparación de objetos y acciones de venta.

### 4.4 Economía
**Estado: PENDIENTE DE REVISIÓN**

- Comprobar que el oro se entregue correctamente y que las recompensas no se dupliquen.
- Revisar si los costes actuales tienen sentido frente a la cantidad de oro que se gana.
- Evitar que el oro pierda valor por no tener usos suficientes.

**Para después:** vendedores, reparación, fabricación, comercio entre jugadores y subastas.

### 4.5 Combate y diferencias entre clases
**Estado: PENDIENTE DE REVISIÓN Y BALANCE**

Ya existe combate por turnos, enemigos, élites, jefes, habilidades y talentos. Primero se deben reparar y equilibrar esas funciones.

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

## 5. Característica principal pendiente: mazmorras automáticas

**Estado: PENDIENTE — NO DAR POR IMPLEMENTADO**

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

## 6. Seguridad de datos y estabilidad técnica

**Estado: PENDIENTE DE AUDITORÍA Y PRUEBAS**

Esta sección tiene prioridad antes de ampliar el juego.

- Revisar la sincronización y las copias de seguridad de la base de datos con `GAME-ANK-DATA`.
- Impedir que una copia antigua sobrescriba datos más recientes.
- Verificar que restaurar una copia no elimine personajes ni progreso.
- Usar migraciones no destructivas y probarlas sobre una copia, nunca sobre la única base de datos real.
- Revisar operaciones simultáneas y transacciones.
- Garantizar que recompensas, compras, entregas de misiones y turnos sean idempotentes.
- Añadir pruebas de concurrencia y de recuperación después de errores.
- Mejorar los registros de errores para poder identificar qué acción falló.
- Manejar errores y límites de longitud de mensajes de Telegram.
- Revisar botones antiguos, callbacks caducados y pantallas que ya no correspondan al estado actual.
- Separar progresivamente la lógica del juego de los manejadores de Telegram, sin reescribir todo innecesariamente.

**Regla absoluta:** antes de cualquier cambio de base de datos, revisar cómo se conserva el progreso. Nunca ejecutar una limpieza o reinicio para solucionar un error normal.

---

## 7. Documentación del proyecto

**Estado: PENDIENTE**

- Revisar el README y los documentos de diseño.
- Corregir cifras contradictorias sobre misiones, objetos, clases y funciones.
- Diferenciar claramente lo implementado, lo probado y lo que solo está diseñado.
- Mantener este archivo como lista principal de arreglos.
- Al completar una tarea, anotar el commit, las pruebas y cualquier limitación que quede.

---

## 8. Sistemas para después — no comenzar en esta fase

Estos sistemas se conservan como ideas de expansión. No deben desplazar los arreglos actuales:

- **Profesiones:** minería, herboristería, desuello y fabricación; definir límites de profesiones por personaje.
- **Comercio entre jugadores:** intercambio y subastas, con protección contra duplicación y registro de operaciones.
- **Gremios:** rangos, invitaciones, objetivos colectivos y comunicación.
- **Arena PvP:** enfrentamientos, clasificación, temporadas y recompensas.
- **Mundo compartido:** localizaciones, NPC, acontecimientos, reputación y actividades comunitarias.
- **Más regiones:** ampliar el contenido por encima del nivel 40 cuando la progresión actual esté estable.

---

## 9. Orden de trabajo acordado

La secuencia recomendada para cerrar la fase actual es:

1. Hacer pruebas reales en Telegram de los callbacks de combate, historia, menú persistente y equipo inicial.
2. Diseñar los efectos que faltan para las ocho pasivas raciales, cuando existan daño elemental, recursos de clase, estados e iniciativa.
3. Implementar la rama de talentos de expedición y conectarla al simulador de mazmorras automáticas; no dar por terminado el árbol mientras sus efectos no cambien resultados.
4. Revisar y corregir progreso de misiones, objetos, inventario y recompensas existentes.
5. Auditar la seguridad de la base de datos y las operaciones repetidas.
6. Probar las funciones existentes de principio a fin y corregir los fallos encontrados.
7. Actualizar este documento y solo entonces pasar a la siguiente etapa de contenido y sistemas nuevos.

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

**Última revisión registrada:** 2026-12-11.  
**Estado general de la fase:** en curso.  
**Siguiente tarea:** probar los cambios en Telegram; después completar el diseño de pasivas raciales y trabajar en talentos de expedición (secciones 3.2 y 3.4).
