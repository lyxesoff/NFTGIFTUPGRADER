import asyncio
import json
import logging
import os
import random
import time
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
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

ADMIN_ID = int(os.getenv("ADMIN_ID", "5125109958"))
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "huylop").lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA").strip()
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://nftgiftupgrader.onrender.com").rstrip("/")
BOT_USERNAME = os.getenv("BOT_USERNAME", "UpgraderGiftGame_bot").lstrip("@")
MIN_DEPOSIT = int(os.getenv("MIN_DEPOSIT", "30"))
PORT = int(os.getenv("PORT", "10000"))

BASE_DIR = Path(__file__).resolve().parent
WEBAPP_DIR = BASE_DIR / "webapp"
WEBAPP_HTML_PATH = WEBAPP_DIR / "index.html"
WEBAPP_JS_PATH = WEBAPP_DIR / "script.js"
WEBAPP_ASSETS_DIR = WEBAPP_DIR / "assets"

WITHDRAW_HOLD_SECONDS = 7 * 24 * 3600
DAILY_SPIN_SECONDS = 24 * 3600
DEFAULT_PROMOS = {"VIP100": 100, "LUXURY777": 777, "START50": 50}

PENDING_REPORTS: dict[int, int] = {}
REPORT_TIMEOUT_SECONDS = 10 * 60

GIFT_CATALOG = {
    "teddy_bear": {"id": "teddy_bear", "name": "Teddy Bear", "value": 15, "rarity": "Common", "emoji": "🧸", "image": "/assets/Teddy%20Bear.webp"},
    "heart": {"id": "heart", "name": "Heart", "value": 15, "rarity": "Common", "emoji": "❤️", "image": "/assets/Heart.webp"},
    "gift_box": {"id": "gift_box", "name": "Gift Box", "value": 25, "rarity": "Common", "emoji": "🎁", "image": "/assets/Gift%20Box.webp"},
    "rose": {"id": "rose", "name": "Rose", "value": 25, "rarity": "Common", "emoji": "🌹", "image": "/assets/Rose.webp"},
    "birthday_cake": {"id": "birthday_cake", "name": "Birthday Cake", "value": 50, "rarity": "Rare", "emoji": "🎂", "image": "/assets/Birthday%20Cake.webp"},
    "flowers": {"id": "flowers", "name": "Flowers", "value": 50, "rarity": "Rare", "emoji": "💐", "image": "/assets/Flowers.webp"},
    "rocket": {"id": "rocket", "name": "Rocket", "value": 50, "rarity": "Rare", "emoji": "🚀", "image": "/assets/Rocket.webp"},
    "trophy": {"id": "trophy", "name": "Trophy", "value": 100, "rarity": "Epic", "emoji": "🏆", "image": "/assets/Trophy.webp"},
    "diamond": {"id": "diamond", "name": "Diamond", "value": 100, "rarity": "Epic", "emoji": "💎", "image": "/assets/Diamond.webp"},
}

NFT_CATALOG = {
    "choco_almond": {"id": "choco_almond", "name": "Choco Almond", "value": 359, "rarity": "Rare", "emoji": "🍫", "image": "/assets/Choco%20Almond.webp"},
    "quarterback": {"id": "quarterback", "name": "Quarterback", "value": 385, "rarity": "Epic", "emoji": "🗽", "image": "/assets/Quarterback.webp"},
    "snoop_dog": {"id": "snoop_dog", "name": "SnoopDog", "value": 400, "rarity": "Legendary", "emoji": "🐶", "image": "/assets/SnoopDog.webp"},
    "spicy_beef": {"id": "spicy_beef", "name": "Spicy Beef", "value": 359, "rarity": "Rare", "emoji": "🍜", "image": "/assets/Spicy%20Beef.webp"},
    "striker": {"id": "striker", "name": "Striker", "value": 359, "rarity": "Legendary", "emoji": "🎒", "image": "/assets/Striker.webp"},
    "tribal_totem": {"id": "tribal_totem", "name": "Tribal Totem", "value": 359, "rarity": "Epic", "emoji": "🔥", "image": "/assets/Tribal%20Totem.webp"},
    "twin_peaks": {"id": "twin_peaks", "name": "Twin Peaks", "value": 359, "rarity": "Mythic", "emoji": "🧦", "image": "/assets/Twin%20Peaks.webp"},
    "sharp_tongue": {"id": "sharp_tongue", "name": "Sharp Tongue", "value": 3386, "rarity": "Mythic", "emoji": "💋", "image": "/assets/Sharp%20Tongue.webp"},
    "ice_crystal": {"id": "ice_crystal", "name": "Ice Crystal", "value": 5643, "rarity": "Mythic", "emoji": "🧊", "image": "/assets/Ice%20Crystal.webp"},
}

ITEM_CATALOG = {**GIFT_CATALOG, **NFT_CATALOG}

