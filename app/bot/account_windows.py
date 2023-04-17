import asyncio
import logging
import operator

from aiogram import Bot, Dispatcher, F, Router
from aiogram.dispatcher.event.bases import UNHANDLED
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, Message, ErrorEvent, Update
from aiogram_dialog import (
    Dialog, Window, LaunchMode, DialogManager, DialogRegistry, StartMode, ChatEvent,
)
from aiogram_dialog.api.exceptions import UnknownIntent
from aiogram_dialog.widgets.common import Whenable
from aiogram_dialog.widgets.data import PreviewAwareGetter
from aiogram_dialog.widgets.input import MessageInput
from aiogram_dialog.widgets.kbd import (
    Start, Select, Row, Column, Back, Button, SwitchTo, Group,
)
from typing import *
from aiogram_dialog.widgets.text import Const, Format
from aiogram_dialog.widgets.utils import WidgetSrc, GetterVariant, ensure_data_getter

from app.bot.common import MenuPoint, CLOSE_DIALOG
from app.bot.helper import CustomMM
from app.bot.states import MainSG, AccountSG

from app.sevices.manager import PasswordManager
from app.db.models import *


async def data_getter(dialog_manager: DialogManager, **kwargs):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    dialog_manager.dialog_data["account_uid"] = "693fb6c5-15d3-4f1a-88b0-99d85de30f04"
    account = await password_manager.get_account(dialog_manager.dialog_data["account_uid"])

    return {"login": account.login,
            "password": "*****"}


async def edit_item_save(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    password_manager = dialog_manager.middleware_data["password_manager"]
    await callback.answer(dialog_manager.dialog_data.__str__())
    await dialog_manager.show()


async def show_password(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    passw_msg = await callback.message.answer("ВАШ пароль")
    await asyncio.sleep(5)
    await passw_msg.delete()


def edit_data_condition(data: Dict, widget: Whenable, manager: DialogManager):
    return "input_data" in manager.dialog_data


account_dialog = Dialog(
    MenuPoint(
        Const("Аккаунт:"),
        Format("Логин: {login}"),
        Format("Пароль: {password}"),
        Button(Const("Показать пароль"), id="show_password", on_click=show_password),
        Group(
            SwitchTo(Const("Изменить логин"), id="edit_login", state=AccountSG.EDIT_LOGIN_STATE),
            SwitchTo(Const("Изменить пароль"), id="edit_password", state=AccountSG.EDIT_LOGIN_STATE),
            SwitchTo(Const("Изменить описание"), id="edit_title", state=AccountSG.EDIT_LOGIN_STATE),
            SwitchTo(Const("Изменить группу"), id="edit_group", state=AccountSG.EDIT_LOGIN_STATE),
            width=2
        ),
        back_state=CLOSE_DIALOG,
        state=AccountSG.MAIN_STATE,
        getter=data_getter
    ),
    MenuPoint(
        Const("Введите новый логин"),
        Format("Измененный логин: {dialog_data[input_data]}", when=edit_data_condition),
        Button(Const("Сохранить"), id="edit_save", on_click=edit_item_save),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_LOGIN_STATE,
        width=2,
        is_input=True
    )
)
