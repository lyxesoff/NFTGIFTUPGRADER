import asyncio
import os
import random
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA").strip()
MIN_DEPOSIT = int(os.getenv("MIN_DEPOSIT", "100"))
PORT = int(os.getenv("PORT", "10000"))

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения")

# Промокоды: код -> бонус звёзд
PROMO_CODES: dict[str, int] = {
    "VIP100": 100,
    "LUXURY777": 777,
    "START50": 50,
}

# Дорогой каталог NFT
NFT_CATALOG: dict[str, dict] = {
    "obsidian_signet": {"name": "Obsidian Signet", "value": 80, "rarity": "Rare"},
    "royal_vault": {"name": "Royal Vault Key", "value": 220, "rarity": "Epic"},
    "aurelia_chronograph": {"name": "Aurelia Chronograph", "value": 550, "rarity": "Legendary"},
    "sovereign_monolith": {"name": "Sovereign Monolith", "value": 1400, "rarity": "Mythic"},
}

# Кейсы (цена в звёздах и дропы: (nft_id, вес))
CASES: dict[str, dict] = {
    "black_card": {
        "title": "🖤 Black Card Case",
        "price": 150,
        "drops": [
            ("obsidian_signet", 52),
            ("royal_vault", 30),
            ("aurelia_chronograph", 14),
            ("sovereign_monolith", 4),
        ],
    },
    "imperial_vault": {
        "title": "👑 Imperial Vault Case",
        "price": 500,
        "drops": [
            ("obsidian_signet", 20),
            ("royal_vault", 38),
            ("aurelia_chronograph", 28),
            ("sovereign_monolith", 14),
        ],
    },
}

# Хранилище в памяти (для продакшена лучше вынести в БД / Supabase)
# user_id -> {
#   "stars": int,
#   "inventory": list[str],
#   "used_promos": set[str],
#   "referrer_id": int | None,
#   "referrals": list[int],
#   "referral_earned": int,
#   "upgrade_source_idx": int | None,
# }
USERS: dict[int, dict] = {}


class UserStates(StatesGroup):
    waiting_promo = State()


def get_user(user_id: int) -> dict:
    if user_id not in USERS:
        USERS[user_id] = {
            "stars": 0,
            "inventory": [],
            "used_promos": set(),
            "referrer_id": None,
            "referrals": [],
            "referral_earned": 0,
            "upgrade_source_idx": None,
        }
    return USERS[user_id]


def pick_weighted(weights: list[tuple[str, int]]) -> str:
    total = sum(w for _, w in weights)
    roll = random.uniform(0, total)
    upto = 0.0
    for item_id, weight in weights:
        upto += weight
        if roll <= upto:
            return item_id
    return weights[-1][0]


def calc_upgrade_chance(source_val: int, target_val: int) -> float:
    if target_val <= 0:
        return 0.0
    # Базовый шанс с 5% маржой дома, зажат в диапазоне [5.0%, 85.0%]
    raw = (source_val / target_val) * 95.0
    return round(max(5.0, min(85.0, raw)), 1)


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📦 Кейсы", callback_data="menu:cases"),
                InlineKeyboardButton(text="⚡ Апгрейдер", callback_data="menu:upgrader"),
            ],
            [
                InlineKeyboardButton(text="💎 Пополнить ⭐", callback_data="menu:deposit"),
                InlineKeyboardButton(text="👑 Профиль", callback_data="menu:profile"),
            ],
        ]
    )


def back_to_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="menu:main")]
        ]
    )


def render_profile_text(message_user_id: int, username: str | None) -> str:
    u = get_user(message_user_id)
    inv_value = sum(NFT_CATALOG[item]["value"] for item in u["inventory"] if item in NFT_CATALOG)
    handle = f"@{username}" if username else "Без тега"
    return (
        "👑 <b>PRIVATE VAULT // ПРОФИЛЬ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"🪪 <b>Аккаунт:</b> {handle} (<code>{message_user_id}</code>)\n"
        f"⭐ <b>Твои звёзды:</b> <code>{u['stars']}</code>\n"
        f"👜 <b>Предметов в инвентаре:</b> <code>{len(u['inventory'])}</code> (оценка: <code>{inv_value}</code> ⭐)\n"
        f"🤝 <b>Рефералов:</b> <code>{len(u['referrals'])}</code> (заработано с них: <code>{u['referral_earned']}</code> ⭐)\n"
        "━━━━━━━━━━━━━━━━━━━━"
    )


