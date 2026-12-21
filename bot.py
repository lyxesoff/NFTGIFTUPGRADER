import asyncio
import os
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiohttp import ClientSession, web

BOT_TOKEN = os.getenv("BOT_TOKEN", "9080894769:AAFQEmTUyDqTRD7LPd2OZltXbWmBx8UUTLQ")
ADMIN_ID = int(os.getenv("ADMIN_ID", "5125109958"))
PORT = int(os.getenv("PORT", "8080"))

SUPABASE_URL = os.getenv("SUPABASE_URL", "https://vmvtbjfzdckeqlxszutq.supabase.co").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "sb_publishable_fHvtt5FPQjzUyCEQu-0zUw_sw8SXuOz")

RIG_STATE = {
    "scope": "none",               # none | self | all
    "mode": "normal",              # normal | rig_win | rig_loss | cap_expensive
    "expensive_threshold": 1000,
    "visual_cap_pct": 75.0,
}

router = Router()


def sb_headers() -> dict:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


async def load_rig_from_supabase() -> None:
    if not SUPABASE_URL or not SUPABASE_KEY:
        return
    url = f"{SUPABASE_URL}/rest/v1/rig_settings?id=eq.1&select=scope,mode,expensive_threshold,visual_cap_pct"
    try:
        async with ClientSession() as session:
            async with session.get(url, headers=sb_headers(), timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data:
                        row = data[0]
                        RIG_STATE["scope"] = row.get("scope", "none")
                        RIG_STATE["mode"] = row.get("mode", "normal")
                        RIG_STATE["expensive_threshold"] = int(row.get("expensive_threshold", 1000))
                        RIG_STATE["visual_cap_pct"] = float(row.get("visual_cap_pct", 75.0))
    except Exception as e:
        print(f"[Supabase load error] {e}")


async def save_rig_to_supabase() -> None:
    if not SUPABASE_URL or not SUPABASE_KEY:
        return
    url = f"{SUPABASE_URL}/rest/v1/rig_settings?id=eq.1"
    payload = {
        "scope": RIG_STATE["scope"],
        "mode": RIG_STATE["mode"],
        "expensive_threshold": RIG_STATE["expensive_threshold"],
        "visual_cap_pct": RIG_STATE["visual_cap_pct"],
    }
    try:
        async with ClientSession() as session:
            async with session.patch(url, headers=sb_headers(), json=payload, timeout=10) as resp:
                if resp.status >= 400:
                    text = await resp.text()
                    print(f"[Supabase save error] {resp.status}: {text}")
    except Exception as e:
        print(f"[Supabase save error] {e}")


def admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Кому: Только себе", callback_data="rig_scope:self"),
            InlineKeyboardButton(text="Кому: Всем", callback_data="rig_scope:all"),
        ],
        [
            InlineKeyboardButton(text="✅ Обычный", callback_data="rig_mode:normal"),
            InlineKeyboardButton(text="📈 Подкрут +", callback_data="rig_mode:rig_win"),
        ],
        [
            InlineKeyboardButton(text="🚫 Вообще не падает", callback_data="rig_mode:rig_loss"),
            InlineKeyboardButton(text="💎 Резать 1000+", callback_data="rig_mode:cap_expensive"),
        ],
        [InlineKeyboardButton(text="🔄 Сбросить (OFF)", callback_data="rig_mode:off")],
    ])


def panel_text() -> str:
    return (
        "⚙️ <b>Админ-панель подкрута</b> (Supabase sync)\n"
        f"Кому: <code>{RIG_STATE['scope']}</code>\n"
        f"Режим: <code>{RIG_STATE['mode']}</code>\n"
        f"Порог дорогих NFT: <code>{RIG_STATE['expensive_threshold']} ⭐</code>"
    )


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    await load_rig_from_supabase()
    await message.answer(panel_text(), reply_markup=admin_kb(), parse_mode="HTML")


@router.callback_query(F.data.startswith("rig_scope:"))
async def cb_scope(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return await call.answer("Нет доступа", show_alert=True)
    RIG_STATE["scope"] = call.data.split(":", 1)[1]
    await save_rig_to_supabase()
    await call.message.edit_text(panel_text(), reply_markup=admin_kb(), parse_mode="HTML")
    await call.answer("Сохранено в Supabase")


@router.callback_query(F.data.startswith("rig_mode:"))
async def cb_mode(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return await call.answer("Нет доступа", show_alert=True)
    mode = call.data.split(":", 1)[1]
    if mode == "off":
        RIG_STATE["scope"] = "none"
        RIG_STATE["mode"] = "normal"
    else:
        RIG_STATE["mode"] = mode
        if RIG_STATE["scope"] == "none":
            RIG_STATE["scope"] = "self"
    await save_rig_to_supabase()
    await call.message.edit_text(panel_text(), reply_markup=admin_kb(), parse_mode="HTML")
    await call.answer("Сохранено в Supabase")


@router.callback_query(F.data.startswith("ok_") | F.data.startswith("no_"))
async def cb_topup(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return await call.answer("Нет доступа", show_alert=True)
    await call.answer("Решение зафиксировано", show_alert=False)
    await call.message.edit_reply_markup(reply_markup=None)


async def rig_status_handler(request: web.Request) -> web.Response:
    headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=headers)
    await load_rig_from_supabase()
    return web.json_response(RIG_STATE, headers=headers)


async def main():
    await load_rig_from_supabase()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    app = web.Application()
    app.router.add_route("GET", "/rig-status", rig_status_handler)
    app.router.add_route("OPTIONS", "/rig-status", rig_status_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
