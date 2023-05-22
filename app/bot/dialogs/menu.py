from operator import itemgetter
from typing import Any, Dict

from aiogram import Bot
from aiogram.types import CallbackQuery, Message, User
from aiogram_dialog import Dialog, DialogManager, LaunchMode, StartMode
from aiogram_dialog.widgets.common import Whenable
from aiogram_dialog.widgets.kbd import (
    Button,
    Group,
    NumberedPager,
    ScrollingGroup,
    Select,
    Start,
    SwitchTo,
    Url,
)
from aiogram_dialog.widgets.text import Const, Format, ScrollingText

from app.bot.dialogs.common import account_checked, create_account
from app.bot.states import *
from app.bot.windows.input_forms import InputForm
from app.bot.windows.menu_point import CLOSE_DIALOG, MenuPoint
from app.sevices.manager import PasswordManager


async def getter(password_manager: PasswordManager, **kwargs):
    data = {
        "items": await password_manager.get_all_groups(),
        "new_accounts_count": await password_manager.count_new_accounts(),
    }
    data.update(await password_manager.get_user_info())

    return data


async def group_checked(callback: CallbackQuery, widget: Any, manager: DialogManager, item: str):
    await manager.start(GroupSG.MAIN_STATE, data={"uid": item})


async def create_group(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager = manager.middleware_data["password_manager"]
    group_uid = await password_manager.create_group()
    # await manager.start(state=GroupSG.MAIN_STATE, data={"uid": group_uid})


async def default_group_getter(password_manager: PasswordManager, **kwargs):
    return {
        "items": await password_manager.get_accounts_in_group(group_uid=None),
    }


async def shared_accounts_getter(password_manager: PasswordManager, **kwargs):
    return {
        "items": await password_manager.get_shared_accounts(),
    }


async def set_master_save(
    input_data: str, dialog_manager: DialogManager, password_manager: PasswordManager, bot: Bot, **kwargs
):
    assert 8 <= len(input_data) < 40, "Длина мастер пароля должна быть не менее 8 символов"

    await bot.send_message(
        password_manager.user.telegram_id,
        f"Ваш мастер пароль: <code>{input_data}</code>" f"\n\n<b>Это сообщение напоминание, удалите его</b>",
    )

    await password_manager.create_or_update_MP(input_data)
    await password_manager.welcome(flag=True)
    await dialog_manager.switch_to(MainSG.MAIN_STATE)


async def master(input_data: str, dialog_manager: DialogManager, password_manager: PasswordManager, **kwargs):
    assert 1 < len(input_data) < 20, "Мастер пароль слишком мал"

    await password_manager.create_or_update_MP(input_data)
    await password_manager.welcome(flag=True)
    await dialog_manager.switch_to(MainSG.MAIN_STATE)


def have_shared(data: Dict, widget: Whenable, manager: DialogManager):
    return data["users_shared_accounts_count"] > 0


main_dialog = Dialog(
    MenuPoint(
        Const(
            "✨ Привет, это менеджер паролей, он позволяет вам хранить все ваши аккаунты и пароли в одном месте."
        ),
        Const(" "),
        Const(
            "✨ Вам нужно будет помнить только <b>один пароль - мастер пароль</b>, чтобы получить доступ ко всем."
        ),
        Const(" "),
        Const(
            "⚠ <b>Мастер пароль</b> обеспечивает первоклассную защиту записей с помощью <b>шифрования по стандартам AES и RSA</b>."
            " Подробнее о защите данных вы можете ознакомиться в разделе помощь."
        ),
        Const(" "),
        Const("✅ <b>Задайте мастер пароль далее сейчас.</b>"),
        SwitchTo(Const("Далее ➡ "), id="set_master", state=MainSG.MASTER_PASSWORD_STATE),
        state=MainSG.HELLO_STATE,
        getter=getter,
    ),
    InputForm(
        Const(
            "⚠ <b>Мастер пароль</b> призван обеспечивать защиту записей от несанкционированного "
            "доступа и хакерских атак, поэтому относитесь к нему максимально серьёзно."
        ),
        Const(" "),
        Const(
            "‼ <b>Мастер пароль должен состоять не менее из 8 символов, содержать цифры и буквы и по возможности спецсимволы</b>."
        ),
        Const(" "),
        Const(
            "‼ <b>Обязательно продублируйте мастер пароль на носители информации, т.к в случае утери вы потеряете доступ к записям</b>."
        ),
        Const(" "),
        Const("✏ Введите мастер пароль."),
        back_state=MainSG.HELLO_STATE,
        state=MainSG.MASTER_PASSWORD_STATE,
        next_state=MainSG.MAIN_STATE,
        input_done=set_master_save,
        form_id="set_master",
    ),
    MenuPoint(
        Const("📌 Главное меню"),
        Format("Ваш ID: <code>{user_id}</code>"),
        Const(" "),
        Format("<b>🔑 Всего записей: {accounts_count}</b>"),
        Format("<b>📂 Всего папок: {groups_count}</b>"),
        Format("<b>🤝 Поделённых записей: {my_shared_accounts_count}</b>"),
        ScrollingGroup(
            Select(
                Format("📂 {item[0]} ({item[2]})"),
                id="item_selector",
                items="items",
                item_id_getter=itemgetter(1),
                on_click=group_checked,
            ),
            width=1,
            height=5,
            id="scroll_passwords",
            hide_on_single_page=True,
        ),
        SwitchTo(
            Format("✨ Записи без папки ({new_accounts_count}) ✨"),
            id="default_group",
            state=MainSG.DEFAULT_GROUP_STATE,
            when="new_accounts_count",
        ),
        SwitchTo(
            Format("🤝🔑 Записи от пользователей ({users_shared_accounts_count})"),
            id="shared_from",
            state=MainSG.SHARED_FROM_USERS_STATE,
            when=have_shared,
        ),
        Group(
            Button(Const("📗 Создать папку"), id="create_record", on_click=create_group),
            Button(Const("🔑 Создать запись"), id="add", on_click=create_account),
            Start(Const("⚙ Настройки"), id="settings", state=SettingsSG.MAIN_STATE),
            Start(
                Const("🆘 Помощь"),
                id="help",
                state=HelpSG.MAIN_STATE,
                mode=StartMode.NEW_STACK,
            ),
            width=2,
        ),
        Url(
            Const("🔓 Проверить пароли на утечку"),
            Const("https://haveibeenpwned.com/Passwords"),
        ),
        state=MainSG.MAIN_STATE,
        getter=getter,
    ),
    MenuPoint(
        Const("✨ Аккаунты без папки"),
        ScrollingGroup(
            Select(
                Format("🔑 {item[0]}"),
                id="item_selector",
                items="items",
                item_id_getter=itemgetter(1),
                on_click=account_checked,
            ),
            width=1,
            height=4,
            id="scroll_passwords",
            hide_on_single_page=True,
        ),
        back_state=MainSG.MAIN_STATE,
        state=MainSG.DEFAULT_GROUP_STATE,
        getter=default_group_getter,
    ),
    MenuPoint(
        Const("✨ Записи от   пользователей"),
        ScrollingGroup(
            Select(
                Format("🔑 {item[0]}"),
                id="item_selector",
                items="items",
                item_id_getter=itemgetter(1),
                on_click=account_checked,
            ),
            width=1,
            height=4,
            id="scroll_passwords",
            hide_on_single_page=True,
        ),
        back_state=MainSG.MAIN_STATE,
        state=MainSG.SHARED_FROM_USERS_STATE,
        getter=shared_accounts_getter,
    ),
    launch_mode=LaunchMode.ROOT,  #
)
