# d:\tool reg\tg_account_store\run.py
import asyncio
import logging

import uvicorn

import bot as tg_bot
import config
import database as db
from app import app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


async def main() -> None:
    db.init_db()
    uv_config = uvicorn.Config(
        app=app,
        host=config.HOST,
        port=config.PORT,
        log_level="info",
    )
    server = uvicorn.Server(uv_config)

    tasks = [asyncio.create_task(server.serve())]
    if config.BOT_TOKEN:
        tasks.append(asyncio.create_task(tg_bot.start_bot_polling()))

    try:
        await asyncio.gather(*tasks)
    except (KeyboardInterrupt, asyncio.CancelledError):
        for t in tasks:
            t.cancel()


if __name__ == "__main__":
    asyncio.run(main())
