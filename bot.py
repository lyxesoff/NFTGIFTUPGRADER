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

ADMIN_ID = int(os.getenv("ADMIN_ID", "5125109958"))
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "huylop").lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN", "9147798084:AAHilbMu6HVOzhN_VxuUl1lBWpi622WaZnA").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://nftgiftupgrader.onrender.com").rstrip("/")
MIN_DEPOSIT = int(os.getenv("MIN_DEPOSIT", "50"))
PORT = int(os.getenv("PORT", "10000"))

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path("/data") if Path("/data").exists() else BASE_DIR
DB_PATH = DATA_DIR / "bot_data.sqlite3"
WEBAPP_DIR = BASE_DIR / "webapp"
WEBAPP_HTML_PATH = WEBAPP_DIR / "index.html"
WEBAPP_ASSETS_DIR = WEBAPP_DIR / "assets"

MAINTENANCE_TEXT = "Упс, вибачте, у програмі проходять техроботи."
ALLOWED_PROMO_LIMITS = (1, 5, 30, 100)
WITHDRAW_HOLD_SECONDS = 7 * 24 * 3600
DAILY_SPIN_SECONDS = 24 * 3600

DEFAULT_PROMOS = {"VIP100": 100, "LUXURY777": 777, "START50": 50}

NFT_CATALOG = {
    "cake": {"id": "cake", "name": "ТОРТИК", "value": 50, "rarity": "Common", "emoji": "🎂"},
    "ring": {"id": "ring", "name": "RING", "value": 150, "rarity": "Epic", "emoji": "💍"},
    "diamond": {"id": "diamond", "name": "DIAMOND", "value": 100, "rarity": "Epic", "emoji": "💎"},
    "vice_cream": {"id": "vice_cream", "name": "VICE CREAM", "value": 417, "rarity": "Rare", "emoji": "🍦"},
    "mirage_lamp": {"id": "mirage_lamp", "name": "MIRAGE LAMP", "value": 518, "rarity": "Rare", "emoji": "🏮"},
    "easter_egg": {"id": "easter_egg", "name": "EASTER EGG", "value": 529, "rarity": "Rare", "emoji": "🥚"},
    "eternal_rose": {"id": "eternal_rose", "name": "ETERNAL ROSE", "value": 3896, "rarity": "Mythic", "emoji": "🌹"},
    "mini_oscar": {"id": "mini_oscar", "name": "MINI OSCAR", "value": 4930, "rarity": "Mythic", "emoji": "🏆"},
    "genie_lamp": {"id": "genie_lamp", "name": "GENIE LAMP", "value": 13542, "rarity": "Mythic", "emoji": "🪔"},
}

NFT_ONLY_CATALOG = {k: v for k, v in NFT_CATALOG.items() if k not in ("ring", "diamond", "cake")}

