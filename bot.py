import os
import asyncio
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)

TOKEN = os.environ.get("BOT_TOKEN")
DOWNLOAD_PATH = "/tmp/downloads"

os.makedirs(DOWNLOAD_PATH, exist_ok=True)


# ---- هندلر /start ----
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 سلام!\n\n"
        "لینک ویدئو یا موزیک بفرست تا دانلودش کنم.\n\n"
        "✅ پشتیبانی از: YouTube، Instagram، Twitter و ۱۰۰۰+ سایت دیگه"
    )


# ---- دریافت لینک ----
async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not url.startswith("http"):
        await update.message.reply_text("❌ لطفاً یه لینک معتبر بفرست.")
        return

    keyboard = [
        [
            InlineKeyboardButton("🎬 ویدئو (MP4)", callback_data=f"video|{url}"),
            InlineKeyboardButton("🎵 موزیک (MP3)", callback_data=f"audio|{url}"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("چی دانلود کنم؟", reply_markup=reply_markup)


# ---- پردازش انتخاب ----
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data.split("|", 1)
    download_type = data[0]
    url = data[1]

    msg = await query.message.reply_text("⏳ در حال دانلود...")

    try:
        file_path = await download_media(url, download_type)

        if download_type == "audio":
            await query.message.reply_audio(
                audio=open(file_path, "rb"),
                caption="✅ دانلود شد!"
            )
        else:
            await query.message.reply_video(
                video=open(file_path, "rb"),
                caption="✅ دانلود شد!",
                supports_streaming=True
            )

        os.remove(file_path)
        await msg.delete()

    except Exception as e:
        await msg.edit_text(f"❌ خطا: {str(e)}")


# ---- تابع دانلود با yt-dlp ----
async def download_media(url: str, media_type: str) -> str:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _download_sync, url, media_type)


def _download_sync(url: str, media_type: str) -> str:
    if media_type == "audio":
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": f"{DOWNLOAD_PATH}/%(title)s.%(ext)s",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
            "quiet": True,
        }
    else:
        ydl_opts = {
            # ویدئوی حداکثر ۵۰ مگ برای تلگرام
            "format": "bestvideo[ext=mp4][filesize<50M]+bestaudio[ext=m4a]/best[ext=mp4][filesize<50M]/best",
            "outtmpl": f"{DOWNLOAD_PATH}/%(title)s.%(ext)s",
            "merge_output_format": "mp4",
            "quiet": True,
        }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)

        # اگه MP3 بود پسوند عوض میشه
        if media_type == "audio":
            filename = filename.rsplit(".", 1)[0] + ".mp3"

        return filename


# ---- اجرای بات ----
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.add_handler(CallbackQueryHandler(handle_callback))

    print("🤖 بات شروع به کار کرد...")
    app.run_polling()


if __name__ == "__main__":
    main()