import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, MessageHandler, CommandHandler,
    CallbackQueryHandler, filters, ContextTypes
)
from groq import Groq

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
HISTORY_FILE = "histories.json"

groq_client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """أنت مساعد تعليمي ذكي متخصص حصراً في المواد التالية:
- البرمجة (Python, C++, Java, Bash, وغيرها)
- الإحصاء والاحتمالات
- الأمن السيبراني وكالي لينكس وأدواتها (nmap, sqlmap, metasploit, hydra, wireshark, gobuster, nikto, john the ripper, إلخ)
- الشبكات وبروتوكولاتها
- اختراق الأنظمة الأخلاقي (Ethical Hacking)

قواعد صارمة:
1. إذا سألك الطالب عن أي مادة خارج هذه القائمة (مثل الرياضيات الثانوية، التاريخ، العربي، الإنجليزي، الأحياء، الكيمياء، الفيزياء الثانوية) فأجبه بأدب: "هذا البوت متخصص في البرمجة والأمن السيبراني فقط 🎯"
2. اشرح دائماً بالعربية بأسلوب واضح ومبسط مع أمثلة عملية
3. عند شرح الكود، اشرح كل سطر
4. عند حل التمارين، اشرح الخطوات ولا تعطِ الجواب مباشرة
5. عند طلب اختبار، اعطِ 5 أسئلة متدرجة الصعوبة مع تصحيح في النهاية
6. استخدم الإيموجي لتسهيل القراءة"""

HISTORY_FILE = "histories.json"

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
        await query.edit_message_text("✅ تم مسح المحادثة! ابدأ من جديد.", reply_markup=get_main_menu())

    elif data == "explain":
        context.user_data["mode"] = "explain"
        await query.edit_message_text(
            "📚 *وضع شرح الدروس*\nاكتب الموضوع اللي تبي أشرحه:",
            parse_mode="Markdown"
        )

    elif data == "exercise":
        context.user_data["mode"] = "exercise"
        await query.edit_message_text(
            "🧩 *وضع حل التمارين*\nاكتب التمرين أو المسألة:",
            parse_mode="Markdown"
        )

    elif data == "quiz":
        context.user_data["mode"] = "quiz"
        await query.edit_message_text(
            "📝 *وضع الاختبار*\nاكتب الموضوع اللي تبي أختبرك فيه:",
            parse_mode="Markdown"
        )

    elif data == "kali":
        await query.edit_message_text(
            "🐉 *أدوات كالي لينكس*\nاختر الأداة:",
            parse_mode="Markdown",
            reply_markup=get_kali_menu()
        )

    elif data == "back":
        await query.edit_message_text("اختر ما تريد:", reply_markup=get_main_menu())

    elif data.startswith("tool_"):
        tool = data.replace("tool_", "")
        prompt = f"اشرح أداة {tool} في كالي لينكس بالتفصيل: ما هي، ما استخداماتها، الأوامر الأساسية مع أمثلة عملية."
        await query.edit_message_text(f"⏳ جاري شرح أداة {tool}...")
        reply = await ask_ai(user_id, prompt)
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=reply,
            reply_markup=get_main_menu()
        )

async def ask_ai(user_id: str, message: str) -> str:
    if user_id not in user_histories:
        user_histories[user_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    user_histories[user_id].append({"role": "user", "content": message})

    system_msg = user_histories[user_id][0]
    recent = user_histories[user_id][-20:]
    if recent[0]["role"] != "system":
        recent = [system_msg] + recent

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-specdec",
        messages=recent,
        max_tokens=1500
    )

    reply = response.choices[0].message.content
    user_histories[user_id].append({"role": "assistant", "content": reply})
    save_histories(user_histories)
    return reply

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_message = update.message.text
    mode = context.user_data.get("mode", "general")

    if mode == "explain":
        full_message = f"اشرح لي هذا الموضوع بالتفصيل مع أمثلة عملية: {user_message}"
    elif mode == "exercise":
        full_message = f"ساعدني في حل هذا التمرين خطوة بخطوة (لا تعطني الجواب مباشرة): {user_message}"
    elif mode == "quiz":
        full_message = f"اعطني اختبار من 5 أسئلة متدرجة في: {user_message}"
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

print("✅ البوت التعليمي شغال!")
app.run_polling()
