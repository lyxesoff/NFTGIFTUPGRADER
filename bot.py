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
        if is_admin(message.from_user.id, mes
