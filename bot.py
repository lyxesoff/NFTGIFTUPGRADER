import asyncio, hashlib, hmac, html, json, logging, os, random, sqlite3, time, uuid
from pathlib import Path
from urllib.parse import parse_qsl

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (CallbackQuery, InlineKeyboardButton as Btn, InlineKeyboardMarkup as KB,
                           LabeledPrice, Message, PreCheckoutQuery, WebAppInfo)

logging.basicConfig(level=logging.INFO)

ADMIN_ID = 5125109958  # @huylop
BOT_TOKEN = os.environ["BOT_TOKEN"].strip()  # только из Environment на Render
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://nftgiftupgrader.onrender.com").rstrip("/")
MIN_DEPOSIT = int(os.getenv("MIN_DEPOSIT", "100"))
PORT = int(os.getenv("PORT", "10000"))
BASE = Path(__file__).resolve().parent
DB = (Path("/data") if Path("/data").exists() else BASE) / "bot_data.sqlite3"
HOLD = 13 * 24 * 3600
MAINT = "упс извините в програме проходят тех роботи"

_items = """ring:RING:150:💍 diamond:DIAMOND:100:💎 vice_cream:VICE_CREAM:417:🍦 mirage_lamp:MIRAGE_LAMP:518:🏮
easter_egg:EASTER_EGG:529:🥚 bday_candle:B-DAY_CANDLE:555:🕯 xmas_stocking:XMAS_STOCKING:559:🧦
party_sparkler:PARTY_SPARKLER:608:🪄 fine_pen:FINE_PEN:784:✒️ eternal_candle:ETERNAL_CANDLE:837:🕯
liberty_figure:LIBERTY_FIGURE:873:🗽 myth_mask:MYTH_MASK:1105:🎭 cookie_heart:COOKIE_HEART:1186:🩵
jingle_bells:JINGLE_BELLS:1313:🔔 spy_agaric:SPY_AGARIC:1408:🍄 snow_mittens:SNOW_MITTENS:1463:🧤
evil_eye:EVIL_EYE:1634:🧿 top_hat:TOP_HAT:1635:🎩 sleigh_bell:SLEIGH_BELL:1895:🛎 star_notepad:STAR_NOTEPAD:1896:📓
santa_hat:SANTA_HAT:2112:🎅 trapped_heart:TRAPPED_HEART:2168:🕸 sakura_flower:SAKURA_FLOWER:2384:🌸
love_candle:LOVE_CANDLE:2654:🕯 eternal_rose:ETERNAL_ROSE:3896:🌹 sharp_tongue:SHARP_TONGUE:4417:👅
mini_oscar:MINI_OSCAR:4930:🏆 astral_shard:ASTRAL_SHARD:9700:💠 hoarse_horse:HOARSE_HORSE:9700:🐎
kissed_frog:KISSED_FROG:9754:🐸 genie_lamp:GENIE_LAMP:13542:🪔"""
NFT = {i: {"id": i, "name": n.replace("_", " "), "value": int(v), "emoji": e}
       for i, n, v, e in (x.split(":") for x in _items.split())}
STARS = {"id": "stars_10", "name": "10 звезд", "value": 10, "emoji": "⭐"}

# (предмет, вес): чем дороже, тем реже
CASES = {
    "nft_gold": {"title": "NFT CASE", "price": 750, "image": "/assets/casenft.jpg",
                 "pool": [(x, x["value"] ** -3) for x in NFT.values() if x["id"] not in ("ring", "diamond")]},
    "random_box": {"title": "RANDOM CASE", "price": 100, "image": "/assets/caserandom.jpg",
                   "pool": [(STARS, 82), (NFT["ring"], 10), (NFT["diamond"], 5),
                            (NFT["vice_cream"], 2), (NFT["mirage_lamp"], 1)]},
}


def q(sql, args=()):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    with conn:
        cur = conn.execute(sql, args)
        rows = cur.fetchall()
    conn.close()
    return rows


