import asyncio
from aiogram.types import CallbackQuery, Message
from aiogram_dialog import DialogManager, Dialog
from aiogram_dialog.widgets.kbd import *
from typing import *

from aiogram_dialog.widgets.text import Const

from app.bot.states import AccountSG, MasterSG
from app.bot.states import GroupSG
from app.bot.windows.menu_point import CLOSE_DIALOG

# mp_input_dialog = Dialog(
#     InputForm(
#         Const("Введите текущий мастер пароль"),
#         back_state=CLOSE_DIALOG,
#         state=MasterSG.INPUT_STATE,
#         form_id="mp",
#         use_fid=True
#     )
# )


async def on_dialog_start(start_data: Dict, manager: DialogManager):
    manager.dialog_data.update(start_data)


async def show_msg(text: str, msg: Message, time_out=3):
    async def as_task():
        new_msg = await msg.answer(text)
        await asyncio.sleep(time_out)
        await new_msg.delete()

    asyncio.create_task(as_task())


async def account_checked(callback: CallbackQuery, widget: Any,
                          manager: DialogManager, item: str):
    await manager.start(AccountSG.MAIN_STATE, data={"uid": item})


async def create_account(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager = manager.middleware_data["password_manager"]
    group_uid = None
    if manager.current_context().state == GroupSG.MAIN_STATE:
        group_uid = manager.dialog_data["uid"]

    uid = await password_manager.create_account(group_uid=group_uid)
    await manager.start(AccountSG.MAIN_STATE, data={"uid": uid})
