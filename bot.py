import asyncio
import json
import logging
import os
import random
import sqlite3
import time
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
    WebAppInfo,
)

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA").strip()
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "huylop").lstrip("@").lower()
ADMIN_ID_ENV = os.getenv("ADMIN_ID", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://nftgiftupgrader.onrender.com").rstrip("/")
MIN_DEPOSIT = int(os.getenv("MIN_DEPOSIT", "100"))
PORT = int(os.getenv("PORT", "10000"))

DATA_DIR = Path("/data") if Path("/data").exists() else Path(".")
DB_PATH = DATA_DIR / "bot_data.sqlite3"
WEBAPP_HTML_PATH = Path(__file__).resolve().parent / "webapp" / "index.html"

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN")

PROMO_CODES: dict[str, int] = {
    "VIP100": 100,
    "LUXURY777": 777,
    "START50": 50,
}

# Каталог NFT (без АЛМАЗ в NFT-кейсі; найдешевший — VICE CREAM = 417)
NFT_CATALOG: dict[str, dict] = {
    "vice_cream": {"id": "vice_cream", "name": "VICE CREAM", "value": 417, "rarity": "Rare", "emoji": "🍦"},
    "mirage_lamp": {"id": "mirage_lamp", "name": "MIRAGE LAMP", "value": 518, "rarity": "Rare", "emoji": "🏮"},
    "easter_egg": {"id": "easter_egg", "name": "EASTER EGG", "value": 529, "rarity": "Rare", "emoji": "🥚"},
    "bday_candle": {"id": "bday_candle", "name": "B-DAY CANDLE", "value": 555, "rarity": "Rare", "emoji": "🕯️"},
    "xmas_stocking": {"id": "xmas_stocking", "name": "XMAS STOCKING", "value": 559, "rarity": "Rare", "emoji": "🧦"},
    "party_sparkler": {"id": "party_sparkler", "name": "PARTY SPARKLER", "value": 608, "rarity": "Rare", "emoji": "🪄"},
    "fine_pen": {"id": "fine_pen", "name": "FINE PEN", "value": 784, "rarity": "Epic", "emoji": "✒️"},
    "eternal_candle": {"id": "eternal_candle", "name": "ETERNAL CANDLE", "value": 837, "rarity": "Epic", "emoji": "🕯️"},
    "liberty_figure": {"id": "liberty_figure", "name": "LIBERTY FIGURE", "value": 873, "rarity": "Epic", "emoji": "🗽"},
    "myth_mask": {"id": "myth_mask", "name": "MYTH MASK", "value": 1105, "rarity": "Epic", "emoji": "🎭"},
    "cookie_heart": {"id": "cookie_heart", "name": "COOKIE HEART", "value": 1186, "rarity": "Epic", "emoji": "🩵"},
    "jingle_bells": {"id": "jingle_bells", "name": "JINGLE BELLS", "value": 1313, "rarity": "Epic", "emoji": "🔔"},
    "spy_agaric": {"id": "spy_agaric", "name": "SPY AGARIC", "value": 1408, "rarity": "Epic", "emoji": "🍄"},
    "snow_mittens": {"id": "snow_mittens", "name": "SNOW MITTENS", "value": 1463, "rarity": "Epic", "emoji": "🧤"},
    "evil_eye": {"id": "evil_eye", "name": "EVIL EYE", "value": 1634, "rarity": "Legendary", "emoji": "🧿"},
    "top_hat": {"id": "top_hat", "name": "TOP HAT", "value": 1635, "rarity": "Legendary", "emoji": "🎩"},
    "sleigh_bell": {"id": "sleigh_bell", "name": "SLEIGH BELL", "value": 1895, "rarity": "Legendary", "emoji": "🛎️"},
    "star_notepad": {"id": "star_notepad", "name": "STAR NOTEPAD", "value": 1896, "rarity": "Legendary", "emoji": "📓"},
    "santa_hat": {"id": "santa_hat", "name": "SANTA HAT", "value": 2112, "rarity": "Legendary", "emoji": "🎅"},
    "trapped_heart": {"id": "trapped_heart", "name": "TRAPPED HEART", "value": 2168, "rarity": "Legendary", "emoji": "🕸️"},
    "sakura_flower": {"id": "sakura_flower", "name": "SAKURA FLOWER", "value": 2384, "rarity": "Legendary", "emoji": "🌸"},
    "love_candle": {"id": "love_candle", "name": "LOVE CANDLE", "value": 2654, "rarity": "Legendary", "emoji": "🕯️"},
    "eternal_rose": {"id": "eternal_rose", "name": "ETERNAL ROSE", "value": 3896, "rarity": "Mythic", "emoji": "🌹"},
    "sharp_tongue": {"id": "sharp_tongue", "name": "SHARP TONGUE", "value": 4417, "rarity": "Mythic", "emoji": "👅"},
    "mini_oscar": {"id": "mini_oscar", "name": "MINI OSCAR", "value": 4930, "rarity": "Mythic", "emoji": "🏆"},
    "astral_shard": {"id": "astral_shard", "name": "ASTRAL SHARD", "value": 9700, "rarity": "Mythic", "emoji": "💠"},
    "hoarse_horse": {"id": "hoarse_horse", "name": "HOARSE HORSE", "value": 9700, "rarity": "Mythic", "emoji": "🐎"},
    "kissed_frog": {"id": "kissed_frog", "name": "KISSED FROG", "value": 9754, "rarity": "Mythic", "emoji": "🐸"},
    "genie_lamp": {"id": "genie_lamp", "name": "GENIE LAMP", "value": 13542, "rarity": "Mythic", "emoji": "🪔"},
}

CASES: dict[str, dict] = {
    "nft_gold": {
        "id": "nft_gold",
        "title": "NFT CASE",
        "subtitle": "Золотий кейс подарунків • без алмаза",
        "price": 300,
        "badge": "300 ⭐",
        "force_cheapest": True,  # Поки що завжди випадає найдешевший NFT (VICE CREAM)
        "pool": list(NFT_CATALOG.keys()),
    },
    "random_box": {
        "id": "random_box",
        "title": "RANDOM CASE",
        "subtitle": "Швидкий кейс • поки що фікс 10 ⭐ на баланс",
        "price": 100,
        "badge": "100 ⭐",
        "force_stars": 10,  # Поки що завжди випадає 10 зірок на баланс Mini App
        "pool": [
            {"id": "stars_10", "name": "10 ЗВЕЗД", "value": 10, "emoji": "⭐"},
            {"id": "stars_15", "name": "15 ЗВЕЗД", "value": 15, "emoji": "✨"},
            {"id": "stars_25", "name": "25 ЗВЕЗД", "value": 25, "emoji": "🎁"},
            {"id": "stars_50", "name": "50 ЗВЕЗД", "value": 50, "emoji": "🚀"},
            {"id": "stars_100", "name": "100 ЗВЕЗД", "value": 100, "emoji": "💎"},
        ],
    },
}

WITHDRAW_HOLD_SECONDS = 7 * 24 * 3600  # 7 днів


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT '',
            stars INTEGER DEFAULT 0,
            referrer_id INTEGER DEFAULT NULL,
            used_promos TEXT DEFAULT '[]',
            created_at INTEGER DEFAULT 0
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory (
            item_uid TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            item_id TEXT NOT NULL,
            name TEXT NOT NULL,
            value INTEGER NOT NULL,
            rarity TEXT NOT NULL,
            emoji TEXT NOT NULL,
            status TEXT DEFAULT 'stored',
            withdraw_started_at INTEGER DEFAULT NULL,
            withdraw_until INTEGER DEFAULT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def db_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def sync_expired_withdrawals(user_id: int | None = None):
    now = int(time.time())
    conn = db_conn()
    cur = conn.cursor()
    if user_id is not None:
        cur.execute(
            "DELETE FROM inventory WHERE user_id = ? AND status = 'withdrawing' AND withdraw_until <= ?",
            (user_id, now),
        )
    else:
        cur.execute(
            "DELETE FROM inventory WHERE status = 'withdrawing' AND withdraw_until <= ?",
            (now,),
        )
    conn.commit()
    conn.close()


def ensure_user(user_id: int, username: str = "", first_name: str = "", ref_id: int | None = None) -> dict:
    sync_expired_withdrawals(user_id)
    now = int(time.time())
    conn = db_conn()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        valid_ref = None
        if ref_id and ref_id != user_id:
            ref_exists = cur.execute("SELECT 1 FROM users WHERE user_id = ?", (ref_id,)).fetchone()
            if ref_exists:
                valid_ref = ref_id
        cur.execute(
            """
            INSERT INTO users (user_id, username, first_name, stars, referrer_id, used_promos, created_at)
            VALUES (?, ?, ?, 0, ?, '[]', ?)
            """,
            (user_id, username or "", first_name or "Player", valid_ref, now),
        )
        conn.commit()
        row = cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    else:
        new_user = username or row["username"]
        new_name = first_name or row["first_name"]
        if new_user != row["username"] or new_name != row["first_name"]:
            cur.execute(
                "UPDATE users SET username = ?, first_name = ? WHERE user_id = ?",
                (new_user, new_name, user_id),
            )
            conn.commit()
            row = cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

    inv_rows = cur.execute(
        "SELECT * FROM inventory WHERE user_id = ? ORDER BY rowid DESC",
        (user_id,),
    ).fetchall()
    ref_count = cur.execute(
        "SELECT COUNT(*) AS cnt FROM users WHERE referrer_id = ?",
        (user_id,),
    ).fetchone()["cnt"]
    conn.close()

    inventory = []
    for r in inv_rows:
        inventory.append(
            {
                "uid": r["item_uid"],
                "item_id": r["item_id"],
                "name": r["name"],
                "value": r["value"],
                "rarity": r["rarity"],
                "emoji": r["emoji"],
                "status": r["status"],
                "withdraw_started_at": r["withdraw_started_at"],
                "withdraw_until": r["withdraw_until"],
            }
        )

    return {
        "user_id": row["user_id"],
        "username": row["username"],
        "first_name": row["first_name"],
        "stars": row["stars"],
        "referrer_id": row["referrer_id"],
        "referrals_count": ref_count,
        "used_promos": json.loads(row["used_promos"] or "[]"),
        "inventory": inventory,
    }


def is_admin_user(user_id: int, username: str | None) -> bool:
    if ADMIN_ID_ENV and str(user_id) == ADMIN_ID_ENV:
        return True
    if username and username.lstrip("@").lower() == ADMIN_USERNAME:
        return True
    return False


async def notify_admins(bot: Bot, text: str):
    targets: set[int] = set()
    if ADMIN_ID_ENV and ADMIN_ID_ENV.isdigit():
        targets.add(int(ADMIN_ID_ENV))

    conn = db_conn()
    rows = conn.execute(
        "SELECT user_id FROM users WHERE LOWER(username) = ?",
        (ADMIN_USERNAME,),
    ).fetchall()
    conn.close()
    for r in rows:
        targets.add(int(r["user_id"]))

    for admin_uid in targets:
        try:
            await bot.send_message(admin_uid, text, parse_mode="HTML")
        except Exception as exc:
            logging.warning("Не вдалося написати адміну %s: %s", admin_uid, exc)


def admin_panel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📤 Заявки (7 днів)", callback_data="adm:withdraws"),
                InlineKeyboardButton(text="📊 Статистика", callback_data="adm:stats"),
            ],
            [
                InlineKeyboardButton(text="⭐ Видати 100 ⭐ собі", callback_data="adm:give_self_100"),
                InlineKeyboardButton(text="🔄 Оновити", callback_data="adm:home"),
            ],
        ]
    )


