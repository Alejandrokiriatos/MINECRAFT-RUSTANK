# GAME ANK — Guía de rediseño visual medieval

Estado: trabajo en curso en `ui/medieval-redesign`. Esta guía no autoriza fusionar ni desplegar el rediseño.

## Dirección visual

- Tipo de juego: MMORPG 2D, web/PWA, interfaz móvil vertical primero. No convertirlo en una interfaz 3D ni exigir girar el teléfono para jugar.
- Densidad: equilibrada. Mostrar de inmediato lo que decide la siguiente acción; llevar datos secundarios a secciones plegables, fichas o paneles.
- Personalidad: fantasía medieval sobria, aventurera y legible; no una plantilla genérica de administración ni una interfaz recargada.
- Paleta: noche azul pizarra `#151b24`, hierro `#2a3945`, cuero `#765234`, oro envejecido `#b58c4b / #dfc17e`, pergamino `#e7d9b9`.
- Tipografía: serif del sistema para títulos; sans-serif para lectura, estadísticas y controles. Sin fuentes remotas.
- Iconografía: SVG de una misma familia; reservar emojis para recursos y contenido del mundo, no usarlos como sistema principal de navegación.
- Superficies: paneles de hierro/cuero con bordes metálicos, profundidad discreta y contraste suficiente. Evitar brillos, texturas pesadas y animaciones constantes.

## Reglas de interacción

- Toda acción importante debe ser clara y ejecutable con controles táctiles; no depender de gestos ocultos.
- Objetivos táctiles mínimos de 44 px; foco visible; estados normal, activo, seleccionado, deshabilitado, error y confirmación.
- Botón oro: acción principal. Verde: completar/recuperar/aceptar. Azul/acero: acción secundaria. Rojo: cancelar/destructiva. Gris: deshabilitada.
- No cambiar rutas, endpoints, reglas de juego, permisos, datos ni lógica del servidor por una mejora visual.
- No reducir legibilidad por decoración; no ocultar HP, maná, nivel, recursos o coste cuando condicionen una decisión.

## Arquitectura visual por pantalla

1. **Inicio**: ficha del héroe, retrato, nivel, HP/maná/XP, oro, resumen de actividad y accesos directos. Una acción principal destacada y las demás agrupadas.
2. **Personajes**: selección clara del personaje activo, resumen comparable de nivel/clase/estado y acción evidente para entrar o crear.
3. **Creación**: pasos visibles (facción, raza, clase, nombre); tarjetas comparables; compatibilidades y restricciones visibles antes de confirmar.
4. **Explorar**: cabecera de región, riesgo/recomendación, enemigos y acciones de exploración; el combate debe distinguir visualmente jugador, enemigo, turno, habilidades, recuperación e historial.
5. **Misiones**: contrato diario destacado; misiones activas, listas para entregar, disponibles y bloqueadas con estados diferentes y requisitos legibles.
6. **Mochila**: filtros por tipo, contador de espacio si existe, rareza, cantidad y acciones contextuales; no confundir vender, usar, equipar o enviar al banco.
7. **Equipo**: distribución de ranuras alrededor del personaje; ranuras vacías distinguibles; estadísticas y comparaciones comprensibles.
8. **Mazmorras**: dificultad, requisitos, grupo, jefe y recompensas ganables jugando. No vender en la tienda equipamiento reservado a jefes/mazmorras.
9. **Mercado**: separar mercado de jugadores, comerciantes NPC, pedidos diarios y venta desde mochila; precios, cantidades y consecuencias siempre visibles.
10. **Profesiones**: habilidad/rango, recetas, materiales, recolección, cargas y herramientas con estados claros.
11. **Grupo**: miembros, roles, líder, invitaciones y chat en bloques diferenciados.
12. **Gremio**: identidad/sala del gremio, aviso, miembros/rangos, eventos, chat y banco. Futuras instalaciones del gremio deben distinguirse de la casa personal.
13. **Amigos**: pestañas separadas para lista existente y búsqueda; solicitudes recibidas con aceptar/rechazar visibles; nombre del personaje como identidad principal; chat contextual.
14. **Eventos**: agenda, requisitos, inscripción, estado y recompensas.
15. **Más / cuenta / administración**: navegación secundaria agrupada; configuración de cuenta y acciones administrativas visualmente separadas y con confirmación.

