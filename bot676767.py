import logging
import requests
from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

# Вставьте сюда токен от @BotFather в кавычках, например: "123456789:AAH..."
BOT_TOKEN = "9244337308:AAEp4Od7azWph62xTmEt2RJ0Hb51_9dwGjk"

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🌤 Погода (Алматы)", "🌤 Погода (Астана)"],
        ["😂 Шутка", "ℹ️ Помощь"],
    ],
    resize_keyboard=True,
)


def get_coordinates(city: str) -> tuple[float, float, str] | None:
    """Находит координаты (lat, lon) и название города через Open-Meteo Geocoding."""
    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city, "count": 1, "language": "ru", "format": "json"}

    response = requests.get(geo_url, params=params, timeout=5)
    response.raise_for_status()

    data = response.json()
    results = data.get("results")
    if not results:
        return None

    item = results[0]
    return float(item["latitude"]), float(item["longitude"]), str(item.get("name", city))


def get_weather(city: str = "Алматы") -> str:
    city = city.strip()
    if not city:
        return "Укажите город. Пример: /weather Алматы"

    try:
        coords = get_coordinates(city)
        if coords is None:
            return f"Город «{city}» не найден (404)."

        lat, lon, resolved_name = coords
        weather_url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m",
        }

        response = requests.get(weather_url, params=params, timeout=5)

        if response.status_code == 200:
            data = response.json()
            temp = data["current"]["temperature_2m"]
            return f"Сейчас в городе {resolved_name}: {temp}°C"

        if response.status_code == 404:
            return f"Данные по городу «{city}» не найдены (404)."

        if response.status_code == 429:
            return "Слишком много запросов к сервису погоды (429). Подождите немного."

        if 500 <= response.status_code < 600:
            return f"Сервер погоды временно недоступен ({response.status_code}). Попробуйте позже."

        return f"Сервер погоды вернул код {response.status_code}."

    except requests.exceptions.Timeout:
        return "Сервер погоды слишком долго отвечает (timeout). Попробуйте ещё раз."

    except requests.exceptions.RequestException:
        return "Ошибка сети или соединения с сервисом погоды."

    except (KeyError, TypeError, ValueError):
        return "Сервис погоды вернул неожиданный формат данных."

    except Exception:
        logger.exception("Непредвиденная ошибка в get_weather")
        return "Произошла ошибка, но бот продолжает работать."

FALLBACK_JOKES = [
    ("Почему программисты путают Хэллоуин и Рождество?", "Потому что Oct 31 == Dec 25."),
    ("Сколько нужно программистов, чтобы вкрутить лампочку?", "Ни одного, это аппаратная проблема."),
]

def get_joke() -> str:
    url = "https://official-joke-api.appspot.com/random_joke"

    try:
        response = requests.get(url, timeout=5)

        if response.status_code == 200:
            data = response.json()
            setup = str(data["setup"])
            punchline = str(data["punchline"])
            return f"{setup}\n\n{punchline}"

        if response.status_code == 404:
            return "Сервис шуток не найден (404)."

        if response.status_code == 429:
            return "Слишком много запросов к сервису шуток (429)."

        if 500 <= response.status_code < 600:
            return f"Сервер шуток сейчас лежит ({response.status_code}). Попробуйте позже."

        return f"Сервис шуток вернул код {response.status_code}."

    except requests.exceptions.Timeout:
        return "Сервер шуток слишком долго отвечает (timeout). Попробуйте ещё раз."

    except requests.exceptions.RequestException:
        return "Ошибка сети или соединения с сервисом шуток."

    except (KeyError, TypeError, ValueError):
        return "Сервис шуток вернул некорректные данные."

    except Exception:
        logger.exception("Непредвиденная ошибка в get_joke")
        return "Не удалось получить шутку, но бот продолжает работать."


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    text = (
        "Привет! Я бот погоды и шуток.\n\n"
        "Команды:\n"
        "• /weather [город] — узнать температуру (по умолчанию Алматы)\n"
        "• /joke — случайная шутка\n"
        "• /help — справка"
    )
    await update.message.reply_text(text, reply_markup=KEYBOARD)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    text = (
        "Как пользоваться:\n"
        "1. Напишите /weather или /weather Астана\n"
        "2. Напишите /joke для получения шутки\n"
        "3. Либо нажмите кнопку внизу экрана"
    )
    await update.message.reply_text(text, reply_markup=KEYBOARD)


async def weather_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    city = " ".join(context.args) if context.args else "Алматы"
    answer = get_weather(city)
    await update.message.reply_text(answer, reply_markup=KEYBOARD)


async def joke_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    answer = get_joke()
    await update.message.reply_text(answer, reply_markup=KEYBOARD)


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    msg = update.message.text.strip()

    if msg == "🌤 Погода (Алматы)":
        await update.message.reply_text(get_weather("Алматы"), reply_markup=KEYBOARD)
    elif msg == "🌤 Погода (Астана)":
        await update.message.reply_text(get_weather("Астана"), reply_markup=KEYBOARD)
    elif msg == "😂 Шутка":
        await update.message.reply_text(get_joke(), reply_markup=KEYBOARD)
    elif msg == "ℹ️ Помощь":
        await help_cmd(update, context)
    else:
        await update.message.reply_text(
            "Используйте /weather <город>, /joke или кнопки ниже.",
            reply_markup=KEYBOARD,
        )


def main() -> None:
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN":
        print("ОШИБКА: укажите реальный BOT_TOKEN от @BotFather в коде!")
        return

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("weather", weather_cmd))
    app.add_handler(CommandHandler("joke", joke_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, button_handler))

    print("Успешно запущен...")
    app.run_polling()


if __name__ == "__main__":
    main()