from aiogram.dispatcher.event.bases import UNHANDLED, SkipHandler
from aiogram.fsm.state import State
from aiogram.types import CallbackQuery, ErrorEvent
from aiogram_dialog import Window, ChatEvent, DialogManager, StartMode, ShowMode
from aiogram_dialog.api.exceptions import UnknownIntent
from aiogram_dialog.widgets.common import Whenable
from aiogram_dialog.widgets.kbd.button import OnClick
from aiogram_dialog.widgets.text import *
from aiogram_dialog.widgets.utils import *
from aiogram_dialog.widgets.kbd import *
from typing import *

from aiogram_dialog.widgets.widget_event import ensure_event_processor

CLOSE_DIALOG = State("close_dialog")


class MenuPoint(Window):
    def __init__(self,
                 *widgets: WidgetSrc,
                 state: State,
                 back_state: Optional[State] = None,
                 getter=None,
                 input_call: Union[OnClick, WidgetEventProcessor, None] = None,
                 is_input=False,
                 width=1):
        self._getter = ensure_data_getter(getter)
        self._input_call = ensure_event_processor(input_call)
        self.is_input = is_input
        self.back_state = back_state
        self._kb_width = width

        back_button = Button(Const("Назад"), id="back", on_click=self.go_back) if back_state else None

        super().__init__(
            *(widgets + (back_button,) if back_button else widgets),
            MessageInput(self._input_handler),
            state=state,
            getter=self._get_data
        )

    async def _input_handler(self, event: ChatEvent, source: MessageInput, manager: DialogManager):
        await self._input_call.process_event(event, source, manager)
        if self.is_input:
            manager.show_mode = ShowMode.EDIT
            manager.dialog_data["input_data"] = event.text
        await event.delete()

    async def go_back(self, callback: CallbackQuery, button: Button,
                      manager: DialogManager):
        if "input_data" in manager.dialog_data:
            del manager.dialog_data["input_data"]

        if self.back_state == CLOSE_DIALOG:
            await manager.done()
        else:
            await manager.switch_to(self.back_state)

    async def _get_data(self, **kwargs):
        return await self._getter(**kwargs)


class ItemSelectorWindow(MenuPoint):
    def __init__(self,
                 *widgets: WidgetSrc,
                 state: State,
                 next_state: State,
                 back_state: Optional[State] = None,
                 head_text: str = "",
                 data_key: str = "?",
                 getter=None):
        super().__init__(Const(head_text),
                         *widgets,
                         Column(Select(
                             Format("{item[0]}"),
                             id=data_key,
                             item_id_getter=lambda x: x[0] + "," + x[1],
                             items="items",
                             on_click=self.item_checked,
                         )),
                         back_state=back_state,
                         state=state,
                         getter=self.__get_data)
        self.data_key = data_key
        self.__getter = ensure_data_getter(getter)
        self.next_state = next_state

    async def __get_data(self, dialog_manager: DialogManager, **kwargs):
        if self.data_key in dialog_manager.dialog_data:
            del dialog_manager.dialog_data[self.data_key]
            del dialog_manager.dialog_data[self.data_key + "_front"]
        return await self.__getter(**kwargs)

    async def item_checked(self, callback: CallbackQuery, widget: Any,
                           manager: DialogManager, item: str):
        item_front, item_id = item.split(',')
        manager.dialog_data[self.data_key] = item_id
        manager.dialog_data[self.data_key + "_front"] = item_front
        if self.next_state.group != manager.current_context().state.group:
            await manager.start(self.next_state, manager.dialog_data, mode=StartMode.NORMAL)
        else:
            await manager.switch_to(self.next_state)


async def bot_error_handler(event: ErrorEvent, dialog_manager: DialogManager):
    """Example of handling UnknownIntent Error and starting new dialog"""

    if isinstance(event.exception, UnknownIntent):
        await event.update.callback_query.message.edit_text("Сообщение устарело")
    else:
        return UNHANDLED
