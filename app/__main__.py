import asyncio
import logging
import aioredis

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.redis import RedisStorage, DefaultKeyBuilder
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from typing import *

from aiogram.types.update import Update

from aiogram_dialog import setup_dialogs
from aiogram_dialog.api.exceptions import UnknownIntent

from app.bot.helper import CustomMM
from app.db import run_orm, close_orm
from app.bot import main_router, setup_bot_commands
from app.sevices.manager import PasswordManager
from app import settings

"""
1. Форматированеи текста и испр ошибок
2. убрать папка- ..
3. заменить описание на имя , группа на папку

        Const("Папка помогает вам групирповать пароли"),
        Const("Закрепление папки позволяет быстрее найти её в списке"),

"""


async def on_startup(dispatcher: Dispatcher, bot: Bot):
    bot_info = await bot.get_me()

    logging.info(f"Name - {bot_info.full_name}")
    logging.info(f"Username - @{bot_info.username}")
    logging.info(f"ID - {bot_info.id}")
    logging.error("Bot started!")


async def on_shutdown(dispatcher: Dispatcher, bot: Bot):
    logging.warning("Stopping bot...")
    await dispatcher.fsm.storage.close()
    await bot.session.close()
    await close_orm()


async def main():
    logging.basicConfig(level=logging.INFO)

    await run_orm()

    bot = Bot(token=settings.TOKEN, parse_mode=ParseMode.HTML)  # задаем токен

    if settings.USE_REDIS:
        storage = RedisStorage(
            redis=await aioredis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0,
                                       password=settings.REDIS_PASSWORD),
            key_builder=DefaultKeyBuilder(with_destiny=True)
        )
    else:

        storage = MemoryStorage()
    # storage = Redis()  # хранилище сессий пользователя
    dp = Dispatcher(storage=storage)  # обработчик событий от telegram
    dp.startup.register(on_startup)  # запуск бота
    dp.shutdown.register(on_shutdown)  # оствнов бота
    # dp.errors.register(bot_error_handler)

    dp.include_router(main_router)  # router(промежуточный объект) для обработки сообщений и диалогов
    setup_dialogs(dp, message_manager=CustomMM())  # регистрация диалогов aiogram-dialog
    await setup_bot_commands(bot)

    users_lock = {}

    def get_lock(uid):
        if uid in users_lock:
            return users_lock[uid]
        else:
            users_lock[uid] = asyncio.Lock()
        return users_lock[uid]

    @dp.update.outer_middleware()
    async def base_middleware(handler, event: Update, data: Dict[str, Any]) -> Any:
        password_manager = await PasswordManager.by_telegram_id(telegram_id=data["event_from_user"].id)
        data["password_manager"] = password_manager
        async with get_lock(data["event_from_user"].id):
            try:
                return await handler(event, data)
            except UnknownIntent:
                pass
            except Exception as e:
                logging.error(f"{e}")

    if settings.USE_WEBHOOK:
        pass
    else:
        await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.error("Bot stopped!")
