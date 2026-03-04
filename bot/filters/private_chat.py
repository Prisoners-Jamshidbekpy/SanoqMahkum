from aiogram import types
from aiogram.filters import BaseFilter


class IsPrivateChat(BaseFilter):
    async def __call__(self, message: types.Message) -> bool:
        return message.chat.type == types.ChatType.PRIVATE
