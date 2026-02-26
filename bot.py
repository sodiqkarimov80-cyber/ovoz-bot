import asyncio
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
import edge_tts
from deep_translator import GoogleTranslator

# --- TOKEN ---
TOKEN = "8610558011:AAGJTOBaHztNfCdH7nJkKfqDPYIo2MfP9ds" # O'zingiznikini tekshirib qo'ying

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Ovozlar bazasi
VOICES = {
    "uz": "uz-UZ-MadinaNeural",
    "ru_m": "ru-RU-DmitryNeural",
    "ru_f": "ru-RU-SvetlanaNeural",
    "en_m": "en-US-ChristopherNeural",
    "en_f": "en-US-MichelleNeural"
}

# Foydalanuvchi ma'lumotlarini saqlash
user_storage = {}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("Salom! Menga matn yuboring, keyin nima qilishni o'zingiz tanlang. 🎤")

@dp.message(F.text)
async def handle_text(message: types.Message):
    user_storage[message.from_user.id] = {"text": message.text}
    
    builder = InlineKeyboardBuilder()
    builder.row(
        types.InlineKeyboardButton(text="📖 Shunchaki o'qish", callback_data="choice_read"),
        types.InlineKeyboardButton(text="🔄 Tarjima qilish", callback_data="choice_translate")
    )
    
    await message.answer("Ushbu matnni nima qilaylik?", reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("choice_"))
async def select_mode(callback: types.CallbackQuery):
    mode = callback.data.split("_")[1]
    user_storage[callback.from_user.id]["mode"] = mode
    
    builder = InlineKeyboardBuilder()
    # O'zbek tili
    builder.row(types.InlineKeyboardButton(text="🇺🇿 O'zbekcha (Ayol)", callback_data="voice_uz"))
    # Rus tili
    builder.row(
        types.InlineKeyboardButton(text="🇷🇺 Ruscha (Erkak)", callback_data="voice_ru_m"),
        types.InlineKeyboardButton(text="🇷🇺 Ruscha (Ayol)", callback_data="voice_ru_f")
    )
    # Ingliz tili
    builder.row(
        types.InlineKeyboardButton(text="🇺🇸 Inglizcha (Erkak)", callback_data="voice_en_m"),
        types.InlineKeyboardButton(text="🇺🇸 Inglizcha (Ayol)", callback_data="voice_en_f")
    )
    
    text = "Qaysi tilda o'qib beray?" if mode == "read" else "Qaysi tilga tarjima qilay?"
    await callback.message.edit_text(text, reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("voice_"))
async def finalize_process(callback: types.CallbackQuery):
    voice_key = callback.data.replace("voice_", "")
    target_lang = voice_key.split("_")[0] # uz, ru yoki en
    
    user_id = callback.from_user.id
    if user_id not in user_storage:
        await callback.answer("Xatolik: Matn topilmadi.")
        return

    data = user_storage[user_id]
    original_text = data["text"]
    mode = data["mode"]
    
    file_name = f"v_{user_id}.mp3"
    await callback.message.edit_text("Tayyorlanmoqda... ⏳")

    try:
        # MANTIQ: Tarjima yoki Shunchaki o'qish
        if mode == "translate" and target_lang != "uz": # O'zbekchaga tarjima keraksiz bo'lsa
            final_text = GoogleTranslator(source='auto', target=target_lang).translate(original_text)
            caption = f"🔄 Tarjima: {final_text}"
        else:
            final_text = original_text
            caption = f"📖 Original matn"

        # Ovoz berish
        communicate = edge_tts.Communicate(final_text, VOICES[voice_key])
        await communicate.save(file_name)

        audio = types.FSInputFile(file_name)
        await callback.message.answer_voice(voice=audio, caption=caption)
        await callback.message.delete()
        
    except Exception as e:
        await callback.message.answer(f"Xato: {e}")
    finally:
        if os.path.exists(file_name): os.remove(file_name)
        if user_id in user_storage: del user_storage[user_id]

async def main():
    print("Bot yoqildi! Rejimlar: O'qish yoki Tarjima.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())