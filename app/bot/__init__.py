import asyncio
import logging

from aiogram import Bot, Router
from aiogram.dispatcher.event.bases import UNHANDLED
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.handlers import ErrorHandler
from aiogram.types import (
    BotCommand,
    BotCommandScopeDefault,
    ErrorEvent,
    Message,
    Update,
    User,
)
from aiogram_dialog import DialogManager, StartMode
from aiogram_dialog.api.exceptions import UnknownIntent

from app.bot.dialogs.account import account_dialog
from app.bot.dialogs.account_share import account_share_dialog

# from app.bot.dialogs.common import mp_input_dialog
from app.bot.dialogs.group import group_dialog
from app.bot.dialogs.help import help_dialog
from app.bot.dialogs.menu import main_dialog
from app.bot.dialogs.settings import change_mp_dialog, settings_dialog
from app.bot.states import AccountSG, HelpSG, MainSG
from app.sevices.exceptions import InvalidMasterPassword
from app.sevices.manager import PasswordManager, MasterPasswordsCached

main_router = Router()

logger = logging.getLogger(__name__)

from typing import *

from aiogram import BaseMiddleware
from aiogram.types import Message


async def show_gui(
    dialog_manager: DialogManager,
    password_manager: PasswordManager,
    state=MainSG.MAIN_STATE,
):
    chat: User = User.get_current()
    if await password_manager.welcome():
        await dialog_manager.start(state, mode=StartMode.RESET_STACK)
    else:
        logger.info(f"New User, name={chat.full_name}")
        await dialog_manager.start(MainSG.HELLO_STATE, mode=StartMode.RESET_STACK)


# обработчик ошибок
@main_router.errors()
async def bot_error_handler(
    event: ErrorEvent, dialog_manager: DialogManager, password_manager: PasswordManager
):
    if isinstance(event.exception, UnknownIntent):
        await event.update.callback_query.message.edit_text("Сообщение устарело")
    await show_gui(dialog_manager, password_manager)


users_commands = {
    "menu": "Показать меню",
    "gen_password": "Сгенерировать пароль",
    "help": "Помощь",
}

mp_cached = MasterPasswordsCached()  # Temporary storage for user MP, it is necessary for security


async def api_middleware(handler, event: Update, data: Dict[str, Any]) -> Any:
    """
    We use middleware for factoring and inserting a password manager; it simplifies handling user events in dialogs.
    """
    password_manager = await PasswordManager.by_telegram_id(data["event_from_user"].id, mp_cached)
    data["password_manager"] = password_manager
    return await handler(event, data)


async def setup_bot_commands(bot: Bot):
    await bot.set_my_commands(
        [
            BotCommand(command=command, description=description)
            for command, description in users_commands.items()
        ],
        scope=BotCommandScopeDefault(),
    )


@main_router.startup()
async def on_startup(bot: Bot):
    logger.info("Setup bot commands")
    await setup_bot_commands(bot)


@main_router.message(CommandStart())
async def start(message: Message, dialog_manager: DialogManager, password_manager: PasswordManager):
    await show_gui(dialog_manager, password_manager)


@main_router.message(Command(commands=["help"]))
async def start(message: Message, dialog_manager: DialogManager, password_manager: PasswordManager):
    await message.delete()
    await dialog_manager.start(HelpSG.MAIN_STATE, mode=StartMode.NEW_STACK)


@main_router.message(Command(commands=["menu"]))
async def start(message: Message, dialog_manager: DialogManager, password_manager: PasswordManager):
    await message.delete()
    await show_gui(dialog_manager, password_manager)


@main_router.message(Command(commands=["gen_password"]))
async def start(message: Message, dialog_manager: DialogManager, password_manager: PasswordManager):
    await message.delete()
    await dialog_manager.start(AccountSG.MAIN_STATE, data={"uid": await password_manager.create_account()})


@main_router.message(Command(commands=["delete_account"]))
async def start(message: Message, dialog_manager: DialogManager, password_manager: PasswordManager):
    if len(message.text.split()) == 2:
        master_password = message.text.split()[1]
        try:
            await password_manager.check_master_password(master_password)
            await password_manager.delete_app_account()
            logger.info(f"Deleted user tg_id={message.from_user.id}")
        except InvalidMasterPassword:
            pass


# подключение диалогов

main_router.include_router(main_dialog)
main_router.include_router(account_dialog)
main_router.include_router(group_dialog)
main_router.include_router(settings_dialog)
main_router.include_router(change_mp_dialog)
main_router.include_router(help_dialog)
main_router.include_router(account_share_dialog)
# main_router.include_router(mp_input_dialog) # it doesn't seem to be used
