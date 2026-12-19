import os
import asyncio
import logging
import html

import aiosqlite
from aiohttp import web

from aiogram import Bot, Dispatcher, Router, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from aiogram.fsm.storage.memory import MemoryStorage

# ==========================================
# 👑 PYHOST PREMIUM CONFIG
# ==========================================

TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = {6397224347}

BRAND = "👑 PyHost Premium"

# On Render, point DATA_DIR to your persistent disk mount path (e.g. /data)
DATA_DIR = os.getenv("DATA_DIR", ".")
DB_PATH = os.path.join(DATA_DIR, "pyhost.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")

os.makedirs(UPLOAD_DIR, exist_ok=True)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("PyHost")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN missing in Render Environment")

bot = Bot(
    TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)

dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)


# ==========================================
# 🗄️ DATABASE
# ==========================================

async def db_init():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY,
                name TEXT,
                balance INTEGER DEFAULT 0,
                joined INTEGER
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS projects(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                filename TEXT,
                status TEXT DEFAULT 'uploaded'
            )
        """)

        await db.commit()


async def add_user(user):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT OR IGNORE INTO users(id, name, joined)
            VALUES(?, ?, strftime('%s','now'))
            """,
            (user.id, user.full_name),
        )
        await db.commit()


async def user_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        row = await cur.fetchone()
        return row[0]


async def add_project(uid, filename):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO projects(user_id, filename) VALUES(?, ?)",
            (uid, filename),
        )
        await db.commit()


async def get_projects(uid):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT id, filename, status FROM projects "
            "WHERE user_id=? ORDER BY id DESC LIMIT 20",
            (uid,),
        )
        return await cur.fetchall()


# ==========================================
# 🧰 HELPERS
# ==========================================

async def safe_edit(call: CallbackQuery, text: str, markup=None):
    """Edit a message without crashing on 'message is not modified'."""
    try:
        await call.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise


# ==========================================
# 🎨 PREMIUM KEYBOARDS
# ==========================================

def user_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🚀 Host New Bot", callback_data="host"),
            InlineKeyboardButton(text="📂 My Projects", callback_data="projects"),
        ],
        [
            InlineKeyboardButton(text="💎 Premium Plans", callback_data="plans"),
            InlineKeyboardButton(text="👛 My Wallet", callback_data="wallet"),
        ],
        [
            InlineKeyboardButton(text="🧾 Invoices", callback_data="invoices"),
            InlineKeyboardButton(text="🎧 Support", callback_data="support"),
        ],
    ])


def admin_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👥 Users", callback_data="a_users"),
            InlineKeyboardButton(text="📊 Statistics", callback_data="a_stats"),
        ],
        [
            InlineKeyboardButton(text="📂 Projects", callback_data="a_projects"),
            InlineKeyboardButton(text="💳 Payments", callback_data="a_payments"),
        ],
        [
            InlineKeyboardButton(text="💰 Wallet Control", callback_data="a_wallet"),
            InlineKeyboardButton(text="💎 Plans", callback_data="a_plans"),
        ],
        [
            InlineKeyboardButton(text="📢 Broadcast", callback_data="a_broadcast"),
            InlineKeyboardButton(text="⚙️ Settings", callback_data="a_settings"),
        ],
    ])


# ==========================================
# 🏠 START
# ==========================================

@router.message(CommandStart())
async def start(message: Message):
    await add_user(message.from_user)

    if message.from_user.id in ADMIN_IDS:
        await message.answer(
            "👑 <b>PYHOST PREMIUM ADMIN</b>\n\n"
            "✨ Welcome back, Super Admin!\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "🛡️ Full Control Panel",
            reply_markup=admin_menu(),
        )
    else:
        await message.answer(
            "🌟 <b>WELCOME TO PYHOST PREMIUM</b>\n\n"
            "🚀 Premium Python Bot Hosting\n"
            "💎 Fast & Reliable Platform\n"
            "🔐 Secure Project Management\n\n"
            "Choose your service below 👇",
            reply_markup=user_menu(),
        )


# ==========================================
# 🆔 SHOW MY ID
# ==========================================

@router.message(Command("id"))
async def my_id(message: Message):
    await message.answer(f"🆔 Your Telegram ID: <code>{message.from_user.id}</code>")


# ==========================================
# 👑 ADMIN COMMAND
# ==========================================

