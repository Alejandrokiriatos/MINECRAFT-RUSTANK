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
**Estado: PENDIENTE**

Las razas muestran ventajas o talentos raciales, pero hay que confirmar que esas ventajas se aplican realmente a las estadísticas y a los cálculos del juego.

**Trabajo necesario:**
- Conectar cada ventaja racial con el perfil del personaje y el sistema que corresponda.
- Comprobar su efecto en combate y en las estadísticas visibles.
- Evitar que una ventaja se aplique dos veces.
- Añadir pruebas comparando personajes equivalentes de distintas razas.

### 3.3 Entregar el equipo inicial al crear personajes
**Estado: PENDIENTE DE VERIFICACIÓN E IMPLEMENTACIÓN**

Existe un catálogo `STARTER_ITEMS` en `item_data.py`, pero no está confirmado que el flujo de creación entregue esos objetos al personaje.

**Trabajo necesario:**
- Revisar qué equipo corresponde a cada clase.
- Entregar el equipo inicial una sola vez, al completar la creación.
- Confirmar que cada personaje recibe objetos compatibles con su clase.
- Asegurar que volver a abrir la historia o el menú no vuelva a entregar el equipo.
- Probar que el inventario y el equipo se conservan al salir y volver al bot.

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
**Estado: PENDIENTE**

Hay una diferencia entre los límites actuales: los enemigos y el sistema de combate llegan al nivel 40, mientras que el cálculo de puntos de talento contempla niveles hasta 60.

**Trabajo necesario ahora:**
- Revisar todos los límites reales de nivel, experiencia, enemigos, misiones y talentos.
- Mantener una progresión coherente y evitar que el personaje pueda invertir puntos en niveles para los que no existe contenido.
- Hasta que se cree contenido superior, dejar claro y coherente cuál es el límite de nivel realmente jugable.
- No anunciar ni habilitar niveles 41–60 como contenido jugable sin enemigos, misiones, recompensas y zonas correspondientes.

**Para después:** ampliar el mundo con regiones y enemigos de nivel 41–50 y 51–60, sus jefes y cadenas de misiones.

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

1. Probar en Telegram los botones de habilidades ya corregidos y completar la prueba real de navegación e historia.
2. Conectar y probar ventajas raciales.
3. Entregar el equipo inicial correctamente.
4. Implementar y probar la rama de talentos de expedición.
5. Corregir límites de nivel, progreso de misiones, objetos, inventario y recompensas existentes.
6. Auditar la seguridad de la base de datos y las operaciones repetidas.
7. Probar las funciones existentes de principio a fin y corregir los fallos encontrados.
8. Actualizar este documento y solo entonces pasar a la siguiente etapa de contenido y sistemas nuevos.

## 10. Registro de cambios

| Fecha | Cambio | Commit / prueba | Estado |
|---|---|---|---|
| 2026-12-11 | Menú de creación persistente y referencia al mensaje de reemplazo | Código en `main`; revisar en Telegram | COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL |
| 2026-12-11 | Eliminación del mensaje escrito para evitar saltos del chat | Prueba añadida en `tests/test_navigation.py`; Actions correcto en el commit registrado | COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL |
| 2026-12-11 | Lectura de historia separada de la sesión de creación | Callback actual de solo lectura; falta prueba real de regresión | COMPLETADO EN CÓDIGO / FALTA PRUEBA REAL |
| 2026-12-11 | Corregir callbacks de habilidades, ataque y técnica básica | Código: `0fb72bf8f8ec5c4e2d9e7a0d2ceaf80e9f2da48b`; pruebas: `c7a6ff9f7d677790a23a513a7a756310050ca694`; Actions: éxito | COMPLETADO EN CÓDIGO Y PRUEBAS / FALTA PRUEBA REAL |

**Última revisión registrada:** 2026-12-11.  
**Estado general de la fase:** en curso.  
**Siguiente tarea:** comprobar en Telegram los callbacks de combate y las correcciones de navegación/historia; después continuar con las ventajas raciales (sección 3.2).
