# ARCHIVO MAESTRO — MMORPG DE TELEGRAM

> Documento central del proyecto. Toda decisión, sistema, regla, contenido y avance aprobado del juego debe quedar registrado aquí. Antes de implementar una función, actualizar este archivo; después de implementarla, marcar su estado y anotar cómo se probó.

## 1. Identidad y visión

- **Tipo:** MMORPG de texto e interfaz interactiva dentro de Telegram.
- **Inspiración:** estructura de progresión, clases, mazmorras, equipo, talentos, facciones y mundo persistente de los MMORPG clásicos, especialmente la experiencia de WoW: Wrath of the Lich King 3.3.5a.
- **Originalidad:** crear universo, nombres, personajes, mapas, textos, iconos y contenido propios. No copiar archivos, recursos, marcas ni contenido protegido de World of Warcraft.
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

## 3. Bucle principal de juego

1. El jugador abre el bot y acepta las reglas.
2. Crea su cuenta de juego y su primer personaje.
3. Elige raza, clase y nombre, según las opciones que se definan.
4. Recibe una misión inicial y conoce la zona de comienzo.
5. Combate criaturas, gana experiencia y obtiene botín.
6. Sube de nivel, aprende habilidades y mejora su equipo.
7. Explora nuevas zonas, completa cadenas de misiones y entra en mazmorras.
8. Se une a grupos y gremios, participa en eventos y PvP cuando esté desbloqueado.

## 4. Sistemas previstos

### 4.1 Cuenta y personajes
- Vincular la cuenta al identificador numérico de Telegram.
- Permitir varios personajes por cuenta si el balance y el almacenamiento lo permiten.
- Nombre único de personaje, clase, raza, nivel, experiencia y ubicación.
- Estado de salud, recursos de clase, atributos y fecha de última actividad.
- Protección frente a duplicados y creación repetida por doble pulsación.

### 4.2 Razas y facciones
- Diseñar varias razas originales agrupadas en dos facciones rivales.
- Cada raza tendrá trasfondo, zona inicial y rasgos equilibrados.
- Las razas, bonificaciones y restricciones exactas quedan **pendientes de diseño**.

### 4.3 Clases
Clases candidatas inspiradas en arquetipos clásicos:
- Guerrero
- Paladín
- Cazador
- Pícaro
- Sacerdote
- Chamán
- Mago
- Brujo
- Druida

La lista final, recursos, roles, habilidades y especializaciones se aprobarán antes de implementarlos. Evitar copiar literalmente textos o nombres distintivos protegidos.

### 4.4 Atributos y progresión
- Nivel, experiencia actual y experiencia necesaria para el siguiente nivel.
- Atributos primarios y secundarios definidos en una tabla de balance.
- Puntos de talento o progresión, si se aprueban.
- Fórmulas centralizadas en módulos de reglas, nunca dispersas por los comandos.
- Límites y recompensas configurables.

### 4.5 Combate
- Combate por turnos, adaptado a Telegram.
- Acciones: atacar, usar habilidad, usar objeto, defenderse y huir cuando proceda.
- Turnos, enfriamientos, costes de recursos, efectos, estados y duración.
- Enemigos con estadísticas, habilidades, dificultad y tablas de botín.
- El servidor comprueba cada acción y evita que un jugador actúe dos veces en el mismo turno.
- Registro resumido del combate para que el jugador entienda qué ocurrió.

### 4.6 Equipo e inventario
- Ranuras de equipo definidas por el diseño.
- Objetos con identificador estable, nombre, calidad, nivel requerido, estadísticas y descripción.
- Inventario con límites claros y posibilidad futura de banco.
- Equipar, desequipar, comparar, vender, comerciar y destruir con confirmación.
- Evitar pérdida accidental de objetos valiosos.
- Botín generado en servidor y registrado en una transacción persistente.

### 4.7 Misiones y mundo
- Zonas conectadas mediante rutas y requisitos de nivel.
- NPC, criaturas, puntos de interés y vendedores.
- Misiones de historia, exploración, recolección y derrota de enemigos.
- Objetivos, progreso, requisitos, recompensas y estados de misión.
- El contenido se guardará en archivos de datos para añadir zonas sin modificar el motor.

### 4.8 Mazmorras, grupos y jefes
- Instancias con encuentros y jefes de varias fases.
- Grupos con líder, invitaciones, roles y salida segura.
- Botín individual o reglas de reparto aprobadas.
- Dificultad escalable con límites definidos.
- Recuperación ante desconexión o reinicio sin duplicar recompensas.

### 4.9 Gremios, economía y PvP
- Gremios con nombre, miembros, rangos, permisos y registro de actividad.
- Moneda del juego y precios configurables.
- Comercio y subastas solo cuando existan controles contra duplicación y abuso.
- PvP, arenas y campos de batalla como fases posteriores.
- Registro de operaciones económicas para detectar exploits.

## 5. Interfaz de Telegram

