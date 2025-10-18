from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from rembg import remove
from PIL import Image
import cv2
import numpy as np
import io

# ضع التوكن بتاعك هنا 👇
BOT_TOKEN = "8367804086:AAH7Q_1YG3gCIymUyWbT6b3l9nFw2uUx10M"

# حفظ الصور واللغة لكل مستخدم
user_data = {}

# شاشة البداية
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🇪🇬 عربي", callback_data="lang_ar"),
         InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("👋 اختر اللغة / Choose your language:", reply_markup=reply_markup)

# لما يختار اللغة
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if query.data == "lang_ar":
        user_data[user_id] = {"lang": "ar"}
        await query.message.reply_text("🎉 أهلاً بيك! ابعتلي صورة علشان أبدأ أتعامل معاها.")
    else:
        user_data[user_id] = {"lang": "en"}
        await query.message.reply_text("🎉 Welcome! Send me a photo to get started.")

# استلام الصورة
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    lang = user_data.get(user_id, {}).get("lang", "en")
    photo = update.message.photo[-1]
    file = await photo.get_file()
    img_bytes = await file.download_as_bytearray()
    user_data[user_id]["image"] = img_bytes

    if lang == "ar":
        text = "اختار العملية اللي تحب تعملها 👇"
        keyboard = [
            [InlineKeyboardButton("🧹 إزالة الخلفية", callback_data="remove_bg")],
            [InlineKeyboardButton("🎨 تغيير اللون", callback_data="replace_color")]
        ]
    else:
        text = "Choose the operation 👇"
        keyboard = [
            [InlineKeyboardButton("🧹 Remove Background", callback_data="remove_bg")],
            [InlineKeyboardButton("🎨 Replace Color", callback_data="replace_color")]
        ]

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup)

# إزالة الخلفية
async def remove_bg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    lang = user_data.get(user_id, {}).get("lang", "en")
    await query.answer()

    if "image" in user_data.get(user_id, {}):
        input_image = user_data[user_id]["image"]
        output_image = remove(input_image)
        caption = "✅ الخلفية اتمسحت بنجاح!" if lang == "ar" else "✅ Background removed successfully!"
        await query.message.reply_photo(photo=output_image, caption=caption)
    else:
        msg = "❌ ابعت صورة الأول." if lang == "ar" else "❌ Please send a photo first."
        await query.message.reply_text(msg)

# اختيار تغيير اللون
async def replace_color(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    lang = user_data.get(user_id, {}).get("lang", "en")
    await query.answer()

    if lang == "ar":
        await query.message.reply_text("🎨 اكتب كود اللون اللي عايز تبدله (مثلاً: #ff0000 للأحمر):")
    else:
        await query.message.reply_text("🎨 Type the color hex code you want to replace with (e.g., #ff0000 for red).")

    user_data[user_id]["mode"] = "replace"

# تنفيذ تغيير اللون
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    lang = user_data.get(user_id, {}).get("lang", "en")
    if user_data.get(user_id, {}).get("mode") == "replace" and "image" in user_data.get(user_id, {}):
        color_code = update.message.text.strip().lstrip("#")
        try:
            new_color = tuple(int(color_code[i:i+2], 16) for i in (0, 2, 4))
            img_bytes = np.asarray(bytearray(user_data[user_id]["image"]), dtype=np.uint8)
            img = cv2.imdecode(img_bytes, cv2.IMREAD_UNCHANGED)

            lower = np.array([200, 200, 200])
            upper = np.array([255, 255, 255])
            mask = cv2.inRange(img, lower, upper)
            img[mask > 0] = new_color

            _, buffer = cv2.imencode(".png", img)
            caption = "🎨 تم تغيير اللون بنجاح!" if lang == "ar" else "🎨 Color replaced successfully!"
            await update.message.reply_photo(photo=io.BytesIO(buffer), caption=caption)
        except:
            msg = "❌ كود اللون غير صحيح." if lang == "ar" else "❌ Invalid color code."
            await update.message.reply_text(msg)
        finally:
            user_data[user_id]["mode"] = None

# إعداد التطبيق
app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(set_language, pattern="lang_"))
app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
app.add_handler(CallbackQueryHandler(remove_bg, pattern="remove_bg"))
app.add_handler(CallbackQueryHandler(replace_color, pattern="replace_color"))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

print("✅ Bot is running...")
app.run_polling()