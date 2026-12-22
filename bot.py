import asyncio
import logging
import os
from urllib.parse import quote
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
    clean_user = username.strip().lstrip("@")
    clean_id = tg_id.strip()

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    timeout = aiohttp.ClientTimeout(total=10)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            q_id = quote(clean_id, safe="")
            q_user = quote(clean_user, safe="")
            get_url = (
                f"{SUPABASE_URL}/rest/v1/profiles"
                f"?or=(tg_id.eq.{q_id},username.ilike.{q_user})"
                f"&select=id,tg_id,username,balance"
            )
            async with session.get(get_url, headers=headers) as resp:
                if resp.status >= 400:
                    logging.error("Supabase GET %s: %s", resp.status, await resp.text())
                    return False
                rows = await resp.json()

            if not isinstance(rows, list) or not rows:
                insert_url = f"{SUPABASE_URL}/rest/v1/profiles"
                payload = {
                    "tg_id": clean_id,
                    "username": clean_user,
                    "balance": amount,
                }
                async with session.post(insert_url, headers=headers, json=payload) as resp:
                    if resp.status >= 400:
                        logging.error("Supabase POST %s: %s", resp.status, await resp.text())
                        return False
                return True

            row = rows[0]
            new_balance = int(row.get("balance") or 0) + amount
            patch_url = f"{SUPABASE_URL}/rest/v1/profiles?id=eq.{row['id']}"
            patch_payload = {
                "username": row.get("username") or clean_user,
                "balance": new_balance,
                "updated_at": "now()",
            }
            async with session.patch(patch_url, headers=headers, json=patch_payload) as resp:
                if resp.status >= 400:
                    logging.error("Supabase PATCH %s: %s", resp.status, await resp.text())
                    return False
        return True
    except Exception as exc:
        logging.error("Supabase error: %s", exc)
        return False


async def send_topup_confirm(chat_id: int, username: str, tg_id: str, amount: int) -> None:
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="Подтвердить",
            callback_data=f"topup_ok:{username}:{tg_id}:{amount}",
        )
    ]])
    await bot.send_message(
        chat_id=chat_id,
        text=(
            f"Пополнение на сайт {SITE_URL}\n"
            f"Аккаунт: @{username} (ID: {tg_id})\n"
            f"Вы подтверждаете покупку {amount} ★?"
        ),
        reply_markup=kb,
    )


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
            await send_topup_confirm(message.chat.id, site_username, site_tg_id, amount)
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
            await call.message.edit_text(
                f"Ошибка записи профиля @{site_username} / {site_tg_id} в Supabase. Проверь логи Render."
            )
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
            await message.answer("Оплата прошла, но ошибка записи в базу. Напиши админу.")


def cors_headers() -> dict:
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }


async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="OK", headers=cors_headers())


async def handle_options(request: web.Request) -> web.Response:
    return web.Response(status=204, headers=cors_headers())


async def handle_topup_request(request: web.Request) -> web.Response:
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "bad_json"}, status=400, headers=cors_headers())

    username = str(data.get("username", "")).strip().lstrip("@")
    tg_id = str(data.get("tg_id", "")).strip()
    try:
        amount = int(data.get("amount", 0))
    except (TypeError, ValueError):
        amount = 0

    if not username or not tg_id.isdigit() or amount < 10:
        return web.json_response({"ok": False, "error": "invalid_params"}, status=400, headers=cors_headers())

    target_chat_id = ADMIN_ID if tg_id == str(ADMIN_ID) else int(tg_id)

    try:
        await send_topup_confirm(target_chat_id, username, tg_id, amount)
    except Exception as exc:
        logging.error("Send confirm failed: %s", exc)
        return web.json_response(
            {"ok": False, "error": "bot_blocked_or_not_started"},
            status=400,
            headers=cors_headers(),
        )

    return web.json_response({"ok": True}, headers=cors_headers())


async def start_http_server():
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_options("/topup-request", handle_options)
    app.router.add_post("/topup-request", handle_topup_request)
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
    await start_http_server()
    await polling_loop()


if __name__ == "__main__":
    asyncio.run(main())
