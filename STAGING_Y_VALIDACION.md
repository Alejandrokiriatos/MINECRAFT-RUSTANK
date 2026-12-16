# Staging y validación — GAME ANK

Estado al 2026-12-16: ensayo **local con datos sintéticos** ejecutado y en
verde. Se intentó crear `GAME-ANK-STAGING-DATA` (privado, vacío) con el
conector GitHub autorizado y GitHub lo rechazó con **403 «Resource not
accessible by integration»**: la GitHub App instalada no tiene permiso de
crear repositorios. El repositorio no existe todavía y no se tocó
`GAME-ANK-DATA`. Sigue sin existir staging privado real ni validación
completa con cuentas reales de Telegram.

## 1. Ensayo local (sin red ni credenciales)

```bash
python local_staging_rehearsal.py
pytest -q tests/test_local_staging_rehearsal.py
```

Cubre, solo con datos ficticios:

- Bases sintéticas con el contrato de esquema v1, v2, v3, v4 y v5.
- Validación previa de cada respaldo (`is_valid_sqlite_database`).
- Snapshot consistente, restauración y migración aditiva a la versión actual conservando
  personaje, nivel, XP, oro, inventario, banco y misión; migración idempotente
  al inicializar dos veces; `integrity_check` y claves foráneas en verde.
- Sincronización simulada con publicación condicionada a la versión esperada:
  la instancia más nueva publica, la obsoleta queda bloqueada, su copia se
  aparta (incluidos WAL/SHM, para que no contaminen la restauración) y la
  recuperación parte de la copia remota vigente.
- Archivo local corrupto: se rechaza, se aparta como `.invalid` y se restaura
  la copia válida de forma atómica.

Esto prueba la lógica local. **No** prueba la API real de GitHub, Render ni
Telegram.

## 2. Único paso seguro pendiente para staging privado real

La sonda por conector (crear/leer/actualizar con SHA, conflicto, restaurar,
limpiar) no pudo ejecutarse porque no hay repositorio de staging que
sondear. Además, aunque existiera, la sonda por conector probaría la API con
la identidad de la App, no la ruta del bot: `verify_sync_staging.py` exige
`GH_STAGING_TOKEN`, una credencial separada de mínimo privilegio que solo
puede crear el propietario por un flujo seguro. No pegar credenciales en el
chat ni en el repositorio:

1. Crear un repositorio **privado y vacío** de staging, distinto de
   `GAME-ANK-DATA` (por ejemplo `GAME-ANK-STAGING-DATA`).
2. Crear una credencial de acceso mínimo con permiso **Contents: Read and
   write solo sobre ese repositorio de staging**. Nunca reutilizar la de
   producción.
3. Guardarla solo como variable privada del entorno donde se ejecute la
   prueba: `GH_STAGING_TOKEN`, junto a `GH_STAGING_REPO`,
   `GH_STAGING_BRANCH` y `GH_STAGING_PATH_PREFIX`.
4. Ejecutar `python verify_sync_staging.py`. La herramienta ya rechaza el
   repositorio de producción, credenciales iguales a las de producción,
   repositorios públicos y rutas inseguras; crea un archivo ficticio único,
   prueba conflicto entre dos instancias y lo elimina al terminar.
5. Registrar aquí fecha, resultado y limpieza. Si la limpieza falla, borrar
   manualmente solo el archivo `sync-probes/probe-*.sqlite3` indicado.

Hasta completar esto, ninguna migración de esquema debe darse por validada
en staging. Excepción por orden expresa del propietario (2026-12-16): la
PR #46 administrativa con esquema v6 aditivo se fusiona y despliega en
producción ya, con su cuenta Nando como superadmin, asumiendo que Render
despliega `main` automáticamente y migra la base real a v6. El staging
privado real y la matriz Telegram siguen pendientes como validación, y el
runbook de vuelta atrás de la sección 6 sigue vigente si hiciera falta.

## 3. Matriz de pruebas reales en Telegram

Usar cuentas controladas, en chat privado salvo donde se indique grupo.
Anotar fecha, cuenta de prueba, resultado y captura o mensaje de error.
No usar personajes reales de la comunidad para pruebas destructivas.

