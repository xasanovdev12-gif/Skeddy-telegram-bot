import logging
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import dateparser
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters,
)

TOKEN = __import__("os").environ.get("BOT_TOKEN")
DB_PATH = "reminders.sqlite3"
TZ = ZoneInfo("Asia/Tashkent")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            due_at TEXT NOT NULL
        )"""
    )
    return conn


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message:
        await update.message.reply_text(
            "Salom! Men Skeddy botman. Eslatma matni va vaqtini yuboring.\n"
            "Masalan: '5 daqiqadan keyin qo'ng'iroq qilish' yoki "
            "'ertaga soat 10:00 uchrashuv'.\n/help — yordam."
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message:
        await update.message.reply_text(
            "/start — botni ishga tushirish\n"
            "/help — yordam\n"
            "Eslatma yaratish uchun vaqt va vazifani bitta xabarda yuboring."
        )


async def alarm(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    reminder_id = job.data["id"]
    try:
        await context.bot.send_message(
            chat_id=job.chat_id,
            text=f"⏰ ESLATMA: {job.data['text']}",
        )
    finally:
        with db() as conn:
            conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))


def schedule_reminder(application, reminder_id, chat_id, text, due_at):
    now = datetime.now(TZ)
    delay = max(0, (due_at - now).total_seconds())
    application.job_queue.run_once(
        alarm,
        delay,
        chat_id=chat_id,
        data={"id": reminder_id, "text": text},
        name=f"reminder-{reminder_id}",
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.effective_chat or not update.message.text:
        return

    user_text = update.message.text.strip()
    parsed_date = dateparser.parse(
        user_text,
        languages=["uz", "en", "ru"],
        settings={
            "PREFER_DATES_FROM": "future",
            "TIMEZONE": "Asia/Tashkent",
            "TO_TIMEZONE": "Asia/Tashkent",
            "RETURN_AS_TIMEZONE_AWARE": True,
        },
    )
    if not parsed_date:
        await update.message.reply_text("Vaqtni aniqlay olmadim. Masalan: 'ertaga 10:00'.")
        return

    due_at = parsed_date.astimezone(TZ)
    now = datetime.now(TZ)
    delay = (due_at - now).total_seconds()
    if delay <= 0:
        await update.message.reply_text("O'tib ketgan vaqtga eslatma o'rnata olmayman.")
        return

    with db() as conn:
        cursor = conn.execute(
            "INSERT INTO reminders(chat_id, text, due_at) VALUES (?, ?, ?)",
            (update.effective_chat.id, user_text, due_at.isoformat()),
        )
        reminder_id = cursor.lastrowid

    if context.job_queue is None:
        with db() as conn:
            conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        await update.message.reply_text(
            "Eslatma xizmati yoqilmagan. JobQueue dependency o'rnatilganini tekshiring."
        )
        return

    schedule_reminder(context.application, reminder_id, update.effective_chat.id, user_text, due_at)
    await update.message.reply_text(
        f"Yaxshi! Eslatma o'rnatildi: {due_at.strftime('%Y-%m-%d %H:%M')} (Toshkent vaqti)."
    )


async def restore_reminders(application):
    now = datetime.now(TZ)
    with db() as conn:
        rows = conn.execute(
            "SELECT id, chat_id, text, due_at FROM reminders"
        ).fetchall()
    for reminder_id, chat_id, text, due_text in rows:
        due_at = datetime.fromisoformat(due_text).astimezone(TZ)
        if due_at <= now:
            try:
                await application.bot.send_message(
                    chat_id=chat_id, text=f"⏰ ESLATMA: {text}"
                )
            except Exception:
                logger.exception("Eski eslatmani yuborib bo'lmadi: %s", reminder_id)
            finally:
                with db() as conn:
                    conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        else:
            schedule_reminder(application, reminder_id, chat_id, text, due_at)


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN muhiti o'zgaruvchisi topilmadi!")

    with db():
        pass

    application = (
        ApplicationBuilder()
        .token(TOKEN)
        .post_init(restore_reminders)
        .build()
    )
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Skeddy bot ishga tushmoqda")
    application.run_polling()


if __name__ == "__main__":
    main()
