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

ADMIN_ID = 5125109958
ADMIN_USERNAME = "huylop"
ADMIN_FIRST_NAME = "𝔗𝟷𝔪𝔬𝔰𝔥𝔠𝔨𝔄"
ADMIN_LAST_NAME = "T1moshckA"
ADMIN_LANG = "uk"

BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://nftgiftupgrader.onrender.com").rstrip("/")
MIN_DEPOSIT = int(os.getenv("MIN_DEPOSIT", "100"))
PORT = int(os.getenv("PORT", "10000"))

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path("/data") if Path("/data").exists() else Path(".")
DB_PATH = DATA_DIR / "bot_data.sqlite3"
WEBAPP_DIR = BASE_DIR / "webapp"
WEBAPP_HTML_PATH = WEBAPP_DIR / "index.html"
WEBAPP_ASSETS_DIR = WEBAPP_DIR / "assets"

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN missing")

MAINTENANCE_TEXT = "упс извините в програме проходят тех роботи"
ALLOWED_PROMO_LIMITS = (1, 5, 30, 100)
WITHDRAW_HOLD_SECONDS = 7 * 24 * 3600
DAILY_SPIN_SECONDS = 24 * 3600

PROMO_CODES: dict[str, int] = {
    "VIP100": 100,
    "LUXURY777": 777,
    "START50": 50,
}