def init_db():
    q("CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, username TEXT DEFAULT '', first_name TEXT DEFAULT '', stars INTEGER DEFAULT 0, referrer_id INTEGER, used_promos TEXT DEFAULT '[]', created_at INTEGER DEFAULT 0)")
    q("CREATE TABLE IF NOT EXISTS inventory(item_uid TEXT PRIMARY KEY, user_id INTEGER NOT NULL, item_id TEXT NOT NULL, name TEXT NOT NULL, value INTEGER NOT NULL, rarity TEXT NOT NULL, emoji TEXT NOT NULL, status TEXT DEFAULT 'stored', withdraw_started_at INTEGER, withdraw_until INTEGER)")
    q("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    q("CREATE TABLE IF NOT EXISTS promos(code TEXT PRIMARY KEY, reward INTEGER NOT NULL, max_uses INTEGER NOT NULL, used_by TEXT DEFAULT '[]', created_at INTEGER DEFAULT 0)")


def ensure_user(uid, username="", name="Player", ref=None):
    if ref == uid or (ref and not q("SELECT 1 FROM users WHERE user_id=?", (ref,))):
        ref = None
    q("INSERT OR IGNORE INTO users(user_id,referrer_id,created_at) VALUES(?,?,?)", (uid, ref, int(time.time())))
    q("UPDATE users SET username=?, first_name=? WHERE user_id=?", (username, name, uid))


def add_stars(uid, n):
    q("UPDATE users SET stars=stars+? WHERE user_id=?", (n, uid))


def add_item(uid, x):
    q("INSERT INTO inventory(item_uid,user_id,item_id,name,value,rarity,emoji) VALUES(?,?,?,?,?,'',?)",
      (uuid.uuid4().hex, uid, x["id"], x["name"], x["value"], x["emoji"]))


def state(uid):
    u = q("SELECT * FROM users WHERE user_id=?", (uid,))[0]
    now = int(time.time())
    inv = [{"uid": r["item_uid"], "name": r["name"], "value": r["value"], "emoji": r["emoji"],
            "status": r["status"], "left": max(0, (r["withdraw_until"] or now) - now)}
           for r in q("SELECT * FROM inventory WHERE user_id=? ORDER BY rowid DESC", (uid,))]
    cases = []
    for cid, c in CASES.items():
        total = sum(w for _, w in c["pool"])
        cases.append({"id": cid, "title": c["title"], "price": c["price"], "image": c["image"],
                      "drops": [{**x, "chance": round(w / total * 100, 3)} for x, w in c["pool"]]})
    return {"user": {"id": uid, "username": u["username"], "name": u["first_name"], "stars": u["stars"],
                     "refs": q("SELECT COUNT(*) c FROM users WHERE referrer_id=?", (uid,))[0]["c"]},
            "inventory": inv, "cases": cases, "catalog": sorted(NFT.values(), key=lambda x: x["value"]),
            "min_deposit": MIN_DEPOSIT}


def maintenance():
    return bool(q("SELECT 1 FROM settings WHERE key='maintenance' AND value='1'"))


def check_init_data(raw):
    data = dict(parse_qsl(raw))
    sign = data.pop("hash", "")
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good, sign) or time.time() - int(data.get("auth_date", 0)) > 86400:
        return None
    return json.loads(data["user"])


class Fail(Exception):
    pass


def own_item(uid, item_uid):
    rows = q("SELECT * FROM inventory WHERE item_uid=? AND user_id=? AND status='stored'", (item_uid, uid))
    if not rows:
        raise Fail("Предмет недоступен")
    return rows[0]


