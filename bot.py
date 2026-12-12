import os
import html
import httpx
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN")
API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")

# اطلاعات موقت کاربران
histories = {}
panels = {}
modes = {}

MODES = {
    "chat": ("💬 گفتگوی هوشمند", "به هر سؤالی پاسخ بده؛ دقیق و دوستانه."),
    "code": ("👨‍💻 برنامه‌نویسی", "یک متخصص حرفه‌ای برنامه‌نویسی باش و کد دقیق ارائه کن."),
    "translate": ("🌐 مترجم حرفه‌ای", "متن‌ها را دقیق و روان ترجمه کن."),
    "write": ("✍️ تولید محتوا", "متن‌های حرفه‌ای، زیبا و خلاقانه تولید کن.")
}

def main_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("💬 چت هوشمند", callback_data="mode_chat"),
            InlineKeyboardButton("👨‍💻 برنامه‌نویسی", callback_data="mode_code")
        ],
        [
            InlineKeyboardButton("🌐 مترجم", callback_data="mode_translate"),
            InlineKeyboardButton("✍️ تولید محتوا", callback_data="mode_write")
        ],
        [
            InlineKeyboardButton("🧠 مدل هوش مصنوعی", callback_data="models"),
            InlineKeyboardButton("🆕 گفتگوی جدید", callback_data="new")
        ],
        [
            InlineKeyboardButton("👤 حساب کاربری", callback_data="account"),
            InlineKeyboardButton("⚙️ تنظیمات", callback_data="settings")
        ],
        [
            InlineKeyboardButton("👑 درباره KING AI", callback_data="about")
        ]
    ])

def back_keyboard():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("⬅️ بازگشت به پنل اصلی", callback_data="home")
    ]])

def panel_text(user, subtitle="دستیار هوشمند اختصاصی شما"):
    mode = modes.get(user, "chat")
    mode_name = MODES[mode][0]

    return (
        "👑 <b>K I N G   A I</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "✨ <b>به قلمرو هوش مصنوعی خوش آمدید</b>\n\n"
        "🤖 دستیار هوشمند شما آماده خدمت است.\n"
        "💎 کیفیت بالا | پاسخ سریع | هوشمند\n\n"
        f"🎯 حالت فعال: <b>{mode_name}</b>\n"
        f"🧠 مدل: <code>{html.escape(MODEL)}</code>\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🌟 <i>{subtitle}</i>\n"
        "👑 <b>POWERED BY KING AI</b>"
    )