| Área | Caso | Resultado esperado |
| --- | --- | --- |
| Entrada | `/start` nuevo y repetido | Prólogo o menú reutilizado, sin duplicar mensajes ni borrar personajes |
| Creación | Facción → raza → clase → nombre, cancelar y reintentar | Solo combinaciones válidas; botones antiguos rechazados |
| Personaje | Abrir ficha, mochila, equipo, banco | Datos correctos y botones de regreso funcionales |
| Misiones | Aceptar, cazar, entregar; contrato diario | Progreso y recompensa una sola vez |
| Combate | Ganar, huir, perder, regeneración | Salud/XP/oro coherentes tras reabrir el menú |
| Talentos | Invertir en combate y expedición | Puntos descontados una vez; efecto visible donde aplica |
| Mazmorra | Entrar nivel 5+, repetir, reclamar | Máximo dos recompensas diarias de progreso; botín repetible |
| Mercado | Publicar, comprar con otra cuenta, retirar, caducar | Oro/objeto se mueven una vez; comisión aplicada |
| Amigos/referidos | Solicitar, aceptar, código de referido | Sin duplicados; recompensa al llegar a nivel 5 |
| Grupo | Invitar, aceptar, rol, chat, salir | Solo amigos; chat privado del grupo |
| Gremio | Crear por botones, buscar, unirse, invitar, rango, expulsar, chat, salir | Permisos por rango; sin texto interno visible |
| Eventos | Ver agenda, inscribirse, publicar/cerrar como admin | Límites de nivel/plazas; solo admin publica |
| Administración | `/admin`, `/cuentas`, `/cuenta ID` en privado y en grupo | En grupo se rechaza; sin datos expuestos |
| Persistencia | Reiniciar el servicio y volver a entrar | Personaje y progreso intactos |
| Concurrencia | Doble toque rápido en botones críticos | Sin recompensas ni compras duplicadas |

## 4. Verificación de Render sin tocar datos

- `GET /health` responde `{"status":"ok","app":"GAME ANK"}` (reconfirmado el
  2026-12-16). Esto solo prueba que el servicio web vive; el formato antiguo
  no identifica el commit desplegado.
- El código de `main` pasa a exponer en `/health` también `commit` (de
  `RENDER_GIT_COMMIT`, si Render lo inyecta y tiene formato de SHA) y
  `schema_version` del código, sin secretos. Cuando el health público
  devuelva esos campos, el commit desplegado quedará probado; hasta
  entonces no debe afirmarse.
- `Procfile` declara solo el proceso `web`: se retiró `worker` para que
  Render no levante un segundo proceso con long polling (doble polling).
- Pendiente de confirmar en el panel privado: commit desplegado, una sola
  instancia de long polling, variables `ADMIN_TELEGRAM_IDS`, `GH_DATA_REPO`,
  `GH_DATA_PATH`, `GH_DATA_BRANCH` y que el respaldo apunta al repositorio
  privado correcto. No copiar valores secretos a este documento.
- Pendiente: esquema real de la base de producción. Solo debe leerse tras el
  ensayo de staging y con un procedimiento de solo lectura acordado.

## 5. Regla de estados

Distinguir siempre: **implementado**, **probado automáticamente**,
**integrado en `main`**, **desplegado en Render** y **validado con cuentas
reales en Telegram**. Un estado no implica el siguiente.

## 6. Vuelta atrás v6 → v5

Probado en local con bases sintéticas: el código v5 rechaza un respaldo v6
(falla cerrado, sin crear base vacía). El downgrade manual consiste en bajar
el marcador `schema_version` de `6` a `5` en una copia: las tablas admin
extra se ignoran en v5, rangos/suspensiones quedan inactivos y se reactivan
al volver a v6. Restaurar el backup pre-v6 es la alternativa, pero pierde el
progreso posterior. Antes de fusionar la PR administrativa debe ensayarse en
staging privado: copia v5 → migrar a v6 → push/pull del respaldo v6 →
downgrade de marcador → arranque con código v5 → re-subida a v6, con backup
pre-v6 verificado. Fusionar la PR administrativa equivale a migrar
producción a v6 si Render despliega `main` automáticamente.