CASES = {
    "free_daily": {
        "id": "free_daily",
        "title": "FREE CASE",
        "subtitle": "Раз в 24 часа • 1–5 ⭐",
        "price": 0,
        "badge": "БЕСПЛАТНО",
        "image": "/assets/freecase.png",
        "is_daily": True,
        "pool": [
            {"kind": "stars", "id": "stars_1", "name": "1 ЗВЕЗДА", "value": 1, "rarity": "Common", "emoji": "⭐", "weight": 35},
            {"kind": "stars", "id": "stars_2", "name": "2 ЗВЕЗДЫ", "value": 2, "rarity": "Common", "emoji": "⭐", "weight": 28},
            {"kind": "stars", "id": "stars_3", "name": "3 ЗВЕЗДЫ", "value": 3, "rarity": "Common", "emoji": "⭐", "weight": 20},
            {"kind": "stars", "id": "stars_4", "name": "4 ЗВЕЗДЫ", "value": 4, "rarity": "Rare", "emoji": "🌟", "weight": 12},
            {"kind": "stars", "id": "stars_5", "name": "5 ЗВЕЗД", "value": 5, "rarity": "Epic", "emoji": "✨", "weight": 5},
        ],
    },
    "nft_gold": {
        "id": "nft_gold",
        "title": "NFT CASE",
        "subtitle": "Только NFT подарки + пасхалка",
        "price": 300,
        "badge": "300 ⭐",
        "image": "/assets/casenft.webp",
        "easter_egg_chance": 0.04,
        "pool": [
            {"kind": "nft", "id": "ice_crystal", "weight": 4},
            {"kind": "nft", "id": "sharp_tongue", "weight": 7},
            {"kind": "nft", "id": "twin_peaks", "weight": 12},
            {"kind": "nft", "id": "striker", "weight": 15},
            {"kind": "nft", "id": "snoop_dog", "weight": 18},
            {"kind": "nft", "id": "quarterback", "weight": 20},
            {"kind": "nft", "id": "tribal_totem", "weight": 22},
            {"kind": "nft", "id": "choco_almond", "weight": 26},
            {"kind": "nft", "id": "spicy_beef", "weight": 28},
        ],
    },
    "case_5050": {
        "id": "case_5050",
        "title": "50/50",
        "subtitle": "Мишка • Сердечко • NFT Статуя (10%)",
        "price": 49,
        "badge": "49 ⭐",
        "image": "/assets/case5050.webp",
        "pool": [
            {"kind": "gift", "id": "teddy_bear", "weight": 45},
            {"kind": "gift", "id": "heart", "weight": 45},
            {"kind": "nft", "id": "quarterback", "weight": 10},
        ],
    },
    "random_box": {
        "id": "random_box",
        "title": "RANDOM CASE",
        "subtitle": "Простые подарки • NFT не падают",
        "price": 100,
        "badge": "100 ⭐",
        "image": "/assets/caserandom.png",
        "block_nft_drop": True,
        "pool": [
            {"kind": "gift", "id": "diamond", "weight": 10},
            {"kind": "gift", "id": "teddy_bear", "weight": 15},
            {"kind": "gift", "id": "heart", "weight": 15},
            {"kind": "gift", "id": "gift_box", "weight": 12},
            {"kind": "gift", "id": "rose", "weight": 12},
            {"kind": "gift", "id": "birthday_cake", "weight": 10},
            {"kind": "gift", "id": "flowers", "weight": 9},
            {"kind": "gift", "id": "rocket", "weight": 8},
            {"kind": "gift", "id": "trophy", "weight": 6},
            {"kind": "nft", "id": "sharp_tongue", "weight": 10},
            {"kind": "nft", "id": "ice_crystal", "weight": 10},
        ],
    },
}


def is_admin(user_id: int | None, username: str | None = None) -> bool:
    if user_id is not None and int(user_id) == ADMIN_ID:
        return True
    return bool(username and username.lstrip("@").lower() == ADMIN_USERNAME.lower())


class PgConn:
    def __init__(self, conn):
        self._conn = conn
        self._cur = conn.cursor()

    def execute(self, sql: str, params=()):
        q = sql.replace("?", "%s")
        self._cur.execute(q, params)
        return self._cur

    def commit(self):
        self._conn.commit()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type:
                self._conn.rollback()
            else:
                self._conn.commit()
        finally:
            self._cur.close()
            self._conn.close()


def db_conn() -> PgConn:
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is missing! Set Supabase Postgres URL in Render Environment.")
    conn = psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row,
        autocommit=False,
        connect_timeout=15,
        prepare_threshold=None,
    )
    return PgConn(conn)