async def show_panel(update, context, text=None, keyboard=None):
    user = update.effective_user.id
    chat_id = update.effective_chat.id
    message_id = panels.get(user)

    if message_id:
        try:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=text or panel_text(user),
                reply_markup=keyboard or main_keyboard(),
                parse_mode=ParseMode.HTML
            )
            return
        except Exception as e:
            if "message is not modified" in str(e).lower():
                return
            print("Panel edit:", repr(e))

    # فقط برای ساخت پنل اولیه یا بازیابی پنل
    msg = await context.bot.send_message(
        chat_id=chat_id,
        text=text or panel_text(user),
        reply_markup=keyboard or main_keyboard(),
        parse_mode=ParseMode.HTML
    )
    panels[user] = msg.message_id

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user.id
    modes.setdefault(user, "chat")
    histories.setdefault(user, [])

    msg = await update.message.reply_text(
        panel_text(user),
        reply_markup=main_keyboard(),
        parse_mode=ParseMode.HTML
    )
    panels[user] = msg.message_id

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user.id
    panels[user] = q.message.message_id

    if q.data == "home":
        await show_panel(update, context)
        return

    if q.data.startswith("mode_"):
        mode = q.data.replace("mode_", "")
        if mode in MODES:
            modes[user] = mode
            await show_panel(
                update, context,
                panel_text(user, "حالت جدید با موفقیت فعال شد.")
            )
        return

    if q.data == "new":
        histories[user] = []
        await show_panel(
            update, context,
            panel_text(user, "گفتگوی جدید آماده است. پیام خود را بفرستید.")
        )
        return

    if q.data == "models":
        text = (
            "🧠 <b>مرکز انتخاب هوش مصنوعی</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"👑 مدل فعال:\n<code>{html.escape(MODEL)}</code>\n\n"
            "برای تغییر مدل، مقدار OPENROUTER_MODEL را در "
            "Variables سرویس Railway تغییر بده.\n\n"
            "✨ مدل انتخابی باید در OpenRouter قابل دسترس باشد."
        )
        await show_panel(update, context, text, back_keyboard())
        return

    if q.data == "account":
        count = len(histories.get(user, [])) // 2
        text = (
            "👤 <b>پروفایل کاربری KING AI</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"🆔 شناسه: <code>{user}</code>\n"
            f"💬 پیام‌های مکالمه: <b>{count}</b>\n"
            f"🎯 حالت: <b>{MODES[modes.get(user, 'chat')][0]}</b>\n"
            "💎 اشتراک: رایگان"
        )
        await show_panel(update, context, text, back_keyboard())
        return

    if q.data == "settings":
        text = (
            "⚙️ <b>تنظیمات KING AI</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "💬 مدیریت تاریخچه از دکمه گفتگوی جدید\n"
            "🧠 انتخاب مدل از بخش مدل هوش مصنوعی\n"
            "🎯 انتخاب تخصص از منوی اصلی\n\n"
            "👑 همه تنظیمات در پنل اصلی"
        )
        await show_panel(update, context, text, back_keyboard())
        return

    if q.data == "about":
        text = (
            "👑 <b>KING AI</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "✨ دستیار هوشمند نسل جدید\n"
            "🧠 قدرت گرفته از OpenRouter\n"
            "💎 طراحی اختصاصی و سلطنتی\n"
            "🌐 پشتیبانی از زبان‌های مختلف\n\n"
            "<i>قدرت هوش مصنوعی در دستان شما</i>"
        )
        await show_panel(update, context, text, back_keyboard())

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user.id
    chat_id = update.effective_chat.id
    message_id = panels.get(user)

    if not message_id:
        return

    if not API_KEY:
        await show_panel(
            update, context,
            "❌ <b>کلید OpenRouter تنظیم نشده است.</b>\n"
            "ابتدا Variables را در Railway تکمیل کن.",
            back_keyboard()
        )
        return

    question = update.message.text.strip()
    if not question:
        return

    history = histories.setdefault(user, [])
    history.append({"role": "user", "content": question})
    history[:] = history[-12:]

    mode = modes.get(user, "chat")
    system_prompt = (
        "تو KING AI هستی؛ یک دستیار هوشمند، حرفه‌ای و مودب. "
        "به زبان کاربر پاسخ بده. "
        + MODES[mode][1]
    )

    status = (
        "👑 <b>KING AI</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "🧠 <b>در حال پردازش درخواست شما...</b>\n\n"
        "✨ لطفاً چند لحظه صبر کنید.\n"
        "━━━━━━━━━━━━━━━━━━"
    )

    try:
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=status,
            reply_markup=back_keyboard(),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        print("Status edit:", repr(e))

    try:
        async with httpx.AsyncClient(timeout=100) as client:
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
                        {"role": "system", "content": system_prompt}
                    ] + history
                }
            )
            response.raise_for_status()
            data = response.json()
            answer = data["choices"][0]["message"]["content"]

        if not answer:
            raise ValueError("Empty AI response")

        history.append({"role": "assistant", "content": answer})
        history[:] = history[-12:]

        safe_answer = html.escape(answer[:3500])
        result = (
            "👑 <b>K I N G   A I</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"{safe_answer}\n\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"🧠 <code>{html.escape(MODEL)}</code>\n"
            "✨ <i>پاسخ هوشمند شما</i>"
        )

        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=result,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🆕 گفتگوی جدید", callback_data="new"),
                    InlineKeyboardButton("🏠 پنل اصلی", callback_data="home")
                ],
                [
                    InlineKeyboardButton("💬 ادامه گفتگو", callback_data="mode_chat")
                ]
            ]),
            parse_mode=ParseMode.HTML
        )

    except Exception as e:
        print("OpenRouter error:", repr(e))
        if history and history[-1]["role"] == "user":
            history.pop()

        try:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=(
                    "👑 <b>KING AI</b>\n"
                    "━━━━━━━━━━━━━━━━━━\n\n"
                    "❌ ارتباط با هوش مصنوعی ناموفق بود.\n"
                    "لطفاً کلید API، اعتبار حساب و مدل انتخابی را بررسی کن.\n\n"
                    "━━━━━━━━━━━━━━━━━━"
                ),
                reply_markup=back_keyboard(),
                parse_mode=ParseMode.HTML
            )
        except Exception as err:
            print("Error display:", repr(err))

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

    print("KING AI PREMIUM PANEL STARTED")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
