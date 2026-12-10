import logging
import json
import random
from telegram import Update, ReplyKeyboardMarkup, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# Словарь для хранения активных игровых сессий
game = {}

FILE_NAME = "players.json"

def save_data(data):
    """Сохранение данных в JSON-файл"""
    with open(FILE_NAME, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_data():
    """Безопасная загрузка данных из JSON-файла"""
    try:
        with open(FILE_NAME, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    
players = load_data()

GAME_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🎮 Новая игра"]
    ],
    resize_keyboard=True
)

async def setup_commands(application: Application):
    commands = [
        BotCommand("start", "Запустить бота"),
        BotCommand("game", "Сыграть в 'Угадай число'"),
        BotCommand("help", "Инструкция к игре"),
        BotCommand("lead", "Топ игроков"),
        BotCommand("fame", "Зал славы"),
    ]
    await application.bot.set_my_commands(commands)

def get_or_create_player(user_id: int, name: str) -> dict:
    str_user_id = str(user_id)  # Приведение к строке решает проблему с JSON
    if str_user_id not in players:
        players[str_user_id] = {
            "name": name,
            "wins": 0,
            "best": None
        }
    else:
        players[str_user_id]["name"] = name
    return players[str_user_id]

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    get_or_create_player(user_id, user_name)
    save_data(players)

    welcome_text = (
        f"Привет, {user_name}! 👋\n\n"
        "Я бот для игры в **'Угадай число'**.\n"
        "Нажми кнопку ниже или напиши /game, чтобы начать!"
    )
    await update.message.reply_text(
        welcome_text, 
        reply_markup=GAME_KEYBOARD,
        parse_mode="Markdown"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "🎲 **Правила игры:**\n\n"
        "1. Я загадываю число от 1 до 100.\n"
        "2. Ты отправляешь мне варианты.\n"
        "3. Я отвечаю «больше» или «меньше», пока ты не угадаешь!\n\n"
        "🏆 **Команды статистики:**\n"
        "/lead — Лидерборд по победам\n"
        "/fame — Зал славы (для игроков с 3+ победами)"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")

async def start_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    get_or_create_player(user_id, user_name)
    save_data(players)

    secret = random.randint(1, 100)
    game[user_id] = secret
    game[f"{user_id}_attempts"] = 0
    
    await update.message.reply_text("Я загадала число от 1 до 100. Угадай! 🎲")

async def leadboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not players:
        await update.message.reply_text("В эту игру еще никто не играл")
        return

    items = list(players.items())
    items.sort(key=lambda pair: pair[1]["wins"], reverse=True)
    top_players = items[:5]

    lines = ["🏆 **Топ игроков:**\n"]
    for place, (uid, p_data) in enumerate(top_players, start=1):
        best_str = f"{p_data['best']} попыток" if p_data['best'] is not None else "нет"
        lines.append(
            f"{place}. {p_data['name']}\n"
            f"   Побед: {p_data['wins']} | Лучший результат: {best_str}\n"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def hall_fame_com(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not players:
        await update.message.reply_text("В эту игру еще никто не играл")
        return

    hall_of_fame = [p for p in players.values() if p["wins"] >= 3]

    if not hall_of_fame:
        await update.message.reply_text("Чтобы войти в этот зал, нужно победить минимум 3 раза 🎖️")
        return

    lines = ["🌟 **Зал славы:**\n"]
    for p_data in hall_of_fame:
        lines.append(f"⭐ {p_data['name']} — побед: {p_data['wins']} (рекорд: {p_data['best']} попыток)")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def handle_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    text = update.message.text

    if text == "🎮 Новая игра":
        await start_game(update, context)
        return

    if user_id not in game:
        await update.message.reply_text(
            "Игра ещё не началась! Нажми «🎮 Новая игра» или напиши /game",
            reply_markup=GAME_KEYBOARD
        )
        return
        
    if not text.isdigit():
        await update.message.reply_text("Это не числооо, попробуй еще раз")
        return

    attempts_key = f"{user_id}_attempts"
    game[attempts_key] = game.get(attempts_key, 0) + 1
    attempts = game[attempts_key]

    guess = int(text)
    secret = game[user_id]

    if guess < secret:
        await update.message.reply_text("больше ⬆️")
    elif guess > secret:
        await update.message.reply_text("меньше ⬇️")
    else:
        # Логика победы и запись результатов
        p = get_or_create_player(user_id, user_name)
        p["wins"] += 1
        
        if p["best"] is None or attempts < p["best"]:
            p["best"] = attempts
        
        win_text = (
            f"🎉 **ДАААА! Ты угадал(а) число!** Это было число **{secret}**\n\n"
            f"👤 **Игрок:** {p['name']}\n" 
            f"🏆 **Всего побед:** {p['wins']}\n"
            f"🎯 **Попыток в этой игре:** {attempts}\n" 
            f"⚡ **Рекорд (мин. попыток):** {p['best']}\n\n"
            f"Хочешь сыграть ещё? Жми кнопку ниже!"
        )

        await update.message.reply_text(
            win_text, 
            reply_markup=GAME_KEYBOARD, 
            parse_mode="Markdown"
        )
        
        # Запись в файл при победе
        save_data(players)
        
        del game[user_id]
        if attempts_key in game:
            del game[attempts_key]

def main():
    TOKEN = "8886812288:AAELC9KYA5jMPiDwuGdPBHo6ifOE9uW40-o"

    app = Application.builder().token(TOKEN).post_init(setup_commands).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("game", start_game))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("lead", leadboard))
    app.add_handler(CommandHandler("fame", hall_fame_com))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_game))

    print("Игровой бот успешно запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()