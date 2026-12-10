import logging
from typing import Optional

from aiohttp import web

logger = logging.getLogger(__name__)


async def health_handler(request: web.Request) -> web.Response:
    """Hosting platformalarining sog'liq tekshiruvi uchun javob."""
    return web.json_response({"status": "ok", "service": "app-finder-bot"})


async def start_health_server(port: int) -> Optional[web.AppRunner]:
    """PORT muhit o'zgaruvchisida berilgan portda HTTP server ochadi."""
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)
    await site.start()
    logger.info(f"Sog'liq tekshiruvi serveri ishga tushdi: 0.0.0.0:{port}/health")
    return runner


async def stop_health_server(runner: Optional[web.AppRunner]) -> None:
    if runner is not None:
        await runner.cleanup()
        logger.info("Sog'liq tekshiruvi serveri yopildi.")
