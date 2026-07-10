import logging
import os
import json
import yt_dlp

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot Token and Admin ID
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8638539242:AAG4nfVIaZ87QC2yJKG1MmgtSoEXJlNXZxE")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))

# Config file for ads and stats
CONFIG_FILE = "config.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "ad_text": "ادعمنا بالاشتراك في قناتنا!",
        "ad_link": "https://t.me/your_channel",
        "users_count": 0,
        "downloads_count": 0,
        "users": []
    }

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)

config = load_config()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id not in config["users"]:
        config["users"].append(user_id)
        config["users_count"] = len(config["users"])
        save_config(config)
    await update.message.reply_text("أهلاً وسهلاً فيك! ابعتلي رابط أي فيديو من يوتيوب، انستغرام، أو تيك توك وبنزلك ياه فوراً.")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("بس ابعتلي رابط الفيديو اللي بدك ياه وبنزلك ياه.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text
    chat_id = update.effective_chat.id

    if "youtube.com" in text or "youtu.be" in text or \
       "instagram.com" in text or \
       "tiktok.com" in text:
        
        # Show ad before download
        keyboard = [[InlineKeyboardButton(config["ad_text"], url=config["ad_link"])]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("لحظة بس، عم جهزلك الفيديو...", reply_markup=reply_markup)

        try:
            message_to_edit = await update.message.reply_text("عم نزل الفيديو، لحظة من فضلك...")
            
            ydl_opts = {
                'format': 'bestvideo[ext=mp4][filesize<50M]+bestaudio[ext=m4a]/best[ext=mp4][filesize<50M]/best[filesize<50M]/best',
                'outtmpl': '%(title)s.%(ext)s',
                'noplaylist': True,
            }

            video_path = None
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info_dict = ydl.extract_info(text, download=True)
                    video_path = ydl.prepare_filename(info_dict)
                
                await message_to_edit.edit_text("تم تنزيل الفيديو. عم أبعتلك ياه...")
                
                if video_path and os.path.exists(video_path):
                    with open(video_path, 'rb') as video_file:
                        await context.bot.send_video(chat_id=chat_id, video=video_file,
                                                     caption="تفضل الفيديو اللي طلبته!")
                    os.remove(video_path)
                else:
                    raise Exception("الفيديو غير موجود.")

            except Exception as e:
                logger.error(f"Error: {e}")
                await message_to_edit.edit_text("عذراً، ما قدرت نزل الفيديو. تأكد من الرابط أو حاول مرة تانية.")
            finally:
                if video_path and os.path.exists(video_path):
                    os.remove(video_path)
            
            config["downloads_count"] += 1
            save_config(config)

        except Exception as e:
            logger.error(f"Error: {e}")
            await update.message.reply_text("عذراً، صار خطأ. حاول مرة تانية.")
    else:
        await update.message.reply_text("ابعتلي رابط فيديو من يوتيوب، انستغرام، أو تيك توك.")

# Admin commands
async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("مالك صلاحية.")
        return
    stats_message = (
        f"إحصائيات البوت:\n"
        f"عدد المستخدمين: {config['users_count']}\n"
        f"عدد التحميلات: {config['downloads_count']}\n"
        f"نص الإعلان: {config['ad_text']}\n"
        f"رابط الإعلان: {config['ad_link']}"
    )
    await update.message.reply_text(stats_message)

async def admin_set_ad_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("اكتب نص الإعلان بعد الأمر. مثال: /setadtext اشترك بقناتنا")
        return
    config["ad_text"] = " ".join(context.args)
    save_config(config)
    await update.message.reply_text(f"تم تحديث نص الإعلان: {config['ad_text']}")

async def admin_set_ad_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("اكتب الرابط بعد الأمر. مثال: /setadlink https://t.me/channel")
        return
    config["ad_link"] = context.args[0]
    save_config(config)
    await update.message.reply_text(f"تم تحديث رابط الإعلان: {config['ad_link']}")

def main() -> None:
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", admin_stats))
    application.add_handler(CommandHandler("setadtext", admin_set_ad_text))
    application.add_handler(CommandHandler("setadlink", admin_set_ad_link))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Bot started polling...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
