import asyncio
import json
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    LabeledPrice,
    PreCheckoutQuery,
)

# Настройки (лучше задать BOT_TOKEN в Environment Variables на Render)
BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA")
ADMIN_ID = int(os.getenv("ADMIN_ID", "5125109958"))
START_COUNT = 238  # стартовое число; если 2 уже есть, можно поменять на 240 или сделать /setcount 240
ENTRY_PRICE_STARS = 15
DATA_FILE = "participants.json"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if "offset" not in data:
                data["offset"] = START_COUNT
            return data
    return {"users": {}, "offset": START_COUNT}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def join_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"⭐ Участвовать ({ENTRY_PRICE_STARS} ⭐)", callback_data="pay_raffle")]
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

    current_total = data["offset"] + len(data["users"])
    await message.answer(
        f"🎁 <b>Розыгрыш NFT-подарков!</b>\n\n"
        f"Всего: <b>20 NFT</b>\n"
        f"Сейчас участников: <b>{current_total}</b>\n"
        f"Вход: <b>{ENTRY_PRICE_STARS} ⭐</b> (анти-бот защита)\n\n"
        f"Жми кнопку ниже, чтобы оплатить и забрать свой номер 👇",
        reply_markup=join_keyboard(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "pay_raffle")
async def on_pay_click(callback: CallbackQuery):
    data = load_data()
    uid = str(callback.from_user.id)

    if uid in data["users"]:
        num = data["users"][uid]["num"]
        await callback.answer(f"Ты уже участвуешь! Твой номер: #{num}", show_alert=True)
        return

    await callback.answer()

    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title="Участие в розыгрыше NFT",
        description=f"Анти-бот защита — вход {ENTRY_PRICE_STARS} ⭐. После оплаты ты получишь свой номер участника.",
        payload=f"raffle_entry_{uid}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="Вход в розыгрыш", amount=ENTRY_PRICE_STARS)],
    )


@dp.pre_checkout_query()
async def on_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    data = load_data()
    uid = str(pre_checkout_query.from_user.id)

    if uid in data["users"]:
        await pre_checkout_query.answer(
            ok=False,
            error_message="Ты уже участвуешь в розыгрыше!",
        )
        return

    await pre_checkout_query.answer(ok=True)


@dp.message(F.successful_payment)
async def on_successful_payment(message: Message):
    payment = message.successful_payment
    if not payment.invoice_payload.startswith("raffle_entry_"):
        return

    data = load_data()
    user = message.from_user
    uid = str(user.id)

    if uid in data["users"]:
        num = data["users"][uid]["num"]
        await message.answer(
            f"✅ Ты уже участвуешь в розыгрыше! Твой номер: <b>#{num}</b>",
            parse_mode="HTML",
        )
        return

    new_num = data["offset"] + len(data["users"]) + 1
    username = f"@{user.username}" if user.username else "без юзернейма"

    data["users"][uid] = {
        "num": new_num,
        "username": username,
        "name": user.full_name,
        "stars": payment.total_amount,
    }
    save_data(data)

    await message.answer(
        f"🎉 <b>Оплата прошла успешно! Ты {new_num} участник!</b>\n\n"
        f"Твой номер закреплён за тобой.\n"
        f"Удачи в розыгрыше! 🍀",
        parse_mode="HTML",
    )

    try:
        await bot.send_message(
            ADMIN_ID,
            f"💰 <b>Новый оплаченный участник!</b>\n"
            f"Номер: <b>#{new_num}</b>\n"
            f"Оплатил: <b>{payment.total_amount} ⭐</b>\n"
            f"Имя: {user.full_name}\n"
            f"Юзер: {username}\n"
            f"ID: <code>{user.id}</code>\n"
            f"Реальных в текущей базе: <b>{len(data['users'])}</b>",
            parse_mode="HTML",
        )
    except Exception as e:
        print(f"Не удалось отправить админу: {e}")


@dp.message(Command("setcount"))
async def cmd_setcount(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Используй: <code>/setcount 240</code>", parse_mode="HTML")
        return
    data = load_data()
    data["offset"] = int(parts[1]) - len(data["users"])
    save_data(data)
    await message.answer(
        f"✅ Готово! Текущий счётчик выставлен на <b>{parts[1]}</b>.\n"
        f"Следующий участник получит номер <b>#{int(parts[1]) + 1}</b>.",
        parse_mode="HTML",
    )


@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    data = load_data()
    real_count = len(data["users"])
    total_count = data["offset"] + real_count

    last_users = list(data["users"].values())[-10:]
    lines = [f"#{u['num']} — {u['name']} ({u['username']})" for u in last_users]
    text_list = "\n".join(lines) if lines else "Пока никого нет"

    await message.answer(
        f"📊 <b>Статистика розыгрыша</b>\n"
        f"Базовый оффсет: {data['offset']}\n"
        f"Реальных (после последнего деплоя): <b>{real_count}</b>\n"
        f"Итоговый номер сейчас: <b>{total_count}</b>\n\n"
        f"<b>Последние участники:</b>\n{text_list}\n\n"
        f"Чтобы поправить счётчик: <code>/setcount 240</code>",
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
