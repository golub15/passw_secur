import asyncio
import datetime
import logging
from operator import itemgetter

from aiogram.types import CallbackQuery, Message, ErrorEvent, Update
from aiogram_dialog import (
    Dialog, Window, LaunchMode, DialogManager, DialogRegistry, StartMode, ChatEvent, ShowMode,
)
from aiogram_dialog.widgets.common import Whenable
from aiogram_dialog.widgets.kbd import (
    Start, Select, Row, Column, Back, Button, SwitchTo, Group, ScrollingGroup, Checkbox, ManagedCheckboxAdapter,
)
from typing import *
from aiogram_dialog.widgets.text import Const, Format
from aiogram_dialog.widgets.utils import WidgetSrc, GetterVariant, ensure_data_getter

from app.bot.common import MenuPoint, InputForm, CLOSE_DIALOG, create_account, account_checked, ConfirmForm
from app.bot.states import MainSG, AccountSG, GroupSG

from app.sevices.manager import PasswordManager
from app.db.models import *


async def edit_group(input_data: str, dialog_manager: DialogManager, password_manager: PasswordManager,
                     **kwargs):
    assert 1 < len(input_data) < 20, "Навание слишком коротко или велико"
    await password_manager.update_group(uid=dialog_manager.dialog_data["uid"],
                                        description=input_data)


async def data_getter(dialog_manager: DialogManager, **kwargs):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    group_info = await password_manager.get_group_info(dialog_manager.dialog_data["uid"])

    checkbox: ManagedCheckboxAdapter = dialog_manager.find("pin_checkbox")
    checkbox.widget.default = group_info["is_pin"]
    return group_info


async def on_dialog_start(start_data: Dict, manager: DialogManager):
    manager.dialog_data.update(start_data)


async def pin_changed(callback: CallbackQuery, checkbox: ManagedCheckboxAdapter, dialog_manager: DialogManager):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    await password_manager.update_group(dialog_manager.dialog_data["uid"], is_pin=checkbox.is_checked())


async def delete_group(callback: CallbackQuery, dialog_manager: DialogManager, password_manager: PasswordManager,
                       **kwargs):
    await password_manager.delete_group(dialog_manager.dialog_data["uid"])
    await dialog_manager.done()


group_dialog = Dialog(
    MenuPoint(
        Format("📗 {description}\n"),
        Const("Папка - это группа паролей"),
        Group(
            Button(Const("➕ Создать запись"), id="add", on_click=create_account),
            SwitchTo(Const("📗 Изменить имя"), id="create_record", state=GroupSG.EDIT_DESCRIPTION_STATE),
            Checkbox(
                Const("❌ Открепить"),
                Const("📌 Закрепить"),
                id="pin_checkbox",
                on_state_changed=pin_changed,
            ),
            SwitchTo(Const("🚫 Удалить папку"), id="delete", state=GroupSG.DELETE_CONFIRM_STATE),
            width=2
        ),
        ScrollingGroup(
            Select(
                Format("{item[0]}"),
                id="item_selector",
                items="items",
                item_id_getter=itemgetter(1),
                on_click=account_checked
            ),
            width=1,
            height=5,
            id="scroll_passwords",
        ),
        back_state=CLOSE_DIALOG,
        state=GroupSG.MAIN_STATE,
        getter=data_getter
    ),
    InputForm(
        Const("Введите название папки"),
        back_state=GroupSG.MAIN_STATE,
        state=GroupSG.EDIT_DESCRIPTION_STATE,
        input_done=edit_group,
        form_id="group_add"
    ),
    ConfirmForm(
        Const("⚠ Папка и аккаунты внутри будут потеряны"),
        state=GroupSG.DELETE_CONFIRM_STATE,
        back_state=GroupSG.MAIN_STATE,
        input_done=delete_group

    ),
    on_start=on_dialog_start
)
