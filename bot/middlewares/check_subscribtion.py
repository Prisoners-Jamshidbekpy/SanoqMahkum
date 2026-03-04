from aiogram import BaseMiddleware
from aiogram.types import Message
from data.config import CHANNELS
from keyboards.inline.subscribtion_keyboard import create_subscribe_keyboard


class SubscriptionMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Message, data):
        not_subscribed = []
        for channel in CHANNELS:
            try:
                member = await event.bot.get_chat_member(
                    chat_id=channel, user_id=event.from_user.id
                )
                if member.status in ["left", "kicked"]:
                    not_subscribed.append(channel)
            except Exception:
                not_subscribed.append(channel)

        if not_subscribed:
            # Foydalanuvchi obuna bo'lmasa, xabar yuboriladi va handlerga o‘tmaydi
            await event.answer(
                "Quyidagi kanallarga obuna bo'ling, aks holda botdan foydalanib bo'lmaydi:",
                reply_markup=create_subscribe_keyboard(not_subscribed),
            )
            return  # handler ishlashini to'xtatadi

        # Agar foydalanuvchi barcha kanallarga obuna bo‘lsa, handler ishlaydi
        return await handler(event, data)
