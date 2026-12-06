import asyncio
import logging

from aiogram import Bot, Dispatcher

from config import load_config
from db import init_db, seed_media
from handlers import routers
from rp.seed import seed_actions


async def main() -> None:
    logging.basicConfig(level=logging.INFO)

    init_db()
    seed_actions()
    media = seed_media()
    logging.info("Seeded %s media rows", media)

    config = load_config()
    bot = Bot(token=config.bot_token)
    dp = Dispatcher()

    for router in routers:
        dp.include_router(router)

    await dp.start_polling(
        bot,
        allowed_updates=[
            "message",
            "callback_query",
            "inline_query",
        ],
    )


if __name__ == "__main__":
    asyncio.run(main())