@router.message(Command("admin"))
async def admin(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return await message.answer("🚫 Access Denied!")

    await message.answer(
        "👑 <b>SUPER ADMIN CONTROL PANEL</b>",
        reply_markup=admin_menu(),
    )


# ==========================================
# 📊 ADMIN ACTIONS
# ==========================================

@router.callback_query(F.data.startswith("a_"))
async def admin_actions(call: CallbackQuery):
    if call.from_user.id not in ADMIN_IDS:
        return await call.answer("🚫 Unauthorized", show_alert=True)

    action = call.data

    if action == "a_users":
        count = await user_count()
        text = f"👥 Total Registered Users: <b>{count}</b>"

    elif action == "a_stats":
        count = await user_count()
        text = (
            "📊 <b>PLATFORM STATISTICS</b>\n\n"
            f"👥 Users: {count}\n"
            "🖥️ Platform: Render\n"
            "🟢 Telegram Bot: Running"
        )

    elif action == "a_projects":
        text = "📂 Project overview is ready for deployment integration."

    elif action == "a_payments":
        text = "💳 Payment management requires gateway integration."

    elif action == "a_wallet":
        text = "👛 Wallet management panel."

    elif action == "a_plans":
        text = "💎 Starter: ৳50\n🥈 Pro: ৳150\n🥇 Enterprise: ৳450"

    elif action == "a_broadcast":
        text = "📢 Broadcast feature requires message workflow setup."

    else:
        text = "⚙️ Platform Settings"

    await safe_edit(call, text, admin_menu())
    await call.answer()


# ==========================================
# 📤 FILE UPLOAD
# ==========================================

@router.message(F.document)
async def upload_file(message: Message):
    await add_user(message.from_user)

    doc = message.document
    filename = doc.file_name or "unknown"

    if not filename.lower().endswith((".py", ".zip")):
        return await message.answer("❌ Only .py and .zip files are supported.")

    if (doc.file_size or 0) > 10 * 1024 * 1024:
        return await message.answer("❌ Maximum upload size is 10 MB.")

    await message.answer(
        "📤 <b>File Received!</b>\n\n"
        f"📁 File: <code>{html.escape(filename)}</code>\n"
        "⏳ Saving your project..."
    )

    safe_name = f"{message.from_user.id}_{doc.file_unique_id}_{os.path.basename(filename)}"
    path = os.path.join(UPLOAD_DIR, safe_name)

    try:
        await bot.download(doc, destination=path)
        await add_project(message.from_user.id, safe_name)

        await message.answer(
            "✅ <b>Upload Successful!</b>\n\n"
            "📂 Project saved.\n"
            "🚀 Actual deployment requires a configured secure Runner."
        )
    except Exception:
        log.exception("Upload failed")
        await message.answer("❌ Upload failed. Please try again.")


# ==========================================
# 📂 PROJECTS
# ==========================================

@router.callback_query(F.data == "projects")
async def projects(call: CallbackQuery):
    rows = await get_projects(call.from_user.id)

    if not rows:
        text = "📂 <b>MY PROJECTS</b>\n\nNo projects uploaded yet."
    else:
        text = "📂 <b>MY PROJECTS</b>\n\n"
        for pid, filename, status in rows:
            text += (
                f"🆔 {pid}\n"
                f"📁 <code>{html.escape(filename)}</code>\n"
                f"📌 Status: {html.escape(status)}\n\n"
            )

    await safe_edit(call, text, user_menu())
    await call.answer()


# ==========================================
# 💎 USER SERVICES
# ==========================================

@router.callback_query(F.data.in_({
    "host", "plans", "wallet", "invoices", "support"
}))
async def user_services(call: CallbackQuery):
    pages = {
        "host": "🚀 <b>HOST NEW BOT</b>\n\nSend your .py or .zip file here.",
        "plans": (
            "💎 <b>PREMIUM PLANS</b>\n\n"
            "🥉 Starter — ৳50/month\n"
            "🥈 Pro — ৳150/month\n"
            "🥇 Enterprise — ৳450/month"
        ),
        "wallet": "👛 Wallet payment integration is pending.",
        "invoices": "🧾 Your invoice list is empty.",
        "support": "🎧 Contact the administrator for support.",
    }

    await safe_edit(call, pages[call.data], user_menu())
    await call.answer()


# ==========================================
# 🌐 HEALTH SERVER (for Render Web Service)
# ==========================================

async def start_web_server():
    """Render Web Services need an open port. Workers don't set PORT, so skip."""
    port = os.getenv("PORT")
    if not port:
        return None

    async def health(_request):
        return web.Response(text=f"{BRAND} is running")

    app = web.Application()
    app.router.add_get("/", health)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(port))
    await site.start()
    log.info("Health server listening on port %s", port)
    return runner


# ==========================================
# 🚀 START BOT
# ==========================================

async def main():
    await db_init()
    runner = await start_web_server()

    await bot.delete_webhook(drop_pending_updates=True)

    log.info("PyHost Premium Started Successfully")

    try:
        await dp.start_polling(bot)
    finally:
        if runner:
            await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
