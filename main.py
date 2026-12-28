# Kerakli kutubxonalarni import qilish (chaqirib olish)
import logging  # Bot faoliyatini jurnallash (logging) uchun
import dateparser  # Matn ichidan vaqtni aniqlash uchun
from datetime import datetime  # Hozirgi vaqt bilan ishlash uchun
from telegram import Update  # Telegramdan keladigan ma'lumotlar turi
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters  # Botning asosiy komponentlari

# --- 1. LOGGING (TIZIM XABARLARI) SOZLAMASI ---
# logging.basicConfig - xabarlar formati va darajasini belgilaydi
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', # Vaqt, nomi va xato darajasini ko'rsatish
    level=logging.INFO # Faqat muhim ma'lumotlarni ko'rsatish
)

# --- 2. START BUYRUG'I ---
# start funksiyasi - foydalanuvchi botni boshlaganda (/start) ishga tushadi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Foydalanuvchiga salomlashish xabarini yuborish
    await update.message.reply_text(
        "Salom! Men Skeddy botman. Sizga eslatmalar yaratishda yordam beraman.\n"
        "Masalan: 'in 5 minutes call mom' yoki 'tomorrow at 10am meeting'.\n"
        "Yordam uchun /help buyrug'ini yozing."
    )

# --- 3. HELP (YORDAM) BUYRUG'I ---
# help_command - foydalanuvchi /help yozganida ko'rsatmalar beradi
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Yordam matnini yuborish
    await update.message.reply_text(
        "Bot buyruqlari:\n"
        "/start - Botni ishga tushirish\n"
        "/help - Yordam xabari\n"
        "\nEslatma yaratish uchun shunchaki matn va vaqtni yozing. Hozircha inglizcha vaqt formatlarini yaxshi tushunaman (masalan: 'in 10 minutes')."
    )

# --- 4. ALARM (ESLATMA XABARI) ---
# alarm funksiyasi - rejalashtirilgan vaqt kelganda ishlaydigan funksiya
async def alarm(context: ContextTypes.DEFAULT_TYPE):
    job = context.job  # Navbatdagi turgan vazifani (job) olish
    # Belgilangan chat_id ga foydalanuvchi yozgan matnni (job.data) yuborish
    await context.bot.send_message(job.chat_id, text=f"⏰ ESLATMA: {job.data}")

# --- 5. XABARLARNI QAYTA ISHLASH (ASOSIY MANTIQ) ---
# handle_message - foydalanuvchi botga biror narsa yozganida ishlaydi
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text  # Foydalanuvchi yozgan xabarni o'zgaruvchiga olish
    chat_id = update.effective_chat.id  # Xabar kelgan chatning ID raqamini olish

    # dateparser.parse - matn ichidan vaqtni qidiradi (masalan: 'in 5 minutes')
    # settings={'PREFER_DATES_FROM': 'future'} - faqat kelajakdagi vaqtni qidirishni buyuradi
    parsed_date = dateparser.parse(user_text, settings={'PREFER_DATES_FROM': 'future'})

    # Agar matn ichidan vaqt topilsa:
    if parsed_date:
        now = datetime.now()  # Hozirgi aniq vaqtni olish
        # Eslatma vaqti va hozirgi vaqt orasidagi farqni soniyalarda hisoblash
        delay = (parsed_date - now).total_seconds()

        # Agar vaqt kelajakda bo'lsa (farq musbat bo'lsa):
        if delay > 0:
            # context.job_queue.run_once - vazifani bir marta, ma'lum vaqtdan (delay) keyin bajarishga qo'yadi
            # alarm - ishga tushadigan funksiya, delay - kutish vaqti (soniyada), data - eslatma matni
            context.job_queue.run_once(alarm, delay, chat_id=chat_id, data=user_text, name=str(chat_id))

            # Foydalanuvchiga eslatma muvaffaqiyatli o'rnatilganini bildirish
            await update.message.reply_text(
                f"Yaxshi! '{user_text}' uchun eslatma o'rnatildi.\nBelgilangan vaqt: {parsed_date.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        else:
            # Agar vaqt o'tmishda bo'lsa (kech qolgan bo'lsa):
            await update.message.reply_text("Kechirasiz, o'tib ketgan vaqtga eslatma o'rnata olmayman.")
    else:
        # Agar dateparser vaqtni aniqlay olmasa:
        await update.message.reply_text(
            f"Tushundim: '{user_text}'. Lekin vaqtni aniqlay olmadim. Iltimos, vaqtni inglizcha ko'rsating (masalan: 'in 10 minutes')."
        )

# --- 6. DASTURNI ISHGA TUSHIRISH ---
# Dastur to'g'ridan-to'g'ri ishga tushirilganda:
if __name__ == '__main__':
    # Telegram Botfather'dan olingan maxsus kod (TOKEN)
    TOKEN = '8720921016:AAECXSXvxv2tiXycMTu5klKWatOgqHyUZI0'

    # ApplicationBuilder orqali bot ilovasini yaratish va tokenni biriktirish
    application = ApplicationBuilder().token(TOKEN).build()

    # /start buyrug'ini botga qo'shish
    application.add_handler(CommandHandler('start', start))

    # /help buyrug'ini botga qo'shish
    application.add_handler(CommandHandler('help', help_command))

    # Har qanday matnni (buyruq bo'lmagan) handle_message funksiyasiga yo'naltirish
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))

    # Botni ishga tushirish (Polling usuli - serverdan ma'lumot kutish)
    print("Bot ishga tushdi...") # Terminalga bot ishga tushganini yozish
    application.run_polling() # Botni to'xtovsiz ishlash rejimiga o'tkazish