def profile_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👜 Мой инвентарь", callback_data="prof:inv")],
            [
                InlineKeyboardButton(text="🎟 Ввести промокод", callback_data="prof:promo"),
                InlineKeyboardButton(text="🔗 Рефералы", callback_data="prof:ref"),
            ],
            [InlineKeyboardButton(text="💎 Пополнить (от 100 ⭐)", callback_data="menu:deposit")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="menu:main")],
        ]
    )


def deposit_kb() -> InlineKeyboardMarkup:
    amounts = [100, 250, 500, 1000]
    rows = []
    for amt in amounts:
        if amt >= MIN_DEPOSIT:
            rows.append(
                [InlineKeyboardButton(text=f"⭐ Пополнить {amt} звёзд", callback_data=f"pay:{amt}")]
            )
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cases_kb() -> InlineKeyboardMarkup:
    rows = []
    for key, case in CASES.items():
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{case['title']} — {case['price']} ⭐",
                    callback_data=f"open_case:{key}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_or_edit(target: Message | CallbackQuery, text: str, kb: InlineKeyboardMarkup):
    if isinstance(target, CallbackQuery):
        try:
            await target.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
        except Exception:
            await target.message.answer(text, reply_markup=kb, parse_mode="HTML")
        await target.answer()
    else:
        await target.answer(text, reply_markup=kb, parse_mode="HTML")


