import logging
import random
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# База данных шуток и советов по категориям
JOKES_DB = {
    "random": [
        "— Чем отличается программист от интроверта?\n— Интроверт смотрит на свои ботинки, когда говорит с вами, а программист — на ваши.",
        "— Как зовут кота, который умеет пользоваться компьютером?\n— Кот-паскаль!",
        "Вчера удалил из друзей человека, который написал 'попробывать'. На душе стало так лехко!",
        "Колобок повесился. Буратино утонул.",
    ],
    "joke_day": "🌟 <b>Шутка дня:</b>\n\n— Дорогой, у меня для тебя две новости: хорошая и плохая.\n— Начни с хорошей!\n— Подушка безопасности сработала отлично!",
    "dark": [
        "— Папа, а почему бабушка бегает по полю зигзагами?\n— Кому бабушка, а кому — замена мишени!",
        "Пришел, увидел, нагадил. (с) Голубь.",
        "Клуб оптимистов был закрыт из-за отсутствия перспектив.",
    ],
    "mems": [
        "Когда нашел решение бага спустя 8 часов гугления, а это была опечатка в имени переменной 🫠",
        "Я: *планирую лечь спать пораньше*\nМой мозг в 3 часа ночи: 'А что если динозавры вымерли, потому что их не пустили на Ковчег за плохое поведение?' 🦖",
        "Ничто так не украшает вечер, как осознание того, что завтра воскресенье!",
    ],
    "puns": [
        "Заходит как-то улитка в бар... а бармен ему и говорит: 'У нас для улиток вход воспрещен!'. И вышвырнул её. Через пару лет улитка возвращается и спрашивает: 'И за что ты меня выбросил?'",
        "Встречаются два электрика: — Ну что, разрядим обстановку?",
        "Какая любимая еда у строителей? — Котлеты по-киевски на растворе!",
    ],
    "tips": [
        "💡 <b>Совет дня:</b> Пейте больше воды и не забывайте делать перерывы при работе за компьютером!",
        "💡 <b>Совет дня:</b> Если код работает с первого раза — проверьте, тот ли файл вы запустили.",
        "💡 <b>Совет дня:</b> Никогда не откладывайте на завтра то, что можно сделать послезавтра!",
        "💡 <b>Совет дня:</b> Улыбнитесь! Это раздражает ваших врагов и поднимает настроение друзьям."
    ]
}

# Постоянная Reply-клавиатура (внизу экрана)
# Включает категории шуток + новые кнопки ['Совет дня', 'Шутка дня', 'О боте']
MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["Совет дня", "Шутка дня", "О боте"],
        ["😂 Случайная шутка", "🤣 Черный юмор"],
        ["🐱 Мемы", "🎭 Каламбуры", "ℹ️ Помощь"]
    ],
    resize_keyboard=True
)

# Inline-клавиатура под сообщением /start
INLINE_START_KEYBOARD = InlineKeyboardMarkup([
    [InlineKeyboardButton("ℹ️ О боте", callback_data="inline_about")],
    [InlineKeyboardButton("🌟 Шутка дня", callback_data="inline_joke_day")],
    [InlineKeyboardButton("👩‍💻 Автор", callback_data="inline_author")]
])

# Функция регистрации меню команд в Telegram
async def setup_commands(application: Application):
    commands = [
        BotCommand("start", "Запустить бота и показать меню"),
        BotCommand("help", "Показать список команд"),
        BotCommand("joke", "Случайная шутка"),
        BotCommand("joke_day", "Шутка дня"),
        BotCommand("random", "Случайная категория"),
        BotCommand("about", "Информация о боте"),
    ]
    await application.bot.set_my_commands(commands)

# Команда /start
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_name = update.effective_user.first_name
    welcome_text = (
        f"Привет, {user_name}! 👋\n\n"
        "Я — бот-юморист! Моя главная задача — поднимать тебе настроение. "
        "Я знаю сотни шуток, мемов, каламбуров и полезных советов.\n\n"
        "Воспользуйся меню внизу экрана или кнопками под сообщением!"
    )
    # Отправляем сообщение с Inline-кнопками и устанавливаем постоянную Reply-клавиатуру
    await update.message.reply_text(
        welcome_text, 
        reply_markup=MAIN_KEYBOARD
    )
    await update.message.reply_text(
        "Быстрый выбор:",
        reply_markup=INLINE_START_KEYBOARD
    )