async def api(request):
    user = check_init_data(request.headers.get("X-Init-Data", ""))
    if not user:
        return web.json_response({"error": "Откройте приложение через Telegram"}, status=401)
    uid, action, bot = user["id"], request.match_info["action"], request.app["bot"]
    if maintenance() and uid != ADMIN_ID:
        return web.json_response({"error": MAINT}, status=503)
    ensure_user(uid, user.get("username", ""), user.get("first_name", "Player"))
    out = {}
    try:
        d = await request.json()
        if action == "open":
            c = CASES.get(d.get("case_id"))
            if not c:
                raise Fail("Нет такого кейса")
            if state(uid)["user"]["stars"] < c["price"]:
                raise Fail("Недостаточно звёзд")
            add_stars(uid, -c["price"])
            x = random.choices([p[0] for p in c["pool"]], [p[1] for p in c["pool"]])[0]
            add_stars(uid, x["value"]) if x is STARS else add_item(uid, x)
            out["won"] = x
        elif action == "sell":
            it = own_item(uid, d.get("uid"))
            q("DELETE FROM inventory WHERE item_uid=?", (it["item_uid"],))
            add_stars(uid, int(it["value"] * 0.8))
        elif action == "upgrade":
            it, t = own_item(uid, d.get("uid")), NFT.get(d.get("target"))
            if not t or t["value"] <= it["value"]:
                raise Fail("Цель должна быть дороже")
            chance = min(75.0, it["value"] / t["value"] * 85)
            win = random.random() * 100 < chance
            q("DELETE FROM inventory WHERE item_uid=?", (it["item_uid"],))
            if win:
                add_item(uid, t)
            out["success"] = win
        elif action == "withdraw":
            it = own_item(uid, d.get("uid"))
            now = int(time.time())
            q("UPDATE inventory SET status='withdrawing', withdraw_started_at=?, withdraw_until=? WHERE item_uid=?",
              (now, now + HOLD, it["item_uid"]))
            tag = "@" + user["username"] if user.get("username") else "без тега"
            try:
                await bot.send_message(
                    ADMIN_ID,
                    f"📤 <b>ВЫВОД NFT</b>\n👤 {html.escape(user.get('first_name', ''))} {tag} (<code>{uid}</code>)\n"
                    f"🎁 {it['emoji']} {it['name']} ({it['value']} ⭐)\n"
                    f"📅 Отправить: <b>{time.strftime('%d.%m.%Y', time.gmtime(now + HOLD))}</b>",
                    parse_mode="HTML",
                    reply_markup=KB(inline_keyboard=[[Btn(text="✅ Отправил", callback_data="sent:" + it["item_uid"])]]))
            except Exception as e:
                logging.warning("Админ не получил заявку (/withdraws): %s", e)
        elif action == "promo":
            code = str(d.get("code", "")).strip().upper()
            rows = q("SELECT * FROM promos WHERE code=?", (code,))
            used = json.loads(rows[0]["used_by"]) if rows else []
            if not rows or uid in used or len(used) >= rows[0]["max_uses"]:
                raise Fail("Промокод недоступен")
            q("UPDATE promos SET used_by=? WHERE code=?", (json.dumps(used + [uid]), code))
            add_stars(uid, rows[0]["reward"])
        elif action == "invoice":
            n = int(d.get("amount", 0))
            if not MIN_DEPOSIT <= n <= 100000:
                raise Fail(f"Минимум {MIN_DEPOSIT} ⭐")
            out["link"] = await bot.create_invoice_link(
                title=f"Пополнение {n} ⭐", description="Баланс в приложении", payload=f"dep:{n}",
                provider_token="", currency="XTR", prices=[LabeledPrice(label="Stars", amount=n)])
        elif action != "state":
            raise Fail("Неизвестный запрос")
    except (Fail, ValueError) as e:
        return web.json_response({"error": str(e)}, status=400)
    return web.json_response({**out, "state": state(uid)})


dp = Dispatcher()


def is_admin(event):
    return event.from_user.id == ADMIN_ID


