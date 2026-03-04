from aiogram import Router, types

router = Router()

# # 🔹 /start komandasi
# @router.message(Command("start"))
# async def bot_start(message: types.Message):
#     logging.info(f"User {message.from_user.full_name} started the bot")
#     await message.answer(
#         f"Salom, {message.from_user.full_name}! 👋\n"
#         "Quyidagi tugmalardan birini tanlang:",
#         reply_markup=keyboard
# )


# # 🔹 Kontakt yuborilganda
# @router.message(lambda message: message.contact)
# async def contact_handler(message: types.Message):
#     phone = message.contact.phone_number
#     name = message.contact.first_name
#     await message.answer(f"✅ Raxmat, {name}!\nSening telefon raqaming: {phone}")


# # 🔹 Joylashuv yuborilganda
# @router.message(lambda message: message.location)
# async def location_handler(message: types.Message):
#     latitude = message.location.latitude
#     longitude = message.location.longitude
#     await message.answer(
#         f"📍 Joylashuving qabul qilindi!\n\n"
#         f"Latitude: {latitude}\nLongitude: {longitude}"
#     )
async def start(message: types.Message):
    await message.answer(
        "Rahmat! Siz barcha kanallarga obuna bo'lgansiz. Botdan foydalanishingiz mumkin."
    )


# @router.message(F.text == "Maxsulotlar")
# async def products_handler(message: types.Message):