async def register_handlers(dp: Dispatcher, bot: Bot):
    @dp.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext):
        await state.clear()
        uid = message.from_user.id
        u = get_user(uid)

        # Обработка реферальной ссылки: /start ref_123456
        args = (message.text or "").split(maxsplit=1)
        if len(args) == 2 and args[1].startswith("ref_"):
            try:
                ref_id = int(args[1].replace("ref_", "", 1))
                if ref_id != uid and u["referrer_id"] is None and ref_id in USERS:
                    u["referrer_id"] = ref_id
                    USERS[ref_id]["referrals"].append(uid)
            except ValueError:
                pass

        text = (
            "✨ <b>LUXURY NFT LOUNGE</b> ✨\n"
            "<i>Эксклюзивные кейсы, дерзкий апгрейдер и моментальные звёзды.</i>\n\n"
            f"⭐ Баланс: <b>{u['stars']}</b> | 👜 Предметов: <b>{len(u['inventory'])}</b>\n"
            f"💎 Минимальное пополнение: <b>{MIN_DEPOSIT} ⭐</b>"
        )
        await message.answer(text, reply_markup=main_menu_kb(), parse_mode="HTML")

    @dp.callback_query(F.data == "menu:main")
    async def cb_main(call: CallbackQuery, state: FSMContext):
        await state.clear()
        uid = call.from_user.id
        u = get_user(uid)
        text = (
            "✨ <b>LUXURY NFT LOUNGE</b> ✨\n\n"
            f"⭐ Баланс: <b>{u['stars']}</b> | 👜 Предметов: <b>{len(u['inventory'])}</b>"
        )
        await send_or_edit(call, text, main_menu_kb())

    # --- ПРОФИЛЬ ---
    @dp.callback_query(F.data == "menu:profile")
    async def cb_profile(call: CallbackQuery, state: FSMContext):
        await state.clear()
        text = render_profile_text(call.from_user.id, call.from_user.username)
        await send_or_edit(call, text, profile_kb())

    @dp.callback_query(F.data == "prof:inv")
    async def cb_inventory(call: CallbackQuery):
        uid = call.from_user.id
        u = get_user(uid)
        if not u["inventory"]:
            await send_or_edit(
                call,
                "👜 <b>Твой инвентарь пуст</b>\n\nОткрой кейс или загляни в апгрейдер.",
                profile_kb(),
            )
            return

        lines = ["👜 <b>ТВОЙ ИНВЕНТАРЬ</b>\n"]
        buttons = []
        for idx, item_id in enumerate(u["inventory"]):
            item = NFT_CATALOG[item_id]
            sell_price = max(1, int(item["value"] * 0.8))
            lines.append(
                f"{idx + 1}. <b>{item['name']}</b> [{item['rarity']}] — <code>{item['value']}</code> ⭐"
            )
            buttons.append(
                [
                    InlineKeyboardButton(
                        text=f"💸 Продать #{idx + 1} ({item['name']}) за {sell_price} ⭐",
                        callback_data=f"sell:{idx}",
                    )
                ]
            )
        buttons.append([InlineKeyboardButton(text="⬅️ Назад в профиль", callback_data="menu:profile")])
        await send_or_edit(call, "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=buttons))

    @dp.callback_query(F.data.startswith("sell:"))
    async def cb_sell_item(call: CallbackQuery):
        uid = call.from_user.id
        u = get_user(uid)
        try:
            idx = int(call.data.split(":", 1)[1])
        except ValueError:
            await call.answer("Ошибка индекса", show_alert=True)
            return

        if idx < 0 or idx >= len(u["inventory"]):
            await call.answer("Предмет уже продан или перемещён", show_alert=True)
            return

        item_id = u["inventory"].pop(idx)
        item = NFT_CATALOG[item_id]
        sell_price = max(1, int(item["value"] * 0.8))
        u["stars"] += sell_price
        await call.answer(f"Продано: {item['name']} (+{sell_price} ⭐)", show_alert=True)
        await cb_inventory(call)

    @dp.callback_query(F.data == "prof:promo")
    async def cb_promo_start(call: CallbackQuery, state: FSMContext):
        await state.set_state(UserStates.waiting_promo)
        await send_or_edit(
            call,
            "🎟 <b>АКТИВАЦИЯ ПРОМОКОДА</b>\n\nОтправь промокод следующим сообщением:",
            InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="✖️ Отмена", callback_data="menu:profile")]
                ]
            ),
        )

    @dp.message(UserStates.waiting_promo)
    async def process_promo(message: Message, state: FSMContext):
        code = (message.text or "").strip().upper()
        uid = message.from_user.id
        u = get_user(uid)
        await state.clear()

        if code not in PROMO_CODES:
            await message.answer(
                "❌ Неверный промокод.",
                reply_markup=profile_kb(),
                parse_mode="HTML",
            )
            return

        if code in u["used_promos"]:
            await message.answer(
                "⚠️ Ты уже активировал этот промокод ранее.",
                reply_markup=profile_kb(),
                parse_mode="HTML",
            )
            return

        bonus = PROMO_CODES[code]
        u["used_promos"].add(code)
        u["stars"] += bonus
        await message.answer(
            f"🎉 Промокод <code>{code}</code> активирован! Начислено <b>+{bonus} ⭐</b>.",
            reply_markup=profile_kb(),
            parse_mode="HTML",
        )

    @dp.callback_query(F.data == "prof:ref")
    async def cb_referrals(call: CallbackQuery):
        uid = call.from_user.id
        u = get_user(uid)
        me = await bot.get_me()
        ref_link = f"https://t.me/{me.username}?start=ref_{uid}"
        text = (
            "🔗 <b>РЕФЕРАЛЬНАЯ СИСТЕМА</b>\n\n"
            f"Твоя ссылка:\n<code>{ref_link}</code>\n\n"
            f"👥 Приглашено игроков: <b>{len(u['referrals'])}</b>\n"
            f"⭐ Заработано бонусов: <b>{u['referral_earned']}</b>\n"
            "<i>Пригласитель получает 10% от пополнений реферала в звёздах.</i>"
        )
        await send_or_edit(call, text, profile_kb())

    # --- ДОНАТ (МИНИМАЛКА 100 ЗВЁЗД) ---
    @dp.callback_query(F.data == "menu:deposit")
    async def cb_deposit_menu(call: CallbackQuery):
        text = (
            "💎 <b>ПОПОЛНЕНИЕ БАЛАНСА (TELEGRAM STARS)</b>\n\n"
            f"Минимальная сумма пополнения — <b>{MIN_DEPOSIT} ⭐</b>.\n"
            "Выбери пакет звёзд ниже:"
        )
        await send_or_edit(call, text, deposit_kb())

    @dp.callback_query(F.data.startswith("pay:"))
    async def cb_send_invoice(call: CallbackQuery):
        try:
            amount = int(call.data.split(":", 1)[1])
        except ValueError:
            await call.answer("Некорректная сумма", show_alert=True)
            return

        if amount < MIN_DEPOSIT:
            await call.answer(
                f"Минимальное пополнение — {MIN_DEPOSIT} звёзд!",
                show_alert=True,
            )
            return

        await call.answer()
        await bot.send_invoice(
            chat_id=call.message.chat.id,
            title=f"Пополнение на {amount} ⭐",
            description=f"Зачисление {amount} звёзд на баланс в LUXURY NFT LOUNGE",
            payload=f"stars_deposit:{amount}",
            currency="XTR",
            prices=[LabeledPrice(label=f"{amount} Stars", amount=amount)],
        )

    @dp.pre_checkout_query()
    async def on_pre_checkout(pre_checkout_query: PreCheckoutQuery):
        payload = pre_checkout_query.invoice_payload or ""
        if payload.startswith("stars_deposit:"):
            try:
                amount = int(payload.split(":", 1)[1])
                if amount >= MIN_DEPOSIT:
                    await pre_checkout_query.answer(ok=True)
                    return
            except ValueError:
                pass
        await pre_checkout_query.answer(
            ok=False,
            error_message=f"Сумма должна быть не меньше {MIN_DEPOSIT} звёзд.",
        )

    @dp.message(F.successful_payment)
    async def on_successful_payment(message: Message):
        sp = message.successful_payment
        amount = int(sp.total_amount)
        uid = message.from_user.id
        u = get_user(uid)
        u["stars"] += amount

        # Реферальный бонус 10% пригласившему
        ref_id = u.get("referrer_id")
        if ref_id and ref_id in USERS:
            ref_bonus = max(1, amount // 10)
            USERS[ref_id]["stars"] += ref_bonus
            USERS[ref_id]["referral_earned"] += ref_bonus

        await message.answer(
            f"✅ Оплата прошла! Начислено <b>+{amount} ⭐</b>.\n"
            f"Текущий баланс: <b>{u['stars']} ⭐</b>",
            reply_markup=main_menu_kb(),
            parse_mode="HTML",
        )

    # --- КЕЙСЫ ---
    @dp.callback_query(F.data == "menu:cases")
    async def cb_cases(call: CallbackQuery):
        u = get_user(call.from_user.id)
        text = (
            "📦 <b>ВИТРИНА ПРЕМИУМ-КЕЙСОВ</b>\n"
            f"Твой баланс: <b>{u['stars']} ⭐</b>\n\n"
            "Выбери кейс для открытия:"
        )
        await send_or_edit(call, text, cases_kb())

    @dp.callback_query(F.data.startswith("open_case:"))
    async def cb_open_case(call: CallbackQuery):
        case_key = call.data.split(":", 1)[1]
        case = CASES.get(case_key)
        if not case:
            await call.answer("Кейс не найден", show_alert=True)
            return

        uid = call.from_user.id
        u = get_user(uid)
        price = case["price"]

        if u["stars"] < price:
            await call.answer(
                f"Недостаточно звёзд! Нужно {price} ⭐, у тебя {u['stars']} ⭐.",
                show_alert=True,
            )
            return

        u["stars"] -= price
        won_id = pick_weighted(case["drops"])
        won_item = NFT_CATALOG[won_id]
        u["inventory"].append(won_id)

        text = (
            f"🎰 <b>{case['title']}</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"✨ Тебе выпал: <b>{won_item['name']}</b>\n"
            f"🏅 Редкость: <b>{won_item['rarity']}</b>\n"
            f"💎 Оценка: <code>{won_item['value']}</code> ⭐\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"Остаток баланса: <b>{u['stars']} ⭐</b>"
        )
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=f"🔁 Открыть ещё ({price} ⭐)",
                        callback_data=f"open_case:{case_key}",
                    )
                ],
                [
                    InlineKeyboardButton(text="👜 Инвентарь", callback_data="prof:inv"),
                    InlineKeyboardButton(text="⬅️ К кейсам", callback_data="menu:cases"),
                ],
            ]
        )
        await send_or_edit(call, text, kb)

    # --- АПГРЕЙДЕР ---
    @dp.callback_query(F.data == "menu:upgrader")
    async def cb_upgrader_start(call: CallbackQuery):
        uid = call.from_user.id
        u = get_user(uid)
        u["upgrade_source_idx"] = None

        if not u["inventory"]:
            await send_or_edit(
                call,
                "⚡ <b>АПГРЕЙДЕР</b>\n\n"
                "У тебя нет предметов в инвентаре для апгрейда. Сначала открой кейс!",
                back_to_menu_kb(),
            )
            return

        lines = [
            "⚡ <b>АПГРЕЙДЕР // ШАГ 1 ИЗ 2</b>\n",
            "Выбери предмет из инвентаря, который пойдёт в апгрейд:\n",
        ]
        buttons = []
        for idx, item_id in enumerate(u["inventory"]):
            item = NFT_CATALOG[item_id]
            lines.append(f"{idx + 1}. <b>{item['name']}</b> — <code>{item['value']}</code> ⭐")
            buttons.append(
                [
                    InlineKeyboardButton(
                        text=f"Выбрать #{idx + 1}: {item['name']} ({item['value']} ⭐)",
                        callback_data=f"upg_src:{idx}",
                    )
                ]
            )
        buttons.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="menu:main")])
        await send_or_edit(call, "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=buttons))

    @dp.callback_query(F.data.startswith("upg_src:"))
    async def cb_upgrader_pick_target(call: CallbackQuery):
        uid = call.from_user.id
        u = get_user(uid)
        try:
            idx = int(call.data.split(":", 1)[1])
        except ValueError:
            await call.answer("Ошибка", show_alert=True)
            return

        if idx < 0 or idx >= len(u["inventory"]):
            await call.answer("Предмет недоступен", show_alert=True)
            return

        src_id = u["inventory"][idx]
        src_item = NFT_CATALOG[src_id]
        u["upgrade_source_idx"] = idx

        targets = [
            (tid, tdata)
            for tid, tdata in NFT_CATALOG.items()
            if tdata["value"] > src_item["value"]
        ]
        if not targets:
            await send_or_edit(
                call,
                f"👑 <b>{src_item['name']}</b> уже максимального уровня в каталоге!",
                back_to_menu_kb(),
            )
            return

        lines = [
            "⚡ <b>АПГРЕЙДЕР // ШАГ 2 ИЗ 2</b>\n",
            f"Исходный NFT: <b>{src_item['name']}</b> (<code>{src_item['value']}</code> ⭐)\n",
            "Выбери цель и шанс успеха:\n",
        ]
        buttons = []
        for tid, tdata in targets:
            chance = calc_upgrade_chance(src_item["value"], tdata["value"])
            lines.append(
                f"• <b>{tdata['name']}</b> [{tdata['rarity']}] — <code>{tdata['value']}</code> ⭐ | Шанс: <b>{chance}%</b>"
            )
            buttons.append(
                [
                    InlineKeyboardButton(
                        text=f"🎯 {tdata['name']} ({chance}%)",
                        callback_data=f"upg_go:{tid}",
                    )
                ]
            )
        buttons.append([InlineKeyboardButton(text="⬅️ Назад к выбору NFT", callback_data="menu:upgrader")])
        await send_or_edit(call, "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=buttons))

    @dp.callback_query(F.data.startswith("upg_go:"))
    async def cb_upgrader_execute(call: CallbackQuery):
        uid = call.from_user.id
        u = get_user(uid)
        idx = u.get("upgrade_source_idx")
        target_id = call.data.split(":", 1)[1]

        if idx is None or idx < 0 or idx >= len(u["inventory"]) or target_id not in NFT_CATALOG:
            await call.answer("Сессия апгрейда устарела, выбери заново", show_alert=True)
            await cb_upgrader_start(call)
            return

        src_id = u["inventory"][idx]
        src_item = NFT_CATALOG[src_id]
        target_item = NFT_CATALOG[target_id]
        chance = calc_upgrade_chance(src_item["value"], target_item["value"])

        # Списываем исходный предмет
        u["inventory"].pop(idx)
        u["upgrade_source_idx"] = None

        roll = random.uniform(0.0, 100.0)
        if roll <= chance:
            u["inventory"].append(target_id)
            result_text = (
                "🔥 <b>АПГРЕЙД УСПЕШЕН!</b>\n\n"
                f"Ты улучшил <b>{src_item['name']}</b> до <b>{target_item['name']}</b> [{target_item['rarity']}]!\n"
                f"Шанс был: <b>{chance}%</b>"
            )
        else:
            result_text = (
                "💨 <b>АПГРЕЙД НЕ УДАЛСЯ</b>\n\n"
                f"<b>{src_item['name']}</b> сгорел при попытке апгрейда на <b>{target_item['name']}</b>.\n"
                f"Шанс был: <b>{chance}%</b>"
            )

        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⚡ Ещё апгрейд", callback_data="menu:upgrader")],
                [InlineKeyboardButton(text="👜 Инвентарь", callback_data="prof:inv")],
                [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="menu:main")],
            ]
        )
        await send_or_edit(call, result_text, kb)


async def health_handler(request: web.Request) -> web.Response:
    return web.Response(text="OK")


async def start_web_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=PORT)
    await site.start()
    return runner


async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    await register_handlers(dp, bot)

    runner = await start_web_server()
    try:
        # На Render Web Service убираем старый webhook, если вдруг висел
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
