from operator import itemgetter
from typing import Any

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram_dialog import (
    Dialog, LaunchMode, DialogManager, StartMode, DialogRegistry, )
from aiogram_dialog.widgets.kbd import SwitchTo, Start, Button, ScrollingGroup, Multiselect, Select, Group
from aiogram_dialog.widgets.text import Const, Format

from app.bot.common import MenuPoint, InputForm, create_account, account_checked
from app.bot.account_windows import account_dialog
from app.bot.group_window import group_dialog
from app.bot.states import MainSG, AccountSG, GroupSG
from app.sevices.manager import PasswordManager

main_router = Router()


async def getter(password_manager: PasswordManager, **kwargs):
    new_accounts_count = await password_manager.count_new_accounts()
    return {
        "items": await password_manager.get_all_groups(),
        "new_accounts_count": new_accounts_count
    }


async def group_checked(callback: CallbackQuery, widget: Any,
                        manager: DialogManager, item: str):
    await manager.start(GroupSG.MAIN_STATE, data={"uid": item})


async def set_welcome(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager = manager.middleware_data["password_manager"]
    await password_manager.welcome(flag=True)
    await manager.switch_to(MainSG.MAIN_STATE)


async def create_group(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager = manager.middleware_data["password_manager"]
    group_uid = await password_manager.create_group()
    # await manager.start(state=GroupSG.MAIN_STATE, data={"uid": group_uid})


async def default_group_getter(password_manager: PasswordManager, **kwargs):
    return {
        "items": await password_manager.get_accounts_in_group(group_uid=None),
    }


main_dialog = Dialog(
    MenuPoint(
        Const("Привет, рады тебя видеть"),
        Button(Const("Начать"), id="next", on_click=set_welcome),
        state=MainSG.HELLO_STATE,
        getter=getter
    ),
    MenuPoint(
        Const("Главное меню"),
        ScrollingGroup(
            Select(
                Format("📂 {item[0]} ({item[2]})"),
                id="item_selector",
                items="items",
                item_id_getter=itemgetter(1),
                on_click=group_checked
            ),
            width=1,
            height=5,
            id="scroll_passwords",
            hide_on_single_page=True
        ),
        SwitchTo(Format("✨ Аккаунты без папки ({new_accounts_count}) ✨"), id="default_group",
                 state=MainSG.DEFAULT_GROUP_STATE,
                 when="new_accounts_count"),
        Group(
            Button(Const("📗 Создать папку"), id="create_record", on_click=create_group),
            Button(Const("🔑 Создать аккаунт"), id="add", on_click=create_account),
            SwitchTo(Const("⚙ Настройки"), id="settings", state=MainSG.SETTINGS_STATE),
            SwitchTo(Const("🆘 Помощь"), id="help", state=MainSG.HELP_STATE),
            width=2
        ),
        state=MainSG.MAIN_STATE,
        getter=getter
    ),
    MenuPoint(
        Const("🆘 Помощь"),
        back_state=MainSG.MAIN_STATE,
        state=MainSG.HELP_STATE,
    ),
    MenuPoint(
        Const("⚙ Настройки"),
        back_state=MainSG.MAIN_STATE,
        state=MainSG.SETTINGS_STATE,
    ),
    MenuPoint(
        Const("✨ Аккаунты без папки"),
        ScrollingGroup(
            Select(
                Format("🔑 {item[0]}"),
                id="item_selector",
                items="items",
                item_id_getter=itemgetter(1),
                on_click=account_checked
            ),
            width=1,
            height=4,
            id="scroll_passwords",
            hide_on_single_page=True
        ),
        back_state=MainSG.MAIN_STATE,
        state=MainSG.DEFAULT_GROUP_STATE,
        getter=default_group_getter
    ),
    launch_mode=LaunchMode.ROOT  #
)


def register_dialogs(registry: DialogRegistry):
    registry.register(main_dialog)
    registry.register(account_dialog)
    registry.register(group_dialog)


@main_router.message(CommandStart())
async def start(message: Message, dialog_manager: DialogManager, password_manager: PasswordManager):
    if await password_manager.welcome():
        await dialog_manager.start(MainSG.MAIN_STATE, mode=StartMode.RESET_STACK)
    else:
        await dialog_manager.start(MainSG.HELLO_STATE, mode=StartMode.RESET_STACK)