- Comando /start para entrada y registro.
- Menú principal con botones: Personaje, Inventario, Habilidades, Misiones, Mundo, Grupo y Ayuda.
- Mensajes editables cuando sea posible para reducir spam.
- Paginación para inventario, misiones y listas largas.
- Confirmación para acciones irreversibles.
- Respuestas claras ante botones caducados, acciones inválidas y errores.
- Comandos administrativos separados y protegidos por una lista de administradores.
- No publicar tokens, claves ni datos privados en mensajes o repositorio.

## 6. Arquitectura técnica inicial

### Stack propuesto
- **Lenguaje:** Python 3.
- **Bot:** aiogram 3.x (confirmar compatibilidad con el entorno de despliegue).
- **Persistencia inicial:** SQLite, con transacciones y copias de seguridad.
- **Configuración:** variables de entorno.
- **Pruebas:** pytest.
- **Despliegue objetivo:** Botkeep, conectado al repositorio GitHub; todavía debe verificarse el registro, el arranque real, la persistencia del disco y la política de suspensión.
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

## 7. Modelo de datos inicial

Entidades previstas:
- users: identidad de Telegram y fechas de registro.
- characters: propietario, nombre, raza, clase, nivel, experiencia, ubicación y estado.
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

## 8. Seguridad y fiabilidad

- Token de Telegram solo en variables secretas del proveedor.
- No guardar secretos en GitHub, logs, capturas ni mensajes.
- Validar tipos, límites y permisos de cada entrada.
- Controlar frecuencia de acciones y comandos.
- Proteger operaciones económicas contra repetición y concurrencia.
- Registrar errores sin filtrar tokens ni datos sensibles.
- Copias de seguridad periódicas y procedimiento probado de restauración.
- La base de datos debe sobrevivir a reinicios y despliegues; confirmar que el almacenamiento del proveedor es persistente antes de confiarle datos reales.

## 9. Plan de desarrollo y criterios de aceptación

### Fase 0 — Preparación del alojamiento
- [ ] Crear cuenta y comprobar que el usuario puede acceder al proveedor desde su ubicación.
- [ ] Conectar GitHub y seleccionar este repositorio.
- [ ] Verificar comando de inicio, variables secretas y logs.
- [ ] Comprobar si el proceso permanece activo y si el disco es persistente.
- [ ] No introducir el token real en el repositorio.

**Aceptación:** un bot de prueba responde a /start después de desplegarse y sobrevive a un reinicio sin perder los datos de prueba.

### Fase 1 — Esqueleto funcional
- [ ] Configuración y arranque.
- [ ] Conexión a Telegram.
- [ ] Base de datos y migraciones.
- [ ] Registro de usuario.
- [ ] Menú principal.
- [ ] Pruebas automatizadas básicas.

**Aceptación:** un usuario puede abrir el bot, registrarse y volver a entrar conservando su cuenta.

### Fase 2 — Primer personaje jugable
- [ ] Creación de personaje.
- [ ] Estadísticas y progresión.
- [ ] Inventario inicial.
- [ ] Una zona inicial y NPC.
- [ ] Primeras misiones.
- [ ] Enemigos y combate por turnos.

**Aceptación:** un jugador completa el ciclo de misión, combate, recompensa y subida de nivel; el progreso permanece tras reiniciar.

### Fase 3 — Contenido y profundidad
- [ ] Más razas y clases.
- [ ] Habilidades y especializaciones.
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

## 10. Reglas de trabajo del proyecto

1. Este archivo es la referencia principal del alcance y las decisiones.
2. No borrar ni reemplazar este archivo sin autorización expresa del propietario.
3. Antes de cambiar una regla de juego, actualizar aquí la decisión.
4. No marcar una función como terminada hasta que exista implementación y prueba.
5. Cada fase debe quedar ejecutable antes de añadir complejidad innecesaria.
6. Mantener compatibilidad con los recursos limitados del alojamiento gratuito.
7. Si una limitación del proveedor obliga a cambiar arquitectura, documentar el motivo y las consecuencias.
8. Priorizar primero una experiencia pequeña, estable y divertida; después ampliar el mundo.

## 11. Registro de decisiones y estado

| Elemento | Estado |
|---|---|
| Repositorio elegido: MINECRAFT-RUSTANK | Confirmado |
| Rama de trabajo: main | Confirmada |
| Plataforma: bot de Telegram | Confirmada |
| Inspiración: MMORPG clásico estilo WotLK 3.3.5a | Confirmada |
| Universo y contenido originales | Regla del proyecto |
| Python + aiogram + SQLite | Propuesta técnica |
| Alojamiento Botkeep | Pendiente de verificación |
| Razas y facciones definitivas | Pendiente |
| Clases y balance definitivos | Pendiente |
| Fórmulas de progresión y combate | Pendiente |
| Primera zona y argumento | Pendiente |

### Historial
- Inicio del proyecto: se seleccionó el repositorio MINECRAFT-RUSTANK para reutilizarlo como base vacía del MMORPG de Telegram.
- Se definió este archivo como documento maestro de alcance, arquitectura, decisiones y progreso.
