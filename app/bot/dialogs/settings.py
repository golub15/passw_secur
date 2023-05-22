from datetime import datetime

from aiogram.types import CallbackQuery
from aiogram_dialog import Dialog, DialogManager
from aiogram_dialog.widgets.kbd import Start, SwitchTo
from aiogram_dialog.widgets.text import Const, Format

from app.bot.states import ChangeMPSG, SettingsSG
from app.bot.windows.input_forms import ConfirmForm, InputForm
from app.bot.windows.menu_point import CLOSE_DIALOG, MenuPoint
from app.sevices.exceptions import *
from app.sevices.manager import PasswordManager


async def getter(password_manager: PasswordManager, dialog_manager: DialogManager, **kwargs):
    delta_hour = password_manager.settings.tz
    dialog_manager.dialog_data["tz"] = f'{"+" if delta_hour >= 0 else "-"}{abs(delta_hour)}'
    return {}


async def mp_stage(
    input_data: str,
    form_id,
    dialog_manager: DialogManager,
    password_manager: PasswordManager,
    **kwargs,
):
    if form_id == "old_mp":
        pass
    elif form_id == "new_mp":
        # todo: validation
        pass
    return ""


async def change_mp(
    callback: CallbackQuery,
    dialog_manager: DialogManager,
    password_manager: PasswordManager,
    **kwargs,
):
    try:
        await password_manager.create_or_update_MP(
            dialog_manager.dialog_data["new_mp"],
            old_master_password=dialog_manager.dialog_data["old_mp"],
        )
        await dialog_manager.done()
    except InvalidMasterPassword:
        await callback.answer("❌ Текущий мастер пароль неверный", show_alert=True)


async def change_tz(
    input_data: str,
    dialog_manager: DialogManager,
    password_manager: PasswordManager,
    **kwargs,
):
    try:
        user_time_hour = datetime.strptime(input_data, "%H:%M").hour
        delta_hour = user_time_hour - datetime.utcnow().hour
        if abs(delta_hour) > 12:
            delta_hour = 24 + delta_hour

        password_manager.settings.tz = delta_hour
        await password_manager.settings.save()
        return f'✅ Ваш часовой пояс UTC{"+" if delta_hour >= 0 else "-"}{abs(delta_hour)}'
    except ValueError:
        raise ValueError("Неверный формат времени")


settings_dialog = Dialog(
    MenuPoint(
        Const("🔧 Настройки"),
        Start(
            Const("🔐 Смена мастер пароля"),
            id="set_master",
            state=ChangeMPSG.OLD_MP_STATE,
        ),
        SwitchTo(Const("⏳ Смена час. пояса"), id="set_time_zone", state=SettingsSG.TZ_STATE),
        state=SettingsSG.MAIN_STATE,
        back_state=CLOSE_DIALOG,
        getter=getter,
    ),
    InputForm(
        Const("Ввведите своё время"),
        Const("<b>Например 20:55</b>"),
        Const(" "),
        Format("Текущая зона UTC {dialog_data[tz]}"),
        back_state=SettingsSG.MAIN_STATE,
        state=SettingsSG.TZ_STATE,
        input_done=change_tz,
        form_id="TZ",
    ),
)

change_mp_dialog = Dialog(
    InputForm(
        Const("Шаг 1️⃣"),
        Const("Введите текущий мастер пароль"),
        back_state=CLOSE_DIALOG,
        state=ChangeMPSG.OLD_MP_STATE,
        next_state=ChangeMPSG.NEW_MP_STATE,
        input_done=mp_stage,
        form_id="old_mp",
        use_fid=True,
    ),
    InputForm(
        Const("Шаг 2️⃣"),
        Const("Введите новый мастер пароль"),
        back_state=ChangeMPSG.OLD_MP_STATE,
        state=ChangeMPSG.NEW_MP_STATE,
        next_state=ChangeMPSG.CONFIRM_MP_STATE,
        input_done=mp_stage,
        form_id="new_mp",
        use_fid=True,
    ),
    ConfirmForm(
        Const("⚠ Я понимаю, что в случае потери мастер пароля, я потеряю доступ к записям"),
        state=ChangeMPSG.CONFIRM_MP_STATE,
        back_state=CLOSE_DIALOG,
        input_done=change_mp,
    ),
)
