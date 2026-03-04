from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def create_subscribe_keyboard(channels: list):
    # inline_keyboard ro'yxatini boshlang'ich bo'sh ro'yxat sifatida yaratamiz
    inline_keyboard = []

    for channel in channels:
        inline_keyboard.append(
            [
                InlineKeyboardButton(
                    text=f"Obuna bo'lish: {channel}", url=f"https://t.me/{channel[1:]}"
                )
            ]
        )

    # InlineKeyboardMarkup yaratiladi va inline_keyboard ga beriladi
    keyboard = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)
    return keyboard
