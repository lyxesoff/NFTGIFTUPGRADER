import asyncio
import logging
import os
import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
SUPABASE_URL = os.environ["SUPABASE_URL"].strip().rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"].strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "5125109958").strip())
SITE_URL = "https://mywolfclan.online"
PORT = int(os.environ.get("PORT", "10000"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def add_balance(username: str, tg_id: str, amount: int) -> bool:
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    timeout = aiohttp.ClientTimeout(total=10)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            url = (
                f"{SUPABASE_URL}/rest/v1/profiles"
                f"?or=(tg_id.eq.{tg_id},username.eq.{username})&select=id,balance"
            )
            async with session.get(url, headers=headers) as resp:
                if resp.status >= 400:
                    logging.error("Supabase GET %s: %s", resp.status, await resp.text())
                    return False
                data = await resp.json()

            if not isinstance(data, list) or not data:
                return False

            profile = data[0]
            new_balance = int(profile.get("balance") or 0) + amount
            patch_url = f"{SUPABASE_URL}/rest/v1/profiles?id=eq.{profile['id']}"
            async with session.patch(patch_url, headers=headers, json={"balance": new_balance}) as resp:
                if resp.status >= 400:
                    logging.error("Supabase PATCH %s: %s", resp.status, await resp.text())
                    return False
        return True
    except Exception as exc:
        logging.error("Supabase error: %s", exc)
        return False


@dp.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject):
    raw = (command.args or "").strip()
    if raw.startswith("topup_"):
        parts = raw[6:].rsplit("_", 2)
        if len(parts) == 3:
            site_username, site_tg_id, amount_str = parts
            try:
                amount = max(10, int(amount_str))
            except ValueError:
                await message.answer("Неверная сумма.")
                return

            kb = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(
                    text="Подтвердить",
                    callback_data=f"topup_ok:{site_username}:{site_tg_id}:{amount}",
                )
            ]])
            await message.answer(
                f"Пополнение на сайт {SITE_URL}\n"
                f"Аккаунт: @{site_username} (ID: {site_tg_id})\n"
                f"Вы подтверждаете покупку {amount} ★?",
                reply_markup=kb,
            )
            return

    await message.answer("Бот онлайн.")


@dp.callback_query(F.data.startswith("topup_ok:"))
async def on_confirm(call: CallbackQuery):
    _, site_username, site_tg_id, amount_str = call.data.split(":")
    amount = int(amount_str)

    if call.from_user.id == ADMIN_ID:
        ok = await add_balance(site_username, site_tg_id, amount)
        if ok:
            await call.message.edit_text(f"Админ: начислено +{amount} ★ для @{site_username}.")
        else:
            await call.message.edit_text(f"Не нашёл профиль @{site_username} / {site_tg_id} в Supabase.")
        await call.answer()
        return

    await call.bot.send_invoice(
        chat_id=call.from_user.id,
        title=f"Пополнение {amount} ★",
        description=f"Пополнение на {SITE_URL} для @{site_username}",
        payload=f"pay:{site_username}:{site_tg_id}:{amount}",
        currency="XTR",
        prices=[LabeledPrice(label=f"{amount} Stars", amount=amount)],
    )
    await call.answer()


@dp.pre_checkout_query()
async def on_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)


@dp.message(F.successful_payment)
async def on_paid(message: Message):
    payload = message.successful_payment.invoice_payload
    if payload.startswith("pay:"):
        _, site_username, site_tg_id, amount_str = payload.split(":")
        amount = int(amount_str)
        ok = await add_balance(site_username, site_tg_id, amount)
        if ok:
            await message.answer(f"Оплата прошла! Начислено +{amount} ★ для @{site_username}.")
        else:
            await message.answer("Оплата прошла, но профиль не найден в базе. Напиши админу.")


async def start_health_server():
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logging.info("HTTP server listening on 0.0.0.0:%s", PORT)


async def polling_loop():
    while True:
        try:
            await bot.delete_webhook(drop_pending_updates=True)
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
        except Exception as exc:
            logging.error("Polling error: %s", exc)
            await asyncio.sleep(5)


async def main():
    await start_health_server()
    await polling_loop()


if __name__ == "__main__":
    asyncio.run(main())
