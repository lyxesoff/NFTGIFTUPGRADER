import asyncio
import os
import aiohttp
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

BOT_TOKEN = os.environ["BOT_TOKEN"]
SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"]
ADMIN_TG_ID = int(os.environ.get("ADMIN_ID", "5125109958"))
SITE_URL = "https://mywolfclan.online"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def add_balance_in_supabase(username: str, tg_id: str, amount: int) -> None:
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    async with aiohttp.ClientSession() as session:
        url = f"{SUPABASE_URL}/rest/v1/profiles?or=(tg_id.eq.{tg_id},username.eq.{username})&select=id,balance"
        async with session.get(url, headers=headers) as resp:
            if resp.status >= 400:
                return
            rows = await resp.json()
        if not isinstance(rows, list) or not rows:
            return
        row = rows[0]
        new_balance = int(row.get("balance") or 0) + amount
        patch_url = f"{SUPABASE_URL}/rest/v1/profiles?id=eq.{row['id']}"
        async with session.patch(patch_url, headers=headers, json={"balance": new_balance}):
            pass


@dp.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject):
    raw = command.args or ""
    if raw.startswith("topup_"):
        rest = raw[6:]
        parts = rest.rsplit("_", 2)
        if len(parts) == 3:
            site_username, site_tg_id, amount_str = parts
            try:
                amount = max(10, int(amount_str))
            except ValueError:
                await message.answer("Некорректная сумма пополнения.")
                return
            kb = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(
                    text="Подтвердить",
                    callback_data=f"confirm_topup:{site_username}:{site_tg_id}:{amount}",
                )
            ]])
            text = (
                f"Пополнение на сайт {SITE_URL}\n"
                f"Аккаунт: @{site_username} (ID: {site_tg_id})\n"
                f"Вы подтверждаете покупку {amount} ★?"
            )
            await message.answer(text, reply_markup=kb)
            return
    await message.answer("Бот готов.")


@dp.callback_query(F.data.startswith("confirm_topup:"))
async def confirm_topup(call: CallbackQuery):
    _, site_username, site_tg_id, amount_str = call.data.split(":")
    amount = int(amount_str)

    if call.from_user.id == ADMIN_TG_ID:
        await add_balance_in_supabase(site_username, site_tg_id, amount)
        await call.message.edit_text(f"Админ-пополнение подтверждено: +{amount} ★ для @{site_username}.")
        await call.answer("Начислено бесплатно")
        return

    await call.bot.send_invoice(
        chat_id=call.from_user.id,
        title=f"Пополнение {amount} ★",
        description=f"Пополнение на сайт {SITE_URL} для @{site_username}",
        payload=f"stars:{site_username}:{site_tg_id}:{amount}",
        currency="XTR",
        prices=[LabeledPrice(label=f"{amount} Stars", amount=amount)],
    )
    await call.answer()


@dp.pre_checkout_query()
async def pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)


@dp.message(F.successful_payment)
async def on_paid_stars(message: Message):
    payload = message.successful_payment.invoice_payload
    if payload.startswith("stars:"):
        _, site_username, site_tg_id, amount_str = payload.split(":")
        await add_balance_in_supabase(site_username, site_tg_id, int(amount_str))
        await message.answer(f"Оплата прошла! Начислено +{amount_str} ★ для @{site_username}.")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
