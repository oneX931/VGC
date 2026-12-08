import json
import os
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
NAMES = ("site", "services", "extras", "faq", "reviews")
PAGES = (
    ("home", "/", "Главная"),
    ("services", "/services", "Услуги"),
    ("faq", "/faq", "Популярные вопросы"),
    ("reviews", "/reviews", "Отзывы"),
)
PHONE = re.compile(r"^\+?[\d\s()\-]{7,20}$")

env_file = BASE / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip())

app = Flask(__name__)
last_sent = {}


@app.context_processor
def flags():
    return {"demo": app.config.get("DEMO", False)}


def load(name):
    try:
        return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise RuntimeError(f"Ошибка в файле data/{name}.json: {error}") from error


def render(template, key, bg, title, *names):
    context = {name: load(name) for name in ("site",) + names}
    return render_template(template, pages=PAGES, key=key, bg=bg, title=title, **context)


@app.route("/")
def home():
    return render("index.html", "home", "hero.jpg", "Главная")


@app.route("/request")
def request_page():
    return render("request.html", "request", "request.jpg", "Оставить заявку")


@app.route("/services")
def services():
    return render("services.html", "services", "services.jpg", "Услуги", "services", "extras")


@app.route("/faq")
def faq():
    return render("faq.html", "faq", "faq.jpg", "Популярные вопросы", "faq")


@app.route("/reviews")
def reviews():
    return render("reviews.html", "reviews", "reviews.jpg", "Отзывы", "reviews")


@app.errorhandler(404)
def not_found(error):
    return render("404.html", "", "services.jpg", "Страница не найдена"), 404


def telegram(method, payload=None):
    url = f"https://api.telegram.org/bot{os.environ.get('TELEGRAM_TOKEN', '')}/{method}"
    body = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read())


def find_chat():
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if chat:
        return chat
    for update in reversed(telegram("getUpdates").get("result", [])):
        for kind in ("message", "my_chat_member", "channel_post"):
            if kind in update:
                chat = str(update[kind]["chat"]["id"])
                os.environ["TELEGRAM_CHAT_ID"] = chat
                print(f"Чат найден. Впишите в .env: TELEGRAM_CHAT_ID={chat}")
                return chat
    return None


@app.post("/api/request")
def send_request():
    data = request.get_json(silent=True) or {}
    if data.get("website"):
        return jsonify(ok=True)
    name = str(data.get("name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    digits = sum(char.isdigit() for char in phone)
    if not 2 <= len(name) <= 60 or not PHONE.match(phone) or not 7 <= digits <= 15:
        return jsonify(ok=False, error="Проверьте имя и номер телефона."), 400
    ip = (request.headers.get("X-Forwarded-For") or request.remote_addr or "").split(",")[0].strip()
    if time.time() - last_sent.get(ip, 0) < 30:
        return jsonify(ok=False, error="Заявка уже отправлена. Подождите немного."), 429
    now = datetime.now(timezone(timedelta(hours=3))).strftime("%d.%m.%Y %H:%M")
    try:
        chat = find_chat()
        if not chat:
            raise RuntimeError("Чат не найден: добавьте бота в чат и напишите там /start")
        telegram("sendMessage", {"chat_id": chat, "text": f"Новая заявка\nИмя: {name}\nТелефон: {phone}\nВремя: {now}"})
    except Exception as error:
        print(f"Ошибка отправки в Telegram: {error}")
        return jsonify(ok=False, error="Не удалось отправить заявку. Позвоните нам по телефону."), 502
    last_sent[ip] = time.time()
    return jsonify(ok=True)


if __name__ == "__main__":
    for name in NAMES:
        load(name)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
