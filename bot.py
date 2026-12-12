import os
import httpx
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN")
API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")

histories = {}

def menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("💬 چت هوشمند", callback_data="chat"),
            InlineKeyboardButton("🧠 مدل‌ها", callback_data="models")
        ],
        [
            InlineKeyboardButton("✨ گفتگوی جدید", callback_data="new"),
            InlineKeyboardButton("👤 حساب من", callback_data="account")
        ],
        [
            InlineKeyboardButton("📚 راهنما", callback_data="help"),
            InlineKeyboardButton("⚙️ تنظیمات", callback_data="settings")
        ],
        [
            InlineKeyboardButton("👑 درباره KING AI", callback_data="about")
        ]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👑 به KING AI خوش آمدید!\n\n"
        "من دستیار هوشمند شما هستم.\n"
        "سؤالتان را بفرستید تا پاسخ بدهم.",
        reply_markup=menu()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id

    if query.data == "chat":
        await query.message.reply_text("💬 پیام خود را ارسال کنید.")
    elif query.data == "new":
        histories.pop(uid, None)
        await query.message.reply_text("✨ گفتگوی جدید شروع شد!")
    elif query.data == "models":
        await query.message.reply_text(
            f"🧠 مدل فعلی:\n{MODEL}\n\n"
            "مدل از طریق متغیر OPENROUTER_MODEL در Railway تغییر می‌کند."
        )
    elif query.data == "account":
        await query.message.reply_text(
            f"👤 حساب شما\n\n🆔 شناسه: {uid}\n"
            f"🤖 مدل: {MODEL}"
        )
    elif query.data == "help":
        await query.message.reply_text(
            "📚 راهنما\n\n"
            "پیام خود را ارسال کنید تا هوش مصنوعی پاسخ دهد.\n"
            "/start برای نمایش منوی اصلی"
        )
    elif query.data == "settings":
        await query.message.reply_text(
            "⚙️ تنظیمات\n\nمدل هوش مصنوعی از Railway قابل تغییر است."
        )
    elif query.data == "about":
        await query.message.reply_text(
            "👑 KING AI\n\nدستیار هوشمند فارسی با قدرت OpenRouter."
        )

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    message = update.message.text

    if not API_KEY:
        await update.message.reply_text("خطا: کلید OpenRouter تنظیم نشده است.")
        return

    history = histories.setdefault(uid, [])
    history.append({"role": "user", "content": message})
    history[:] = history[-20:]

    status = await update.message.reply_text("👑 KING AI در حال فکر کردن...")

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json",
                    "X-Title": "KING AI"
                },
                json={
                    "model": MODEL,
                    "messages": [
                        {"role": "system", "content":
                         "تو KING AI هستی، یک دستیار هوشمند و حرفه‌ای. "
                         "به زبان کاربر، محترمانه و دقیق پاسخ بده."}
                    ] + history
                }
            )
            response.raise_for_status()
            data = response.json()
            answer = data["choices"][0]["message"]["content"]

        history.append({"role": "assistant", "content": answer})
        history[:] = history[-20:]

        if len(answer) <= 4000:
            await status.edit_text("👑 KING AI\n\n" + answer)
        else:
            await status.edit_text("👑 KING AI پاسخ شما:")
            for i in range(0, len(answer), 4000):
                await update.message.reply_text(answer[i:i+4000])

    except Exception as e:
        if history and history[-1]["role"] == "user":
            history.pop()
        await status.edit_text(
            "❌ خطا در ارتباط با هوش مصنوعی.\n"
            "لطفاً دوباره تلاش کنید."
        )
        print("OpenRouter error:", repr(e))

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

    print("KING AI is running...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
