import asyncio
import logging

import coloredlogs
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.fsm.storage.redis import DefaultKeyBuilder, RedisStorage
from aiogram_dialog import setup_dialogs
from redis import Redis

from app import settings
from app.bot import api_middleware, main_router, setup_bot_commands
from app.bot.helper import CustomMM
from app.db import close_orm, run_orm

logger = logging.getLogger(__package__)

coloredlogs.install(level=logging.DEBUG, fmt="%(asctime)s %(name)s %(levelname)s %(message)s")

logging.getLogger("asyncio").setLevel(logging.INFO)
logging.getLogger("aiogram").setLevel(logging.INFO)
logging.getLogger("tortoise").setLevel(logging.INFO)
logging.getLogger("aiogram_dialog").setLevel(logging.INFO)


"""
1. Форматированеи текста и испр ошибок
2. убрать папка- ..
3. заменить описание на имя , группа на папку

        Const("Папка помогает вам групирповать пароли"),
        Const("Закрепление папки позволяет быстрее найти её в списке"),

"""


async def on_startup(dispatcher: Dispatcher, bot: Bot):
    bot_info = await bot.get_me()

    logger.info(f"Name - {bot_info.full_name}")
    logger.info(f"Username - @{bot_info.username}")
    logger.info(f"ID - {bot_info.id}")
    logger.error("Bot started!")


async def on_shutdown(dispatcher: Dispatcher, bot: Bot):
    logger.warning("Stopping bot...")
    await dispatcher.fsm.storage.close()
    await bot.session.close()
    await close_orm()


async def main():
    logger.info("Start")

    await run_orm()

    bot = Bot(token=settings.TOKEN, parse_mode=ParseMode.HTML)  # задаем токен

    if settings.USE_REDIS:
        storage = RedisStorage(
            redis=Redis(
                host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0, password=settings.REDIS_PASSWORD
            ),
            key_builder=DefaultKeyBuilder(with_destiny=True),
        )
    else:
        storage = MemoryStorage()

    dp = Dispatcher(
        storage=storage, events_isolation=SimpleEventIsolation()
    )  # обработчик событий от telegram

    dp.startup.register(on_startup)  # запуск бота
    dp.shutdown.register(on_shutdown)  # останов бота

    dp.include_router(main_router)  # router(промежуточный объект) для обработки сообщений и диалогов
    setup_dialogs(dp, message_manager=CustomMM())  # регистрация диалогов aiogram-dialog
    dp.update.outer_middleware.register(api_middleware)  # регистрация обработчика api

    if settings.USE_WEBHOOK:
        pass
    else:
        await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        event_loop = asyncio.get_event_loop()
        event_loop.run_until_complete(main())
    except (KeyboardInterrupt, SystemExit):
        logger.error("Bot stopped!")