@dp.message(CommandStart())
async def start(m: Message):
    arg = (m.text or "").partition(" ")[2]
    ref = int(arg[4:]) if arg.startswith("ref_") and arg[4:].isdigit() else None
    ensure_user(m.from_user.id, m.from_user.username or "", m.from_user.first_name, ref)
    if maintenance() and not is_admin(m):
        return await m.answer(MAINT)
    await m.answer("🎄 С наступающим! Открывай приложение 🎁", reply_markup=KB(inline_keyboard=[[
        Btn(text="🎅 Открыть", web_app=WebAppInfo(url=WEBAPP_URL))]]))


@dp.message(Command("admin", "give", "addpromo", "tech", "withdraws"), F.from_user.id == ADMIN_ID)
async def admin(m: Message):
    cmd, *a = m.text.split()
    cmd = cmd[1:].split("@")[0]
    if cmd == "give" and 1 <= len(a) <= 2 and all(x.isdigit() for x in a):
        target = int(a[0]) if len(a) == 2 else ADMIN_ID
        ensure_user(target) if not q("SELECT 1 FROM users WHERE user_id=?", (target,)) else None
        add_stars(target, int(a[-1]))
        await m.answer("✅ Выдано")
    elif cmd == "addpromo" and len(a) == 3 and a[1].isdigit() and a[2].isdigit():
        q("INSERT OR REPLACE INTO promos(code,reward,max_uses) VALUES(?,?,?)", (a[0].upper(), int(a[1]), int(a[2])))
        await m.answer("✅ Промокод создан")
    elif cmd == "tech" and a and a[0] in ("on", "off"):
        q("INSERT OR REPLACE INTO settings VALUES('maintenance',?)", ("1" if a[0] == "on" else "0",))
        await m.answer("Техработы: " + a[0])
    elif cmd == "withdraws":
        rows = q("SELECT * FROM inventory WHERE status='withdrawing' ORDER BY withdraw_until LIMIT 30")
        await m.answer("\n".join(
            f"{r['emoji']} {r['name']} — ID {r['user_id']}, до {time.strftime('%d.%m', time.gmtime(r['withdraw_until']))}"
            for r in rows) or "Заявок нет")
    else:
        await m.answer("/give [ID] сумма\n/addpromo КОД награда лимит\n/tech on|off\n/withdraws")


@dp.callback_query(F.data.startswith("sent:"), F.from_user.id == ADMIN_ID)
async def sent(c: CallbackQuery):
    rows = q("DELETE FROM inventory WHERE item_uid=? AND status='withdrawing' RETURNING *", (c.data[5:],))
    if not rows:
        return await c.answer("Уже обработано")
    await c.message.edit_text(c.message.html_text + "\n\n✅ Отправлено", parse_mode="HTML")
    await c.answer()
    await c.bot.send_message(rows[0]["user_id"], f"🎁 {rows[0]['name']} отправлен!")


@dp.pre_checkout_query()
async def checkout(p: PreCheckoutQuery):
    await p.answer(ok=p.invoice_payload.startswith("dep:") and not maintenance(), error_message="Оплата сейчас недоступна")


@dp.message(F.successful_payment)
async def paid(m: Message):
    n = m.successful_payment.total_amount
    ensure_user(m.from_user.id, m.from_user.username or "", m.from_user.first_name)
    add_stars(m.from_user.id, n)
    ref = q("SELECT referrer_id r FROM users WHERE user_id=?", (m.from_user.id,))[0]["r"]
    if ref:
        add_stars(ref, n // 10)
    await m.answer(f"✅ Зачислено +{n} ⭐")


async def index(_):
    return web.FileResponse(BASE / "webapp" / "index.html")


async def main():
    init_db()
    bot = Bot(BOT_TOKEN)
    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", index)
    app.router.add_get("/health", index)
    app.router.add_post("/api/{action}", api)
    if (BASE / "webapp" / "assets").exists():
        app.router.add_static("/assets", BASE / "webapp" / "assets")
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    await bot.delete_webhook()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
