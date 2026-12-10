import asyncio
import sqlite3

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message


TOKEN = "8776213201:AAGMmNJcEnmGe12YIQtFxtBnZ7rwxGbUupY"
DB = "study.db"


# ============ КЕСТЕ ҚҰРУ ============

def init_db():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            task TEXT NOT NULL,
            deadline TEXT,
            status TEXT
        )
    """)

    con.commit()
    con.close()

    print("Дерекқорға қосылды")


# ============ CREATE ============

def add_task(subject, task, deadline):
    con = sqlite3.connect(DB)
    cur = con.cursor()

    cur.execute(
        """
        INSERT INTO tasks
        (subject, task, deadline, status)
        VALUES (?, ?, ?, ?)
        """,
        (subject, task, deadline, "Не выполнено")
    )

    con.commit()
    con.close()


# ============ READ ============

def get_all_tasks():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    cur.execute("""
        SELECT id, subject, task, deadline, status
        FROM tasks
        ORDER BY id
    """)

    rows = cur.fetchall()

    con.close()

    return rows


# ============ UPDATE ============

def update_task(task_id, new_status):
    con = sqlite3.connect(DB)
    cur = con.cursor()

    cur.execute(
        """
        UPDATE tasks
        SET status = ?
        WHERE id = ?
        """,
        (new_status, task_id)
    )

    con.commit()
    con.close()


# ============ DELETE ============

def delete_task(task_id):
    con = sqlite3.connect(DB)
    cur = con.cursor()

    cur.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    con.commit()
    con.close()


# ============ /start ============

async def start_command(message: Message):

    await message.answer(
        "📚 Привет! Это StudyDB — твой учебный планировщик.\n\n"
        "Доступные команды:\n"
        "/add — добавить задание\n"
        "/list — показать задания\n"
        "/update — изменить статус\n"
        "/delete — удалить задание\n"
        "/help — помощь"
    )


# ============ /help ============

async def help_command(message: Message):

    await message.answer(
        "📚 StudyDB\n\n"
        "➕ /add — добавить задание\n"
        "📋 /list — показать все задания\n"
        "✏️ /update — изменить статус\n"
        "🗑 /delete — удалить задание\n\n"
        "Пример:\n"
        "/add Математика 20 задач 10.10"
    )


# ============ /add ============

async def add_command(message: Message):

    args = message.text.split()

    if len(args) < 4:
        await message.answer(
            "❌ Неправильный формат.\n\n"
            "Используй:\n"
            "/add предмет задание дедлайн\n\n"
            "Например:\n"
            "/add Математика 20 задач 10.10"
        )
        return

    subject = args[1]
    deadline = args[-1]
    task = " ".join(args[2:-1])

    add_task(subject, task, deadline)

    await message.answer(
        "✅ Задание добавлено!\n\n"
        f"📚 Предмет: {subject}\n"
        f"📝 Задание: {task}\n"
        f"📅 Дедлайн: {deadline}\n"
        f"📌 Статус: Не выполнено"
    )


# ============ /list ============

async def list_command(message: Message):

    tasks = get_all_tasks()

    if not tasks:
        await message.answer("📭 База пока пустая.")
        return

    text = "📚 ТВОИ ЗАДАНИЯ:\n\n"

    for task_id, subject, task, deadline, status in tasks:

        if status == "Выполнено":
            emoji = "✅"
        else:
            emoji = "❌"

        text += (
            f"{task_id}. {emoji} {subject}\n"
            f"   📝 {task}\n"
            f"   📅 Дедлайн: {deadline}\n"
            f"   📌 Статус: {status}\n\n"
        )

    await message.answer(text)


# ============ /update ============

async def update_command(message: Message):

    args = message.text.split()

    if len(args) != 3:
        await message.answer(
            "❌ Неправильный формат.\n\n"
            "Используй:\n"
            "/update ID done\n\n"
            "Например:\n"
            "/update 1 done"
        )
        return

    try:
        task_id = int(args[1])
    except ValueError:
        await message.answer("❌ ID должен быть числом.")
        return

    if args[2].lower() == "done":
        new_status = "Выполнено"

    elif args[2].lower() == "notdone":
        new_status = "Не выполнено"

    else:
        await message.answer(
            "❌ Используй:\n"
            "done — выполнено\n"
            "notdone — не выполнено"
        )
        return

    update_task(task_id, new_status)

    await message.answer(
        f"✅ Задание №{task_id} изменено!\n"
        f"📌 Статус: {new_status}"
    )


# ============ /delete ============

async def delete_command(message: Message):

    args = message.text.split()

    if len(args) != 2:
        await message.answer(
            "❌ Укажи ID задания.\n\n"
            "Например:\n"
            "/delete 2"
        )
        return

    try:
        task_id = int(args[1])
    except ValueError:
        await message.answer("❌ ID должен быть числом.")
        return

    delete_task(task_id)

    await message.answer(
        f"🗑 Задание №{task_id} удалено."
    )


# ============ MAIN ============

async def main():

    init_db()

    bot = Bot(token=TOKEN)
    dp = Dispatcher()

    dp.message.register(start_command, Command("start"))
    dp.message.register(help_command, Command("help"))
    dp.message.register(add_command, Command("add"))
    dp.message.register(list_command, Command("list"))
    dp.message.register(update_command, Command("update"))
    dp.message.register(delete_command, Command("delete"))

    print("StudyDB бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())