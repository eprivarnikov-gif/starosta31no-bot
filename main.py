import os
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DB_PATH = os.getenv("DB_PATH", "starosta31no.db")

if not TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN. Добавьте токен в переменные окружения.")

bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📅 Расписание"), KeyboardButton(text="👥 Студенты")],
        [KeyboardButton(text="📢 Объявления"), KeyboardButton(text="☑️ Моя посещаемость")],
    ],
    resize_keyboard=True
)
ADMIN_MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📅 Расписание"), KeyboardButton(text="👥 Студенты")],
        [KeyboardButton(text="📢 Объявления"), KeyboardButton(text="☑️ Моя посещаемость")],
        [KeyboardButton(text="🛠 Команды старосты")],
    ],
    resize_keyboard=True
)

STUDENTS = [
    "Апанасенко Виктория",
    "Афендикова Валерия",
    "Евтушенко Вероника",
    "Калашникова Кристина",
    "Кириллова-Баран Алина",
    "Пономарец Анастасия",
    "Приварников Егор",
    "Салько Дарья",
]

SCHEDULE = [
    ("Понедельник, 14.12.2026", "Практика", "08:00, 09:30, 11:00, 13:00"),
    ("Вторник, 15.12.2026", "Практика", "09:30, 11:00, 13:00, 14:30"),
    ("Среда, 16.12.2026", "Практика", "08:00, 09:30, 11:00, 13:00"),
    ("Четверг, 17.12.2026", "Практика", "08:00, 09:30, 11:00, 13:00"),
    ("Пятница, 18.12.2026", "Практика", "08:00, 09:30, 11:00, 13:00"),
]

