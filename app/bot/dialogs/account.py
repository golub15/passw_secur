import re
from operator import itemgetter
from typing import Dict

from aiogram.types import CallbackQuery, Message
from aiogram_dialog import Dialog, DialogManager
from aiogram_dialog.widgets.common import Whenable
from aiogram_dialog.widgets.input import MessageInput
from aiogram_dialog.widgets.kbd import (
    Button,
    Group,
    ManagedRadioAdapter,
    Radio,
    ScrollingGroup,
    Select,
    Start,
    SwitchTo,
)
from aiogram_dialog.widgets.text import Const, Format

from app.bot.dialogs.common import on_dialog_start, show_msg
from app.bot.states import AccountSG, AccountShareSG
from app.bot.windows.input_forms import ConfirmForm, InputForm
from app.bot.windows.menu_point import CLOSE_DIALOG, MenuPoint
from app.sevices.exceptions import InvalidMasterPassword, MasterPasswordExpired
from app.sevices.manager import PasswordManager


async def data_getter(dialog_manager: DialogManager, **kwargs):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    account_info = await password_manager.get_account_info(dialog_manager.dialog_data["uid"])

    account_info["url_btn_text"] = "➕ Добавить ссылку" if account_info["url"] == "" else "✏🌎 Изменить ссылку"
    account_info["login_btn_text"] = "➕ Добавить логин" if account_info["login"] == "" else "✏ Изменить логин"

    dialog_manager.dialog_data.update(account_info)

    return account_info


async def group_edit_getter(dialog_manager: DialogManager, **kwargs):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    account_data = await password_manager.get_account_info(dialog_manager.dialog_data["uid"])
    if account_data["group_uid"] is not None:
        group_radio: ManagedRadioAdapter = dialog_manager.find("group_radio")
        if account_data["group_uid"] != group_radio.get_checked():
            group_radio.widget.set_widget_data(dialog_manager, account_data["group_uid"])

    return {"items": await password_manager.get_all_groups()}


async def edit_item_save(
    input_data: str,
    form_id,
    dialog_manager: DialogManager,
    password_manager: PasswordManager,
    **kwargs,
):
    uid = dialog_manager.dialog_data["uid"]
    if form_id == "login":
        assert input_data == "" or 0 < len(input_data) < 20, "Длина логина должна быть от 1 до 20 символов"
        await password_manager.update_account(uid, login=input_data)
    elif form_id == "description":
        assert 1 < len(input_data) < 20, "Длина имени должна быть от 1 до 20 символов"
        await password_manager.update_account(uid, description=input_data)
    elif form_id == "url":
        assert input_data == "" or 1 < len(input_data) < 100, "Длина ссылки должна быть от 1 до 100 символов"
        await password_manager.update_account(uid, url=input_data)
    elif form_id == "password":
        assert 1 < len(input_data) < 40, "Длина пароля должна быть от 1 до 20 символов"
        await password_manager.update_account(uid, password=input_data)


async def group_checked(
    callback: CallbackQuery,
    widget: ManagedRadioAdapter,
    dialog_manager: DialogManager,
    item_id: str,
):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    await password_manager.update_account(dialog_manager.dialog_data["uid"], group_id=item_id)


async def show_password(callback: CallbackQuery, button: Button, dialog_manager: DialogManager):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    try:
        password = await password_manager.get_account_password(dialog_manager.dialog_data["uid"])
        await show_msg(f"<code>{password}</code>", time_out=30)
    except MasterPasswordExpired:
        await callback.answer(
            "✨ Просто введите свой мастер пароль как сообщение и нажмите еще раз. Пароль будет запомнен на 7 минут!!",
            show_alert=True,
        )


def group_description_condition(data: Dict, widget: Whenable, manager: DialogManager):
    return data["group_description"] is not None


def login_condition(data: Dict, widget: Whenable, manager: DialogManager):
    return data["login"] != ""


def url_condition(data: Dict, widget: Whenable, manager: DialogManager):
    return data["url"] != ""


def is_shared(data: Dict, widget: Whenable, manager: DialogManager):
    return "is_shared" not in data


async def MP_input(event: Message, source: MessageInput, dialog_manager: DialogManager):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    # todo: add validation
    try:
        await password_manager.get_account_password(dialog_manager.dialog_data["uid"], event.text)
        await show_msg(f"✅ Пароль запомнен", time_out=3)
    except InvalidMasterPassword:
        await show_msg(f"❌ Неверный мастер пароль", time_out=3)