def render_admin_text() -> str:
    sync_expired_withdrawals()
    conn = db_conn()
    users_cnt = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    stars_sum = conn.execute("SELECT COALESCE(SUM(stars), 0) AS s FROM users").fetchone()["s"]
    hold_cnt = conn.execute("SELECT COUNT(*) AS c FROM inventory WHERE status = 'withdrawing'").fetchone()["c"]
    conn.close()
    return (
        "👑 <b>АДМІН-ПАНЕЛЬ (@huylop)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Гравців у базі: <code>{users_cnt}</code>\n"
        f"⭐ Сумарно зірок на балансах: <code>{stars_sum}</code>\n"
        f"⏳ Предметів на 7-денному виводі: <code>{hold_cnt}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "<i>Обери потрібну дію або напиши, які кнопки додати далі.</i>"
    )


async def register_bot_handlers(dp: Dispatcher, bot: Bot):
    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        ref_id = None
        args = (message.text or "").split(maxsplit=1)
        if len(args) == 2 and args[1].startswith("ref_"):
            try:
                ref_id = int(args[1].replace("ref_", "", 1))
            except ValueError:
                ref_id = None

        u = ensure_user(
            user_id=message.from_user.id,
            username=message.from_user.username or "",
            first_name=message.from_user.first_name or "Player",
            ref_id=ref_id,
        )

        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="👑 Відкрити NFT Lounge",
                        web_app=WebAppInfo(url=WEBAPP_URL),
                    )
                ],
                [
                    InlineKeyboardButton(
                        text=f"💎 Поповнити від {MIN_DEPOSIT} ⭐",
                        callback_data=f"bot_pay:{MIN_DEPOSIT}",
                    )
                ],
            ]
        )
        await message.answer(
            "✨ <b>LUXURY NFT LOUNGE</b> ✨\n\n"
            f"⭐ Твій баланс: <b>{u['stars']}</b>\n"
            f"👜 Подарків в інвентарі: <b>{len(u['inventory'])}</b>\n"
            f"💎 Мінімальне поповнення: <b>{MIN_DEPOSIT} ⭐</b>\n\n"
            "Тисни кнопку нижче, щоб відкрити додаток.",
            reply_markup=kb,
            parse_mode="HTML",
        )

    @dp.message(Command("admin"))
    async def cmd_admin(message: Message):
        if not is_admin_user(message.from_user.id, message.from_user.username):
            await message.answer("⛔ Доступ заборонено.")
            return
        ensure_user(
            message.from_user.id,
            message.from_user.username or "huylop",
            message.from_user.first_name or "Admin",
        )
        await message.answer(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")

    @dp.callback_query(F.data.startswith("adm:"))
    async def cb_admin(call: CallbackQuery):
        if not is_admin_user(call.from_user.id, call.from_user.username):
            await call.answer("Немає прав", show_alert=True)
            return

        action = call.data.split(":", 1)[1]
        if action in ("home", "refresh"):
            await call.message.edit_text(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")
            await call.answer()
            return

        if action == "stats":
            await call.message.edit_text(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")
            await call.answer("Статистику оновлено")
            return

        if action == "give_self_100":
            ensure_user(call.from_user.id, call.from_user.username or "huylop", call.from_user.first_name or "Admin")
            conn = db_conn()
            conn.execute("UPDATE users SET stars = stars + 100 WHERE user_id = ?", (call.from_user.id,))
            conn.commit()
            conn.close()
            await call.message.edit_text(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")
            await call.answer("Нараховано +100 ⭐", show_alert=True)
            return

        if action == "withdraws":
            sync_expired_withdrawals()
            now = int(time.time())
            conn = db_conn()
            rows = conn.execute(
                """
                SELECT i.*, u.username
                FROM inventory i
                LEFT JOIN users u ON u.user_id = i.user_id
                WHERE i.status = 'withdrawing'
                ORDER BY i.withdraw_until ASC
                LIMIT 15
                """
            ).fetchall()
            conn.close()

            if not rows:
                txt = "📤 <b>АКТИВНІ 7-ДЕННІ ВИВОДИ</b>\n\nНаразі немає предметів на холді."
            else:
                lines = ["📤 <b>АКТИВНІ 7-ДЕННІ ВИВОДИ</b>\n"]
                for r in rows:
                    rem = max(0, (r["withdraw_until"] or now) - now)
                    days = rem // 86400
                    hours = (rem % 86400) // 3600
                    uname = f"@{r['username']}" if r["username"] else f"ID {r['user_id']}"
                    lines.append(
                        f"• <b>{r['emoji']} {r['name']}</b> ({r['value']} ⭐) — {uname} (<code>{r['user_id']}</code>) | залишилось: <b>{days}д {hours}г</b>"
                    )
                txt = "\n".join(lines)

            await call.message.edit_text(txt, reply_markup=admin_panel_kb(), parse_mode="HTML")
            await call.answer()

    @dp.callback_query(F.data.startswith("bot_pay:"))
    async def cb_bot_pay(call: CallbackQuery):
        try:
            amount = int(call.data.split(":", 1)[1])
        except ValueError:
            await call.answer("Помилка суми", show_alert=True)
            return

        if amount < MIN_DEPOSIT:
            await call.answer(f"Мінімум {MIN_DEPOSIT} ⭐", show_alert=True)
            return

        await call.answer()
        await bot.send_invoice(
            chat_id=call.message.chat.id,
            title=f"Поповнення {amount} ⭐",
            description=f"Поповнення балансу в додатку на {amount} зірок",
            payload=f"stars_deposit:{amount}",
            provider_token="",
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
            error_message=f"Мінімальне поповнення — {MIN_DEPOSIT} зірок.",
        )

    @dp.message(F.successful_payment)
    async def on_successful_payment(message: Message):
        sp = message.successful_payment
        amount = int(sp.total_amount)
        uid = message.from_user.id
        u = ensure_user(uid, message.from_user.username or "", message.from_user.first_name or "Player")

        conn = db_conn()
        conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (amount, uid))
        ref_id = u.get("referrer_id")
        if ref_id:
            bonus = max(1, amount // 10)
            conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (bonus, ref_id))
        conn.commit()
        conn.close()

        updated = ensure_user(uid)
        await message.answer(
            f"✅ Оплата пройшла! Зараховано <b>+{amount} ⭐</b>.\n"
            f"Актуальний баланс: <b>{updated['stars']} ⭐</b>",
            parse_mode="HTML",
        )


# --- HTTP API для Mini App ---
def build_app_state(user_id: int, username: str = "", first_name: str = "") -> dict:
    u = ensure_user(user_id, username, first_name)
    now = int(time.time())
    cases_payload = []
    for c in CASES.values():
        if c["id"] == "nft_gold":
            drops_list = [
                {
                    "id": item["id"],
                    "name": item["name"],
                    "value": item["value"],
                    "rarity": item["rarity"],
                    "emoji": item["emoji"],
                }
                for item in NFT_CATALOG.values()
            ]
        else:
            drops_list = c["pool"]
        cases_payload.append(
            {
                "id": c["id"],
                "title": c["title"],
                "subtitle": c["subtitle"],
                "price": c["price"],
                "badge": c["badge"],
                "drops": drops_list,
            }
        )

    inv_payload = []
    for it in u["inventory"]:
        rem = max(0, (it["withdraw_until"] or now) - now) if it["status"] == "withdrawing" else 0
        inv_payload.append(
            {
                **it,
                "remaining_seconds": rem,
            }
        )

    return {
        "user": {
            "id": u["user_id"],
            "username": u["username"],
            "first_name": u["first_name"],
            "stars": u["stars"],
            "referrals_count": u["referrals_count"],
            "min_deposit": MIN_DEPOSIT,
        },
        "cases": cases_payload,
        "inventory": inv_payload,
        "catalog": list(NFT_CATALOG.values()),
        "server_now": now,
    }


async def handle_index(request: web.Request) -> web.Response:
    if not WEBAPP_HTML_PATH.exists():
        return web.Response(text="webapp/index.html not found", status=404)
    return web.Response(text=WEBAPP_HTML_PATH.read_text(encoding="utf-8"), content_type="text/html")


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True})


async def handle_api_state(request: web.Request) -> web.Response:
    try:
        user_id = int(request.query.get("user_id", "0"))
    except ValueError:
        return web.json_response({"error": "Invalid user_id"}, status=400)
    if user_id <= 0:
        return web.json_response({"error": "user_id required"}, status=400)

    username = request.query.get("username", "")
    first_name = request.query.get("first_name", "Player")
    return web.json_response(build_app_state(user_id, username, first_name))


async def handle_api_create_invoice(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    amount = int(data.get("amount", 0))

    if user_id <= 0 or amount < MIN_DEPOSIT:
        return web.json_response(
            {"error": f"Мінімальна сума поповнення — {MIN_DEPOSIT} ⭐"},
            status=400,
        )

    ensure_user(user_id)
    invoice_link = await bot.create_invoice_link(
        title=f"Поповнення {amount} ⭐",
        description=f"Поповнення балансу в додатку на {amount} зірок",
        payload=f"stars_deposit:{amount}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=f"{amount} Stars", amount=amount)],
    )
    return web.json_response({"invoice_link": invoice_link})


async def handle_api_open_case(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    case_id = str(data.get("case_id", ""))
    case = CASES.get(case_id)

    if user_id <= 0 or not case:
        return web.json_response({"error": "Невірний запит"}, status=400)

    u = ensure_user(user_id)
    price = case["price"]
    if u["stars"] < price:
        return web.json_response(
            {"error": f"Недостатньо зірок! Потрібно {price} ⭐"},
            status=400,
        )

    conn = db_conn()
    conn.execute("UPDATE users SET stars = stars - ? WHERE user_id = ?", (price, user_id))

    if case_id == "nft_gold" and case.get("force_cheapest"):
        # Завжди найдешевший NFT з каталогу (крім алмаза)
        cheapest = min(NFT_CATALOG.values(), key=lambda x: x["value"])
        item_uid = f"nft_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        conn.execute(
            """
            INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')
            """,
            (
                item_uid,
                user_id,
                cheapest["id"],
                cheapest["name"],
                cheapest["value"],
                cheapest["rarity"],
                cheapest["emoji"],
            ),
        )
        conn.commit()
        conn.close()
        won = {
            "kind": "nft",
            "uid": item_uid,
            "id": cheapest["id"],
            "name": cheapest["name"],
            "value": cheapest["value"],
            "rarity": cheapest["rarity"],
            "emoji": cheapest["emoji"],
        }
    elif case_id == "random_box" and case.get("force_stars"):
        # Поки що завжди випадає 10 зірок на баланс Mini App
        reward_stars = int(case["force_stars"])
        conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (reward_stars, user_id))
        conn.commit()
        conn.close()
        won = {
            "kind": "stars",
            "id": "stars_10",
            "name": f"{reward_stars} ЗВЕЗД",
            "value": reward_stars,
            "stars_added": reward_stars,
            "emoji": "⭐",
        }
    else:
        conn.rollback()
        conn.close()
        return web.json_response({"error": "Кейс не налаштований"}, status=400)

    return web.json_response({"won": won, "state": build_app_state(user_id)})


async def handle_api_sell(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_uid = str(data.get("item_uid", ""))
    u = ensure_user(user_id)

    target = next((x for x in u["inventory"] if x["uid"] == item_uid), None)
    if not target:
        return web.json_response({"error": "Предмет не знайдено"}, status=404)
    if target["status"] == "withdrawing":
        return web.json_response({"error": "Предмет на 7-денному виводі — продати не можна!"}, status=400)

    sell_stars = max(1, int(target["value"] * 0.8))
    conn = db_conn()
    conn.execute("DELETE FROM inventory WHERE item_uid = ? AND user_id = ?", (item_uid, user_id))
    conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (sell_stars, user_id))
    conn.commit()
    conn.close()
    return web.json_response({"sold_stars": sell_stars, "state": build_app_state(user_id)})


async def handle_api_upgrade(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    source_uid = str(data.get("source_uid", ""))
    target_id = str(data.get("target_id", ""))

    u = ensure_user(user_id)
    src = next((x for x in u["inventory"] if x["uid"] == source_uid), None)
    tgt = NFT_CATALOG.get(target_id)

    if not src or not tgt:
        return web.json_response({"error": "Невірний предмет або ціль"}, status=400)
    if src["status"] == "withdrawing":
        return web.json_response({"error": "Предмет на 7-денному виводі — апгрейд заблоковано!"}, status=400)
    if tgt["value"] <= src["value"]:
        return web.json_response({"error": "Ціль має бути дорожчою за поточний NFT"}, status=400)

    chance = round(max(5.0, min(85.0, (src["value"] / tgt["value"]) * 95.0)), 1)
    success = random.uniform(0.0, 100.0) <= chance

    conn = db_conn()
    conn.execute("DELETE FROM inventory WHERE item_uid = ? AND user_id = ?", (source_uid, user_id))
    new_item_uid = None
    if success:
        new_item_uid = f"nft_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        conn.execute(
            """
            INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')
            """,
            (new_item_uid, user_id, tgt["id"], tgt["name"], tgt["value"], tgt["rarity"], tgt["emoji"]),
        )
    conn.commit()
    conn.close()

    return web.json_response(
        {
            "success": success,
            "chance": chance,
            "target": tgt,
            "state": build_app_state(user_id),
        }
    )


async def handle_api_withdraw(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_uid = str(data.get("item_uid", ""))

    u = ensure_user(user_id)
    target = next((x for x in u["inventory"] if x["uid"] == item_uid), None)
    if not target:
        return web.json_response({"error": "Предмет не знайдено"}, status=404)
    if target["status"] == "withdrawing":
        return web.json_response({"error": "Вже поставлено на 7-денний вивід"}, status=400)

    now = int(time.time())
    until = now + WITHDRAW_HOLD_SECONDS

    conn = db_conn()
    conn.execute(
        """
        UPDATE inventory
        SET status = 'withdrawing', withdraw_started_at = ?, withdraw_until = ?
        WHERE item_uid = ? AND user_id = ?
        """,
        (now, until, item_uid, user_id),
    )
    conn.commit()
    conn.close()

    handle = f"@{u['username']}" if u["username"] else "Без тега"
    await notify_admins(
        bot,
        "📤 <b>ЗАЯВКА НА ВИВІД (7 ДНІВ)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Користувач: {handle} (<code>{user_id}</code>)\n"
        f"🎁 Предмет: <b>{target['emoji']} {target['name']}</b> ({target['value']} ⭐)\n"
        f"⏳ Холд до зникнення з інвентарю: <b>7 днів</b>\n"
        "━━━━━━━━━━━━━━━━━━━━",
    )

    return web.json_response({"withdraw_until": until, "state": build_app_state(user_id)})


async def handle_api_promo(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    code = str(data.get("code", "")).strip().upper()
    u = ensure_user(user_id)

    if code not in PROMO_CODES:
        return web.json_response({"error": "Невірний промокод"}, status=400)
    if code in u["used_promos"]:
        return web.json_response({"error": "Промокод уже активовано"}, status=400)

    bonus = PROMO_CODES[code]
    used_list = list(u["used_promos"]) + [code]
    conn = db_conn()
    conn.execute(
        "UPDATE users SET stars = stars + ?, used_promos = ? WHERE user_id = ?",
        (bonus, json.dumps(used_list), user_id),
    )
    conn.commit()
    conn.close()

    return web.json_response({"bonus": bonus, "state": build_app_state(user_id)})


async def main():
    init_db()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    await register_bot_handlers(dp, bot)

    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", handle_index)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/state", handle_api_state)
    app.router.add_post("/api/create_invoice", handle_api_create_invoice)
    app.router.add_post("/api/open_case", handle_api_open_case)
    app.router.add_post("/api/sell", handle_api_sell)
    app.router.add_post("/api/upgrade", handle_api_upgrade)
    app.router.add_post("/api/withdraw", handle_api_withdraw)
    app.router.add_post("/api/promo", handle_api_promo)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=PORT)
    await site.start()

    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
