import asyncio
import logging

from database.db import init_db
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from bot.handlers import router


async def main():
    logging.basicConfig(level=logging.INFO)

    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()


    dp.include_router(router)

    try:
        print("Бот запускается...")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")
