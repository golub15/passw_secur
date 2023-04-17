from aiogram.types import CallbackQuery
from aiogram_dialog import DialogProtocol, DialogManager
from aiogram_dialog.widgets import kbd


# class Button(kbd.Button):
#     async def _process_own_callback(
#             self,
#             callback: CallbackQuery,
#             dialog: DialogProtocol,
#             manager: DialogManager,
#     ) -> bool:
#         try:
#             await self.on_click.process_event(callback, self, manager, manager.middleware_data["password_manager"])
#         except Exception as err:
#             await callback.answer(f"❌ Произошла какая-то ошибка, повоторите запрос.\nКод: {err}", show_alert=True)
#         return True
