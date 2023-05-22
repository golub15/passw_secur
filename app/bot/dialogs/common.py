import asyncio
from typing import *

from aiogram import Bot
from aiogram.types import CallbackQuery, Message, User
from aiogram_dialog import Dialog, DialogManager
from aiogram_dialog.widgets.kbd import *
from aiogram_dialog.widgets.text import Const

from app.bot.states import AccountSG, GroupSG, MasterSG
from app.bot.windows.menu_point import CLOSE_DIALOG


async def on_dialog_start(start_data: Dict, manager: DialogManager):
    manager.dialog_data.update(start_data)


async def show_msg(text: str, time_out=3):
    bot: Bot = Bot.get_current()  # use contex vars
    chat: User = User.get_current()

    async def as_task():
        new_msg = await bot.send_message(chat.id, text)
        await asyncio.sleep(time_out)
        await new_msg.delete()

    asyncio.create_task(as_task())


async def account_checked(callback: CallbackQuery, widget: Any, manager: DialogManager, item: str):
    await manager.start(AccountSG.MAIN_STATE, data={"uid": item})


async def create_account(callback: CallbackQuery, button: Button, manager: DialogManager):
    password_manager = manager.middleware_data["password_manager"]
    group_uid = None
    if manager.current_context().state == GroupSG.MAIN_STATE:
        group_uid = manager.dialog_data["uid"]

    uid = await password_manager.create_account(group_uid=group_uid)
    await manager.start(AccountSG.MAIN_STATE, data={"uid": uid})
