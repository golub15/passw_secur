import asyncio
import datetime
import logging

from aiogram.types import CallbackQuery, Message, ErrorEvent, Update
from aiogram_dialog import (
    Dialog, Window, LaunchMode, DialogManager, DialogRegistry, StartMode, ChatEvent, ShowMode,
)
from aiogram_dialog.widgets.common import Whenable
from aiogram_dialog.widgets.kbd import (
    Start, Select, Row, Column, Back, Button, SwitchTo, Group, Radio, ScrollingGroup,
)
from typing import *
from aiogram_dialog.widgets.text import Const, Format
from aiogram_dialog.widgets.utils import WidgetSrc, GetterVariant, ensure_data_getter

from app.bot.common import MenuPoint, InputForm, CLOSE_DIALOG
from app.bot.states import MainSG, AccountSG

from app.sevices.manager import PasswordManager
from app.db.models import *


async def data_getter(dialog_manager: DialogManager, **kwargs):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    account_info = await password_manager.get_account_info(dialog_manager.dialog_data["uid"])

    return account_info


from aiogram_dialog.widgets.kbd import ManagedRadioAdapter


async def group_edit_getter(dialog_manager: DialogManager, **kwargs):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    account_data = await password_manager.get_account_info(dialog_manager.dialog_data["uid"])
    if account_data["group_uid"] is not None:
        group_radio: ManagedRadioAdapter = dialog_manager.find("group_radio")
        if account_data["group_uid"] != group_radio.get_checked():
            group_radio.widget.set_widget_data(dialog_manager, account_data["group_uid"])

    return {"items": await password_manager.get_all_groups()}


async def edit_item_save(input_data: str, form_id, dialog_manager: DialogManager, password_manager: PasswordManager,
                         **kwargs):
    uid = dialog_manager.dialog_data["uid"]
    if form_id == "edit_login":
        assert 1 < len(input_data) < 20, "Логин слишком большой или мал"
        assert input_data.isascii(), "Только латинские буквы"
        await password_manager.update_account(uid, login=input_data)
    elif form_id == "edit_description":
        assert 1 < len(input_data) < 20, "Описание слишком большое или мало"
        await password_manager.update_account(uid, description=input_data)
    elif form_id == "edit_url":
        assert 1 < len(input_data) < 40, "Ссылка слишком велика или мала"
        await password_manager.update_account(uid, url=input_data)
    elif form_id == "edit_password":
        pass
        # assert 1 < len(input_data) < 40, "Ссылка слишком велика или мала"
        # await password_manager.update_account(uid=uid, url=input_data)


async def group_checked(callback: CallbackQuery, widget: ManagedRadioAdapter, dialog_manager: DialogManager,
                        item_id: str):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    await password_manager.update_account(dialog_manager.dialog_data["uid"], group_id=item_id)


async def show_password(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    password = await password_manager.get_account_password(dialog_manager.dialog_data["uid"])
    msg = await callback.message.answer(f"<code>{password}</code>", protect_content=False)
    await asyncio.sleep(4)
    await msg.delete()


async def on_dialog_start(start_data: Dict, manager: DialogManager):
    manager.dialog_data.update(start_data)


def group_description_condition(data: Dict, widget: Whenable, manager: DialogManager):
    return data["group_description"] is not None


def url_condition(data: Dict, widget: Whenable, manager: DialogManager):
    return data["url"] is not None


account_dialog = Dialog(
    MenuPoint(
        Format("📗 {description}"),
        Format("📂 {group_description}", when=group_description_condition),
        Format("⏲ {modified_time_str}"),
        Const(""),
        Format("Логин: {login}"),
        Format("Пароль: *****"),
        Format("{url}", when=url_condition),

        Button(Const("🔑 Показать пароль"), id="show_password", on_click=show_password),
        Group(
            SwitchTo(Const("⚙ Изменить логин"), id="edit_login", state=AccountSG.EDIT_LOGIN_STATE),
            SwitchTo(Const("⚙ Изменить пароль"), id="edit_password", state=AccountSG.EDIT_PASSWORD_STATE),
            SwitchTo(Const("⚙ Изменить описание"), id="edit_title", state=AccountSG.EDIT_DESCRIPTION_STATE),
            SwitchTo(Const("⚙ Изменить ссылку"), id="edit_url", state=AccountSG.EDIT_URL_STATE),
            SwitchTo(Const("⚙ Изменить группу"), id="edit_group", state=AccountSG.EDIT_GROUP_STATE),
            width=2
        ),
        back_state=CLOSE_DIALOG,
        state=AccountSG.MAIN_STATE,
        getter=data_getter
    ),
    InputForm(
        Const("Введите новый логин"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_LOGIN_STATE,
        input_done=edit_item_save,
        form_id="edit_login"
    ),
    InputForm(
        Const("Введите новый пароль"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_PASSWORD_STATE,
        input_done=edit_item_save,
        form_id="edit_passw"
    ),
    InputForm(
        Const("Введите новое описание"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_DESCRIPTION_STATE,
        input_done=edit_item_save,
        form_id="edit_description"
    ),
    InputForm(
        Const("Введите новую ссылку"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_URL_STATE,
        input_done=edit_item_save,
        form_id="edit_url"
    ),
    MenuPoint(
        Const("Выберите папку"),
        ScrollingGroup(
            Radio(
                checked_text=Format("✅ {item[0]}"),
                unchecked_text=Format("{item[0]}"),
                id="group_radio",
                items="items",
                item_id_getter=lambda x: x[1],
                on_state_changed=group_checked
            ),
            width=1,
            height=5,
            id="scroll_group_radio",
        ),
        state=AccountSG.EDIT_GROUP_STATE,
        back_state=AccountSG.MAIN_STATE,
        getter=group_edit_getter
    ),
    on_start=on_dialog_start
)