CASES = {
    "free_daily": {
        "id": "free_daily",
        "title": "FREE CASE",
        "subtitle": "Раз в 24 часа • выпадает 1–5 ⭐ (в барабане крутятся NFT и сердца)",
        "price": 0,
        "badge": "FREE",
        "image": "/assets/freecase.jpg",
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
        "subtitle": "Только NFT подарки • без кольца и бриллианта",
        "price": 300,
        "badge": "300 ⭐",
        "image": "/assets/casenft.jpg",
        "pool": [{"kind": "nft", "id": k, "weight": max(1, 2000 // max(100, v["value"]))} for k, v in NFT_ONLY_CATALOG.items()],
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

ADMIN_PROMO_DRAFTS = {}
ADMIN_AWAITING_INPUT = {}

def is_admin(user_id, username=None):
    if user_id is not None and int(user_id) == ADMIN_ID:
        return True
    if username and username.lstrip("@").lower() == ADMIN_USERNAME.lower():
        return True
    return False

def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT DEFAULT '', first_name TEXT DEFAULT '', stars INTEGER DEFAULT 0, deposited_stars INTEGER DEFAULT 0, activity_progress INTEGER DEFAULT 25, activity_claimed INTEGER DEFAULT 0, last_daily_spin INTEGER DEFAULT 0, referrer_id INTEGER DEFAULT NULL, used_promos TEXT DEFAULT '[]', created_at INTEGER DEFAULT 0)")
        cur.execute("CREATE TABLE IF NOT EXISTS inventory (item_uid TEXT PRIMARY KEY, user_id INTEGER NOT NULL, item_id TEXT NOT NULL, name TEXT NOT NULL, value INTEGER NOT NULL, rarity TEXT NOT NULL, emoji TEXT NOT NULL, status TEXT DEFAULT 'stored', withdraw_started_at INTEGER DEFAULT NULL, withdraw_until INTEGER DEFAULT NULL)")
        cur.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        cur.execute("CREATE TABLE IF NOT EXISTS promos (code TEXT PRIMARY KEY, reward INTEGER NOT NULL, max_uses INTEGER NOT NULL, used_by TEXT DEFAULT '[]', created_at INTEGER DEFAULT 0)")
        cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('maintenance', '0')")
        now = int(time.time())
        for code, reward in DEFAULT_PROMOS.items():
            cur.execute("INSERT OR IGNORE INTO promos (code, reward, max_uses, used_by, created_at) VALUES (?, ?, 100, '[]', ?)", (code, reward, now))
        conn.commit()

def db_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def sync_withdrawals(user_id=None):
    now = int(time.time())
    with db_conn() as conn:
        if user_id is not None:
            conn.execute("DELETE FROM inventory WHERE user_id = ? AND status = 'withdrawing' AND withdraw_until <= ?", (user_id, now))
        else:
            conn.execute("DELETE FROM inventory WHERE status = 'withdrawing' AND withdraw_until <= ?", (now,))
        conn.commit()

def ensure_user(user_id, username="", first_name="", ref_id=None):
    sync_withdrawals(user_id)
    now = int(time.time())
    with db_conn() as conn:
        cur = conn.cursor()
        row = cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            valid_ref = ref_id if (ref_id and ref_id != user_id and cur.execute("SELECT 1 FROM users WHERE user_id = ?", (ref_id,)).fetchone()) else None
            cur.execute("INSERT INTO users (user_id, username, first_name, stars, deposited_stars, activity_progress, activity_claimed, last_daily_spin, referrer_id, used_promos, created_at) VALUES (?, ?, ?, 0, 0, 25, 0, 0, ?, '[]', ?)", (user_id, username or "", first_name or "Player", valid_ref, now))
            conn.commit()
            row = cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        inv = [dict(r) for r in cur.execute("SELECT * FROM inventory WHERE user_id = ? ORDER BY rowid DESC", (user_id,)).fetchall()]
        ref_count = cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE referrer_id = ?", (user_id,)).fetchone()["cnt"]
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
        "inventory": [
            {
                "uid": x["item_uid"],
                "item_id": x["item_id"],
                "name": x["name"],
                "value": x["value"],
                "rarity": x["rarity"],
                "emoji": x["emoji"],
                "status": x["status"],
                "withdraw_started_at": x["withdraw_started_at"],
                "withdraw_until": x["withdraw_until"],
            }
            for x in inv
        ],
    }

def is_maint_on():
    with db_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'maintenance'").fetchone()
    return bool(row and str(row["value"]) == "1")

def set_maint(val):
    with db_conn() as conn:
        conn.execute("INSERT INTO settings (key, value) VALUES ('maintenance', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", ("1" if val else "0",))
        conn.commit()

def give_stars(uid, amt):
    ensure_user(uid)
    with db_conn() as conn:
        conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (int(amt), int(uid)))
        conn.commit()
        return int(conn.execute("SELECT stars FROM users WHERE user_id = ?", (int(uid),)).fetchone()["stars"])

def create_promo(code, reward, max_uses):
    clean = (code or "").strip().upper()
    if not clean or len(clean) > 32:
        return False, "Неверный код промокода."
    if int(reward) <= 0:
        return False, "Награда должна быть больше 0."
    if int(max_uses) not in ALLOWED_PROMO_LIMITS:
        return False, "Лимит: 1, 5, 30 или 100."
    with db_conn() as conn:
        conn.execute("INSERT INTO promos (code, reward, max_uses, used_by, created_at) VALUES (?, ?, ?, '[]', ?) ON CONFLICT(code) DO UPDATE SET reward=excluded.reward, max_uses=excluded.max_uses, used_by='[]', created_at=excluded.created_at", (clean, int(reward), int(max_uses), int(time.time())))
        conn.commit()
    return True, f"Промокод {clean} (+{int(reward)} ⭐, лимит {int(max_uses)}) сохранён."

def redeem_promo(uid, code):
    clean = (code or "").strip().upper()
    if not clean:
        return False, "Введите промокод", 0
    ensure_user(uid)
    with db_conn() as conn:
        row = conn.execute("SELECT * FROM promos WHERE code = ?", (clean,)).fetchone()
        if not row:
            return False, "Неверный промокод", 0
        used = json.loads(row["used_by"] or "[]")
        if int(uid) in used:
            return False, "Уже активирован", 0
        if len(used) >= int(row["max_uses"]):
            return False, "Лимит исчерпан", 0
        used.append(int(uid))
        reward = int(row["reward"])
        conn.execute("UPDATE promos SET used_by = ? WHERE code = ?", (json.dumps(used), clean))
        conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (reward, int(uid)))
        conn.commit()
    return True, "OK", reward

def build_state(user_id, username="", first_name=""):
    u = ensure_user(user_id, username, first_name)
    now = int(time.time())
    daily_rem = max(0, (u["last_daily_spin"] + DAILY_SPIN_SECONDS) - now) if u["last_daily_spin"] else 0
    cases_out = []
    for c in CASES.values():
        if c.get("is_daily"):
            drops = [{"kind": p["kind"], "id": p["id"], "name": p["name"], "value": p["value"], "rarity": p["rarity"], "emoji": p["emoji"]} for p in c["pool"]]
            spinner_props = [
                {"kind": "stars", "id": "stars_1", "name": "1 ★", "value": 1, "emoji": "⭐"},
                {"kind": "stars", "id": "stars_2", "name": "2 ★", "value": 2, "emoji": "⭐"},
                {"kind": "stars", "id": "stars_3", "name": "3 ★", "value": 3, "emoji": "⭐"},
                {"kind": "stars", "id": "stars_4", "name": "4 ★", "value": 4, "emoji": "🌟"},
                {"kind": "stars", "id": "stars_5", "name": "5 ★", "value": 5, "emoji": "✨"},
                {"kind": "deco", "id": "heart", "name": "HEART", "value": 0, "emoji": "🤍"},
                {"kind": "deco", "id": "cake", "name": "ТОРТИК", "value": 50, "emoji": "🎂"},
                {"kind": "deco", "id": "eternal_rose", "name": "ROSE", "value": 3896, "emoji": "🌹"},
                {"kind": "deco", "id": "mini_oscar", "name": "OSCAR", "value": 4930, "emoji": "🏆"},
                {"kind": "deco", "id": "genie_lamp", "name": "GENIE", "value": 13542, "emoji": "🪔"},
            ]
        elif c["id"] == "nft_gold":
            drops = [{"kind": "nft", "id": v["id"], "name": v["name"], "value": v["value"], "rarity": v["rarity"], "emoji": v["emoji"]} for v in NFT_ONLY_CATALOG.values()]
            spinner_props = drops
        else:
            drops = [{"kind": p["kind"], "id": p["id"], "name": p["name"], "value": p["value"], "rarity": p["rarity"], "emoji": p["emoji"]} for p in c["pool"]]
            spinner_props = drops
        cases_out.append({
            "id": c["id"],
            "title": c["title"],
            "subtitle": c["subtitle"],
            "price": c["price"],
            "badge": c["badge"],
            "image": c.get("image", ""),
            "is_daily": bool(c.get("is_daily")),
            "drops": drops,
            "spinner_props": spinner_props,
        })
    inv_out = [{**it, "remaining_seconds": max(0, (it["withdraw_until"] or now) - now) if it["status"] == "withdrawing" else 0} for it in u["inventory"]]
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
            "free_case_remaining_seconds": daily_rem,
            "referrals_count": u["referrals_count"],
            "min_deposit": MIN_DEPOSIT,
        },
        "cases": cases_out,
        "inventory": inv_out,
        "catalog": list(NFT_CATALOG.values()),
        "shop_items": sorted(list(NFT_CATALOG.values()), key=lambda x: x["value"]),
        "server_now": now,
    }

