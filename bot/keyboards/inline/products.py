from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from .callbackproducts import CourseCallback

# Kategoriya menyusi
categorymenu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="📱 Telefonlar", callback_data="phones"),
            InlineKeyboardButton(text="💻 Noutbuklar", callback_data="laptops"),
        ],
        [
            InlineKeyboardButton(text="💻 Kompyuterlar", callback_data="kompyuterlar"),
        ],
        [
            InlineKeyboardButton(text="Ictning sahifasiga o'tish", url="https://ictacademy.uz"),
        ],
        [
            InlineKeyboardButton(text="Qidiruv", switch_inline_query_current_chat="qidiruv"),
        ],
        [
            InlineKeyboardButton(text="⬅️ Ortga", callback_data="back"),
        ],
        [
            InlineKeyboardButton(text="Ulashish", switch_inline_query="Zo'r bot"),
        ],
    ]
)

course_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🐍 Python",
                callback_data=CourseCallback(course_id="python").pack(),  # ✅ to‘g‘ri usul
            )
        ]
    ]
)
