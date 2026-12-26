"""
Telegram-бот для круглосуточной работы на Render.com (бесплатный тариф).

Особенности:
- Polling Telegram запускается в отдельном потоке (daemon).
- Параллельно Flask-сервер слушает порт и отвечает на health-check,
  чтобы Render считал сервис "живым".
- Каждый день в 08:00 (Europe/Moscow) планировщик APScheduler отправляет
  случайное романтичное сообщение одному человеку — Насте (NASTYA_ID).
- Токен читается из переменной окружения BOT_TOKEN (не хранится в коде!).
"""

import os
import random
import threading
import time

import telebot
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from flask import Flask

# ============================================================
# Токен берётся из переменной окружения BOT_TOKEN.
# Локально (PowerShell):      $env:BOT_TOKEN="ваш_токен"
# На Render.com:              Environment -> BOT_TOKEN
# ============================================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

if not BOT_TOKEN:
    raise SystemExit(
        "ОШИБКА: не задана переменная окружения BOT_TOKEN!\n"
        "Локально в PowerShell выполните:  $env:BOT_TOKEN=\"ваш_токен\"\n"
        "На Render.com добавьте её в Environment Variables."
    )

bot = telebot.TeleBot(BOT_TOKEN)

# Единственный получатель утренних сообщений — Настя
NASTYA_ID = 1306544057

# ------------------- Утренние сообщения для Насти (15 шт.) -------------------

MORNING_MESSAGES = [
    "Доброе утро, Настюша! Ты самая прекрасная девушка в этом мире. "
    "Я тебя очень сильно люблю ❤️",

    "Доброе утро, моя любимая! Пусть этот день будет таким же чудесным, "
    "как твоя улыбка 😘",

    "С добрым утром, Настенька! Просыпайся солнышком — сегодня мир снова "
    "будет немного лучше, потому что в нём есть ты ☀️",

    "Доброе утро, моё счастье! Спасибо, что ты есть: с тобой каждое утро "
    "добрее, а каждый день светлее 💖",

    "Просыпайся, красавица! Сегодня отличный день, чтобы покорить мир — "
    "а я всегда рядом, чтобы поддержать 🌸",

    "Доброе утро, Настюша! Знаешь, что я подумал первым делом сегодня? "
    "О тебе. Как и всегда 💭❤️",

    "С добрым утром, любимая! Пусть кофе будет крепким, настроение — "
    "прекрасным, а вечером я расскажу, как сильно по тебе скучал ☕💕",

    "Доброе утро, моя хорошая! Сегодня я проснулся с мыслью, что ты — "
    "лучшее, что случилось со мной. Пусть твой день будет таким же тёплым, "
    "как мои объятия 🤗❤️",

    "Утро доброе, Настенька! Ты — моя первая мысль после пробуждения и "
    "последняя перед сном. Хорошего тебе дня, родная 🌹",

    "С пробуждением, солнышко! Пусть сегодня всё складывается легко, "
    "а улыбка не сходит с твоего лица. Я мысленно рядом 💫",

    "Доброе утро, любимая! Хочу, чтобы ты знала: каждый день с тобой — "
    "это подарок. Наслаждайся сегодняшним днём 🎁💕",

    "Просыпайся, моя радость! Пусть этот день принесёт тебе что-то "
    "приятное, а я буду ждать вечера, чтобы услышать твой голос 🥰",

    "Доброе утро, моя нежность! Ты — как тёплый лучик света в моей жизни. "
    "Пусть день будет добрым и светлым ✨",

    "С добрым утром, Настюша! Я уже скучаю. Пусть сегодня тебе всё "
    "удаётся, а настроение будет отличным 🍀💖",

    "Доброе утро, моя девочка! Пусть сегодняшний день будет полон "
    "маленьких радостей, а вечером я напомню, как сильно тебя люблю 🌙❤️",
]

# ------------------------- Хендлеры бота -------------------------

@bot.message_handler(commands=["start"])
def handle_start(message):
    """Приветствует пользователя. Утренние сообщения идут только Насте."""
    if message.chat.id == NASTYA_ID:
        bot.reply_to(
            message,
            "Привет, Настюша! Я буду присылать тебе доброе утро "
            "каждый день в 08:00 💕",
        )
    else:
        bot.reply_to(
            message,
            "Привет! Этот бот создан для одного особенного человека 😉",
        )


@bot.message_handler(commands=["health"])
def handle_health(message):
    """Команда /health в чате — проверка, что бот жив."""
    bot.reply_to(message, "Я на связи! ✅")


# ------------------- Утренняя рассылка (APScheduler) -------------------

def send_morning_message():
    """Отправляет случайное утреннее сообщение только Насте (NASTYA_ID)."""
    text = random.choice(MORNING_MESSAGES)
    try:
        bot.send_message(NASTYA_ID, text)
        print(f"[SCHEDULER] Утреннее сообщение отправлено: {NASTYA_ID}", flush=True)
    except Exception as e:
        print(f"[SCHEDULER] Ошибка отправки: {e}", flush=True)


def start_scheduler():
    """Запускает планировщик: каждый день в 08:00 по Москве."""
    scheduler = BackgroundScheduler(timezone="Europe/Moscow")
    scheduler.add_job(
        send_morning_message,
        CronTrigger(hour=8, minute=0, timezone="Europe/Moscow"),
        id="morning_message",
        # если сервис "проспал" момент отправки — отправит в течение часа
        misfire_grace_time=3600,
    )
    scheduler.start()
    print("[SCHEDULER] Запущен: ежедневно в 08:00 (Europe/Moscow)", flush=True)


# --------------------- Flask-сервер (health-check) ---------------------

app = Flask(__name__)


@app.route("/", methods=["GET", "HEAD"])
def index():
    """Главная страница — по ней будет пинговать UptimeRobot."""
    return "Бот работает! ✅", 200


@app.route("/health", methods=["GET", "HEAD"])
def health():
    """Health-check эндпоинт для Render."""
    return {"status": "ok"}, 200


# --------------------------- Запуск ---------------------------

def run_bot_polling():
    """Бесконечный polling Telegram в отдельном потоке."""
    print("[BOT] Polling запущен...", flush=True)
    while True:
        try:
            bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except Exception as e:
            error_text = str(e)
            if "409" in error_text or "Conflict" in error_text:
                print(
                    "[BOT][WARNING] 409 Conflict: похоже, старый экземпляр "
                    "бота ещё работает (деплой). Ждём 20 секунд и пробуем "
                    "снова...",
                    flush=True,
                )
                time.sleep(20)
            else:
                print(
                    f"[BOT][WARNING] Ошибка polling: {e}. "
                    "Повтор через 10 секунд...",
                    flush=True,
                )
                time.sleep(10)


if __name__ == "__main__":
    # 1. Планировщик утренних сообщений (08:00 Europe/Moscow)
    start_scheduler()

    # 2. Поток с ботом: daemon=True — завершится вместе с процессом
    bot_thread = threading.Thread(target=run_bot_polling, daemon=True)
    bot_thread.start()

    # Flask обязан слушать порт — Render требует открытый порт для web-сервиса.
    port = int(os.environ.get("PORT", 5000))
    print(f"[WEB] Flask слушает порт {port}...", flush=True)
    app.run(host="0.0.0.0", port=port, threaded=True)