async def delete_account(
    callback: CallbackQuery,
    dialog_manager: DialogManager,
    password_manager: PasswordManager,
    **kwargs,
):
    await password_manager.delete_account(dialog_manager.dialog_data["uid"])
    await dialog_manager.done()


async def account_share(callback: CallbackQuery, widget, manager: DialogManager):
    await manager.start(AccountShareSG.SHARE_STATE, data={"uid": manager.dialog_data["uid"]})


account_dialog = Dialog(
    MenuPoint(
        Format("📗 {description}"),
        Format("📂 {group_description}", when=group_description_condition),
        Format("⏰ {modified_time_str}"),
        Format("🙎 От ID={from_user_id}", when="from_user_id"),
        Format("🌎 {url}", when=url_condition),
        Const(" "),
        Format("Логин: <code>{login}</code>", when=login_condition),
        Button(Const("🔑 Показать пароль"), id="show_password", on_click=show_password),
        Group(
            SwitchTo(
                Format("{login_btn_text}"),
                id="edit_login",
                state=AccountSG.EDIT_LOGIN_STATE,
            ),
            SwitchTo(Format("{url_btn_text}"), id="edit_url", state=AccountSG.EDIT_URL_STATE),
            SwitchTo(
                Const("✏ Переименовать"),
                id="edit_description",
                state=AccountSG.EDIT_DESCRIPTION_STATE,
            ),
            SwitchTo(
                Const("↘📁 Переместить"),
                id="edit_group",
                state=AccountSG.EDIT_GROUP_STATE,
            ),
            Button(Const("🙍 ‍Поделиться"), id="share", on_click=account_share),
            SwitchTo(
                Const("✏🔑Изменить пароль"),
                id="edit_password",
                state=AccountSG.EDIT_PASSWORD_STATE,
            ),
            width=2,
            when=is_shared,
        ),
        SwitchTo(
            Const("🚫 Удалить запись"),
            id="delete",
            state=AccountSG.DELETE_CONFIRM_STATE,
            when=is_shared,
        ),
        is_input=True,
        input_handler=MP_input,
        back_state=CLOSE_DIALOG,
        state=AccountSG.MAIN_STATE,
        getter=data_getter,
    ),
    InputForm(
        Const("Введите новый логин"),
        Const("⚠ Только латиница и цифры"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_LOGIN_STATE,
        input_done=edit_item_save,
        form_id="login",
        confirm_btn=False,
        use_fid=True,
        do_empty=True,
    ),
    InputForm(
        Const("Введите новый пароль"),
        Const(" "),
        Const("⚠ Всегда старайтесь делать надежный пароль, содержащий не менее 8 символов"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_PASSWORD_STATE,
        input_done=edit_item_save,
        form_id="password",
    ),
    InputForm(
        Const("Введите новое имя"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_DESCRIPTION_STATE,
        input_done=edit_item_save,
        form_id="description",
        use_fid=True,
        confirm_btn=False,
    ),
    InputForm(
        Const("Введите новую ссылку"),
        back_state=AccountSG.MAIN_STATE,
        state=AccountSG.EDIT_URL_STATE,
        input_done=edit_item_save,
        form_id="url",
        confirm_btn=False,
        use_fid=True,
        do_empty=True,
    ),
    ConfirmForm(
        Const("⚠ Запись будет безвозвратно потеряна"),
        state=AccountSG.DELETE_CONFIRM_STATE,
        back_state=AccountSG.MAIN_STATE,
        input_done=delete_account,
    ),
    MenuPoint(
        Const("Выберите папку"),
        ScrollingGroup(
            Radio(
                checked_text=Format("✅ 📂 {item[0]}"),
                unchecked_text=Format("📂 {item[0]}"),
                id="group_radio",
                items="items",
                item_id_getter=lambda x: x[1],
                on_state_changed=group_checked,
            ),
            width=1,
            height=5,
            id="scroll_group_radio",
            hide_on_single_page=True,
        ),
        state=AccountSG.EDIT_GROUP_STATE,
        back_state=AccountSG.MAIN_STATE,
        getter=group_edit_getter,
    ),
    on_start=on_dialog_start,
)
