# GAME ANK — Guía de interfaz reconstruida

## Objetivo

La primera revisión visual no resolvió la comodidad de juego. Esta revisión reorganiza la jerarquía y los espacios de interacción de todo el cliente, con un combate que se siente como un MMORPG y no como un formulario con botones.

## Referencias de diseño investigadas

- **Giang Hồ (React + Phaser):** HUD separado del mundo, vitales, minimapa/objetivos, chat y barra de habilidades.
- **RealmForge (Phaser + Preact):** hotbar de acciones, seis espacios de habilidad, objetivos y controles adaptables.
- **Helbreath Base Game (Phaser + React):** ventanas clásicas de MMORPG, objetivo, grupo, inventario, mapa y habilidades.
- **RPGJS:** módulos de interfaz y controles móviles sin obligar a adoptar un cliente pesado.

Se toma la organización y la facilidad de uso, no se copia su paleta ni sus recursos.

## Reglas globales

- Vertical sigue siendo totalmente jugable.
- Horizontal es una alternativa de comodidad, nunca un requisito.
- En móvil horizontal, navegación lateral persistente; en vertical, navegación inferior.
- Controles táctiles amplios, texto legible, foco visible y nada de acciones escondidas en gestos.
- Mantener la app ligera, sin frameworks ni fuentes remotas.
- El jugador debe poder identificar siempre: dónde está, qué puede hacer, qué cuesta una acción y qué resultado obtuvo.
- Los paneles secundarios se pliegan; las acciones importantes nunca quedan enterradas en el historial.

## Distribución por zonas

1. **Marco global:** barra superior con personaje/estado; navegación principal consistente; contenido centrado y adaptable.
2. **Inicio:** héroe, salud/experiencia, objetivo diario y atajos de actividad. Una acción principal destacada.
3. **Explorar:** región y riesgo primero; criaturas en tarjetas comparables; recompensa y requisito antes de entrar.
4. **Combate:** escenario/objetivo, salud del enemigo, estado del héroe, aviso de amenaza, acciones y registro separados.
5. **Héroe:** equipo y atributos con comparación directa; mochila filtrable; misiones con estados distinguibles.
6. **Comunidad:** grupo, amigos y gremio con miembros, roles, invitaciones y chat en zonas distintas.
7. **Sistemas:** mercado, profesiones, eventos, cuenta y administración, con sus operaciones separadas y confirmaciones.

## Combate

- Retratos enfrentados y barras grandes, sin que el registro robe espacio a las acciones.
- Ataque básico siempre visible.
- Defensa táctica: consume la acción ofensiva y reduce un 55% el daño de la respuesta enemiga, también ante especiales y furia.
- Técnicas de clase y habilidades desbloqueadas con descripción breve y recarga.
- Aviso visible cuando el enemigo prepara ataque especial o está enfurecido.
- Registro plegable para consultar daño, curación, escudos, victoria y recompensas.
- En horizontal, escenario a la izquierda y controles a la derecha; en vertical, escenario arriba y acciones debajo.

## Construcción — próxima actualización

- **Casa personal:** propiedad individual, mejoras y decoración; almacenamiento privado, trofeos, descanso y espacios para mascotas/personalización.
- **Castillo del gremio:** propiedad colectiva; sala principal, almacén común, tablón, sala de reuniones, trofeos y servicios que se desbloquean por nivel de gremio.
- Los permisos deben distinguir líder, oficiales y miembros; las aportaciones se registran con quién aportó qué.
- Cada construcción debe mostrar materiales, oro, tiempo/requisitos, nivel requerido, progreso y beneficio antes de confirmar.
- Beneficios moderados: recuperación/descanso, pequeñas ventajas de oficios, eventos de gremio y capacidad de almacenamiento. Nada de vender armaduras de jefe ni sustituir mazmorras.
- No se conceden beneficios hasta que existan persistencia transaccional, controles de permisos, pruebas y recuperación ante fallos.

## Validación antes de cerrar

- Probar 320, 360, 390, 430 px; teléfono horizontal corto; tablet y escritorio.
- Revisar inicio, explorar, combate, mochila, equipo, misiones, mercado, amigos, gremio, mazmorra y configuración.
- Comprobar que no hay botones cortados, scroll horizontal accidental ni controles menores de 44 px.
- Ejecutar pruebas de API, combate, sintaxis JS y simulación de balance.
- Probar PWA nueva y caché sin cachear respuestas de API.
- La revisión visual automatizada no sustituye la comprobación en un teléfono real.

## Estado

- La primera entrega de interfaz (PR #74) se conserva como historial.
- La rama de trabajo vigente es `feat/global-mmorpg-interface`, basada en la rama de habilidades de cuatro espacios.
- La PR #83 reúne el marco global y la barra de habilidades. No se considera integrada ni desplegada hasta que CI y la fusión se confirmen.


## Segunda fase — Marco global de interfaz (18-12-2026)

- Navegación lateral completa en escritorio y en móvil horizontal de poca altura; el móvil vertical conserva la barra inferior.
- Navegación agrupada en Mundo, Aventura y Comunidad con acceso directo a personaje/equipo, mazmorras, grupo, gremio, amigos, mercado, profesiones y eventos.
- Cabecera de personaje organizada en identidad/nivel y métricas compactas de salud/oro.
- El contenido se amplía en escritorio para dejar de presentar todas las páginas como una columna estrecha.
- Caché PWA pasa a v20. No se modifican rutas API ni persistencia del jugador.
- Validación visual real en dispositivos todavía pendiente; las pruebas automatizadas no sustituyen esa comprobación.


## Tercera fase — Pulido por pantalla (18-12-2026)

- Inicio: panel del héroe con jerarquía visual más marcada, barras de vida/experiencia, accesos táctiles elevados y panel «Hoy» separado.
- Explorar: cabecera de región diferenciada, enemigos organizados en tarjetas consistentes y cuadrícula adaptable en escritorio.
- Combate: arena con marco propio, retratos enfrentados, vitales reforzados y controles separados del área del encuentro.
- Los cambios solo reorganizan presentación; no alteran fórmulas, recompensas, endpoints ni persistencia.
- Correcciones de CI: prueba de caché alineada con v20 y navegación lateral en el mismo orden funcional que la barra inferior.
- **CI verde** en el commit de código `0793fdabc2c1ec141579e0eba328f01f2ad2ebcf`: compilación, sintaxis JS, 571 pruebas y simulación de 101.760 combates en niveles 1–40. La actualización documental posterior no altera código.
- Pendiente: inspección visual real en teléfono Android, tablet y escritorio. Render no confirmado.