## Construcción futura: separación conceptual

- **Casa personal**: decoración, almacenamiento propio, trofeos, mascotas y personalización.
- **Sede del gremio**: almacén colectivo, sala de reuniones, servicios compartidos, trofeos y mejoras de organización.
- Los edificios y servicios deben explicar coste, requisitos, aportación, propietario y quién puede usarlos.
- La progresión de combate no se debe saltar mediante compras: armas/armaduras y recompensas exclusivas de jefes o mazmorras se ganan jugando.

## Rendimiento y compatibilidad

- Diseñar primero para teléfono Android modesto y conexión irregular.
- Mantener CSS y SVG ligeros; no añadir librerías de UI, fuentes remotas, fondos grandes ni vídeo.
- Mantener PWA/offline shell y no cachear respuestas de API como si fueran contenido estático.
- Respetar áreas seguras, pantallas estrechas, texto largo y orientación horizontal como adaptación, no como requisito.
- Evitar que las animaciones afecten a usuarios con `prefers-reduced-motion`.

## Criterios obligatorios antes de terminar

- [ ] Inventario de cada pantalla y sus estados vacíos, cargando, error, seleccionado y deshabilitado.
- [ ] Revisión de todos los títulos, iconos, tarjetas, botones, formularios, chips, barras, fichas y diálogos.
- [ ] Pruebas en 320, 360, 390, 430, 768 y escritorio; sin desbordamientos ni botones cortados.
- [ ] Revisión visual real de inicio, explorar/combate, mochila/equipo, misiones, mercado, amigos, gremio, mazmorra y configuración.
- [ ] Comprobar que todos los controles siguen funcionando y que no cambian rutas ni peticiones.
- [ ] Ejecutar suite completa de tests y revisar cualquier regresión.
- [ ] Confirmar que la instalación PWA recibe la nueva cáscara y que el modo offline no rompe la interfaz.
- [ ] Mantener esta PR como borrador hasta que los puntos anteriores estén completos y el propietario apruebe.
- [ ] Solo después: revisión final del diff; no fusionar ni desplegar automáticamente.

## Estado actual

- Rama aislada: `ui/medieval-redesign`.
- PR: #74, borrador abierto hacia `main`.
- Ya hay una primera pasada de paleta, paneles, navegación, iconos SVG, títulos, acentos por módulo, manifiesto e icono PWA, adaptación móvil y documentación.
- Los tests de varias revisiones previas de esta rama pasaron; el commit más reciente aún está en CI.
- No se ha fusionado ni desplegado. `main`, Render y los datos de jugadores permanecen fuera de este trabajo.
### Componentes visuales añadidos en el pase actual

- Gremio: invitaciones, sala, aviso, eventos activos, creación de eventos, banco, libro de movimientos, miembros, invitaciones a amigos, ranking, creación y búsqueda de gremios.
- Grupo: invitaciones, selección de rol, miembros y chat.
- Mazmorras y eventos: tarjetas de expedición, recompensas pendientes, estados de inscripción y publicación administrativa.
- Profesiones: tarjetas de profesión aprendida/no aprendida, recetas, regiones de Desuello y nodos de recolección.
- Cuenta: bloques separados para correo, contraseña, Telegram y sesiones; Posada y tarjetas de personajes también tienen estados propios.
- Encabezados que aún mezclaban emoji se pasaron a SVG del juego; el SVG instalado usa el mismo oro `#dfc17e` que la paleta.
- Mochila: icono SVG por familia de objeto (arma, armadura, accesorio, material, consumible); la línea de resumen solo enseña ataque/defensa cuando existen. Chat con mensajes separados por emisor y búsqueda de amigos con tarjetas de resultado propias.
- Calidad visual: se añadieron comprobaciones automáticas de contraste mínimo para texto y botones, además de controles para desbordamiento en móviles estrechos.