NFT_CATALOG: dict[str, dict] = {
    "cake": {"id": "cake", "name": "ТОРТИК", "value": 50, "rarity": "Common", "emoji": "🎂"},
    "ring": {"id": "ring", "name": "RING", "value": 150, "rarity": "Epic", "emoji": "💍"},
    "diamond": {"id": "diamond", "name": "DIAMOND", "value": 100, "rarity": "Epic", "emoji": "💎"},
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

NFT_ONLY_CATALOG: dict[str, dict] = {
    k: v for k, v in NFT_CATALOG.items() if k not in ("ring", "diamond", "cake")
}

CASES: dict[str, dict] = {
    "nft_gold": {
        "id": "nft_gold",
        "title": "NFT CASE",
        "subtitle": "Только NFT подарки • без кольца и бриллианта",
        "price": 300,
        "badge": "300 ⭐",
        "image": "/assets/casenft.jpg",
        "pool": [
            {"kind": "nft", "id": nft_id, "weight": max(1, 2000 // max(100, item["value"]))}
            for nft_id, item in NFT_ONLY_CATALOG.items()
        ],
    },
    "random_box": {
        "id": "random_box",
        "title": "RANDOM CASE",
        "subtitle": "Обычно 10 ⭐ • иногда кольцо 💍 и NFT",
        "price": 100,
        "badge": "100 ⭐",
        "image": "/assets/caserandom.jpg",
        "pool": [
            {"kind": "stars", "id": "stars_10", "name": "10 ЗВЕЗД", "value": 10, "rarity": "Common", "emoji": "⭐", "weight": 82},
            {"kind": "nft", "id": "ring", "name": "RING", "value": 150, "rarity": "Epic", "emoji": "💍", "weight": 10},
            {"kind": "nft", "id": "diamond", "name": "DIAMOND", "value": 100, "rarity": "Epic", "emoji": "💎", "weight": 5},
            {"kind": "nft", "id": "vice_cream", "name": "VICE CREAM", "value": 417, "rarity": "Rare", "emoji": "🍦", "weight": 2},
            {"kind": "nft", "id": "mirage_lamp", "name": "MIRAGE LAMP", "value": 518, "rarity": "Rare", "emoji": "🏮", "weight": 1},
        ],
    },
}

DAILY_POOL = [
    {"id": "heart", "label": "Сердечко", "emoji": "🤍", "kind": "heart", "value": 0, "weight": 35},
    {"id": "star_1", "label": "+1 Звезда", "emoji": "⭐", "kind": "stars", "value": 1, "weight": 40},
    {"id": "star_4", "label": "+4 Звезды", "emoji": "🌟", "kind": "stars", "value": 4, "weight": 20},
    {"id": "cake_gift", "label": "Тортик", "emoji": "🎂", "kind": "nft", "nft_id": "cake", "value": 50, "weight": 5},
]

ADMIN_PROMO_DRAFTS: dict[int, dict] = {}
ADMIN_AWAITING_INPUT: dict[int, str] = {}


def is_admin_user(user_id: int | None, username: str | None = None) -> bool:
    if user_id is not None and int(user_id) == ADMIN_ID:
        return True
    if username and username.lstrip("@").lower() == ADMIN_USERNAME:
        return True
    return False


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
            deposited_stars INTEGER DEFAULT 0,
            activity_progress INTEGER DEFAULT 25,
            activity_claimed INTEGER DEFAULT 0,
            last_daily_spin INTEGER DEFAULT 0,
            referrer_id INTEGER DEFAULT NULL,
            used_promos TEXT DEFAULT '[]',
            created_at INTEGER DEFAULT 0
        )
        """
    )
    cols = [r[1] for r in cur.execute("PRAGMA table_info(users)").fetchall()]
    if "deposited_stars" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN deposited_stars INTEGER DEFAULT 0")
    if "activity_progress" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN activity_progress INTEGER DEFAULT 25")
    if "activity_claimed" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN activity_claimed INTEGER DEFAULT 0")
    if "last_daily_spin" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN last_daily_spin INTEGER DEFAULT 0")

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
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS promos (
            code TEXT PRIMARY KEY,
            reward INTEGER NOT NULL,
            max_uses INTEGER NOT NULL,
            used_by TEXT DEFAULT '[]',
            created_at INTEGER DEFAULT 0
        )
        """
    )
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('maintenance', '0')")
    for p_code, p_reward in PROMO_CODES.items():
        cur.execute(
            "INSERT OR IGNORE INTO promos (code, reward, max_uses, used_by, created_at) VALUES (?, ?, 100, '[]', ?)",
            (p_code.upper(), int(p_reward), int(time.time())),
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
            INSERT INTO users (
                user_id, username, first_name, stars, deposited_stars,
                activity_progress, activity_claimed, last_daily_spin,
                referrer_id, used_promos, created_at
            )
            VALUES (?, ?, ?, 0, 0, 25, 0, 0, ?, '[]', ?)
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

    inventory = [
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
        for r in inv_rows
    ]

    return {
        "user_id": row["user_id"],
        "username": row["username"],
        "first_name": row["first_name"],
        "stars": row["stars"],
        "deposited_stars": row["deposited_stars"] or 0,
        "activity_progress": row["activity_progress"] if row["activity_progress"] is not None else 25,
        "activity_claimed": bool(row["activity_claimed"]),
        "last_daily_spin": row["last_daily_spin"] or 0,
        "referrer_id": row["referrer_id"],
        "referrals_count": ref_count,
        "used_promos": json.loads(row["used_promos"] or "[]"),
        "inventory": inventory,
    }


def is_maintenance_on() -> bool:
    conn = db_conn()
    row = conn.execute("SELECT value FROM settings WHERE key = 'maintenance'").fetchone()
    conn.close()
    return bool(row and str(row["value"]) == "1")


def set_maintenance_state(enabled: bool) -> bool:
    conn = db_conn()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES ('maintenance', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        ("1" if enabled else "0",),
    )
    conn.commit()
    conn.close()
    return bool(enabled)


def give_stars_to_user(target_user_id: int, amount: int, username: str = "", first_name: str = "") -> int:
    ensure_user(target_user_id, username=username, first_name=first_name)
    conn = db_conn()
    conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (int(amount), int(target_user_id)))
    conn.commit()
    new_bal = conn.execute("SELECT stars FROM users WHERE user_id = ?", (int(target_user_id),)).fetchone()["stars"]
    conn.close()
    return int(new_bal)


def create_promo_code(code: str, reward: int, max_uses: int) -> tuple[bool, str]:
    clean = (code or "").strip().upper()
    if not clean or len(clean) > 32:
        return False, "Неверный код промокода (1-32 символа)."
    if int(reward) <= 0 or int(reward) > 10_000_000:
        return False, "Награда должна быть больше 0."
    if int(max_uses) not in ALLOWED_PROMO_LIMITS:
        return False, "Лимит может быть только: 1, 5, 30 или 100."

    conn = db_conn()
    conn.execute(
        """
        INSERT INTO promos (code, reward, max_uses, used_by, created_at)
        VALUES (?, ?, ?, '[]', ?)
        ON CONFLICT(code) DO UPDATE SET
            reward = excluded.reward,
            max_uses = excluded.max_uses,
            used_by = '[]',
            created_at = excluded.created_at
        """,
        (clean, int(reward), int(max_uses), int(time.time())),
    )
    conn.commit()
    conn.close()
    return True, f"Промокод <code>{clean}</code> сохранён: <b>+{int(reward)} ⭐</b>, лимит: <b>{int(max_uses)}</b> чел."


def list_promo_codes() -> list[dict]:
    conn = db_conn()
    rows = conn.execute("SELECT * FROM promos ORDER BY created_at DESC, code ASC").fetchall()
    conn.close()
    result = []
    for r in rows:
        used = json.loads(r["used_by"] or "[]")
        result.append(
            {
                "code": r["code"],
                "reward": int(r["reward"]),
                "max_uses": int(r["max_uses"]),
                "used_count": len(used),
                "left": max(0, int(r["max_uses"]) - len(used)),
            }
        )
    return result


def redeem_promo_code(user_id: int, code: str) -> tuple[bool, str, int]:
    clean = (code or "").strip().upper()
    if not clean:
        return False, "Введите промокод", 0

    ensure_user(user_id)
    conn = db_conn()
    row = conn.execute("SELECT * FROM promos WHERE code = ?", (clean,)).fetchone()
    if not row:
        conn.close()
        return False, "Неверный промокод", 0

    used_by = json.loads(row["used_by"] or "[]")
    max_uses = int(row["max_uses"])
    reward = int(row["reward"])

    if int(user_id) in used_by:
        conn.close()
        return False, "Вы уже активировали этот промокод", 0

    if len(used_by) >= max_uses:
        conn.close()
        return False, "Лимит активаций промокода исчерпан", 0

    used_by.append(int(user_id))
    u_row = conn.execute("SELECT used_promos FROM users WHERE user_id = ?", (int(user_id),)).fetchone()
    u_promos = json.loads((u_row["used_promos"] if u_row else None) or "[]")
    if clean not in u_promos:
        u_promos.append(clean)

    conn.execute("UPDATE promos SET used_by = ? WHERE code = ?", (json.dumps(used_by), clean))
    conn.execute(
        "UPDATE users SET stars = stars + ?, used_promos = ? WHERE user_id = ?",
        (reward, json.dumps(u_promos), int(user_id)),
    )
    conn.commit()
    conn.close()
    return True, "Активировано", reward


async def notify_admins(bot: Bot, text: str):
    try:
        await bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    except Exception as exc:
        logging.warning("Admin notify error %s: %s", ADMIN_ID, exc)


def admin_panel_kb() -> InlineKeyboardMarkup:
    maint = is_maintenance_on()
    maint_btn_text = "🔴 Выключить техработы" if maint else "🟢 Включить техработы"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⭐ Выдать себе +100", callback_data="adm:give_self:100"),
                InlineKeyboardButton(text="⭐ Выдать себе +1000", callback_data="adm:give_self:1000"),
            ],
            [
                InlineKeyboardButton(text="🎟 Создать промокод", callback_data="adm:promo_new"),
                InlineKeyboardButton(text="📋 Промокоды", callback_data="adm:promo_list"),
            ],
            [
                InlineKeyboardButton(text=maint_btn_text, callback_data="adm:toggle_maint"),
                InlineKeyboardButton(text="📤 Заявки (7д)", callback_data="adm:withdraws"),
            ],
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data="adm:stats"),
                InlineKeyboardButton(text="🔄 Обновить", callback_data="adm:home"),
            ],
        ]
    )


