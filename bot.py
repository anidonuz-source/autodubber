import os
import asyncio
import time
import logging
import uuid
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

# Config ma'lumotlari
from config import BOT_TOKEN, TEMP_DIR
from audio_extractor import extract_audio, extract_original_audio, merge_video_audio, get_video_duration
from speech_to_text import SpeechToText
from voice_detector import VoiceGenderDetector
from translator import Translator
from text_to_speech import UzbekTTS

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Modellarni yuklash
print("🚀 Modellar yuklanmoqda, iltimos kuting...")
stt = SpeechToText()
translator = Translator()
tts = UzbekTTS(method="edge")
gender_detector = VoiceGenderDetector()

# PYROGRAM CLIENT
app = Client(
    "auto_dubber_bot",
    bot_token="8117937238:AAHXEan6MVzChqmBNV5XwsV6eJy12XLXItg",
    api_id=34969145,
    api_hash="1ded2f88915e16084c37725c02f099ca",
    workdir="F:/AutoDubber"
)

def get_progress_bar(percent):
    done = int(percent / 10)
    return "🔹" * done + "⬜" * (10 - done)

@app.on_message(filters.command("start"))
async def start(client, message: Message):
    welcome_text = (
        "👋 **Assalomu alaykum!**\n\n"
        "Men — sun'iy intellekt asosida ishlovchi **Auto Dubber** botiman. "
        "Har qanday tildagi videolarni o'zbek tiliga professional darajada dublyaj qilib beraman.\n\n"
        "✨ **Imkoniyatlar:**\n"
        "⚡️ 2 GB gacha videolarni qabul qilish\n"
        "🎵 Fon musiqasini saqlab qolish\n"
        "🗣 Realistik o'zbekcha ovozlar\n\n"
        "Ishni boshlash uchun quyidagi tugmani bosing 👇"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 Dublyaj qilish", callback_data="start_dubbing")]
    ])
    await message.reply_text(welcome_text, reply_markup=keyboard)

@app.on_callback_query(filters.regex("start_dubbing"))
async def ask_video(client, callback_query: CallbackQuery):
    await callback_query.message.edit_text(
        "📝 **Tayyorman!**\n\nIltimos, dublyaj qilmoqchi bo'lgan videongizni yuboring.\n"
        "*(Video fayl yoki xabar ko'rinishida bo'lishi mumkin)*"
    )

@app.on_message(filters.video | filters.document)
async def handle_video(client, message: Message):
    video = message.video or message.document
    if message.document and not (video.mime_type and video.mime_type.startswith("video/")):
        return

    rid = str(uuid.uuid4().hex[:6])
    msg = await message.reply_text("📥 **Video qabul qilindi!**\nTayyorlanmoqda...")
    start_time = time.time()

    try:
        v_path = os.path.join(TEMP_DIR, f"in_{rid}.mp4")
        
        # Mukammal Progress Callback
        last_update_time = 0
        async def progress(current, total):
            nonlocal last_update_time
            now = time.time()
            if now - last_update_time < 4: return 
            last_update_time = now
            
            percent = current * 100 / total
            elapsed = now - start_time
            speed = current / elapsed if elapsed > 0 else 0
            remaining = (total - current) / speed if speed > 0 else 0
            
            bar = get_progress_bar(percent)
            await msg.edit_text(
                f"📥 **1/6 Video yuklanmoqda**\n\n"
                f"{bar} {percent:.1f}%\n"
                f"⏱ Qolgan vaqt: {int(remaining)}s\n"
                f"🚀 Tezlik: {speed/1024/1024:.1f} MB/s"
            )

        await client.download_media(message, file_name=v_path, progress=progress)
        
        # Jarayon boshlanishi
        duration = get_video_duration(v_path)
        await msg.edit_text("🔊 **2/6 Ovoz va fon musiqasi ajratilmoqda...**")

        stt_a = os.path.join(TEMP_DIR, f"stt_{rid}.wav")
        bg_a = os.path.join(TEMP_DIR, f"bg_{rid}.wav")
        extract_audio(v_path, stt_a)
        extract_original_audio(v_path, bg_a)

        await msg.edit_text("🗣️ **3/6 Ovoz matnga o'girilmoqda...**\n*(Bu video uzunligiga qarab 5-20 daqiqa olishi mumkin)*")
        segs = stt.transcribe(stt_a)

        await msg.edit_text("🔍 **4/6 Ovoz turi aniqlanib, tarjima qilinmoqda...**")
        segs = gender_detector.assign_genders(stt_a, segs)
        trans = translator.translate_segments(segs)

        await msg.edit_text("🎙️ **5/6 O'zbekcha ovoz sintez qilinmoqda...**")
        uz_a = await tts.generate_full_audio(trans, duration, rid)
        
        await msg.edit_text("🎬 **6/6 Video va yangi ovoz birlashtirilmoqda...**")
        out_v = os.path.join(TEMP_DIR, f"out_{rid}.mp4")
        merge_video_audio(v_path, uz_a, out_v, bg_a)

        elapsed = time.time() - start_time
        await msg.edit_text(f"✅ **Dublyaj muvaffaqiyatli yakunlandi!**\n⏱ Umumiy vaqt: {int(elapsed/60)} daqiqa {int(elapsed%60)} soniya")
        
        await message.reply_video(
            video=out_v, 
            caption=f"🎬 **Dublyaj tayyor!**\n\n⏱ Davomiyligi: {int(duration)}s\n🚀 @AutoDubberBot orqali tayyorlandi",
            supports_streaming=True
        )
        await msg.delete()

    except Exception as e:
        logger.error(f"Xato: {e}")
        await msg.edit_text(f"❌ **Xatolik yuz berdi!**\nTexnik sabablarga ko'ra jarayon to'xtadi.")
    finally:
        for f in os.listdir(TEMP_DIR):
            if rid in f:
                try: os.remove(os.path.join(TEMP_DIR, f))
                except: pass

if __name__ == "__main__":
    print("🤖 Auto Dubber Power Bot ishga tushmoqda...")
    app.run()