def init_db() -> None:
    with db_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                stars BIGINT DEFAULT 0,
                deposited_stars BIGINT DEFAULT 0,
                referrals BIGINT DEFAULT 0,
                activity_progress INTEGER DEFAULT 25,
                activity_claimed INTEGER DEFAULT 0,
                last_daily_spin BIGINT DEFAULT 0,
                referrer_id BIGINT DEFAULT NULL,
                used_promos TEXT DEFAULT '[]',
                created_at BIGINT DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS inventory (
                item_uid TEXT PRIMARY KEY,
                user_id BIGINT NOT NULL,
                item_id TEXT NOT NULL,
                name TEXT NOT NULL,
                value BIGINT NOT NULL,
                rarity TEXT NOT NULL,
                emoji TEXT NOT NULL,
                image TEXT DEFAULT '',
                status TEXT DEFAULT 'stored',
                withdraw_started_at BIGINT DEFAULT NULL,
                withdraw_until BIGINT DEFAULT NULL,
                created_at BIGINT DEFAULT 0
            )
            """
        )
        conn.execute("ALTER TABLE inventory ADD COLUMN IF NOT EXISTS created_at BIGINT DEFAULT 0")
        conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS promos (
                code TEXT PRIMARY KEY,
                reward BIGINT NOT NULL,
                max_uses INTEGER NOT NULL,
                used_by TEXT DEFAULT '[]',
                created_at BIGINT DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                text TEXT NOT NULL,
                created_at BIGINT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS case_spins (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                case_id TEXT NOT NULL,
                won_kind TEXT NOT NULL,
                won_id TEXT NOT NULL,
                won_name TEXT NOT NULL,
                won_value BIGINT NOT NULL,
                created_at BIGINT NOT NULL
            )
            """
        )
        conn.execute("INSERT INTO settings (key, value) VALUES ('maintenance', '0') ON CONFLICT (key) DO NOTHING")
        now = int(time.time())
        for code, reward in DEFAULT_PROMOS.items():
            conn.execute(
                "INSERT INTO promos (code, reward, max_uses, used_by, created_at) VALUES (%s, %s, 100, '[]', %s) ON CONFLICT (code) DO NOTHING",
                (code, reward, now),
            )
        conn.commit()


def is_maint_on() -> bool:
    with db_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'maintenance'").fetchone()
    return bool(row and str(row["value"]) == "1")


def set_maint(enabled: bool) -> None:
    with db_conn() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
            ("1" if enabled else "0",),
        )
        conn.commit()


