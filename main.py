import logging
import dateparser
from datetime import datetime
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters
)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! Men Skeddy botman. Sizga eslatmalar yaratishda yordam beraman.\n"
        "Masalan: 'in 5 minutes call mom' yoki 'tomorrow at 10am meeting'.\n"
        "Yordam uchun /help buyrug'ini yozing."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bot buyruqlari:\n"
        "/start - Botni ishga tushirish\n"
        "/help - Yordam xabari\n"
        "\nEslatma yaratish uchun matn va vaqtni yozing."
    )

async def alarm(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    await context.bot.send_message(
        job.chat_id,
        text=f"⏰ ESLATMA: {job.data}"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    chat_id = update.effective_chat.id

    parsed_date = dateparser.parse(
        user_text,
        settings={'PREFER_DATES_FROM': 'future'}
    )

    if parsed_date:
        now = datetime.now()
        delay = (parsed_date - now).total_seconds()

        if delay > 0:
            context.job_queue.run_once(
                alarm,
                delay,
                chat_id=chat_id,
                data=user_text,
                name=str(chat_id)
            )

            await update.message.reply_text(
                f"Yaxshi! '{user_text}' uchun eslatma o'rnatildi.\n"
                f"Belgilangan vaqt: {parsed_date.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        else:
            await update.message.reply_text(
                "Kechirasiz, o'tib ketgan vaqtga eslatma o'rnata olmayman."
            )
    else:
        await update.message.reply_text(
            f"Tushundim: '{user_text}'. Lekin vaqtni aniqlay olmadim."
        )

if __name__ == '__main__':
    import os

    TOKEN = os.getenv("BOT_TOKEN")

    if not TOKEN:
        raise RuntimeError("BOT_TOKEN muhiti o'zgaruvchisi topilmadi!")

    application = ApplicationBuilder().token(TOKEN).build()

    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('help', help_command))

    application.add_handler(
        MessageHandler(
            filters.TEXT & (~filters.COMMAND),
            handle_message
        )
    )

    print("Bot ishga tushdi...")
    application.run_polling()
