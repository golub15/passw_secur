from datetime import datetime

from aiogram.types import CallbackQuery, Message
from aiogram_dialog import (
    Dialog, LaunchMode, DialogManager, StartMode, Window, )
from aiogram_dialog.manager.manager import ManagerImpl
from aiogram_dialog.widgets.kbd import SwitchTo, Button, ScrollingGroup, Select, Group, Start, Url, NumberedPager, \
    Cancel, StubScroll
from aiogram_dialog.widgets.text import Const, Format, ScrollingText

from app.bot.helper import CustomMM
from app.bot.states import *
from app.bot.windows.menu_point import MenuPoint

text = {
    1: "📃 1 Страница - Регистрация в боте\n📃 2 Страница - Создание и редактироавние записи (пароля)",
    2: "🙎‍♂️🙎‍♂️🙎‍♂️✅2️⃣🚫",
    3: "",
}


async def paging_getter(dialog_manager: DialogManager, **_kwargs):
    current_page = await dialog_manager.find("help_scroll").get_page()
    return {
        "pages": 5,
        "current_page": current_page + 1,
        "info": text[current_page + 1],
    }


async def close(callback: CallbackQuery, button: Button, manager: DialogManager):
    await manager.reset_stack(remove_keyboard=False)
    await Message(
        chat=manager.middleware_data["event_chat"],
        message_id=manager.current_stack().last_message_id,
        date=datetime.now(),
    ).delete()


help_dialog = Dialog(
    MenuPoint(
        Const("🆘 Помощь"),
        Format("Страница {current_page} из {pages}"),
        Const(" "),
        Format("{info}"),
        StubScroll(id="help_scroll", pages="pages"),
        NumberedPager(
            scroll="help_scroll",
        ),
        Button(Const("❌ Закрыть окно"), id="close", on_click=close),
        state=HelpSG.MAIN_STATE,
        getter=paging_getter,
        is_input=True
    )
)
