from __future__ import annotations

import asyncio
import logging
import os
import re
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout, web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import ErrorEvent

from config import load_settings
from database import SCHEMA_VERSION, GameDatabase
from github_store import GitHubStore, is_valid_sqlite_database, sync_loop
from handlers import router
from web_app import register_web_routes

logger = logging.getLogger(__name__)


def health_payload() -> dict[str, object]:
    """Datos públicos no secretos para verificar qué código responde."""
    commit = os.getenv("RENDER_GIT_COMMIT", "").strip().lower()
    return {
        "status": "ok",
        "app": "GAME ANK",
        "commit": commit if re.fullmatch(r"[0-9a-f]{7,40}", commit) else None,
        "schema_version": SCHEMA_VERSION,
    }


async def global_error_handler(event: ErrorEvent) -> bool:
    """Última red: registra el fallo y responde en vez de dejar silencio."""
    logger.exception("Error no controlado procesando una actualización", exc_info=event.exception)
    update = event.update
    try:
        if update.callback_query is not None:
            await update.callback_query.answer(
                "Algo falló. Tu progreso no ha cambiado; inténtalo de nuevo.",
                show_alert=True,
            )
        elif update.message is not None:
            await update.message.answer(
                "Algo falló. Tu progreso no ha cambiado; inténtalo de nuevo o usa /menu."
            )
    except Exception:
        logger.exception("No se pudo avisar al jugador del error")
    return True


async def health(_: web.Request) -> web.Response:
    return web.json_response(health_payload())


async def prepare_database(store: GitHubStore, database_path: Path) -> None:
    """Restaura o valida la base antes de permitir que el bot arranque."""
    if not store.enabled:
        conflict_marker = database_path.with_name(database_path.name + ".sync-conflict")
        if conflict_marker.exists():
            raise RuntimeError(
                "GAME ANK no arrancará: existe una marca de conflicto entre respaldos "
                "que requiere reconciliación manual. Se conservan los archivos."
            )
        if database_path.exists() and not is_valid_sqlite_database(database_path):
            raise RuntimeError(
                "GAME ANK no arrancará: la base local existe, pero no pasó la "
                "validación SQLite. Se conserva para recuperación y no se crea otra vacía."
            )
        recovery_artifacts = [
            artifact
            for pattern in (
                database_path.name + ".invalid*",
                database_path.name + ".restore.tmp",
                database_path.name + ".sync-conflict",
            )
            for artifact in database_path.parent.glob(pattern)
        ]
        if not database_path.exists() and (
            database_path.with_name(database_path.name + "-wal").exists()
            or recovery_artifacts
        ):
            raise RuntimeError(
                "GAME ANK no arrancará: hay archivos de recuperación de una base anterior. "
                "Se evita iniciar una partida vacía antes de revisar esos datos."
            )
        return

    restored = False
    try:
        restored = await store.pull(database_path)
    except Exception as exc:
        logger.exception(
            "No se pudo restaurar la base desde GitHub; se revisará si existe una base local íntegra"
        )
        if not is_valid_sqlite_database(database_path):
            raise RuntimeError(
                "GAME ANK no arrancará: no se pudo recuperar el respaldo y no existe "
                "una base local íntegra. Se evita crear una base vacía sobre el progreso."
            ) from exc

    conflict_marker = database_path.with_name(database_path.name + ".sync-conflict")
    if conflict_marker.exists():
        raise RuntimeError(
            "GAME ANK no arrancará: la copia local y el respaldo remoto presentan "
            "un conflicto que requiere reconciliación manual. Se conservan ambas copias."
        )

    if restored:
        for suffix in ("-wal", "-shm"):
            stale = database_path.with_name(database_path.name + suffix)
            stale.unlink(missing_ok=True)

    if not is_valid_sqlite_database(database_path):
        raise RuntimeError(
            "GAME ANK no arrancará: el repositorio de datos no contiene un respaldo "
            "válido y tampoco existe una base local íntegra."
        )

    if restored:
        # La comprobación SQLite puede volver a crear sidecars al abrir una
        # base restaurada cuyo journal_mode persistido sea WAL.
        for suffix in ("-wal", "-shm"):
            stale = database_path.with_name(database_path.name + suffix)
            stale.unlink(missing_ok=True)


async def keep_render_awake(public_url: str, interval: int) -> None:
    """Pide /health por la URL pública para generar tráfico entrante periódico."""
    url = public_url.rstrip("/") + "/health"
    timeout = ClientTimeout(total=20)
    async with ClientSession(timeout=timeout) as session:
        while True:
            await asyncio.sleep(interval)
            try:
                async with session.get(url) as response:
                    logger.info("Auto-ping Render: HTTP %s", response.status)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Falló el auto-ping a Render")


async def main() -> None:
    settings = load_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    store = GitHubStore(
        settings.github_token,
        settings.github_repo,
        settings.github_path,
        settings.github_branch,
    )
    await prepare_database(store, settings.database_path)

    db = GameDatabase(settings.database_path)
    db.initialize()

    bot = dp = None
    if settings.telegram_enabled:
        bot = Bot(
            token=settings.bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        dp = Dispatcher()
        dp["db"] = db
        dp.include_router(router)
        dp.errors.register(global_error_handler)
    else:
        logger.warning(
            "Telegram desactivado (GAME_ANK_TELEGRAM_DISABLED): "
            "el proceso sirve solo la app web y su API")

    app = web.Application()
    app["db"] = db
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    register_web_routes(app)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("GAME ANK: servidor de salud escuchando en 0.0.0.0:%s", port)

    background: list[asyncio.Task] = []
    public_url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    if public_url:
        background.append(
            asyncio.create_task(
                keep_render_awake(public_url, settings.keepalive_interval),
                name="keepalive",
            )
        )
        logger.info(
            "Auto-ping de Render activado cada %s minutos",
            settings.keepalive_interval // 60,
        )
    else:
        logger.warning("RENDER_EXTERNAL_URL no está definida; auto-ping desactivado")

    if store.enabled:
        background.append(
            asyncio.create_task(
                sync_loop(store, settings.database_path, settings.sync_interval),
                name="github-sync",
            )
        )
        logger.info(
            "Sincronización con GitHub activa cada %s segundos (%s)",
            settings.sync_interval,
            settings.github_repo,
        )
    else:
        logger.warning("GH_TOKEN/GH_DATA_REPO no configurados; sincronización desactivada")

    try:
        logger.info("GAME ANK iniciado. Base de datos: %s", settings.database_path)
        if bot is not None and dp is not None:
            await bot.delete_webhook()
            await dp.start_polling(
                bot, allowed_updates=dp.resolve_used_update_types())
        else:
            await asyncio.Event().wait()
    finally:
        for task in background:
            task.cancel()
        await asyncio.gather(*background, return_exceptions=True)
        if store.enabled:
            try:
                await store.push(settings.database_path, "chore: copia final al detener el bot")
            except Exception:
                logger.exception("No se pudo publicar la copia final en GitHub")
        await runner.cleanup()
        if bot is not None:
            await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