async def register_handlers(dp):
    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        u = ensure_user(message.from_user.id, message.from_user.username or "", message.from_user.first_name or "Player")
        rows = [[InlineKeyboardButton(text="👑 Открыть NFT Lounge", web_app=WebAppInfo(url=WEBAPP_URL))]]
        if is_admin(message.from_user.id, message.from_user.username):
            rows.append([InlineKeyboardButton(text="🛠 Админ-панель", callback_data="adm:home")])
        await message.answer(f"✨ LUXURY NFT LOUNGE\n\n⭐ Баланс: <b>{u['stars']}</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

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
            await message.answer(f"✅ Выдано. Баланс: <b>{bal} ⭐</b>", parse_mode="HTML")

    @dp.pre_checkout_query()
    async def on_pre_checkout(q: PreCheckoutQuery):
        await q.answer(ok=True)

    @dp.message(F.successful_payment)
    async def on_paid(message: Message):
        amt = int(message.successful_payment.total_amount)
        bal = give_stars(message.from_user.id, amt)
        await message.answer(f"✅ Зачислено +{amt} ⭐. Баланс: <b>{bal} ⭐</b>", parse_mode="HTML")

async def handle_index(request):
    if not WEBAPP_HTML_PATH.exists():
        return web.Response(text="webapp/index.html not found", status=404)
    return web.Response(text=WEBAPP_HTML_PATH.read_text(encoding="utf-8"), content_type="text/html")

async def handle_health(request):
    return web.json_response({"ok": True})

async def handle_state(request):
    user_id = int(request.query.get("user_id", "0"))
    if user_id <= 0:
        return web.json_response({"error": "user_id required"}, status=400)
    return web.json_response(build_state(user_id, request.query.get("username", ""), request.query.get("first_name", "Player")))

async def handle_open_case(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    case_id = str(data.get("case_id", ""))
    case = CASES.get(case_id)
    if user_id <= 0 or not case:
        return web.json_response({"error": "Неверный запрос"}, status=400)
    u = ensure_user(user_id)
    now = int(time.time())
    if case.get("is_daily"):
        last_spin = int(u.get("last_daily_spin") or 0)
        if last_spin and (now - last_spin) < DAILY_SPIN_SECONDS:
            rem = DAILY_SPIN_SECONDS - (now - last_spin)
            return web.json_response({"error": f"Доступно раз в 24 часа. Осталось: {rem // 3600}ч {(rem % 3600) // 60}м"}, status=400)
        weights = [max(1, int(p.get("weight", 1))) for p in case["pool"]]
        picked = random.choices(case["pool"], weights=weights, k=1)[0]
        stars_win = max(1, min(5, int(picked["value"])))
        with db_conn() as conn:
            conn.execute("UPDATE users SET stars = stars + ?, last_daily_spin = ? WHERE user_id = ?", (stars_win, now, user_id))
            conn.commit()
        won = {"kind": "stars", "id": f"stars_{stars_win}", "name": f"{stars_win} ★", "value": stars_win, "stars_added": stars_win, "emoji": "⭐"}
        return web.json_response({"won": won, "state": build_state(user_id)})
    if u["stars"] < case["price"]:
        return web.json_response({"error": f"Нужно {case['price']} ⭐"}, status=400)
    with db_conn() as conn:
        conn.execute("UPDATE users SET stars = stars - ? WHERE user_id = ?", (case["price"], user_id))
        if case_id == "nft_gold":
            pool = [p for p in case["pool"] if p["id"] in NFT_ONLY_CATALOG]
            picked = random.choices(pool, weights=[max(1, p["weight"]) for p in pool], k=1)[0]
            meta = NFT_ONLY_CATALOG[picked["id"]]
            uid = f"nft_{int(time.time()*1000)}_{random.randint(1000,9999)}"
            conn.execute("INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')", (uid, user_id, meta["id"], meta["name"], meta["value"], meta["rarity"], meta["emoji"]))
            won = {"kind": "nft", "uid": uid, **meta}
        else:
            picked = random.choices(case["pool"], weights=[max(1, p["weight"]) for p in case["pool"]], k=1)[0]
            if picked["kind"] == "stars":
                amt = int(picked["value"])
                conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (amt, user_id))
                won = {"kind": "stars", "id": picked["id"], "name": picked["name"], "value": amt, "stars_added": amt, "emoji": picked["emoji"]}
            else:
                meta = NFT_CATALOG[picked["id"]]
                uid = f"nft_{int(time.time()*1000)}_{random.randint(1000,9999)}"
                conn.execute("INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')", (uid, user_id, meta["id"], meta["name"], meta["value"], meta["rarity"], meta["emoji"]))
                won = {"kind": "nft", "uid": uid, **meta}
        conn.commit()
    return web.json_response({"won": won, "state": build_state(user_id)})

async def handle_create_invoice(request):
    bot = request.app["bot"]
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    amount = int(data.get("amount", 0))
    if user_id <= 0 or amount < MIN_DEPOSIT:
        return web.json_response({"error": f"Минимум {MIN_DEPOSIT} ⭐"}, status=400)
    link = await bot.create_invoice_link(title=f"Пополнение {amount} ⭐", description=f"+{amount} ⭐", payload=f"stars_deposit:{amount}", provider_token="", currency="XTR", prices=[LabeledPrice(label=f"{amount} Stars", amount=amount)])
    return web.json_response({"invoice_link": link})

async def handle_sell(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    uid = str(data.get("item_uid", ""))
    u = ensure_user(user_id)
    it = next((x for x in u["inventory"] if x["uid"] == uid), None)
    if not it:
        return web.json_response({"error": "Не найдено"}, status=404)
    sold = max(1, int(it["value"] * 0.8))
    with db_conn() as conn:
        conn.execute("DELETE FROM inventory WHERE item_uid = ? AND user_id = ?", (uid, user_id))
        conn.execute("UPDATE users SET stars = stars + ? WHERE user_id = ?", (sold, user_id))
        conn.commit()
    return web.json_response({"sold_stars": sold, "state": build_state(user_id)})

async def handle_buy_shop(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    item_id = str(data.get("item_id", ""))
    tgt = NFT_CATALOG.get(item_id)
    u = ensure_user(user_id)
    if not tgt or u["stars"] < tgt["value"]:
        return web.json_response({"error": "Недостаточно звёзд"}, status=400)
    uid = f"nft_{int(time.time()*1000)}_{random.randint(1000,9999)}"
    with db_conn() as conn:
        conn.execute("UPDATE users SET stars = stars - ? WHERE user_id = ?", (tgt["value"], user_id))
        conn.execute("INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')", (uid, user_id, tgt["id"], tgt["name"], tgt["value"], tgt["rarity"], tgt["emoji"]))
        conn.commit()
    return web.json_response({"bought": tgt, "uid": uid, "state": build_state(user_id)})

async def handle_upgrade(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    src_uid = str(data.get("source_uid", ""))
    tgt_id = str(data.get("target_id", ""))
    u = ensure_user(user_id)
    src = next((x for x in u["inventory"] if x["uid"] == src_uid), None)
    tgt = NFT_CATALOG.get(tgt_id)
    if not src or not tgt or tgt["value"] <= src["value"]:
        return web.json_response({"error": "Неверная цель"}, status=400)
    chance = round(max(5.0, min(85.0, (src["value"] / tgt["value"]) * 95.0)), 2)
    ok = random.uniform(0, 100) < chance
    with db_conn() as conn:
        conn.execute("DELETE FROM inventory WHERE item_uid = ? AND user_id = ?", (src_uid, user_id))
        if ok:
            new_uid = f"nft_{int(time.time()*1000)}_{random.randint(1000,9999)}"
            conn.execute("INSERT INTO inventory (item_uid, user_id, item_id, name, value, rarity, emoji, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'stored')", (new_uid, user_id, tgt["id"], tgt["name"], tgt["value"], tgt["rarity"], tgt["emoji"]))
        conn.commit()
    return web.json_response({"success": ok, "chance": chance, "target": tgt, "state": build_state(user_id)})

async def handle_withdraw(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    uid = str(data.get("item_uid", ""))
    now = int(time.time())
    until = now + WITHDRAW_HOLD_SECONDS
    with db_conn() as conn:
        conn.execute("UPDATE inventory SET status = 'withdrawing', withdraw_started_at = ?, withdraw_until = ? WHERE item_uid = ? AND user_id = ?", (now, until, uid, user_id))
        conn.commit()
    return web.json_response({"withdraw_until": until, "state": build_state(user_id)})

async def handle_promo(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    code = str(data.get("code", "")).strip().upper()
    ok, msg, bonus = redeem_promo(user_id, code)
    if not ok:
        return web.json_response({"error": msg}, status=400)
    return web.json_response({"bonus": bonus, "state": build_state(user_id)})

async def handle_claim_activity(request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    with db_conn() as conn:
        conn.execute("UPDATE users SET stars = stars + 10, activity_claimed = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
    return web.json_response({"bonus": 10, "state": build_state(user_id)})

async def handle_asset(request):
    name = Path(request.match_info.get("filename", "")).name
    if not name or not WEBAPP_ASSETS_DIR.exists():
        return web.Response(status=404)
    stem = Path(name).stem
    for cand in [WEBAPP_ASSETS_DIR / name] + [WEBAPP_ASSETS_DIR / f"{stem}{ext}" for ext in (".jpg", ".jpeg", ".png", ".webp", ".svg")]:
        if cand.exists() and cand.is_file():
            ctype = "image/svg+xml" if cand.suffix.lower() == ".svg" else ("image/png" if cand.suffix.lower() == ".png" else "image/jpeg")
            return web.Response(body=cand.read_bytes(), content_type=ctype)
    return web.Response(status=404)

async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN missing")
    init_db()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    await register_handlers(dp)
    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", handle_index)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/assets/{filename:.+}", handle_asset)
    app.router.add_get("/api/state", handle_state)
    app.router.add_post("/api/create_invoice", handle_create_invoice)
    app.router.add_post("/api/open_case", handle_open_case)
    app.router.add_post("/api/sell", handle_sell)
    app.router.add_post("/api/buy_shop", handle_buy_shop)
    app.router.add_post("/api/upgrade", handle_upgrade)
    app.router.add_post("/api/withdraw", handle_withdraw)
    app.router.add_post("/api/promo", handle_promo)
    app.router.add_post("/api/claim_activity", handle_claim_activity)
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
