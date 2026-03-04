from aiogram import types
from aiogram.filters import BaseFilter


class AdminFilter(BaseFilter):
    async def __call__(self, message: types.Message) -> bool:
        return message.from_user.id in [123456789]
