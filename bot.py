import asyncio
import json
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

# Настройки (лучше задать BOT_TOKEN в Environment Variables на Render)
BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA")
ADMIN_ID = int(os.getenv("ADMIN_ID", "5125109958"))
START_COUNT = 238
DATA_FILE = "participants.json"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"users": {}}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def join_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎉 Принять участие", callback_data="join_raffle")]
        ]
    )


@dp.message(Command("start"))
async def cmd_start(message: Message):
    data = load_data()
    uid = str(message.from_user.id)

    if uid in data["users"]:
        num = data["users"][uid]["num"]
        await message.answer(
            f"✅ Ты уже участвуешь в розыгрыше!\n"
            f"Твой номер: <b>#{num}</b>\n\n"
            f"Удачи! 🍀",
            parse_mode="HTML",
        )
        return

    current_total = START_COUNT + len(data["users"])
    await message.answer(
        f"🎁 <b>Розыгрыш запущен!</b>\n\n"
        f"Сейчас участников: <b>{current_total}</b>\n"
        f"Жми кнопку ниже, чтобы забрать свой номер 👇",
        reply_markup=join_keyboard(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "join_raffle")
async def on_join(callback: CallbackQuery):
    data = load_data()
    user = callback.from_user
    uid = str(user.id)

    if uid in data["users"]:
        num = data["users"][uid]["num"]
        await callback.answer(f"Ты уже участвуешь! Твой номер: #{num}", show_alert=True)
        return

    # Первый реальный участник получит номер 239
    new_num = START_COUNT + len(data["users"]) + 1
    username = f"@{user.username}" if user.username else "без юзернейма"

    data["users"][uid] = {
        "num": new_num,
        "username": username,
        "name": user.full_name,
    }
    save_data(data)

    await callback.message.edit_text(
        f"🎉 <b>Поздравляю! Ты {new_num} участник!</b>\n\n"
        f"Твой номер закреплён за тобой.\n"
        f"Удачи в розыгрыше! 🍀",
        parse_mode="HTML",
    )
    await callback.answer(f"Готово! Ты #{new_num} участник 🎉")

    # Уведомление именно тебе (5125109958)
    try:
        await bot.send_message(
            ADMIN_ID,
            f"🆕 <b>Новый участник розыгрыша!</b>\n"
            f"Номер: <b>#{new_num}</b>\n"
            f"Имя: {user.full_name}\n"
            f"Юзер: {username}\n"
            f"ID: <code>{user.id}</code>\n"
            f"Всего реальных: <b>{len(data['users'])}</b>",
            parse_mode="HTML",
        )
    except Exception as e:
        print(f"Не удалось отправить админу: {e}")


@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    data = load_data()
    real_count = len(data["users"])
    total_count = START_COUNT + real_count

    last_users = list(data["users"].values())[-10:]
    lines = [f"#{u['num']} — {u['name']} ({u['username']})" for u in last_users]
    text_list = "\n".join(lines) if lines else "Пока никого нет"

    await message.answer(
        f"📊 <b>Статистика розыгрыша</b>\n"
        f"Стартовое число: {START_COUNT}\n"
        f"Реальных участников: <b>{real_count}</b>\n"
        f"Итоговый номер сейчас: <b>{total_count}</b>\n\n"
        f"<b>Последние участники:</b>\n{text_list}",
        parse_mode="HTML",
    )


async def handle_health(request):
    return web.Response(text="Bot is running")


async def start_webserver():
    app = web.Application()
    app.router.add_get("/", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    await start_webserver()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