def promo_limits_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1 (кто успеет)", callback_data="adm:plim:1"),
                InlineKeyboardButton(text="5 чел.", callback_data="adm:plim:5"),
                InlineKeyboardButton(text="30 чел.", callback_data="adm:plim:30"),
                InlineKeyboardButton(text="100 чел.", callback_data="adm:plim:100"),
            ],
            [InlineKeyboardButton(text="⬅️ Назад в админку", callback_data="adm:home")],
        ]
    )


def render_admin_text() -> str:
    sync_expired_withdrawals()
    conn = db_conn()
    users_cnt = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    stars_sum = conn.execute("SELECT COALESCE(SUM(stars), 0) AS s FROM users").fetchone()["s"]
    hold_cnt = conn.execute("SELECT COUNT(*) AS c FROM inventory WHERE status = 'withdrawing'").fetchone()["c"]
    promos_cnt = conn.execute("SELECT COUNT(*) AS c FROM promos").fetchone()["c"]
    conn.close()
    maint_status = "ВКЛЮЧЕНЫ (доступ только у админа)" if is_maintenance_on() else "ВЫКЛЮЧЕНЫ"
    return (
        f"👑 <b>АДМИН-ПАНЕЛЬ (@{ADMIN_USERNAME})</b>\n"
        f"👤 Админ: <code>{ADMIN_ID}</code> • {ADMIN_FIRST_NAME} {ADMIN_LAST_NAME} ({ADMIN_LANG})\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"🛠 Техработы: <b>{maint_status}</b>\n"
        f"👥 Игроков в базе: <code>{users_cnt}</code>\n"
        f"⭐ Всего звёзд на балансах: <code>{stars_sum}</code>\n"
        f"🎟 Промокодов в базе: <code>{promos_cnt}</code>\n"
        f"⏳ Предметов на 7-дневном выводе: <code>{hold_cnt}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Команды: <code>/give 1000</code>, <code>/addpromo КОД 250 5</code> (лимит: 1, 5, 30, 100), <code>/tech on|off</code>"
    )