# Команда /help
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "📜 <b>Список доступных команд:</b>\n\n"
        "/start — Перезапустить бота и показать меню\n"
        "/help — Показать это справочное сообщение\n"
        "/joke — Получить случайную шутку\n"
        "/joke_day — Узнать 'Шутку дня'\n"
        "/random — Случайная категория шуток\n"
        "/about — Информация о боте\n\n"
        "Вы также можете нажимать на кнопки клавиатуры!"
    )
    await update.message.reply_text(help_text, parse_mode="HTML")

# Команда /joke
async def joke_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    joke = random.choice(JOKES_DB["random"])
    await update.message.reply_text(joke)

# Команда /joke_day
async def joke_day_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(JOKES_DB["joke_day"], parse_mode="HTML")

# Команда /random
async def random_category_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    categories = ["random", "dark", "mems", "puns"]
    chosen_cat = random.choice(categories)
    joke = random.choice(JOKES_DB[chosen_cat])
    await update.message.reply_text(f"🎲 <b>Случайная категория:</b>\n\n{joke}", parse_mode="HTML")

# Команда /about
async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    about_text = (
        "🤖 <b>О боте:</b>\n\n"
        "Версия: 1.0\n"
        "Библиотека: <code>python-telegram-bot v20+</code>\n"
        "Создан специально для того, чтобы ваш день проходил с улыбкой! 😊"
    )
    await update.message.reply_text(about_text, parse_mode="HTML")

# Обработчик нажатий на Inline-кнопки под сообщениями
async def inline_button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "inline_about":
        await about_command(update, context)
    elif query.data == "inline_joke_day":
        await joke_day_command(update, context)
    elif query.data == "inline_author":
        author_text = "👩‍💻 <b>Автор бота:</b> Жансая"
        await query.message.reply_text(author_text, parse_mode="HTML")

# Обработчик Reply-кнопок (нижняя постоянная клавиатура)
# Разные ответы реализованы через условия if / elif / else
async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    # Запрошенные кнопки с разным ответом через if/elif/else
    if text == "Совет дня":
        tip = random.choice(JOKES_DB["tips"])
        await update.message.reply_text(tip, parse_mode="HTML")
        
    elif text == "Шутка дня":
        await joke_day_command(update, context)
        
    elif text == "О боте":
        await about_command(update, context)
        
    # Категории шуток из прошлых версий
    elif text == "😂 Случайная шутка":
        await joke_command(update, context)
        
    elif text == "🤣 Черный юмор":
        joke = random.choice(JOKES_DB["dark"])
        await update.message.reply_text(joke)
        
    elif text == "🐱 Мемы":
        joke = random.choice(JOKES_DB["mems"])
        await update.message.reply_text(joke)
        
    elif text == "🎭 Каламбуры":
        joke = random.choice(JOKES_DB["puns"])
        await update.message.reply_text(joke)
        
    elif text == "ℹ️ Помощь":
        await help_command(update, context)
        
    else:
        # Ответ по умолчанию, если отправлен неизвестный текст
        await update.message.reply_text("Я не знаю такой команды. Воспользуйтесь кнопками внизу!")

def main():
    TOKEN = "8828450442:AAF0rW9VLkZmWJZyY5p5BDrDsSDFqkyWB-Q"

    app = Application.builder().token(TOKEN).post_init(setup_commands).build()

    # 1. Регистрация команд
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("joke", joke_command))
    app.add_handler(CommandHandler("joke_day", joke_day_command))
    app.add_handler(CommandHandler("random", random_category_command))
    app.add_handler(CommandHandler("about", about_command))

    # 2. Регистрация Inline-кнопок
    app.add_handler(CallbackQueryHandler(inline_button_handler))

    # 3. Регистрация текстовых сообщений (Reply-кнопки)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_buttons))

    print("Бот успешно запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()