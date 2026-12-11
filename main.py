from __future__ import annotations

import asyncio
import logging
import os

from aiohttp import ClientSession, ClientTimeout, web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import load_settings
from database import GameDatabase
from handlers import router

logger = logging.getLogger(__name__)
PING_INTERVAL_SECONDS = 10 * 60


async def health(_: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "app": "GAME ANK"})


async def keep_render_awake(public_url: str) -> None:
    """Pide /health por la URL pública para generar tráfico entrante periódico."""
    url = public_url.rstrip("/") + "/health"
    timeout = ClientTimeout(total=20)
    async with ClientSession(timeout=timeout) as session:
        while True:
            await asyncio.sleep(PING_INTERVAL_SECONDS)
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

    db = GameDatabase(settings.database_path)
    db.initialize()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp["db"] = db
    dp.include_router(router)

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("GAME ANK: servidor de salud escuchando en 0.0.0.0:%s", port)

    public_url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    ping_task = None
    if public_url:
        ping_task = asyncio.create_task(keep_render_awake(public_url))
        logger.info("Auto-ping de Render activado cada %s minutos", PING_INTERVAL_SECONDS // 60)
    else:
        logger.warning("RENDER_EXTERNAL_URL no está definida; auto-ping desactivado")

    try:
        logger.info("GAME ANK iniciado. Base de datos: %s", settings.database_path)
        await bot.delete_webhook()
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        if ping_task:
            ping_task.cancel()
            await asyncio.gather(ping_task, return_exceptions=True)
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
