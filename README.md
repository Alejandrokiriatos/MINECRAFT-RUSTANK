# KAME ANK — primera entrega funcional

Bot MMORPG de Telegram en Python + aiogram 3.34.0. Esta entrega implementa el primer recorrido jugable: prólogo, elección de facción, raza, clase y nombre; los personajes quedan guardados en SQLite y sobreviven al reinicio siempre que el proveedor conserve el directorio de datos.

## Arranque

1. Usa Python 3.11 o superior.
2. Instala dependencias: `pip install -r requirements.txt`.
3. Configura `BOT_TOKEN` como variable de entorno o en un `.env` local copiado de `.env.example`.
4. Ejecuta `python main.py`.

El proceso usa long polling; el hosting debe permitir un worker persistente y almacenamiento persistente para `DATA_DIR` (por defecto `data`). Si el proveedor borra el disco al reiniciar o redeplegar, SQLite no podrá conservar los personajes.

## Comandos

- `/start`: prólogo y acceso a personajes / creación.
- `/personajes`: lista de personajes de la cuenta.
- `/personaje` o `/menu`: acceso equivalente.
- `/lore`: vuelve a leer la historia pública.
- `/cancelar`: cancela una creación en curso.

## Seguridad

El token nunca se guarda en el repositorio. Configúralo como secreto `BOT_TOKEN` en el proveedor. Como el token de prueba compartido anteriormente apareció en el chat, lo prudente es revocarlo con BotFather y crear uno nuevo antes de conectar el bot definitivo.

## Estado del contenido

Las 14 razas y las 10 clases incluidas son propuestas originales para probar la creación de personaje, no una aprobación definitiva del catálogo. Los talentos raciales usan valores iniciales simbólicos del 0,5–1% y requieren simulaciones. Todavía no están implementados combate, misiones activas, profesiones, subastas, mazmorras ni las dos ramas de talentos; se incorporarán siguiendo `ARCHIVO_MAESTRO.md`.

## Próxima etapa técnica

Añadir atributos y las cinco habilidades iniciales por clase; después construir el combate por turnos y el sistema de misiones de la zona inicial. La simulación de mazmorras automáticas se diseñará aparte para que los talentos de expedición modifiquen decisiones y resultados, no para garantizar victorias.
