import asyncio
import logging

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from typing import *

from aiogram.types.update import Update
from aiogram_dialog import setup_dialogs
from app.bot.helper import CustomMM
from app.bot.menu import main_router
from app.bot.common import bot_error_handler
from app.db import run_orm, close_orm

from app.sevices.manager import PasswordManager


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

    bot = Bot(token="6027127761:AAFJC3xU-8MRgr70_cfxL020W7BmOYDhkuE", parse_mode=ParseMode.HTML)  # задаем токен

    storage = MemoryStorage()  # хранилище сессий пользователя
    dp = Dispatcher(storage=storage)  # обработчик событий от telegram
    dp.startup.register(on_startup)  # запуск бота
    dp.shutdown.register(on_shutdown)  # оствнов бота
    dp.errors.register(bot_error_handler)  # обработчик ошибок
    dp.include_router(main_router)  # router(промежуточный объект) для обработки сообщений и диалогов
    setup_dialogs(dp, message_manager=CustomMM())  # регистрация диалогов aiogram-dialog

    s_lock = {}

    def get_lock(uid):
        if uid in s_lock:
            return s_lock[uid]
        else:
            s_lock[uid] = asyncio.Lock()
        return s_lock[uid]

    @dp.update.outer_middleware()
    async def database_transaction_middleware(handler, event: Update, data: Dict[str, Any]) -> Any:
        password_manager = await PasswordManager.by_telegram_id(telegram_id=data["event_from_user"].id)
        data["password_manager"] = password_manager
        async with get_lock(data["event_from_user"].id):
            return await handler(event, data)

    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.error("Bot stopped!")