def ensure_user(user_id: int, username: str = "", first_name: str = "", referrer_id: int | None = None) -> dict:
    now = int(time.time())
    with db_conn() as conn:
        conn.execute(
            "DELETE FROM inventory WHERE user_id = ? AND status = 'withdrawing' AND withdraw_until <= ?",
            (user_id, now),
        )
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            ref_val = referrer_id if (referrer_id and referrer_id != user_id) else None
            conn.execute(
                "INSERT INTO users (user_id, username, first_name, referrer_id, created_at) VALUES (?, ?, ?, ?, ?) ON CONFLICT (user_id) DO NOTHING",
                (user_id, username or "", first_name or "Player", ref_val, now),
            )
            if ref_val:
                conn.execute("UPDATE users SET referrals = referrals + 1 WHERE user_id = ?", (ref_val,))
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        elif username or first_name:
            conn.execute(
                "UPDATE users SET username = COALESCE(NULLIF(?, ''), username), first_name = COALESCE(NULLIF(?, ''), first_name) WHERE user_id = ?",
                (username, first_name, user_id),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

        inv = [
            {
                "uid": r["item_uid"],
                "item_id": r["item_id"],
                "name": r["name"],
                "value": r["value"],
                "rarity": r["rarity"],
                "emoji": r["emoji"],
                "image": r["image"] or ITEM_CATALOG.get(r["item_id"], {}).get("image", ""),
                "status": r["status"],
                "withdraw_until": r["withdraw_until"],
            }
            for r in conn.execute(
                "SELECT * FROM inventory WHERE user_id = ? ORDER BY created_at DESC, item_uid DESC",
                (user_id,),
            ).fetchall()
        ]
    return {
        "user_id": row["user_id"],
        "username": row["username"],
        "first_name": row["first_name"],
        "stars": row["stars"],
        "deposited_stars": row["deposited_stars"] or 0,
        "referrals": row["referrals"] or 0,
        "activity_progress": row["activity_progress"] or 25,
        "activity_claimed": row["activity_claimed"] or 0,
        "last_daily_spin": row["last_daily_spin"] or 0,
        "used_promos": json.loads(row["used_promos"] or "[]"),
        "inventory": inv,
    }


def give_stars(user_id: int, amount: int, is_deposit: bool = False) -> int:
    ensure_user(user_id)
    with db_conn() as conn:
        if is_deposit:
            prog_add = min(75, max(5, amount // 10))
            conn.execute(
                """
                UPDATE users
                SET stars = stars + ?,
                    deposited_stars = deposited_stars + ?,
                    activity_progress = LEAST(100, activity_progress + ?)
                WHERE user_id = ?
                """,
                (amount, amount, prog_add, user_id),
            )
        else:
            conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (amount, user_id))
        conn.commit()
        return int(conn.execute("SELECT stars FROM users WHERE user_id = ?", (user_id,)).fetchone()["stars"])


def enrich_case(case: dict) -> dict:
    drops = []
    for p in case["pool"]:
        if p["kind"] in ("nft", "gift"):
            meta = ITEM_CATALOG[p["id"]]
            drops.append({**meta, "kind": p["kind"], "weight": p["weight"]})
        else:
            drops.append({
                "id": p["id"],
                "name": p["name"],
                "value": p["value"],
                "rarity": p["rarity"],
                "emoji": p["emoji"],
                "image": "",
                "kind": "stars",
                "weight": p["weight"],
            })
    return {
        "id": case["id"],
        "title": case["title"],
        "subtitle": case["subtitle"],
        "price": case["price"],
        "badge": case["badge"],
        "image": case.get("image", ""),
        "is_daily": bool(case.get("is_daily")),
        "no_drop": bool(case.get("no_drop")),
        "drops": drops,
        "spinner_props": drops,
    }


def build_state(user_id: int, username: str = "", first_name: str = "") -> dict:
    u = ensure_user(user_id, username, first_name)
    now = int(time.time())
    daily_rem = max(0, (u["last_daily_spin"] + DAILY_SPIN_SECONDS) - now) if u["last_daily_spin"] else 0
    with db_conn() as conn:
        spins = [
            dict(r)
            for r in conn.execute(
                "SELECT case_id, won_kind, won_id, won_name, won_value, created_at FROM case_spins WHERE user_id = ? ORDER BY id DESC LIMIT 20",
                (user_id,),
            ).fetchall()
        ]
    return {
        "user": {
            "id": u["user_id"],
            "username": u["username"],
            "first_name": u["first_name"],
            "stars": u["stars"],
            "deposited_stars": u["deposited_stars"],
            "referrals": u["referrals"],
            "activity_progress": u["activity_progress"],
            "activity_claimed": u["activity_claimed"],
            "daily_remaining_seconds": daily_rem,
            "referral_link": f"https://t.me/{BOT_USERNAME}?start=ref_{u['user_id']}",
            "min_deposit": MIN_DEPOSIT,
        },
        "maintenance": is_maint_on(),
        "cases": [enrich_case(c) for c in CASES.values()],
        "case_history": spins,
        "inventory": [
            {**it, "remaining_seconds": max(0, (it["withdraw_until"] or now) - now) if it["status"] == "withdrawing" else 0}
            for it in u["inventory"]
        ],
        "shop_items": sorted(NFT_CATALOG.values(), key=lambda x: x["value"]),
        "craft_pool": sorted(ITEM_CATALOG.values(), key=lambda x: x["value"]),
        "server_now": now,
    }


def _craft_bounds(total_value: int, catalog_values: list[int]) -> tuple[int, int]:
    if total_value < 150:
        min_floor = 15
        max_cap = max(100, int(total_value * 1.4))
    elif total_value < 500:
        min_floor = max(50, int(total_value * 0.25))
        max_cap = max(385, int(total_value * 1.5))
    elif total_value < 1500:
        min_floor = max(500, int(total_value * 0.5))
        max_cap = max(3386, int(total_value * 1.8))
    else:
        min_floor = max(385, int(total_value * 0.55))
        max_cap = max(5643, int(total_value * 2.0))

    if catalog_values:
        valid_floors = [v for v in sorted(set(catalog_values)) if v <= max(min_floor, int(total_value * 0.5))]
        if valid_floors and total_value >= 200:
            min_floor = min(min_floor, valid_floors[-1])
    return min_floor, max_cap


async def notify_admin(bot: Bot, text: str) -> None:
    if not ADMIN_ID:
        return
    try:
        await bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    except Exception as exc:
        logging.warning("Failed to notify admin: %s", exc)


async def register_handlers(dp: Dispatcher) -> None:
    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        ref_id = None
        parts = (message.text or "").split(maxsplit=1)
        if len(parts) == 2 and parts[1].startswith("ref_"):
            raw = parts[1].replace("ref_", "", 1)
            if raw.isdigit():
                ref_id = int(raw)

        u = ensure_user(
            message.from_user.id,
            message.from_user.username or "",
            message.from_user.first_name or "Player",
            referrer_id=ref_id,
        )
        rows = [[InlineKeyboardButton(text="⚡ Открыть UPGRADERGIFT", web_app=WebAppInfo(url=WEBAPP_URL))]]
        if is_admin(message.from_user.id, message.from_user.username):
            rows.append([InlineKeyboardButton(text="🛠 Админ-панель", callback_data="adm:home")])
        await message.answer(
            f"✨ <b>UPGRADERGIFT LOUNGE</b>\n⭐ Баланс: <b>{u['stars']}</b> • Рефералов: <b>{u['referrals']}</b>\n"
            f"Найти баг? Напиши <code>/report</code>.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
            parse_mode="HTML",
        )

    @dp.message(Command("report"))
    async def cmd_report(message: Message):
        PENDING_REPORTS[message.from_user.id] = int(time.time())
        await message.answer(
            "📝 <b>Опишите проблему</b> одним сообщением.\nЧтобы отменить — отправьте <code>/cancel</code>.",
            parse_mode="HTML",
        )

    @dp.message(Command("cancel"))
    async def cmd_cancel(message: Message):
        PENDING_REPORTS.pop(message.from_user.id, None)
        await message.answer("❌ Действие отменено.")

    @dp.message(Command("give"))
    async def cmd_give(message: Message):
        if not is_admin(message.from_user.id, message.from_user.username):
            return
        parts = (message.text or "").split()
        if len(parts) == 2 and parts[1].isdigit():
            bal = give_stars(message.from_user.id, int(parts[1]))
            await message.answer(f"✅ Баланс: <b>{bal} ⭐</b>", parse_mode="HTML")
        elif len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            bal = give_stars(int(parts[1]), int(parts[2]))
            await message.answer(f"✅ Юзеру {parts[1]} выдано +{parts[2]} ⭐. Баланс: <b>{bal} ⭐</b>", parse_mode="HTML")

    @dp.message(Command("promo"))
    async def cmd_promo(message: Message):
        if not is_admin(message.from_user.id, message.from_user.username):
            return
        parts = (message.text or "").split()
        if len(parts) < 3 or not parts[2].isdigit():
            await message.answer("Формат: <code>/promo CODE 250 100</code>", parse_mode="HTML")
            return
        code = parts[1].strip().upper()
        reward = int(parts[2])
        max_uses = int(parts[3]) if len(parts) >= 4 and parts[3].isdigit() else 100
        with db_conn() as conn:
            conn.execute(
                "INSERT INTO promos (code, reward, max_uses, used_by, created_at) VALUES (?, ?, ?, '[]', ?) "
                "ON CONFLICT (code) DO UPDATE SET reward = EXCLUDED.reward, max_uses = EXCLUDED.max_uses",
                (code, reward, max_uses, int(time.time())),
            )
            conn.commit()
        await message.answer(f"✅ Промокод <b>{code}</b>: +{reward} ⭐ (лимит {max_uses})", parse_mode="HTML")

    @dp.message(Command("tech"))
    async def cmd_tech(message: Message):
        if not is_admin(message.from_user.id, message.from_user.username):
            return
        parts = (message.text or "").split()
        if len(parts) == 2 and parts[1].lower() in ("on", "off"):
            enabled = parts[1].lower() == "on"
            set_maint(enabled)
            await message.answer(f"✅ Техработы: <b>{'ON' if enabled else 'OFF'}</b>", parse_mode="HTML")

    @dp.callback_query(F.data == "adm:home")
    async def cb_admin(call: CallbackQuery):
        if not is_admin(call.from_user.id, call.from_user.username):
            await call.answer("Нет прав", show_alert=True)
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⭐ +500 себе", callback_data="adm:give500"), InlineKeyboardButton(text="⭐ +2000 себе", callback_data="adm:give2000")],
                [InlineKeyboardButton(text=f"🛠 Техработы: {'ON' if is_maint_on() else 'OFF'}", callback_data="adm:tech")],
            ]
        )
        await call.message.answer(
            "👑 Админ @huylop\nКоманды: <code>/give 500</code>, <code>/promo VIP500 500 50</code>, <code>/tech on|off</code>, <code>/report</code>",
            reply_markup=kb,
            parse_mode="HTML",
        )
        await call.answer()

    @dp.callback_query(F.data.startswith("adm:give"))
    async def cb_admin_give(call: CallbackQuery):
        if not is_admin(call.from_user.id, call.from_user.username):
            return
        amt = 2000 if call.data.endswith("2000") else 500
        bal = give_stars(call.from_user.id, amt)
        await call.answer(f"+{amt} ⭐! Баланс: {bal}", show_alert=True)

    @dp.callback_query(F.data == "adm:tech")
    async def cb_admin_tech(call: CallbackQuery):
        if not is_admin(call.from_user.id, call.from_user.username):
            return
        new_val = not is_maint_on()
        set_maint(new_val)
        await call.answer(f"Техработы: {'ON' if new_val else 'OFF'}", show_alert=True)

    @dp.pre_checkout_query()
    async def on_pre_checkout(q: PreCheckoutQuery):
        await q.answer(ok=True)

    @dp.message(F.successful_payment)
    async def on_paid(message: Message):
        amt = int(message.successful_payment.total_amount)
        bal = give_stars(message.from_user.id, amt, is_deposit=True)
        await message.answer(f"✅ Зачислено +{amt} ⭐. Баланс: <b>{bal} ⭐</b>", parse_mode="HTML")

    @dp.message(F.text & ~F.text.startswith("/"))
    async def on_report_text(message: Message):
        uid = message.from_user.id
        started = PENDING_REPORTS.get(uid)
        if not started:
            return
        now = int(time.time())
        PENDING_REPORTS.pop(uid, None)
        if (now - started) > REPORT_TIMEOUT_SECONDS:
            await message.answer("⌛ Время ожидания вышло. Отправьте <code>/report</code> заново.", parse_mode="HTML")
            return

        text = (message.text or "").strip()
        if not text:
            await message.answer("⚠️ Пустой текст. Отправьте <code>/report</code> заново.", parse_mode="HTML")
            return

        uname = message.from_user.username or ""
        fname = message.from_user.first_name or "Player"
        with db_conn() as conn:
            row = conn.execute(
                "INSERT INTO reports (user_id, username, first_name, text, created_at) VALUES (?, ?, ?, ?, ?) RETURNING id",
                (uid, uname, fname, text, now),
            ).fetchone()
            report_id = row["id"]
            conn.commit()

        handle_str = f"@{uname}" if uname else "без username"
        await notify_admin(
            message.bot,
            f"🚨 <b>Новый репорт #{report_id}</b>\n"
            f"👤 {fname} ({handle_str}, ID: <code>{uid}</code>)\n"
            f"📝 {text}",
        )
        await message.answer(f"✅ Репорт #{report_id} отправлен администратору.")