async def send_admin_panel(message: Message):
    uid = message.from_user.id if message.from_user else 0
    uname = message.from_user.username if message.from_user else ""
    if not is_admin_user(uid, uname):
        await message.answer(f"⛔ Доступ запрещён. Ваш ID: <code>{uid}</code>", parse_mode="HTML")
        return
    ensure_user(
        ADMIN_ID,
        username=uname or ADMIN_USERNAME,
        first_name=(message.from_user.first_name if message.from_user else "") or ADMIN_FIRST_NAME,
    )
    await message.answer(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")


async def register_bot_handlers(dp: Dispatcher, bot: Bot):
    @dp.message(Command("admin"))
    async def cmd_admin(message: Message):
        await send_admin_panel(message)

    @dp.message.outer_middleware()
    async def maintenance_msg_mw(handler, event, data):
        if isinstance(event, Message) and event.from_user:
            if (event.text or "").strip().lower().startswith("/admin"):
                return await handler(event, data)
            if is_maintenance_on() and not is_admin_user(event.from_user.id, event.from_user.username):
                await event.answer(MAINTENANCE_TEXT)
                return
        return await handler(event, data)

    @dp.callback_query.outer_middleware()
    async def maintenance_cb_mw(handler, event, data):
        if isinstance(event, CallbackQuery) and event.from_user:
            if (event.data or "").startswith("adm:"):
                return await handler(event, data)
            if is_maintenance_on() and not is_admin_user(event.from_user.id, event.from_user.username):
                await event.answer(MAINTENANCE_TEXT, show_alert=True)
                return
        return await handler(event, data)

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

        rows = [
            [
                InlineKeyboardButton(
                    text="👑 Открыть NFT Lounge",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
        if is_admin_user(message.from_user.id, message.from_user.username):
            rows.append([InlineKeyboardButton(text="🛠 Админ-панель", callback_data="adm:home")])

        kb = InlineKeyboardMarkup(inline_keyboard=rows)
        await message.answer(
            "✨ <b>LUXURY NFT LOUNGE</b> ✨\n\n"
            f"⭐ Ваш баланс: <b>{u['stars']}</b>\n"
            f"👜 Подарков в инвентаре: <b>{len(u['inventory'])}</b>\n\n"
            "Открывайте приложение и пополняйте баланс внутри него.",
            reply_markup=kb,
            parse_mode="HTML",
        )

    @dp.callback_query(F.data.startswith("adm:"))
    async def cb_admin(call: CallbackQuery):
        if not is_admin_user(call.from_user.id, call.from_user.username):
            await call.answer("Нет прав", show_alert=True)
            return

        action = call.data.split(":", 1)[1]
        if action in ("home", "refresh"):
            try:
                await call.message.edit_text(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")
            except Exception as exc:
                if "message is not modified" not in str(exc):
                    raise
            await call.answer()
            return

        if action == "stats":
            try:
                await call.message.edit_text(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")
            except Exception as exc:
                if "message is not modified" not in str(exc):
                    raise
            await call.answer("Статистика обновлена")
            return

        if action.startswith("give_self:"):
            amt = int(action.split(":", 1)[1])
            new_bal = give_stars_to_user(
                call.from_user.id,
                amt,
                username=call.from_user.username or ADMIN_USERNAME,
                first_name=call.from_user.first_name or ADMIN_FIRST_NAME,
            )
            try:
                await call.message.edit_text(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")
            except Exception as exc:
                if "message is not modified" not in str(exc):
                    raise
            await call.answer(f"Начислено +{amt} ⭐. Баланс: {new_bal} ⭐", show_alert=True)
            return

        if action == "toggle_maint":
            new_state = set_maintenance_state(not is_maintenance_on())
            try:
                await call.message.edit_text(render_admin_text(), reply_markup=admin_panel_kb(), parse_mode="HTML")
            except Exception as exc:
                if "message is not modified" not in str(exc):
                    raise
            await call.answer("Техработы ВКЛЮЧЕНЫ" if new_state else "Техработы ВЫКЛЮЧЕНЫ", show_alert=True)
            return

        if action == "promo_new":
            ADMIN_AWAITING_INPUT[call.from_user.id] = "promo_code"
            ADMIN_PROMO_DRAFTS[call.from_user.id] = {}
            await call.message.answer(
                "🎟 <b>Создание промокода (Шаг 1/3)</b>\n"
                "Напиши название промокода (например: <code>NEWYEAR</code>):",
                parse_mode="HTML",
            )
            await call.answer()
            return

        if action.startswith("plim:"):
            lim = int(action.split(":", 1)[1])
            draft = ADMIN_PROMO_DRAFTS.get(call.from_user.id)
            if not draft or "code" not in draft or "reward" not in draft:
                await call.answer("Сначала начни создание промокода", show_alert=True)
                return
            ok, msg = create_promo_code(draft["code"], draft["reward"], lim)
            ADMIN_PROMO_DRAFTS.pop(call.from_user.id, None)
            ADMIN_AWAITING_INPUT.pop(call.from_user.id, None)
            await call.message.answer(msg if ok else f"❌ {msg}", parse_mode="HTML")
            await call.answer()
            return

        if action == "promo_list":
            items = list_promo_codes()
            if not items:
                await call.message.answer("Промокодов пока нет.")
            else:
                lines = [
                    f"• <code>{p['code']}</code>: <b>+{p['reward']} ⭐</b> | {p['used_count']}/{p['max_uses']} (осталось {p['left']})"
                    for p in items
                ]
                await call.message.answer("📋 <b>Список промокодов:</b>\n" + "\n".join(lines), parse_mode="HTML")
            await call.answer()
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
                txt = "📤 <b>АКТИВНЫЕ 7-ДНЕВНЫЕ ВЫВОДЫ</b>\n\nСейчас нет предметов на холде."
            else:
                lines = ["📤 <b>АКТИВНЫЕ 7-ДНЕВНЫЕ ВЫВОДЫ</b>\n"]
                for r in rows:
                    rem = max(0, (r["withdraw_until"] or now) - now)
                    days = rem // 86400
                    hours = (rem % 86400) // 3600
                    uname = f"@{r['username']}" if r["username"] else f"ID {r['user_id']}"
                    lines.append(
                        f"• <b>{r['emoji']} {r['name']}</b> ({r['value']} ⭐) — {uname} (<code>{r['user_id']}</code>) | осталось: <b>{days}д {hours}ч</b>"
                    )
                txt = "\n".join(lines)

            try:
                await call.message.edit_text(txt, reply_markup=admin_panel_kb(), parse_mode="HTML")
            except Exception as exc:
                if "message is not modified" not in str(exc):
                    raise
            await call.answer()

    @dp.message(Command("give"))
    async def cmd_give(message: Message):
        if not is_admin_user(message.from_user.id, message.from_user.username):
            await message.answer("⛔ Доступ запрещён.")
            return
        parts = (message.text or "").split()
        if len(parts) == 2 and parts[1].isdigit():
            amt = int(parts[1])
            bal = give_stars_to_user(message.from_user.id, amt, message.from_user.username or ADMIN_USERNAME, message.from_user.first_name or ADMIN_FIRST_NAME)
            await message.answer(f"✅ Выдано себе <b>+{amt} ⭐</b>. Баланс: <b>{bal} ⭐</b>", parse_mode="HTML")
        elif len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            target_id = int(parts[1])
            amt = int(parts[2])
            bal = give_stars_to_user(target_id, amt)
            await message.answer(f"✅ Выдано игроку <code>{target_id}</code> <b>+{amt} ⭐</b>. Баланс: <b>{bal} ⭐</b>", parse_mode="HTML")
        else:
            await message.answer("Использование: <code>/give 1000</code> или <code>/give ID 1000</code>", parse_mode="HTML")

    @dp.message(Command("addpromo"))
    async def cmd_addpromo(message: Message):
        if not is_admin_user(message.from_user.id, message.from_user.username):
            await message.answer("⛔ Доступ запрещён.")
            return
        parts = (message.text or "").split()
        if len(parts) != 4 or not parts[2].isdigit() or not parts[3].isdigit():
            await message.answer("Использование: <code>/addpromo КОД НАГРАДА ЛИМИТ</code> (лимит: 1, 5, 30, 100)", parse_mode="HTML")
            return
        ok, msg = create_promo_code(parts[1], int(parts[2]), int(parts[3]))
        await message.answer(msg if ok else f"❌ {msg}", parse_mode="HTML")

    @dp.message(Command("tech"))
    async def cmd_tech(message: Message):
        if not is_admin_user(message.from_user.id, message.from_user.username):
            await message.answer("⛔ Доступ запрещён.")
            return
        parts = (message.text or "").split()
        if len(parts) == 2 and parts[1].lower() in ("on", "1", "true"):
            set_maintenance_state(True)
            await message.answer(f"🛠 Техработы <b>ВКЛЮЧЕНЫ</b>. Остальным бот пишет: <code>{MAINTENANCE_TEXT}</code>", parse_mode="HTML")
        elif len(parts) == 2 and parts[1].lower() in ("off", "0", "false"):
            set_maintenance_state(False)
            await message.answer("✅ Техработы <b>ВЫКЛЮЧЕНЫ</b>.", parse_mode="HTML")
        else:
            await message.answer("Использование: <code>/tech on</code> или <code>/tech off</code>", parse_mode="HTML")

    @dp.message(F.text & ~F.text.startswith("/"))
    async def admin_wizard_text(message: Message):
        step = ADMIN_AWAITING_INPUT.get(message.from_user.id)
        if not step or not is_admin_user(message.from_user.id, message.from_user.username):
            return
        txt = (message.text or "").strip()
        if step == "promo_code":
            ADMIN_PROMO_DRAFTS[message.from_user.id] = {"code": txt.upper()}
            ADMIN_AWAITING_INPUT[message.from_user.id] = "promo_reward"
            await message.answer(
                f"Код: <code>{txt.upper()}</code>\n"
                "<b>Шаг 2/3:</b> Сколько ⭐ даёт промокод? (напиши число, например <code>250</code>)",
                parse_mode="HTML",
            )
        elif step == "promo_reward":
            if not txt.isdigit() or int(txt) <= 0:
                await message.answer("❌ Введи положительное число звёзд.")
                return
            ADMIN_PROMO_DRAFTS[message.from_user.id]["reward"] = int(txt)
            ADMIN_AWAITING_INPUT[message.from_user.id] = "promo_limit"
            await message.answer(
                f"Награда: <b>+{int(txt)} ⭐</b>\n"
                "<b>Шаг 3/3:</b> Выбери, сколько человек могут активировать промокод:",
                reply_markup=promo_limits_kb(),
                parse_mode="HTML",
            )

    @dp.pre_checkout_query()
    async def on_pre_checkout(pre_checkout_query: PreCheckoutQuery):
        payload = pre_checkout_query.invoice_payload or ""
        if payload.startswith("stars_deposit:"):
            try:
                amount = int(payload.split(":", 1)[1])
                if amount >= 50:
                    await pre_checkout_query.answer(ok=True)
                    return
            except ValueError:
                pass
        await pre_checkout_query.answer(
            ok=False,
            error_message="Некорректная сумма пополнения.",
        )

    @dp.message(F.successful_payment)
    async def on_successful_payment(message: Message):
        sp = message.successful_payment
        amount = int(sp.total_amount)
        uid = message.from_user.id
        u = ensure_user(uid, message.from_user.username or "", message.from_user.first_name or "Player")

        conn = db_conn()
        conn.execute(
            """
            UPDATE users
            SET stars = stars + ?,
                deposited_stars = deposited_stars + ?,
                activity_progress = MIN(100, activity_progress + 15)
            WHERE user_id = ?
            """,
            (amount, amount, uid),
        )
        ref_id = u.get("referrer_id")
        if ref_id:
            bonus = max(1, amount // 10)
            conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (bonus, ref_id))
        conn.commit()
        conn.close()

        updated = ensure_user(uid)
        await message.answer(
            f"✅ Оплата прошла! Зачислено <b>+{amount} ⭐</b>.\n"
            f"Текущий баланс: <b>{updated['stars']} ⭐</b>",
            parse_mode="HTML",
        )


def build_app_state(user_id: int, username: str = "", first_name: str = "") -> dict:
    u = ensure_user(user_id, username, first_name)
    now = int(time.time())
    cases_payload = []
    for c in CASES.values():
        if c["id"] == "nft_gold":
            drops_list = [
                {
                    "kind": "nft",
                    "id": item["id"],
                    "name": item["name"],
                    "value": item["value"],
                    "rarity": item["rarity"],
                    "emoji": item["emoji"],
                }
                for item in NFT_ONLY_CATALOG.values()
            ]
        else:
            drops_list = [
                {
                    "kind": p.get("kind", "nft"),
                    "id": p["id"],
                    "name": p["name"],
                    "value": p["value"],
                    "rarity": p["rarity"],
                    "emoji": p["emoji"],
                }
                for p in c["pool"]
            ]
        cases_payload.append(
            {
                "id": c["id"],
                "title": c["title"],
                "subtitle": c["subtitle"],
                "price": c["price"],
                "badge": c["badge"],
                "image": c.get("image", ""),
                "drops": drops_list,
            }
        )

    inv_payload = []
    for it in u["inventory"]:
        rem = max(0, (it["withdraw_until"] or now) - now) if it["status"] == "withdrawing" else 0
        inv_payload.append({**it, "remaining_seconds": rem})

    daily_rem = max(0, (u["last_daily_spin"] + DAILY_SPIN_SECONDS) - now) if u["last_daily_spin"] else 0
    shop_items = sorted(list(NFT_CATALOG.values()), key=lambda x: x["value"])

    return {
        "user": {
            "id": u["user_id"],
            "username": u["username"],
            "first_name": u["first_name"],
            "stars": u["stars"],
            "deposited_stars": u["deposited_stars"],
            "activity_progress": u["activity_progress"],
            "activity_claimed": u["activity_claimed"],
            "daily_remaining_seconds": daily_rem,
            "referrals_count": u["referrals_count"],
            "min_deposit": MIN_DEPOSIT,
        },
        "cases": cases_payload,
        "inventory": inv_payload,
        "catalog": list(NFT_CATALOG.values()),
        "shop_items": shop_items,
        "daily_pool": DAILY_POOL,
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
    if is_maintenance_on() and not is_admin_user(user_id, request.query.get("username", "")):
        return web.json_response({"error": MAINTENANCE_TEXT, "maintenance": True}, status=503)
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

    if user_id <= 0 or amount < 50:
        return web.json_response(
            {"error": "Минимальная сумма пополнения — 50 ⭐"},
            status=400,
        )

    ensure_user(user_id)
    invoice_link = await bot.create_invoice_link(
        title=f"Пополнение {amount} ⭐",
        description=f"Пополнение баланса в приложении на {amount} звёзд",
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
        return web.json_response({"error": "Неверный запрос"}, status=400)

    u = ensure_user(user_id)
    price = case["price"]
    if u["stars"] < price:
        return web.json_response(
            {"error": f"Недостаточно звёзд! Нужно {price} ⭐"},
            status=400,
        )

    conn = db_conn()
    conn.execute(
        "UPDATE users SET stars = stars - ?, activity_progress = MIN(100, activity_progress + 5) WHERE user_id = ?",
        (price, user_id),
    )

    if case_id == "nft_gold":
        pool = [
            p for p in (case.get("pool") or [])
            if p.get("kind") == "nft" and p.get("id") in NFT_ONLY_CATALOG
        ]
        if not pool:
            pool = [{"kind": "nft", "id": nft_id, "weight": 1} for nft_id in NFT_ONLY_CATALOG]
        weights = [max(1, int(p.get("weight", 1))) for p in pool]
        picked = random.choices(pool, weights=weights, k=1)[0]
        nft_meta = NFT_ONLY_CATALOG[picked["id"]]
        item_uid = f"nft_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        conn.execute(
            """
            INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')
            """,
            (
                item_uid,
                user_id,
                nft_meta["id"],
                nft_meta["name"],
                int(nft_meta["value"]),
                nft_meta.get("rarity", "Epic"),
                nft_meta.get("emoji", "🎁"),
            ),
        )
        conn.commit()
        conn.close()
        won = {
            "kind": "nft",
            "uid": item_uid,
            "id": nft_meta["id"],
            "name": nft_meta["name"],
            "value": int(nft_meta["value"]),
            "rarity": nft_meta.get("rarity", "Epic"),
            "emoji": nft_meta.get("emoji", "🎁"),
        }
    elif case_id == "random_box":
        pool = case.get("pool") or []
        weights = [max(1, int(p.get("weight", 1))) for p in pool]
        picked = random.choices(pool, weights=weights, k=1)[0]
        if picked.get("kind") == "stars":
            reward_stars = int(picked.get("value", 10))
            conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (reward_stars, user_id))
            conn.commit()
            conn.close()
            won = {
                "kind": "stars",
                "id": picked.get("id", "stars_10"),
                "name": picked.get("name", "10 ЗВЕЗД"),
                "value": reward_stars,
                "stars_added": reward_stars,
                "emoji": picked.get("emoji", "⭐"),
            }
        else:
            nft_meta = NFT_CATALOG[picked["id"]]
            item_uid = f"nft_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
            conn.execute(
                """
                INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')
                """,
                (
                    item_uid,
                    user_id,
                    nft_meta["id"],
                    nft_meta["name"],
                    int(nft_meta["value"]),
                    nft_meta.get("rarity", "Epic"),
                    nft_meta.get("emoji", "💍"),
                ),
            )
            conn.commit()
            conn.close()
            won = {
                "kind": "nft",
                "uid": item_uid,
                "id": nft_meta["id"],
                "name": nft_meta["name"],
                "value": int(nft_meta["value"]),
                "rarity": nft_meta.get("rarity", "Epic"),
                "emoji": nft_meta.get("emoji", "💍"),
            }
    else:
        conn.rollback()
        conn.close()
        return web.json_response({"error": "Кейс не настроен"}, status=400)

    return web.json_response({"won": won, "state": build_app_state(user_id)})


async def handle_api_sell(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_uid = str(data.get("item_uid", ""))
    u = ensure_user(user_id)

    target = next((x for x in u["inventory"] if x["uid"] == item_uid), None)
    if not target:
        return web.json_response({"error": "Предмет не найден"}, status=404)
    if target["status"] == "withdrawing":
        return web.json_response({"error": "Предмет на 7-дневном выводе — продать нельзя!"}, status=400)

    sell_stars = max(1, int(target["value"] * 0.8))
    conn = db_conn()
    conn.execute("DELETE FROM inventory WHERE item_uid = ? AND user_id = ?", (item_uid, user_id))
    conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (sell_stars, user_id))
    conn.commit()
    conn.close()
    return web.json_response({"sold_stars": sell_stars, "state": build_app_state(user_id)})


async def handle_api_buy_shop(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_id = str(data.get("item_id", ""))
    tgt = NFT_CATALOG.get(item_id)
    if user_id <= 0 or not tgt:
        return web.json_response({"error": "Товар не найден"}, status=404)
    u = ensure_user(user_id)
    price = int(tgt["value"])
    if u["stars"] < price:
        return web.json_response({"error": f"Недостаточно звёзд! Нужно {price} ⭐"}, status=400)

    item_uid = f"nft_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
    conn = db_conn()
    conn.execute("UPDATE users SET stars = stars - ? WHERE user_id = ?", (price, user_id))
    conn.execute(
        """
        INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')
        """,
        (item_uid, user_id, tgt["id"], tgt["name"], tgt["value"], tgt["rarity"], tgt["emoji"]),
    )
    conn.commit()
    conn.close()
    return web.json_response({"bought": tgt, "uid": item_uid, "state": build_app_state(user_id)})


async def handle_api_upgrade(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    source_uid = str(data.get("source_uid", ""))
    target_id = str(data.get("target_id", ""))
    custom_chance = data.get("chance")

    u = ensure_user(user_id)
    src = next((x for x in u["inventory"] if x["uid"] == source_uid), None)
    tgt = NFT_CATALOG.get(target_id)

    if not src or not tgt:
        return web.json_response({"error": "Неверный предмет или цель"}, status=400)
    if src["status"] == "withdrawing":
        return web.json_response({"error": "Предмет на 7-дневном выводе — апгрейд заблокирован!"}, status=400)
    if tgt["value"] <= src["value"]:
        return web.json_response({"error": "Цель должна быть дороже текущего NFT"}, status=400)

    base_chance = (src["value"] / tgt["value"]) * 95.0
    if custom_chance is not None:
        try:
            chance = round(max(1.0, min(85.0, float(custom_chance))), 2)
        except (ValueError, TypeError):
            chance = round(max(5.0, min(85.0, base_chance)), 2)
    else:
        chance = round(max(5.0, min(85.0, base_chance)), 2)

    success = random.uniform(0, 100) < chance

    conn = db_conn()
    conn.execute(
        "DELETE FROM inventory WHERE item_uid = ? AND user_id = ?",
        (source_uid, user_id),
    )
    conn.execute(
        "UPDATE users SET activity_progress = MIN(100, activity_progress + 5) WHERE user_id = ?",
        (user_id,),
    )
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
            "new_uid": new_item_uid,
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
        return web.json_response({"error": "Предмет не найден"}, status=404)
    if target["status"] == "withdrawing":
        return web.json_response({"error": "Уже поставлено на 7-дневный вывод"}, status=400)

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
        "📤 <b>ЗАЯВКА НА ВЫВОД (7 ДНЕЙ)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Пользователь: {handle} (<code>{user_id}</code>)\n"
        f"🎁 Предмет: <b>{target['emoji']} {target['name']}</b> ({target['value']} ⭐)\n"
        f"⏳ Холд до исчезновения из инвентаря: <b>7 дней</b>\n"
        "━━━━━━━━━━━━━━━━━━━━",
    )

    return web.json_response({"withdraw_until": until, "state": build_app_state(user_id)})


async def handle_api_upgrade_items(request: web.Request) -> web.Response:
    try:
        user_id = int(request.query.get("user_id", "0"))
    except ValueError:
        return web.json_response({"error": "Invalid user_id"}, status=400)
    u = ensure_user(user_id)
    stored_items = [x for x in u["inventory"] if x.get("status") != "withdrawing"]
    targets = sorted(list(NFT_CATALOG.values()), key=lambda x: x["value"])
    return web.json_response({
        "inventory_items": stored_items,
        "targets": targets,
        "theme": {
            "accent": "#8b5cf6",
            "accent_strong": "#6d28d9",
            "bg_deep": "#090814",
            "panel": "#131124",
        },
    })


async def handle_api_promo(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    code = str(data.get("code", "")).strip().upper()
    ok, msg, bonus = redeem_promo_code(user_id, code)
    if not ok:
        return web.json_response({"error": msg}, status=400)
    return web.json_response({"bonus": bonus, "state": build_app_state(user_id)})


async def handle_api_daily_spin(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    if user_id <= 0:
        return web.json_response({"error": "Invalid user_id"}, status=400)

    u = ensure_user(user_id)
    now = int(time.time())
    last_spin = int(u.get("last_daily_spin") or 0)
    if last_spin and (now - last_spin) < DAILY_SPIN_SECONDS:
        rem = DAILY_SPIN_SECONDS - (now - last_spin)
        return web.json_response({"error": "Ежедневная рулетка ещё на кулдауне", "remaining_seconds": rem}, status=400)

    weights = [max(1, int(item.get("weight", 1))) for item in DAILY_POOL]
    picked = random.choices(DAILY_POOL, weights=weights, k=1)[0]

    conn = db_conn()
    conn.execute("UPDATE users SET last_daily_spin = ? WHERE user_id = ?", (now, user_id))
    if picked["kind"] == "stars":
        conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (int(picked["value"]), user_id))
    elif picked["kind"] == "nft":
        nft_meta = NFT_CATALOG.get(picked.get("nft_id", "cake"))
        if nft_meta:
            item_uid = f"nft_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
            conn.execute(
                """
                INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')
                """,
                (item_uid, user_id, nft_meta["id"], nft_meta["name"], nft_meta["value"], nft_meta["rarity"], nft_meta["emoji"]),
            )
    conn.commit()
    conn.close()

    return web.json_response({"prize": picked, "state": build_app_state(user_id)})


async def handle_api_claim_activity(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    if user_id <= 0:
        return web.json_response({"error": "Invalid user_id"}, status=400)
    u = ensure_user(user_id)
    if u.get("activity_claimed"):
        return web.json_response({"error": "Бонус уже получен"}, status=400)
    if int(u.get("activity_progress") or 0) < 100:
        return web.json_response({"error": "Нужно 100% прогресса активности"}, status=400)

    conn = db_conn()
    conn.execute("UPDATE users SET stars = stars + 10, activity_claimed = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    return web.json_response({"bonus": 10, "state": build_app_state(user_id)})


async def handle_asset_file(request: web.Request) -> web.Response:
    name = Path(request.match_info.get("filename", "")).name
    if not name or not WEBAPP_ASSETS_DIR.exists():
        return web.Response(status=404)
    candidates = [WEBAPP_ASSETS_DIR / name]
    stem = Path(name).stem
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidates.append(WEBAPP_ASSETS_DIR / f"{stem}{ext}")
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    for cand in candidates:
        if cand.exists() and cand.is_file():
            ctype = mime_map.get(cand.suffix.lower(), "application/octet-stream")
            return web.Response(body=cand.read_bytes(), content_type=ctype)
    return web.Response(status=404)


async def main():
    init_db()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    await register_bot_handlers(dp, bot)

    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", handle_index)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/assets/{filename:.+}", handle_asset_file)
    app.router.add_get("/api/state", handle_api_state)
    app.router.add_post("/api/create_invoice", handle_api_create_invoice)
    app.router.add_post("/api/open_case", handle_api_open_case)
    app.router.add_post("/api/sell", handle_api_sell)
    app.router.add_post("/api/buy_shop", handle_api_buy_shop)
    app.router.add_post("/api/upgrade", handle_api_upgrade)
    app.router.add_post("/api/withdraw", handle_api_withdraw)
    app.router.add_get("/api/upgrade_items", handle_api_upgrade_items)
    app.router.add_post("/api/promo", handle_api_promo)
    app.router.add_post("/api/daily_spin", handle_api_daily_spin)
    app.router.add_post("/api/claim_activity", handle_api_claim_activity)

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
