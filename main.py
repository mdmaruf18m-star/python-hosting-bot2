import hmac
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Header, HTTPException
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Update,
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

TOKEN = os.environ["BOT_TOKEN"]
SECRET = os.environ["WEBHOOK_SECRET"]
BASE_URL = (
    os.getenv("BASE_URL") or os.getenv("RENDER_EXTERNAL_URL", "")
).rstrip("/")

bot = Bot(token=TOKEN)
dp = Dispatcher()

keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="💰 Balance"),
         KeyboardButton(text="📥 Deposit")],
        [KeyboardButton(text="📤 Withdraw"),
         KeyboardButton(text="📞 Support")]
    ],
    resize_keyboard=True
)

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "🎉 Welcome to Payment Bot!\n\n"
        "নিচের Menu থেকে একটি অপশন নির্বাচন করুন।",
        reply_markup=keyboard
    )

@dp.message(F.text == "💰 Balance")
async def balance(message: Message):
    await message.answer("💰 Balance: Demo account")

@dp.message(F.text == "📥 Deposit")
async def deposit(message: Message):
    await message.answer("📥 Deposit system coming soon.")

@dp.message(F.text == "📤 Withdraw")
async def withdraw(message: Message):
    await message.answer("📤 Withdraw system coming soon.")

@dp.message(F.text == "📞 Support")
async def support(message: Message):
    await message.answer("📞 Contact: @YourSupport")

@dp.message()
async def other(message: Message):
    await message.answer("Menu ব্যবহার করতে /start চাপুন।")

@asynccontextmanager
async def lifespan(app: FastAPI):
    if BASE_URL:
        await bot.set_webhook(
            f"{BASE_URL}/webhook",
            secret_token=SECRET,
            drop_pending_updates=True,
            allowed_updates=dp.resolve_used_update_types(),
        )
    yield
    await bot.session.close()

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def home():
    return {"status": "Bot is running"}

@app.post("/webhook")
async def webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str = Header(default="")
):
    if not hmac.compare_digest(x_telegram_bot_api_secret_token, SECRET):
        raise HTTPException(status_code=403)

    data = await request.json()
    update = Update.model_validate(
        data, context={"bot": bot}
    )
    await dp.feed_update(bot, update)
    return {"ok": True}