async def handle_index(request: web.Request) -> web.Response:
    if not WEBAPP_HTML_PATH.exists():
        return web.Response(text="webapp/index.html not found", status=404)
    return web.Response(text=WEBAPP_HTML_PATH.read_text(encoding="utf-8"), content_type="text/html")


async def handle_script(request: web.Request) -> web.Response:
    if not WEBAPP_JS_PATH.exists():
        return web.Response(text="webapp/script.js not found", status=404)
    return web.Response(text=WEBAPP_JS_PATH.read_text(encoding="utf-8"), content_type="application/javascript")


async def handle_asset(request: web.Request) -> web.Response:
    name = request.match_info.get("name", "")
    safe_name = Path(name).name
    path = WEBAPP_ASSETS_DIR / safe_name
    if not path.exists() or not path.is_file():
        return web.Response(status=404)
    ext = path.suffix.lower()
    ctype = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
        ".svg": "image/svg+xml",
    }.get(ext, "application/octet-stream")
    return web.Response(body=path.read_bytes(), content_type=ctype)


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True})


async def handle_state(request: web.Request) -> web.Response:
    user_id = int(request.query.get("user_id", "0"))
    if user_id <= 0:
        return web.json_response({"error": "user_id required"}, status=400)
    return web.json_response(build_state(user_id, request.query.get("username", ""), request.query.get("first_name", "Player")))


