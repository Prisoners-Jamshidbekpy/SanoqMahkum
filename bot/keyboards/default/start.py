from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📞 Contact", request_contact=True),
            KeyboardButton(text="📍 Location", request_location=True),
        ],
        [
            KeyboardButton(text=" Maxsulotlar"),
            KeyboardButton(text=" Qo'llanma"),
        ],
    ],
    resize_keyboard=True,
)
