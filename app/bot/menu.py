from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram_dialog import (
    Dialog, LaunchMode, DialogManager, StartMode, DialogRegistry, )
from aiogram_dialog.widgets.kbd import SwitchTo, Start, Button
from aiogram_dialog.widgets.text import Const

from app.bot.common import MenuPoint
from app.bot.account_windows import account_dialog
from app.bot.states import MainSG, AccountSG
from app.sevices.manager import PasswordManager

main_router = Router()


async def getter(**kwargs):
    return {}
    # print(kwargs['q'])


from app.db.models import User


async def create_account(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager = manager.middleware_data["password_manager"]
    await password_manager.create_account()


async def set_welcome(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager = manager.middleware_data["password_manager"]
    await password_manager.welcome(flag=True)
    await manager.switch_to(MainSG.MAIN_STATE)


main_dialog = Dialog(
    MenuPoint(
        Const("Привет, рады тебя привет..."),
        Button(Const("Начать"), id="next", on_click=set_welcome),
        state=MainSG.HELLO_STATE,
        getter=getter
    ),
    MenuPoint(
        Const("Главное меню"),
        Start(Const("Создать запись"), id="add", on_click=create_account, state=AccountSG.MAIN_STATE),
        Button(Const("Настройки"), id="settings", on_click=create_account),
        Button(Const("Записи"), id="records", on_click=create_account),
        state=MainSG.MAIN_STATE,
        getter=getter
    ),
    launch_mode=LaunchMode.ROOT #
)


def register_dialogs(registry: DialogRegistry):
    registry.register(main_dialog)
    registry.register(account_dialog)


@main_router.message(CommandStart())
async def start(message: Message, dialog_manager: DialogManager, password_manager: PasswordManager):
    if await password_manager.welcome():
        await dialog_manager.start(MainSG.MAIN_STATE, mode=StartMode.RESET_STACK)
    else:
        await dialog_manager.start(MainSG.HELLO_STATE, mode=StartMode.RESET_STACK)