def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS links (
        student_no INTEGER PRIMARY KEY, telegram_id INTEGER UNIQUE
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS announcements (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, body TEXT
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS attendance (
        day TEXT, student_no INTEGER, present INTEGER,
        PRIMARY KEY(day, student_no)
    )""")
    return con

def is_admin(user_id: int) -> bool:
    return ADMIN_ID != 0 and user_id == ADMIN_ID

@dp.message(CommandStart())
async def start(message: Message):
    kb = ADMIN_MENU if is_admin(message.from_user.id) else MENU
    await message.answer(
        "Здравствуйте! Это бот группы <b>31_НО</b>.\nВыберите раздел в меню ниже.",
        reply_markup=kb
    )

@dp.message(Command("myid"))
async def myid(message: Message):
    await message.answer(f"Ваш Telegram ID: <code>{message.from_user.id}</code>\nСообщите этот номер старосте для настройки доступа. Не отправляйте токен бота.")

@dp.message(F.text == "📅 Расписание")
async def schedule(message: Message):
    lines = ["<b>Расписание группы 31_НО · 14–18 декабря 2026</b>"]
    for day, subject, times in SCHEDULE:
        lines.append(f"\n<b>{day}</b>\n{subject}\nВремя по таблице: {times}")
    lines.append("\nНа присланной фотографии на все эти дни указана практика. Кабинеты неразборчивы/не заполнены.")
    await message.answer("\n".join(lines), reply_markup=ADMIN_MENU if is_admin(message.from_user.id) else MENU)

@dp.message(F.text == "👥 Студенты")
async def students(message: Message):
    text = "<b>Список обучающихся · 31_НО</b>\n" + "\n".join(
        f"{i}. {name}" for i, name in enumerate(STUDENTS, 1)
    )
    await message.answer(text)

@dp.message(F.text == "📢 Объявления")
async def announcements(message: Message):
    con = db()
    rows = con.execute("SELECT created_at, body FROM announcements ORDER BY id DESC LIMIT 10").fetchall()
    con.close()
    if not rows:
        await message.answer("Пока объявлений нет.")
        return
    text = "<b>Объявления деканата</b>\n\n" + "\n\n".join(f"<i>{d}</i>\n{b}" for d, b in rows)
    await message.answer(text)

@dp.message(F.text == "☑️ Моя посещаемость")
async def my_attendance(message: Message):
    con = db()
    row = con.execute("SELECT student_no FROM links WHERE telegram_id=?", (message.from_user.id,)).fetchone()
    if not row:
        con.close()
        await message.answer("Ваш Telegram-аккаунт пока не привязан к фамилии в списке. Напишите старосте, чтобы он настроил привязку.")
        return
    no = row[0]
    rows = con.execute("SELECT day, present FROM attendance WHERE student_no=? ORDER BY day DESC LIMIT 20", (no,)).fetchall()
    con.close()
    if not rows:
        await message.answer("Отметок пока нет.")
        return
    lines = ["<b>Ваша посещаемость</b>"]
    for day, present in rows:
        lines.append(f"{day}: {'Присутствовал(а)' if present else 'Отсутствовал(а)'}")
    await message.answer("\n".join(lines))

@dp.message(F.text == "🛠 Команды старосты")
async def admin_help(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer(
        "<b>Команды старосты</b>\n"
        "<code>/bind НОМЕР_STУДЕНТА TELEGRAM_ID</code> — привязать студента к Telegram.\n"
        "Пример: <code>/bind 1 123456789</code>\n\n"
        "<code>/mark ГГГГ-ММ-ДД НОМЕРА_ПРИСУТСТВУЮЩИХ</code> — записать посещаемость; все остальные будут отмечены отсутствующими.\n"
        "Пример: <code>/mark 2026-12-14 1,2,4,8</code>\n\n"
        "<code>/announce Текст объявления</code> — добавить объявление для группы.\n"
        "<code>/myid</code> — узнать свой Telegram ID."
    )

@dp.message(Command("bind"))
async def bind_student(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Эта команда доступна только старосте.")
        return
    parts = (message.text or "").split()
    if len(parts) != 3:
        await message.answer("Формат: /bind НОМЕР_STУДЕНТА TELEGRAM_ID")
        return
    try:
        no, tid = int(parts[1]), int(parts[2])
        if no < 1 or no > len(STUDENTS):
            raise ValueError
        con = db()
        con.execute("INSERT OR REPLACE INTO links(student_no, telegram_id) VALUES(?, ?)", (no, tid))
        con.commit()
        con.close()
        await message.answer(f"Готово: {STUDENTS[no-1]} привязан(а) к Telegram ID {tid}.")
    except ValueError:
        await message.answer("Проверь номер студента (от 1 до 8) и Telegram ID.")

@dp.message(Command("mark"))
async def mark_attendance(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Эта команда доступна только старосте.")
        return
    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 3:
        await message.answer("Формат: /mark ГГГГ-ММ-ДД НОМЕРА_ПРИСУТСТВУЮЩИХ\nНапример: /mark 2026-12-14 1,2,4,8")
        return
    day, raw = parts[1], parts[2]
    try:
        datetime.strptime(day, "%Y-%m-%d")
        present = {int(x.strip()) for x in raw.split(",") if x.strip()}
        if any(x < 1 or x > len(STUDENTS) for x in present):
            raise ValueError
        con = db()
        for no in range(1, len(STUDENTS) + 1):
            con.execute(
                "INSERT OR REPLACE INTO attendance(day, student_no, present) VALUES(?,?,?)",
                (day, no, 1 if no in present else 0)
            )
        con.commit()
        con.close()
        await message.answer(f"Посещаемость за {day} сохранена. Присутствовали: {len(present)} из {len(STUDENTS)}.")
    except ValueError:
        await message.answer("Проверь дату (ГГГГ-ММ-ДД) и номера студентов от 1 до 8.")

@dp.message(Command("announce"))
async def announce(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Эта команда доступна только старосте.")
        return
    body = (message.text or "").partition(" ")[2].strip()
    if not body:
        await message.answer("Формат: /announce Текст объявления")
        return
    con = db()
    con.execute("INSERT INTO announcements(created_at, body) VALUES(?, ?)",
                (datetime.now().strftime("%d.%m.%Y %H:%M"), body))
    con.commit()
    con.close()
    await message.answer("Объявление добавлено в раздел «Объявления».")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
