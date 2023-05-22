from logging import getLogger
from typing import Optional

from aiogram import Bot
from aiogram.types import Message
from aiogram_dialog.api.entities import NewMessage, ShowMode
from aiogram_dialog.manager.message_manager import MessageManager

logger = getLogger(__name__)


class CustomMM(MessageManager):
    async def show_message(
        self,
        bot: Bot,
        new_message: NewMessage,
        old_message: Optional[Message],
    ):
        if not old_message or new_message.show_mode is ShowMode.SEND:
            logger.debug(
                "Send new message, because: mode=%s, has old_message=%s",
                new_message.show_mode,
                bool(old_message),
            )
            try:
                await self.remove_message_safe(bot, old_message)
            except Exception as e:
                pass
            return await self.send_message(bot, new_message)

        if not self._can_edit(new_message, old_message):
            await self.remove_message_safe(bot, old_message)
            return await self.send_message(bot, new_message)

        return await self.edit_message_safe(bot, new_message, old_message)
