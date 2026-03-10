import random
import json
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

TOKEN = "8692203955:AAFtKZuZHDkVHaZP-LJGOFubxLXt28DjZkw"

# So'zlarni o'qiymiz
with open("words.json","r",encoding="utf-8") as f:
    words=json.load(f)

games={}
mistakes={}

# ===== Menyular =====
def main_menu():
    keyboard=[["📚 Eps topik so‘zlar"],["🔁 Xatolarim testi"],["❌ Xatolarim"]]
    return ReplyKeyboardMarkup(keyboard,resize_keyboard=True)

def eps_menu():
    keyboard=[["📗 1-100","📘 100-200"],["📙 200-300","📕 300-400"],
              ["📓 400-500","📔 500-600"],["📒 600-700","📑 700-800"],["⬅️ Orqaga"]]
    return ReplyKeyboardMarkup(keyboard,resize_keyboard=True)

def build_keyboard(game):
    korean=list(game["remaining"].keys())
    uzbek=list(game["remaining"].values())
    random.shuffle(korean)
    random.shuffle(uzbek)
    keyboard=[]
    size=max(len(korean),len(uzbek))
    for i in range(size):
        k=korean[i] if i<len(korean) else " "
        u=uzbek[i] if i<len(uzbek) else " "
        keyboard.append([InlineKeyboardButton(k,callback_data="k_"+k),
                         InlineKeyboardButton(u,callback_data="u_"+u)])
    return InlineKeyboardMarkup(keyboard)

# ===== /start =====
async def start(update:Update,context:ContextTypes.DEFAULT_TYPE):
    user=update.effective_user.id
    if user in games and games[user]["index"]<len(games[user]["all"]):
        keyboard=ReplyKeyboardMarkup([["▶️ Davom etish"],["⏹️ Tugatish"]],resize_keyboard=True)
        await update.message.reply_text("O‘yiningiz davom etmoqda:",reply_markup=keyboard)
    else:
        await update.message.reply_text("📚 Asosiy menyu",reply_markup=main_menu())

# ===== O'yinni boshlash =====
def start_game(user,word_list):
    random.shuffle(word_list)
    games[user]={"all":word_list,"index":0,"selected":None,"remaining":{},"correct":[]}
    if user not in mistakes:
        mistakes[user]=[]

# ===== Keyingi 10 ta so'z =====
async def next_round(update,user):
    game=games[user]
    batch=game["all"][game["index"]:game["index"]+10]
    if not batch:
        await update.message.reply_text("🎉 Bo‘limdagi so‘zlar tugadi")
        return
    game["pairs"]=dict(batch)
    game["remaining"]=dict(batch)
    keyboard=build_keyboard(game)
    text=""
    if "wrong_text" in game:
        text=game["wrong_text"]
    # Inline tugma xabar
    if hasattr(update,"message") and update.message:
        await update.message.reply_text(text+"\n🇰🇷 Koreyscha so'zlarni moslang",reply_markup=keyboard)
    else:
        await update.callback_query.message.reply_text(text+"\n🇰🇷 Koreyscha so'zlarni moslang",reply_markup=keyboard)

# ===== Tugmalar bosilganda =====
async def button(update:Update,context:ContextTypes.DEFAULT_TYPE):
    query=update.callback_query
    user=query.from_user.id
    data=query.data
    await query.answer()
    if user not in games: return
    game=games[user]

    if data.startswith("k_"):
        game["selected"]=data[2:]
        return

    if data.startswith("u_"):
        uz=data[2:]
        kor=game["selected"]
        if kor is None: return

        if game["pairs"].get(kor)==uz:
            game["correct"].append((kor,uz))
            del game["remaining"][kor]
        else:
            # Xato
            await query.answer("❌ Xato !!!", show_alert=True)
            if user not in mistakes:
                mistakes[user]=[]
            mistakes[user].append((kor,game["pairs"][kor]))
            mistakes[user]=mistakes[user][-20:]
            return

        # Topilganlar matni
        text="✔️ Topilganlar:\n"
        for k,u in game["correct"]:
            text+=f"✔️ {k} = {u}\n"

        keyboard=build_keyboard(game)
        await query.edit_message_text(text,reply_markup=keyboard)
        game["selected"]=None

        # 10 ta tugasa
        if not game["remaining"]:
            game["index"]+=10
            game["correct"]=[]
            keyboard=ReplyKeyboardMarkup([["▶️ Davom etish"],["⏹️ Tugatish"]],resize_keyboard=True)
            await query.message.reply_text("✅ Keyingi bosqichni tanlang:",reply_markup=keyboard)

# ===== Xatolar =====
async def show_mistakes(update:Update):
    user=update.effective_user.id
    if user not in mistakes or not mistakes[user]:
        await update.message.reply_text("❌ Xato so‘z yo‘q")
        return
    text="❌ Oxirgi 20 ta xato so‘z:\n\n"
    for k,u in mistakes[user]:
        text+=f"{k} - {u}\n"
    await update.message.reply_text(text)

# ===== Menu handler =====
async def menu_handler(update:Update,context:ContextTypes.DEFAULT_TYPE):
    text=update.message.text
    user=update.effective_user.id

    if text=="▶️ Davom etish":
        if user in games: await next_round(update,user)
        return
    elif text=="⏹️ Tugatish":
        if user in games: del games[user]
        await update.message.reply_text("O‘yin yakunlandi ✅",reply_markup=main_menu())
        return

    if text=="📚 Eps topik so‘zlar":
        await update.message.reply_text("Bo‘limni tanlang",reply_markup=eps_menu())
    elif text=="📗 1-100": word_list=list(words.items())[0:100]
    elif text=="📘 100-200": word_list=list(words.items())[100:200]
    elif text=="📙 200-300": word_list=list(words.items())[200:300]
    elif text=="📕 300-400": word_list=list(words.items())[300:400]
    elif text=="📓 400-500": word_list=list(words.items())[400:500]
    elif text=="📔 500-600": word_list=list(words.items())[500:600]
    elif text=="📒 600-700": word_list=list(words.items())[600:700]
    elif text=="📑 700-800": word_list=list(words.items())[700:800]
    elif text=="⬅️ Orqaga":
        await update.message.reply_text("📚 Asosiy menyu",reply_markup=main_menu())
        return
    elif text=="❌ Xatolarim": await show_mistakes(update); return
    elif text=="🔁 Xatolarim testi":
        if user not in mistakes or not mistakes[user]:
            await update.message.reply_text("❌ Xato so‘z yo‘q")
            return
        start_game(user,mistakes[user])
        await next_round(update,user)
        return
    else: return

    start_game(user,word_list)
    await next_round(update,user)

# ===== Bot ishga tushirish =====
app=ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start",start))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,menu_handler))
print("Bot ishga tushdi")
app.run_polling()
