from operator import itemgetter

from aiogram.types import CallbackQuery, Message
from aiogram_dialog import Data, Dialog, DialogManager
from aiogram_dialog.widgets.kbd import (
    Button,
    Group,
    ManagedRadioAdapter,
    Radio,
    ScrollingGroup,
    Select,
    SwitchTo,
)
from aiogram_dialog.widgets.text import Const, Format

from app.bot.dialogs.common import on_dialog_start, show_msg
from app.bot.states import AccountSG, AccountShareSG, MasterSG
from app.bot.windows.input_forms import ConfirmForm, InputForm
from app.bot.windows.menu_point import CLOSE_DIALOG, MenuPoint
from app.sevices.exceptions import InvalidMasterPassword, UserNotFound
from app.sevices.manager import PasswordManager


async def share_getter(dialog_manager: DialogManager, **kwargs):
    password_manager: PasswordManager = dialog_manager.middleware_data["password_manager"]
    return {"items": await password_manager.get_shared_users(dialog_manager.dialog_data["uid"])}


async def share_user_click(callback: CallbackQuery, widget, manager: DialogManager, item: str):
    manager.dialog_data["share_user_id"] = item
    await manager.switch_to(state=AccountShareSG.SHARE_USER_INFO_STATE)


async def share_add_user(
    input_data: str, form_id, dialog_manager: DialogManager, password_manager: PasswordManager, **kwargs
):
    if form_id == "share_user_id":
        assert input_data.isdigit(), "ID состоит только из цифр"
    else:
        try:
            await password_manager.add_shared_user(
                dialog_manager.dialog_data["uid"],
                dialog_manager.dialog_data["share_user_id"],
                dialog_manager.dialog_data["mp"],
            )
        except UserNotFound:
            raise ValueError("Нет пользователя")
        except InvalidMasterPassword:
            raise ValueError("Неверный мастер пароль")


async def delete_shared_user(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager: PasswordManager = manager.middleware_data["password_manager"]
    await password_manager.delete_shared_user(
        manager.dialog_data["uid"], manager.dialog_data["share_user_id"]
    )


async def process_result(start_data: Data, result: dict, manager: DialogManager):
    manager.dialog_data.update(result)


account_share_dialog = Dialog(
    MenuPoint(
        Const("✨ Доступные пользователи"),
        SwitchTo(
            Const("➕🙎 Добавить пользователя"),
            id="add_share_user",
            state=AccountShareSG.SHARE_USER_ADD_STATE,
        ),
        ScrollingGroup(
            Select(
                Format("🙎 ID={item[0]}"),
                id="item_selector",
                items="items",
                item_id_getter=itemgetter(0),
                on_click=share_user_click,
            ),
            width=1,
            height=4,
            id="scroll_share_users",
            hide_on_single_page=True,
        ),
        back_state=CLOSE_DIALOG,
        state=AccountShareSG.SHARE_STATE,
        getter=share_getter,
    ),
    MenuPoint(
        Format("🙎‍ ID=<code>{dialog_data[share_user_id]}</code>"),
        SwitchTo(
            Const("❌ Удалить"),
            id="delete_share_user",
            state=AccountShareSG.SHARE_STATE,
            on_click=delete_shared_user,
        ),
        back_state=AccountShareSG.SHARE_STATE,
        state=AccountShareSG.SHARE_USER_INFO_STATE,
    ),
    InputForm(
        Const("🙎 ‍Введите ID пользователя"),
        back_state=AccountShareSG.SHARE_STATE,
        state=AccountShareSG.SHARE_USER_ADD_STATE,
        next_state=AccountShareSG.MP_INPUT_STATE,
        input_done=share_add_user,
        form_id="share_user_id",
        use_fid=True,
        confirm_btn=False,
    ),
    InputForm(
        Const("Введите мастер пароль"),
        back_state=AccountShareSG.SHARE_USER_ADD_STATE,
        done_state=AccountShareSG.SHARE_STATE,
        state=AccountShareSG.MP_INPUT_STATE,
        form_id="mp",
        input_done=share_add_user,
        use_fid=True,
        confirm_btn=False,
        secret_field=True,
    ),
    on_start=on_dialog_start,
    on_process_result=process_result,
)