async def handle_check_referrals(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    if user_id <= 0:
        return web.json_response({"error": "user_id required"}, status=400)
    u = ensure_user(user_id)
    refs = int(u["referrals"] or 0)
    return web.json_response({
        "referrals": refs,
        "message": f"Активных рефералов: {refs}. Награды за них уже учтены.",
        "state": build_state(user_id),
    })


async def handle_create_invoice(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    amount = int(data.get("amount", 0))
    if user_id <= 0 or amount < MIN_DEPOSIT:
        return web.json_response({"error": f"Минимум {MIN_DEPOSIT} ⭐"}, status=400)
    link = await bot.create_invoice_link(
        title=f"Пополнение {amount} ⭐",
        description=f"+{amount} ⭐ на баланс UPGRADERGIFT",
        payload=f"stars_deposit:{amount}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=f"{amount} Stars", amount=amount)],
    )
    return web.json_response({"invoice_link": link})


async def handle_open_case(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    case_id = str(data.get("case_id", ""))
    case = CASES.get(case_id)
    if user_id <= 0 or not case:
        return web.json_response({"error": "Неверный запрос"}, status=400)
    u = ensure_user(user_id)
    now = int(time.time())

    if case.get("is_daily"):
        if u["last_daily_spin"] and (now - u["last_daily_spin"]) < DAILY_SPIN_SECONDS:
            return web.json_response({"error": "Бесплатный кейс доступен раз в 24 часа"}, status=400)
        picked = random.choices(case["pool"], weights=[p["weight"] for p in case["pool"]], k=1)[0]
        stars_win = int(picked["value"])
        with db_conn() as conn:
            conn.execute("UPDATE users SET stars = stars + ?, last_daily_spin = ? WHERE user_id = ?", (stars_win, now, user_id))
            conn.execute(
                "INSERT INTO case_spins (user_id, case_id, won_kind, won_id, won_name, won_value, created_at) VALUES (?, ?, 'stars', ?, ?, ?, ?)",
                (user_id, case_id, picked["id"], picked["name"], stars_win, now),
            )
            conn.commit()
        return web.json_response({
            "won": {"kind": "stars", "id": picked["id"], "name": picked["name"], "value": stars_win, "rarity": picked["rarity"], "emoji": "⭐", "image": ""},
            "state": build_state(user_id),
        })

    if u["stars"] < case["price"]:
        return web.json_response({"error": "Недостаточно звёзд"}, status=400)

    if case.get("no_drop"):
        with db_conn() as conn:
            conn.execute("UPDATE users SET stars = stars - ? WHERE user_id = ?", (case["price"], user_id))
            conn.execute(
                "INSERT INTO case_spins (user_id, case_id, won_kind, won_id, won_name, won_value, created_at) VALUES (?, ?, 'none', 'none', 'НИЧЕГО', 0, ?)",
                (user_id, case_id, now),
            )
            conn.commit()
        return web.json_response({
            "won": {"kind": "none", "id": "none", "name": "НИЧЕГО", "value": 0, "rarity": "None", "emoji": "💨", "image": ""},
            "no_drop": True,
            "state": build_state(user_id),
        })

    easter_bonus = 0
    if case_id == "nft_gold" and random.random() < float(case.get("easter_egg_chance", 0)):
        easter_bonus = 15

    pool = case["pool"]
    if case.get("block_nft_drop"):
        pool = [p for p in pool if p["kind"] != "nft" and p.get("weight", 0) > 0]
    else:
        pool = [p for p in pool if p.get("weight", 0) > 0]

    picked = random.choices(pool, weights=[p["weight"] for p in pool], k=1)[0]
    meta = ITEM_CATALOG[picked["id"]]

    with db_conn() as conn:
        conn.execute("UPDATE users SET stars = stars - ? WHERE user_id = ?", (case["price"], user_id))
        if easter_bonus:
            conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (easter_bonus, user_id))

        uid = f"{picked['kind']}_{int(time.time()*1000)}_{random.randint(1000,9999)}"
        conn.execute(
            "INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, image, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'stored', ?)",
            (uid, user_id, meta["id"], meta["name"], meta["value"], meta["rarity"], meta["emoji"], meta["image"], now),
        )
        conn.execute(
            "INSERT INTO case_spins (user_id, case_id, won_kind, won_id, won_name, won_value, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, case_id, picked["kind"], meta["id"], meta["name"], meta["value"], now),
        )
        conn.commit()

    won = {"kind": picked["kind"], "uid": uid, **meta}
    return web.json_response({
        "won": won,
        "easter_egg": f"🥚 Пасхалка! +{easter_bonus} ⭐ бонусом" if easter_bonus else "",
        "state": build_state(user_id),
    })


async def handle_claim_activity(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    u = ensure_user(user_id)
    if u["activity_claimed"]:
        return web.json_response({"error": "Бонус уже получен"}, status=400)
    if u["activity_progress"] < 100:
        return web.json_response({"error": "Нужно 100% активности"}, status=400)
    with db_conn() as conn:
        conn.execute("UPDATE users SET stars = stars + 10, activity_claimed = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
    return web.json_response({"reward": 10, "state": build_state(user_id)})


async def handle_buy_item(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_id = str(data.get("item_id", ""))
    meta = NFT_CATALOG.get(item_id)
    if not meta:
        return web.json_response({"error": "Подарок не найден"}, status=404)
    u = ensure_user(user_id)
    if u["stars"] < meta["value"]:
        return web.json_response({"error": "Недостаточно звёзд"}, status=400)
    now = int(time.time())
    uid = f"nft_{int(time.time()*1000)}_{random.randint(1000,9999)}"
    with db_conn() as conn:
        conn.execute("UPDATE users SET stars = stars - ? WHERE user_id = ?", (meta["value"], user_id))
        conn.execute(
            "INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, image, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'stored', ?)",
            (uid, user_id, meta["id"], meta["name"], meta["value"], meta["rarity"], meta["emoji"], meta["image"], now),
        )
        conn.commit()
    return web.json_response({"item": {"uid": uid, **meta}, "state": build_state(user_id)})


async def handle_craft(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    raw_uids = data.get("item_uids") or []
    if user_id <= 0 or not isinstance(raw_uids, list):
        return web.json_response({"error": "Неверный запрос"}, status=400)

    uids = [str(u) for u in raw_uids if u]
    if len(uids) < 3:
        return web.json_response({"error": "Нужно минимум 3 предмета в слотах"}, status=400)
    if len(uids) > 9:
        return web.json_response({"error": "Максимум 9 слотов для крафта"}, status=400)

    u = ensure_user(user_id)
    inv_map = {it["uid"]: it for it in u["inventory"] if it["status"] == "stored"}
    if len(set(uids)) != len(uids) or any(uid not in inv_map for uid in uids):
        return web.json_response({"error": "Один или несколько предметов недоступны"}, status=400)

    total_value = sum(int(inv_map[uid]["value"]) for uid in uids)
    all_items = list(ITEM_CATALOG.values())
    min_floor, max_cap = _craft_bounds(total_value, [int(x["value"]) for x in all_items])

    lower_pool = [x for x in all_items if min_floor <= int(x["value"]) < total_value]
    if not lower_pool:
        lower_pool = [x for x in all_items if int(x["value"]) < total_value] or all_items

    mid_pool = [x for x in all_items if total_value <= int(x["value"]) <= max_cap]
    high_pool = [x for x in NFT_CATALOG.values() if int(x["value"]) > total_value] or list(NFT_CATALOG.values())

    roll = random.random()
    if roll < 0.78:
        weights = [1.0 / max(1, total_value - int(x["value"]) + 15) for x in lower_pool]
        picked = random.choices(lower_pool, weights=weights, k=1)[0]
    elif roll < 0.92 and mid_pool:
        weights = [1.0 / max(1, int(x["value"]) - total_value + 25) for x in mid_pool]
        picked = random.choices(mid_pool, weights=weights, k=1)[0]
    else:
        weights = [1.0 / max(1, int(x["value"])) for x in high_pool]
        picked = random.choices(high_pool, weights=weights, k=1)[0]

    now = int(time.time())
    kind = "nft" if picked["id"] in NFT_CATALOG else "gift"
    new_uid = f"{kind}_{int(time.time()*1000)}_{random.randint(1000,9999)}"

    with db_conn() as conn:
        placeholders = ",".join("?" for _ in uids)
        conn.execute(
            f"DELETE FROM inventory WHERE user_id = ? AND status = 'stored' AND item_uid IN ({placeholders})",
            [user_id, *uids],
        )
        conn.execute(
            "INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, image, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'stored', ?)",
            (new_uid, user_id, picked["id"], picked["name"], picked["value"], picked["rarity"], picked["emoji"], picked["image"], now),
        )
        conn.commit()

    won = {"kind": kind, "uid": new_uid, **picked}
    is_top_drop = kind == "nft" and int(picked["value"]) >= total_value
    return web.json_response({
        "won": won,
        "total_value": total_value,
        "min_floor": min_floor,
        "max_cap": max_cap,
        "is_top_drop": is_top_drop,
        "state": build_state(user_id),
    })


async def handle_sell_item(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_uid = str(data.get("item_uid", ""))
    u = ensure_user(user_id)
    item = next((it for it in u["inventory"] if it["uid"] == item_uid and it["status"] == "stored"), None)
    if not item:
        return web.json_response({"error": "Предмет не найден"}, status=400)
    sell_val = max(1, int(item["value"]))
    with db_conn() as conn:
        conn.execute("DELETE FROM inventory WHERE item_uid = ? AND user_id = ?", (item_uid, user_id))
        conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (sell_val, user_id))
        conn.commit()
    return web.json_response({"sold_stars": sell_val, "state": build_state(user_id)})


async def handle_withdraw_item(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_uid = str(data.get("item_uid", ""))
    u = ensure_user(user_id)
    item = next((it for it in u["inventory"] if it["uid"] == item_uid and it["status"] == "stored"), None)
    if not item:
        return web.json_response({"error": "Предмет недоступен для вывода"}, status=400)
    now = int(time.time())
    until = now + WITHDRAW_HOLD_SECONDS
    with db_conn() as conn:
        conn.execute(
            "UPDATE inventory SET status = 'withdrawing', withdraw_started_at = ?, withdraw_until = ? WHERE item_uid = ? AND user_id = ?",
            (now, until, item_uid, user_id),
        )
        conn.commit()

    is_nft = item["item_id"] in NFT_CATALOG or str(item_uid).startswith("nft_")
    if is_nft:
        uname = f"@{u['username']}" if u["username"] else "без username"
        await notify_admin(
            bot,
            f"📤 <b>Заявка на вывод NFT</b>\n"
            f"👤 {u['first_name']} ({uname}, ID: <code>{user_id}</code>)\n"
            f"🎁 {item['emoji']} <b>{item['name']}</b> ({item['value']} ⭐)\n"
            f"🔑 UID: <code>{item_uid}</code>\n"
            f"⏳ Холд: 7 дней",
        )

    return web.json_response({"withdraw_until": until, "state": build_state(user_id)})


async def handle_redeem_promo(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    code = str(data.get("code", "")).strip().upper()
    if user_id <= 0 or not code:
        return web.json_response({"error": "Введите промокод"}, status=400)
    u = ensure_user(user_id)
    with db_conn() as conn:
        row = conn.execute("SELECT * FROM promos WHERE code = ?", (code,)).fetchone()
        if not row:
            return web.json_response({"error": "Промокод не найден"}, status=404)
        used_by = json.loads(row["used_by"] or "[]")
        if user_id in used_by or code in u["used_promos"]:
            return web.json_response({"error": "Промокод уже активирован"}, status=400)
        if len(used_by) >= int(row["max_uses"]):
            return web.json_response({"error": "Лимит активаций исчерпан"}, status=400)
        used_by.append(user_id)
        new_used = list(set(u["used_promos"] + [code]))
        reward = int(row["reward"])
        conn.execute("UPDATE promos SET used_by = ? WHERE code = ?", (json.dumps(used_by), code))
        conn.execute(
            "UPDATE users SET stars = stars + ?, used_promos = ? WHERE user_id = ?",
            (reward, json.dumps(new_used), user_id),
        )
        conn.commit()
    return web.json_response({"reward": reward, "state": build_state(user_id)})


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN missing")
    init_db()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    await register_handlers(dp)

    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", handle_index)
    app.router.add_get("/script.js", handle_script)
    app.router.add_get("/assets/{name}", handle_asset)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/state", handle_state)
    app.router.add_post("/api/check_referrals", handle_check_referrals)
    app.router.add_post("/api/create_invoice", handle_create_invoice)
    app.router.add_post("/api/open_case", handle_open_case)
    app.router.add_post("/api/claim_activity", handle_claim_activity)
    app.router.add_post("/api/buy_item", handle_buy_item)
    app.router.add_post("/api/craft", handle_craft)
    app.router.add_post("/api/sell_item", handle_sell_item)
    app.router.add_post("/api/withdraw_item", handle_withdraw_item)
    app.router.add_post("/api/redeem_promo", handle_redeem_promo)

    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, host="0.0.0.0", port=PORT).start()
    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
