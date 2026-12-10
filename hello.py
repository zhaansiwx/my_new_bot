import asyncio
import json
import logging
import os
import random

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN (или TOKEN) не найден в .env")

# Инициализация диспетчера и роутера
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)


# === БАЗА ДАННЫХ КНИГ ===
BOOKS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "books.json")

def load_books():
    """Загружает книги один раз при запуске бота."""
    with open(BOOKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

BOOKS_DATABASE = load_books()

# === ДАННЫЕ ПОЛЬЗОВАТЕЛЕЙ (JSON) ===
user_data = {}

def load_data():
    global user_data
    if os.path.exists("users.json"):
        with open("users.json", "r", encoding="utf-8") as f:
            user_data = json.load(f)

def save_data():
    with open("users.json", "w", encoding="utf-8") as f:
        json.dump(user_data, f, ensure_ascii=False, indent=4)


# === FSM СОСТОЯНИЯ ===
class UserProfileState(StatesGroup):
    waiting_for_name = State()
    waiting_for_favorite_genre = State()
    waiting_for_favorite_book = State()
    edit_single_name = State()
    edit_single_genre = State()
    edit_single_book = State()
    waiting_for_search_query = State()


# === КЛАВИАТУРЫ ===
def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎲 Рекомендация"), KeyboardButton(text="📚 По жанрам")],
            [KeyboardButton(text="🔍 Поиск"), KeyboardButton(text="📁 Мои списки")],
            [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="⚙️ Изменить профиль")]
        ],
        resize_keyboard=True
    )

def get_genres_inline_keyboard():
    genres = [
        ("📚 Фэнтези", "genre_Фэнтези"), ("🕵️ Детектив", "genre_Детектив"),
        ("🚀 Фантастика", "genre_Фантастика"), ("❤️ Роман", "genre_Роман"),
        ("😱 Ужасы", "genre_Ужасы"), ("🔍 Триллер", "genre_Триллер"),
        ("🏛 Исторический", "genre_Исторический роман"), ("🌍 Приключения", "genre_Приключения"),
        ("👤 Биография", "genre_Биография"), ("💼 Бизнес", "genre_Бизнес"),
        ("🧠 Психология", "genre_Психология"), ("📖 Классика", "genre_Классика"),
        ("🎭 Драма", "genre_Драма"), ("😂 Комедия", "genre_Комедия"),
        ("🔬 Научпоп", "genre_Научно-популярная литература"), ("👶 Детская", "genre_Детская литература")
    ]
    
    inline_keyboard = []
    for i in range(0, len(genres), 2):
        row = [InlineKeyboardButton(text=genres[i][0], callback_data=genres[i][1])]
        if i + 1 < len(genres):
            row.append(InlineKeyboardButton(text=genres[i+1][0], callback_data=genres[i+1][1]))
        inline_keyboard.append(row)
        
    return InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

def get_edit_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👤 Имя", callback_data="edit_name")],
            [InlineKeyboardButton(text="📚 Любимый жанр", callback_data="edit_genre")],
            [InlineKeyboardButton(text="❤️ Любимая книга", callback_data="edit_book")]
        ]
    )

def get_book_action_keyboard(book_title):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить в список", callback_data=f"addlist_{book_title}")]
        ]
    )

def get_status_keyboard(book_title):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Прочитано", callback_data=f"setstatus_read_{book_title}")],
            [InlineKeyboardButton(text="📌 В планах", callback_data=f"setstatus_planned_{book_title}")],
            [InlineKeyboardButton(text="📖 Читаю", callback_data=f"setstatus_reading_{book_title}")],
            [InlineKeyboardButton(text="❤️ Любимые", callback_data=f"setstatus_favorite_{book_title}")],
            [InlineKeyboardButton(text="❌ Заброшена", callback_data=f"setstatus_dropped_{book_title}")]
        ]
    )


# === ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ ===
def format_book(book, genre_name=""):
    genre_str = f"🏷 <b>Жанр:</b> {genre_name}\n" if genre_name else ""
    return (
        f"📖 <b>{book['title']}</b> ({book['year']} г.)\n"
        f"✍️ <b>Автор:</b> {book['author']}\n"
        f"{genre_str}"
        f"📝 <b>Описание:</b> {book['description']}"
    )


# === ОБРАБОТЧИКИ КОМАНД ===

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)

    if user_id in user_data:
        await message.answer(
            f"С возвращением, {user_data[user_id]['name']}! 📚\nИспользуйте меню ниже.",
            reply_markup=get_main_keyboard()
        )
        return

    await state.set_state(UserProfileState.waiting_for_name)
    await message.answer("Добро пожаловать в «Мини-библиотеку»! 📚\n\n1. Как тебя зовут?")


# === FSM АНКЕТА ===
@router.message(UserProfileState.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(UserProfileState.waiting_for_favorite_genre)
    await message.answer("2. Какой у тебя любимый жанр книг?")

@router.message(UserProfileState.waiting_for_favorite_genre)
async def process_genre(message: Message, state: FSMContext):
    await state.update_data(favorite_genre=message.text.strip())
    await state.set_state(UserProfileState.waiting_for_favorite_book)
    await message.answer("3. Какая у тебя любимая книга?")

@router.message(UserProfileState.waiting_for_favorite_book)
async def process_book(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    data = await state.get_data()

    user_data[user_id] = {
        "name": data.get("name"),
        "favorite_genre": data.get("favorite_genre"),
        "favorite_book": message.text.strip(),
        "lists": {
            "read": [],
            "planned": [],
            "reading": [],
            "favorite": [],
            "dropped": []
        }
    }
    save_data()
    await state.clear()

    await message.answer("Регистрация завершена! 🎉", reply_markup=get_main_keyboard())


# === РЕКОМЕНДАЦИЯ И ЖАНРЫ ===

@router.message(F.text == "🎲 Рекомендация")
@router.message(Command("random"))
async def cmd_random_recommendation(message: Message):
    all_genres = list(BOOKS_DATABASE.keys())
    random_genre = random.choice(all_genres)
    random_book = random.choice(BOOKS_DATABASE[random_genre])

    text = f"🎲 <b>Случайная рекомендация:</b>\n\n" + format_book(random_book, random_genre)
    await message.answer(text, parse_mode="HTML", reply_markup=get_book_action_keyboard(random_book["title"]))


@router.message(F.text == "📚 По жанрам")
@router.message(Command("genre"))
async def cmd_show_genres(message: Message):
    await message.answer("Выберите интересующий вас жанр:", reply_markup=get_genres_inline_keyboard())


@router.callback_query(F.data.startswith("genre_"))
async def process_genre_click(call: CallbackQuery):
    genre_name = call.data.split("genre_")[1]
    
    if genre_name in BOOKS_DATABASE:
        random_book = random.choice(BOOKS_DATABASE[genre_name])
        text = f"📚 <b>Рекомендация в жанре «{genre_name}»:</b>\n\n" + format_book(random_book)
        
        await call.message.answer(
            text, 
            parse_mode="HTML", 
            reply_markup=get_book_action_keyboard(random_book["title"])
        )
    await call.answer()


# === ПОИСК КНИГ ===

@router.message(F.text == "🔍 Поиск")
@router.message(Command("search"))
async def cmd_search(message: Message, state: FSMContext):
    await state.set_state(UserProfileState.waiting_for_search_query)
    await message.answer("🔍 Введите название книги или имя автора для поиска:")


@router.message(UserProfileState.waiting_for_search_query)
async def process_search_query(message: Message, state: FSMContext):
    query = message.text.strip().lower()
    await state.clear()

    found_books = []
    for genre, books in BOOKS_DATABASE.items():
        for book in books:
            if query in book["title"].lower() or query in book["author"].lower():
                found_books.append((book, genre))

    if not found_books:
        await message.answer("❌ К сожалению, ничего не найдено.", reply_markup=get_main_keyboard())
        return

    await message.answer(f"🔎 Найдено книг: {len(found_books)}")
    for book, genre in found_books[:5]:
        text = format_book(book, genre)
        await message.answer(text, parse_mode="HTML", reply_markup=get_book_action_keyboard(book["title"]))


# === ЛИЧНЫЕ СПИСКИ И СТАТУСЫ ===

@router.callback_query(F.data.startswith("addlist_"))
async def process_add_to_list(call: CallbackQuery):
    book_title = call.data.split("addlist_")[1]
    await call.message.answer(
        f"Выберите статус для книги <b>«{book_title}»</b>:",
        parse_mode="HTML",
        reply_markup=get_status_keyboard(book_title)
    )
    await call.answer()


@router.callback_query(F.data.startswith("setstatus_"))
async def process_set_status(call: CallbackQuery):
    user_id = str(call.from_user.id)
    _, status, book_title = call.data.split("_", 2)

    # Защита от отсутствия пользователя в базе
    if user_id not in user_data:
        user_data[user_id] = {
            "name": call.from_user.first_name,
            "favorite_genre": "Не указан",
            "favorite_book": "Не указана",
            "lists": {"read": [], "planned": [], "reading": [], "favorite": [], "dropped": []}
        }

    if "lists" not in user_data[user_id]:
        user_data[user_id]["lists"] = {"read": [], "planned": [], "reading": [], "favorite": [], "dropped": []}

    # Удаляем книгу из других списков для предотвращения дублей
    for s in user_data[user_id]["lists"]:
        if book_title in user_data[user_id]["lists"][s]:
            user_data[user_id]["lists"][s].remove(book_title)

    # Добавляем в выбранный список
    user_data[user_id]["lists"][status].append(book_title)
    save_data()

    status_names = {
        "read": "✅ Прочитано",
        "planned": "📌 В планах",
        "reading": "📖 Читаю",
        "favorite": "❤️ Любимые",
        "dropped": "❌ Заброшена"
    }

    await call.message.edit_text(f"Книга <b>«{book_title}»</b> добавлена в список <b>{status_names[status]}</b>!", parse_mode="HTML")
    await call.answer()

MY_NAME = "Жансая"
MY_AGE = 16
MY_HOBBY = "тикток қарау"
@router.message(Command("about"))
async def about_handler(message:Message):
    text = (f"Менің атым {MY_NAME} \n"
            f"менің жасым {MY_AGE} \n"
            f"менің хоббиым {MY_HOBBY} \n"
    )
    await message.answer(text)

game = {}
@router.message(Command("game"))

async def start_game(message:Message):
    user_id = message.from_user.id
    secret = random.randint(1, 100)
    game[user_id] = secret

    await message.reply("я загадала число от 1 до 100.Угадай!")

@router.message()
async def handle_guess(message:Message):
    user_id = message.from_user.id

    if user_id not in game:
        return
    text = message.text

    if not text.isdigit():
        await message.reply_text("Это не числооо,попробуй еще разз")
        return

    guess = int(text)
    secret = game[user_id]
    if guess < secret:
        await message.reply("больше")
    elif guess > secret:
        await message.reply("меньше")
    else:
        await message.reply("Даа ты угадала!")
        del game[user_id]



@router.message(F.text == "📁 Мои списки")
@router.message(Command("mylists"))
async def cmd_my_lists(message: Message):
    user_id = str(message.from_user.id)
    
    if user_id not in user_data or "lists" not in user_data[user_id]:
        await message.answer("У вас пока нет сохраненных книг.")
        return

    lists = user_data[user_id]["lists"]
    
    text = "📁 <b>Ваши списки книг:</b>\n\n"
    text += f"✅ <b>Прочитано ({len(lists.get('read', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('read', [])) if lists.get('read') else "Пусто") + "\n\n"
    
    text += f"📌 <b>В планах ({len(lists.get('planned', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('planned', [])) if lists.get('planned') else "Пусто") + "\n\n"

    text += f"📖 <b>Читаю ({len(lists.get('reading', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('reading', [])) if lists.get('reading') else "Пусто") + "\n\n"

    text += f"❤️ <b>Любимые ({len(lists.get('favorite', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('favorite', [])) if lists.get('favorite') else "Пусто") + "\n\n"

    text += f"❌ <b>Заброшены ({len(lists.get('dropped', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('dropped', [])) if lists.get('dropped') else "Пусто")

    await message.answer(text, parse_mode="HTML")


# === ПРОФИЛЬ И РЕДАКТИРОВАНИЕ ===

@router.message(F.text == "👤 Профиль")
@router.message(Command("profile"))
async def cmd_profile(message: Message):
    user_id = str(message.from_user.id)
    if user_id in user_data:
        profile = user_data[user_id]
        profile_text = (
            "📖 <b>Ваш профиль</b>\n\n"
            f"👤 <b>Имя:</b> {profile['name']}\n"
            f"📚 <b>Любимый жанр:</b> {profile['favorite_genre']}\n"
            f"❤️ <b>Любимая книга:</b> {profile['favorite_book']}"
        )
        await message.answer(profile_text, parse_mode="HTML")
    else:
        await message.answer("Профиль не найден. Пройдите регистрацию через /start")


@router.message(F.text == "⚙️ Изменить профиль")
@router.message(Command("edit_profile"))
async def cmd_edit_profile(message: Message):
    user_id = str(message.from_user.id)
    if user_id not in user_data:
        await message.answer("Сначала зарегистрируйтесь с помощью /start")
        return

    await message.answer("⚙️ Что вы хотите изменить?", reply_markup=get_edit_keyboard())


@router.callback_query(F.data == "edit_name")
async def cb_edit_name(call: CallbackQuery, state: FSMContext):
    await state.set_state(UserProfileState.edit_single_name)
    await call.message.answer("✍️ Введите новое имя:")
    await call.answer()

@router.callback_query(F.data == "edit_genre")
async def cb_edit_genre(call: CallbackQuery, state: FSMContext):
    await state.set_state(UserProfileState.edit_single_genre)
    await call.message.answer("✍️ Введите ваш новый любимый жанр:")
    await call.answer()

@router.callback_query(F.data == "edit_book")
async def cb_edit_book(call: CallbackQuery, state: FSMContext):
    await state.set_state(UserProfileState.edit_single_book)
    await call.message.answer("✍️ Введите вашу новую любимую книгу:")
    await call.answer()


@router.message(UserProfileState.edit_single_name)
async def update_single_name(message: Message, state: FSMContext):
    user_data[str(message.from_user.id)]["name"] = message.text.strip()
    save_data()
    await state.clear()
    await message.answer("✅ Имя обновлено!", reply_markup=get_main_keyboard())

@router.message(UserProfileState.edit_single_genre)
async def update_single_genre(message: Message, state: FSMContext):
    user_data[str(message.from_user.id)]["favorite_genre"] = message.text.strip()
    save_data()
    await state.clear()
    await message.answer("✅ Любимый жанр обновлен!", reply_markup=get_main_keyboard())

@router.message(UserProfileState.edit_single_book)
async def update_single_book(message: Message, state: FSMContext):
    user_data[str(message.from_user.id)]["favorite_book"] = message.text.strip()
    save_data()
    await state.clear()
    await message.answer("✅ Любимая книга обновлена!", reply_markup=get_main_keyboard())


# === ЗАПУСК БОТА ===
async def main():
    load_data()
    bot = Bot(token=TOKEN)
    print("Бот успешно запущен!")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")