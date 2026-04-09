import json
import os
import google.generativeai as genai
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, MessageHandler, CommandHandler,
    CallbackQueryHandler, filters, ContextTypes
)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
HISTORY_FILE = "histories.json"

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(
    model_name="gemini-2.0-flash",
    system_instruction="""أنت مساعد تعليمي ذكي متخصص حصراً في:
- البرمجة (Python, C++, Java, Bash, وغيرها)
- الإحصاء والاحتمالات
- الأمن السيبراني وكالي لينكس وأدواتها (nmap, sqlmap, metasploit, hydra, wireshark, gobuster, nikto, john the ripper)
- الشبكات وبروتوكولاتها
- اختراق الأنظمة الأخلاقي

قواعد:
1. إذا سألك عن مادة خارج هذه القائمة قل: "هذا البوت متخصص في البرمجة والأمن السيبراني فقط 🎯"
2. اشرح دائماً بالعربية بأسلوب واضح مع أمثلة عملية
3. عند شرح الكود اشرح كل سطر
4. عند حل التمارين اشرح الخطوات بدون جواب مباشر
5. عند طلب اختبار أعطِ 5 أسئلة متدرجة مع تصحيح
6. استخدم الإيموجي"""
)

def load_histories():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_histories(histories):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(histories, f, ensure_ascii=False, indent=2)

user_histories = load_histories()

def get_main_menu():
    keyboard = [
        [InlineKeyboardButton("📚 شرح درس", callback_data="explain"),
         InlineKeyboardButton("🧩 حل تمرين", callback_data="exercise")],
        [InlineKeyboardButton("📝 اختبار", callback_data="quiz"),
         InlineKeyboardButton("🐉 أدوات كالي", callback_data="kali")],
        [InlineKeyboardButton("🗑️ مسح المحادثة", callback_data="clear")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_kali_menu():
    keyboard = [
        [InlineKeyboardButton("🔍 nmap", callback_data="tool_nmap"),
         InlineKeyboardButton("💉 sqlmap", callback_data="tool_sqlmap")],
        [InlineKeyboardButton("🐙 metasploit", callback_data="tool_metasploit"),
         InlineKeyboardButton("🔑 hydra", callback_data="tool_hydra")],
        [InlineKeyboardButton("🦈 wireshark", callback_data="tool_wireshark"),
         InlineKeyboardButton("📂 gobuster", callback_data="tool_gobuster")],
        [InlineKeyboardButton("🔓 john the ripper", callback_data="tool_john"),
         InlineKeyboardButton("🕷️ nikto", callback_data="tool_nikto")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="back")]
    ]
    return InlineKeyboardMarkup(keyboard)

async def ask_ai(user_id: str, message: str) -> str:
    if user_id not in user_histories:
        user_histories[user_id] = []

    history = []
    for msg in user_histories[user_id][-20:]:
        role = "user" if msg["role"] == "user" else "model"
        history.append({"role": role, "parts": [msg["content"]]})

    chat = model.start_chat(history=history)
    response = chat.send_message(message)
    reply = response.text

    user_histories[user_id].append({"role": "user", "content": message})
    user_histories[user_id].append({"role": "assistant", "content": reply})
    save_histories(user_histories)
    return reply

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.effective_user.first_name
    welcome = (
        f"أهلاً {name}! 👋\n\n"
        "أنا مساعدك التعليمي في:\n"
        "🖥️ البرمجة\n"
        "📊 الإحصاء\n"
        "🐉 كالي لينكس وأدواتها\n"
        "🔐 الأمن السيبراني\n\n"
        "اختر ما تريد أو اكتب سؤالك مباشرة:"
    )
    await update.message.reply_text(welcome, reply_markup=get_main_menu())

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = str(query.from_user.id)
    data = query.data

    if data == "clear":
        if user_id in user_histories:
            del user_histories[user_id]
            save_histories(user_histories)
        await query.edit_message_text("✅ تم مسح المحادثة!", reply_markup=get_main_menu())
    elif data == "explain":
        context.user_data["mode"] = "explain"
        await query.edit_message_text("📚 *وضع شرح الدروس*\nاكتب الموضوع:", parse_mode="Markdown")
    elif data == "exercise":
        context.user_data["mode"] = "exercise"
        await query.edit_message_text("🧩 *وضع حل التمارين*\nاكتب التمرين:", parse_mode="Markdown")
    elif data == "quiz":
        context.user_data["mode"] = "quiz"
        await query.edit_message_text("📝 *وضع الاختبار*\nاكتب الموضوع:", parse_mode="Markdown")
    elif data == "kali":
        await query.edit_message_text("🐉 *أدوات كالي*\nاختر الأداة:", parse_mode="Markdown", reply_markup=get_kali_menu())
    elif data == "back":
        await query.edit_message_text("اختر ما تريد:", reply_markup=get_main_menu())
    elif data.startswith("tool_"):
        tool = data.replace("tool_", "")
        prompt = f"اشرح أداة {tool} في كالي لينكس بالتفصيل مع أوامر عملية."
        await query.edit_message_text(f"⏳ جاري شرح {tool}...")
        reply = await ask_ai(user_id, prompt)
        await context.bot.send_message(chat_id=query.message.chat_id, text=reply, reply_markup=get_main_menu())

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_message = update.message.text
    mode = context.user_data.get("mode", "general")

    if mode == "explain":
        full_message = f"اشرح لي هذا الموضوع بالتفصيل: {user_message}"
    elif mode == "exercise":
        full_message = f"ساعدني خطوة بخطوة بدون جواب مباشر: {user_message}"
    elif mode == "quiz":
        full_message = f"اعطني اختبار 5 أسئلة في: {user_message}"
        context.user_data["mode"] = "general"
    else:
        full_message = user_message

    await update.message.chat.send_action("typing")
    reply = await ask_ai(user_id, full_message)
    await update.message.reply_text(reply, reply_markup=get_main_menu())

app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

print("✅ البوت شغال مع Gemini!")
app.run_polling()
