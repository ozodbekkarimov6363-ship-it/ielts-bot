import random
import sqlite3
import asyncio
import time

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import CommandStart

# ================= CONFIG =================
TOKEN = "8900514648:AAG4XB90hCvKPabk-3RNAhsggQ6TTnnS0ms"
CHANNEL = "@iiv_imperya"
CREATOR = "@aazamatovc"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ================= DATABASE =================
conn = sqlite3.connect("ielts.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    score INTEGER DEFAULT 0
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS mistakes (
    user_id INTEGER,
    question TEXT,
    your_answer TEXT,
    correct_answer TEXT
)
""")
conn.commit()

# ================= QUESTIONS (30 GRAMMAR + 30 WRITING) =================
data = {
    "reading": [
        {"q": "She ___ to school every day.", "options": ["A) go","B) goes","C) going","D) gone"], "a": "B"},
        {"q": "___ apple is red.", "options": ["A) A","B) An","C) The","D) No article"], "a": "B"},
        {"q": "I ___ English.", "options": ["A) speak","B) speaks","C) speaking","D) spoke"], "a": "A"},
        {"q": "He ___ happy.", "options": ["A) is","B) are","C) am","D) be"], "a": "A"},
        {"q": "They ___ students.", "options": ["A) is","B) are","C) am","D) be"], "a": "B"},
        {"q": "I ___ yesterday.", "options": ["A) go","B) went","C) goes","D) going"], "a": "B"},
        {"q": "She ___ TV now.", "options": ["A) watch","B) watches","C) is watching","D) watched"], "a": "C"},
        {"q": "We ___ football.", "options": ["A) plays","B) play","C) playing","D) played"], "a": "B"},
        {"q": "He ___ not like tea.", "options": ["A) do","B) does","C) is","D) are"], "a": "B"},
        {"q": "I ___ a book now.", "options": ["A) read","B) reads","C) am reading","D) readed"], "a": "C"},
    ] * 3,  # 30 ta

    "writing": [
        {"q": "Write about education importance."},
        {"q": "Describe your hometown."},
        {"q": "Talk about technology impact."},
        {"q": "Write about your best friend."},
        {"q": "Explain sports benefits."},
        {"q": "Write about climate change."},
        {"q": "Describe your favorite place."},
        {"q": "Write about social media."},
        {"q": "Talk about healthy life."},
        {"q": "Write about your dreams."},
    ] * 3   # 30 ta
}

# ================= STATE =================
state = {}

# ================= MENU =================
menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📚 Reading")],
        [KeyboardButton(text="✍️ Writing")],
        [KeyboardButton(text="🏆 Leaderboard")]
    ],
    resize_keyboard=True
)

# ================= CHECK SUB =================
async def check_sub(user_id):
    try:
        member = await bot.get_chat_member(CHANNEL, user_id)
        return member.status not in ["left", "kicked"]
    except:
        return False

# ================= START =================
@dp.message(CommandStart())
async def start(message: Message):
    ok = await check_sub(message.from_user.id)

    if not ok:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📢 Kanalga obuna bo‘lish", url=f"https://t.me/{CHANNEL[1:]}")]
        ])
        await message.answer("❌ Avval kanalga obuna bo‘ling:", reply_markup=kb)
        return

    await message.answer(f"🎓 IELTS BOT\n👨‍💻 Yaratuvchi: {CREATOR}", reply_markup=menu)

# ================= SEND QUESTION =================
async def send_q(message: Message, uid):
    s = state[uid]
    q = s["questions"][s["index"]]

    text = f"❓ Q{s['index']+1}\n\n{q['q']}"

    if s["section"] == "reading":
        text += "\n\n" + "\n".join(q["options"])

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="A", callback_data="A"),
             InlineKeyboardButton(text="B", callback_data="B")],
            [InlineKeyboardButton(text="C", callback_data="C"),
             InlineKeyboardButton(text="D", callback_data="D")]
        ])
        await message.answer(text, reply_markup=kb)
    else:
        await message.answer(text)

# ================= START TEST =================
@dp.message(F.text.in_(["📚 Reading", "✍️ Writing"]))
async def start_test(message: Message):
    ok = await check_sub(message.from_user.id)
    if not ok:
        return await message.answer("❌ Kanalga obuna bo‘ling")

    uid = message.from_user.id
    section = "reading" if "Reading" in message.text else "writing"

    selected = random.sample(data[section], 10)

    state[uid] = {
        "section": section,
        "index": 0,
        "questions": selected,
        "score": 0,
        "start_time": time.time()
    }

    await send_q(message, uid)

# ================= ANSWER =================
@dp.callback_query(F.data.in_(["A","B","C","D"]))
async def check(callback: CallbackQuery):
    uid = callback.from_user.id
    s = state.get(uid)
    if not s:
        return await callback.answer("Start bosing", show_alert=True)

    q = s["questions"][s["index"]]

    if callback.data == q["a"]:
        s["score"] += 1
    else:
        cur.execute("INSERT INTO mistakes VALUES (?,?,?,?)",
                    (uid, q["q"], callback.data, q["a"]))
        conn.commit()

    s["index"] += 1

    if s["index"] < len(s["questions"]):
        await send_q(callback.message, uid)
    else:
        await finish(callback.message, uid)

    await callback.answer()

# ================= FINISH =================
async def finish(message: Message, uid):
    s = state[uid]

    total = len(s["questions"])
    score = s["score"]
    band = round((score / total) * 9, 1)

    cur.execute("INSERT OR IGNORE INTO users VALUES (?,?)", (uid, 0))
    cur.execute("UPDATE users SET score = score + ? WHERE user_id = ?", (score, uid))
    conn.commit()

    await message.answer(
        f"🏁 FINISHED\nScore: {score}/{total}\nBand: {band}\n👨‍💻 {CREATOR}"
    )

    state.pop(uid, None)

# ================= LEADERBOARD =================
@dp.message(F.text == "🏆 Leaderboard")
async def leaderboard(message: Message):
    cur.execute("SELECT user_id, score FROM users ORDER BY score DESC LIMIT 10")
    rows = cur.fetchall()

    text = "🏆 TOP USERS:\n\n"
    for i, r in enumerate(rows, 1):
        text += f"{i}. {r[0]} - {r[1]}\n"

    await message.answer(text)

# ================= RUN =================
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
