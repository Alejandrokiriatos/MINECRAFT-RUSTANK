# Diseño de la próxima expansión — Casa personal y Castillo del Gremio

Estado: propuesta funcional para la siguiente actualización. No hay construcción implementada todavía. Los costes, tiempos y porcentajes quedan pendientes de balance y aprobación antes de programar.

## 1. Dos propiedades diferentes

### Casa personal

- Pertenece a un personaje, no a toda la cuenta ni al gremio.
- Solo el propietario decide las mejoras y la decoración.
- Puede invitar visitantes con permisos de solo lectura; nunca pueden retirar objetos.
- Progresión visual por etapas: terreno/refugio, casa, residencia y mansión. Cada etapa cambia el aspecto y abre espacios.
- Habitaciones previstas:
  - Dormitorio/posada: descanso y recuperación fuera de combate.
  - Cofre privado: almacenamiento adicional separado de mochila y banco.
  - Sala de trofeos: exhibir objetos de jefes, logros y recuerdos sin consumirlos.
  - Taller/jardín: espacio para futuras actividades de profesiones, sin crear materiales gratis.
  - Patio: decoración y mascotas como contenido principalmente cosmético.

### Castillo o sede del gremio

- Pertenece al gremio y permanece con él cuando un miembro abandona el grupo.
- El líder y los oficiales autorizados administran mejoras; todos los miembros pueden aportar materiales/oro.
- Las aportaciones se registran con personaje, fecha, recurso y cantidad.
- Los permisos son distintos para contribuir, consultar, retirar y mejorar. Los retiros del almacén común requieren permiso y quedan auditados.
- Progresión visual: campamento, salón, fortaleza, castillo y ciudadela.
- Dependencias previstas:
  - Salón principal: nivel y resumen del gremio.
  - Almacén común: depósito y retiro con permisos.
  - Sala de reuniones: avisos, agenda y eventos.
  - Patio de entrenamiento: desafíos amistosos y prácticas, sin entregar equipo de jefe.
  - Taller del gremio: proyectos colectivos y futuras recetas cooperativas.
  - Salón de trofeos: exhibir logros de mazmorras y jefes.
  - Cuartel: preparar grupos de cinco y mostrar los roles requeridos.

## 2. Beneficios propuestos

Los beneficios deben ser útiles pero moderados; la construcción no debe reemplazar la progresión, las mazmorras ni los jefes.

| Sistema | Beneficio | Límite de diseño |
|---|---|---|
| Casa | Descanso mejorado | Solo fuera de combate; no resucita ni cura instantáneamente gratis |
| Casa | Cofre privado | Capacidad adicional; no altera el inventario existente |
| Casa | Trofeos/decoración | Principalmente cosmético |
| Casa | Espacio de profesión | Facilita organización o proyectos; no crea recursos sin coste |
| Castillo | Almacén común | Compartido con permisos y auditoría |
| Castillo | Eventos de gremio | Bonificaciones pequeñas sobre eventos existentes, no duplicar recompensas |
| Castillo | Sala de reuniones | Coordina grupo, roles y actividades |
| Castillo | Taller colectivo | Desbloquea proyectos y recetas futuras con materiales reales |
| Castillo | Trofeos | Reconocimiento de logros colectivos |

## 3. Economía y progresión

- No se fija todavía ningún coste ni porcentaje. Primero se inventarían materiales ya existentes, fuentes de obtención y precios actuales.
- Los recursos de construcción deben proceder de juego, profesiones, mercado o aportaciones; nunca se crean de la nada.
- Mejoras de casa se pagan desde el personaje propietario.
- Mejoras del castillo se pagan desde el tesoro del gremio y materiales aportados.
- Evitar que el líder pueda apropiarse del depósito de un miembro sin permiso explícito.
- Ninguna mejora vende o entrega armas/armaduras exclusivas de jefes o mazmorras.
- Las mejoras de gremio deben integrarse con los niveles/perks existentes y no duplicar los beneficios actuales de capacidad, eventos o mercado.

## 4. Reglas y protección de datos

- Construcción y retirada de materiales deben ser transaccionales e idempotentes.
- No borrar, reemplazar ni reiniciar la base de producción ni el repositorio privado GAME-ANK-DATA.
- Migraciones exclusivamente aditivas, con pruebas sobre copias sintéticas de cada versión.
- Las casas sobreviven a cambios de gremio; el castillo sobrevive a que un miembro se marche, y la disolución del gremio requiere una política explícita antes de implementarse.
- Los permisos se comprueban en servidor, no solo ocultando botones.
- Mostrar siempre propietario, nivel, coste, materiales faltantes, requisito, progreso y efecto antes de confirmar una mejora.

## 5. Orden recomendado de implementación

1. Auditoría del inventario de materiales, sistema de gremio, banco, permisos, niveles y beneficios ya existentes.
2. Diseñar y probar el modelo de datos aditivo en una base sintética.
3. Implementar casa personal y cofre privado.
4. Implementar sede de gremio y permisos del almacén común.
5. Añadir mejoras, salas y beneficios graduales.
6. Crear interfaz de construcción con vista de edificio, progreso, materiales y confirmación.
7. Probar concurrencia, aportaciones, retiros, miembros que entran/salen y recuperación de errores.
8. Validar en teléfono real y producción sin tocar datos existentes.

## 6. Fuera de alcance de esta propuesta

- No activar PvP, subastas ni sistemas de viaje nuevos.
- No permitir comprar equipo de mazmorra o de jefe.
- No dar bonificaciones de combate grandes por tener una casa o pertenecer a un gremio.
- No implementar nada de esto dentro de la actualización de combate/interfaz.
