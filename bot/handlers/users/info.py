from aiogram import Router, types
from aiogram.filters import Command

router = Router()


@router.message(Command("info_html"))
async def bot_info_html(message: types.Message):
    text = "<i>Bot haqida ma'lumot</i>"
    await message.answer(text, parse_mode="HTML")


@router.message(Command("info_markdown"))
async def bot_info_markdown(message: types.Message):
    text = "*Bot haqida ma'lumot*"
    await message.answer(text, parse_mode="MarkdownV2")
