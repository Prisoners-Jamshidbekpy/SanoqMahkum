from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from keyboards.inline.callbackproducts import CourseCallback
from keyboards.inline.products import categorymenu, course_menu

router = Router()


@router.message(F.text.contains("Maxsulotlar"))
async def bot_menu(message: Message):
    await message.answer(text="Quyidagi menyudan tanlang:", reply_markup=categorymenu)


# Telefon tugmasi bosilganda
@router.callback_query(F.data == "phones")
async def show_phones(callback: CallbackQuery):
    await callback.message.edit_text(
        text="📱 Telefonlar bo‘limi:\nQuyidagilardan birini tanlang:", reply_markup=course_menu
    )
    await callback.answer()


@router.callback_query(CourseCallback.filter())
async def handle_course(callback: CallbackQuery, callback_data: CourseCallback):
    # callback_data turi CourseCallback, undan .course_id orqali olamiz
    course_id = callback_data.course_id
    await callback.message.answer(f"📘 Siz tanlagan kurs: {course_id.title()}")
    await callback.answer(cache_time=60)
