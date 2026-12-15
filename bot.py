import asyncio
import json
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)

TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = os.getenv("RENDER_EXTERNAL_URL", "https://nftgiftupgrader.onrender.com")
ADMIN_USERNAME = "huylop"

REQUIRED_REFERRALS_FOR_WITHDRAW = 4
REQUIRED_TOPUP_FOR_WITHDRAW = 43

if not TOKEN:
    raise RuntimeError("Не найдена переменная окружения BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

bot_state = {
    "bank": 0,
    "rig_mode": "neutral",
    "maintenance": False,
}

# {user_id: {"username": str, "balance": int, "topup_total": int, "referrals": int, "referred_by": int | None, "inventory": list[dict]}}
users_db: dict[int, dict] = {}
promocodes_db: dict[str, dict] = {}
admin_awaiting: dict[int, str] = {}


def is_admin(username: str | None) -> bool:
    return bool(username and username.lstrip("@").lower() == ADMIN_USERNAME)


def ensure_user(user_id: int, username: str | None = None, ref_id: int | None = None) -> dict:
    clean_name = (username or "").lstrip("@")
    if user_id not in users_db:
        valid_ref = ref_id if (ref_id and ref_id != user_id and ref_id in users_db) else None
        users_db[user_id] = {
            "username": clean_name,
            "balance": 0,
            "topup_total": 0,
            "referrals": 0,
            "referred_by": valid_ref,
            "inventory": [],
        }
        if valid_ref is not None:
            users_db[valid_ref]["referrals"] += 1
    else:
        if clean_name:
            users_db[user_id]["username"] = clean_name
    return users_db[user_id]


def find_user_by_target(target: str) -> tuple[int, dict] | None:
    clean = target.strip().lstrip("@")
    if clean.isdigit():
        uid = int(clean)
        if uid in users_db:
            return uid, users_db[uid]
    low = clean.lower()
    for uid, data in users_db.items():
        if data.get("username", "").lower() == low:
            return uid, data
    return None


def rig_label(mode: str) -> str:
    if mode == "plus":
        return "В ПЛЮС (+)"
    if mode == "minus":
        return "В МИНУС (-)"
    return "ОБЫЧНЫЙ (0)"


def maint_label(enabled: bool) -> str:
    return "ВКЛЮЧЕНЫ 🔴" if enabled else "ВЫКЛЮЧЕНЫ 🟢"


def user_start_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❄️ Открыть UPGRADERGIFT",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )


def admin_panel_keyboard() -> InlineKeyboardMarkup:
    maint_btn_text = (
        "🟢 Закончить техработы" if bot_state["maintenance"] else "🔴 Начать техработы"
    )
    maint_btn_cb = "adm_maint_off" if bot_state["maintenance"] else "adm_maint_on"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📈 Подкрут в +", callback_data="adm_rig_plus"),
                InlineKeyboardButton(text="📉 Подкрут в -", callback_data="adm_rig_minus"),
                InlineKeyboardButton(text="⚖️ Сброс", callback_data="adm_rig_zero"),
            ],
            [
                InlineKeyboardButton(text="💸 Выдать баланс игроку", callback_data="adm_give_bal"),
                InlineKeyboardButton(text="🏦 Пополнить казну бота", callback_data="adm_add_bank"),
            ],
            [
                InlineKeyboardButton(text="🎟️ Создать промокод", callback_data="adm_make_promo"),
                InlineKeyboardButton(text="📋 Список промокодов", callback_data="adm_list_promo"),
            ],
            [
                InlineKeyboardButton(text=maint_btn_text, callback_data=maint_btn_cb),
            ],
        ]
    )


def format_admin_text() -> str:
    return (
        "👑 <b>АДМИН-ПАНЕЛЬ (@huylop)</b>\n\n"
        f"🏦 Баланс бота: <b>{bot_state['bank']} ⭐</b>\n"
        f"🎲 Режим подкрута: <b>{rig_label(bot_state['rig_mode'])}</b>\n"
        f"🛠️ Техработы: <b>{maint_label(bot_state['maintenance'])}</b>\n"
        f"👥 Игроков в базе: <b>{len(users_db)}</b>"
    )


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>UPGRADERGIFT</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
  :root {
    --bg-grad: radial-gradient(circle at 50% -10%, #1d294d 0%, #0b0f1d 45%, #070911 100%);
    --surface: rgba(17, 22, 38, 0.88);
    --border: rgba(255, 255, 255, 0.08);
    --accent: #7c5cff;
    --accent-2: #38bdf8;
    --gold: #fbbf24;
    --gold-soft: rgba(251, 191, 36, 0.14);
    --text: #f8fafc;
    --muted: #94a3b8;
  }

  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    -webkit-tap-highlight-color: transparent;
    user-select: none;
  }

  body {
    background: var(--bg-grad);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
    padding: 12px 12px 88px;
    position: relative;
  }

  .snow-layer {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 1;
    overflow: hidden;
  }

  .flake {
    position: absolute;
    top: -16px;
    color: rgba(226, 238, 255, 0.72);
    animation: snowFall linear infinite;
  }

  @keyframes snowFall {
    0% { transform: translate3d(0, -16px, 0) rotate(0deg); }
    50% { transform: translate3d(14px, 50vh, 0) rotate(180deg); }
    100% { transform: translate3d(-10px, 108vh, 0) rotate(360deg); }
  }

  .maint-overlay {
    display: none;
    position: fixed;
    inset: 0;
    background: #070a13;
    z-index: 100;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 24px;
  }

  .maint-overlay.show { display: flex; }

  .container {
    position: relative;
    z-index: 2;
    max-width: 440px;
    margin: 0 auto;
  }

  .header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--surface);
    border: 1px solid var(--border);
    backdrop-filter: blur(16px);
    border-radius: 18px;
    padding: 10px 12px;
    margin-bottom: 12px;
  }

  .brand { display: flex; align-items: center; gap: 7px; font-weight: 900; font-size: 13px; }

  .brand-icon {
    width: 26px;
    height: 26px;
    border-radius: 9px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
  }

  .santa-trigger { font-size: 18px; cursor: pointer; transition: transform 0.25s ease; }
  .santa-trigger:active { transform: scale(1.35) rotate(-12deg); }

  .header-right { display: flex; align-items: center; gap: 7px; }

  .pill-btn {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--border);
    color: var(--text);
    border-radius: 12px;
    padding: 7px 10px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
  }

  .balance-pill {
    display: flex;
    align-items: center;
    gap: 6px;
    background: var(--gold-soft);
    border: 1px solid rgba(251, 191, 36, 0.35);
    border-radius: 12px;
    padding: 4px 5px 4px 10px;
    color: var(--gold);
    font-weight: 800;
    font-size: 13px;
  }

  .add-star-btn {
    width: 24px;
    height: 24px;
    border-radius: 8px;
    border: none;
    background: linear-gradient(135deg, #7c5cff, #5b38eb);
    color: #fff;
    font-weight: 900;
    font-size: 15px;
    cursor: pointer;
  }

  .view { display: none; animation: fadeIn 0.22s ease; }
  .view.active { display: block; }

  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(5px); }
    to { opacity: 1; transform: translateY(0); }
  }

  .slots-grid {
    display: grid;
    grid-template-columns: 1fr 18px 1fr;
    align-items: center;
    gap: 6px;
    margin-bottom: 14px;
  }

  .slot-box {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 18px;
    height: 118px;
    padding: 10px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    cursor: pointer;
  }

  .slot-box.target {
    background: linear-gradient(160deg, rgba(124, 92, 255, 0.16), rgba(17, 22, 38, 0.92));
  }

  .slot-ico { font-size: 34px; margin-bottom: 5px; }
  .slot-name { font-size: 11px; font-weight: 800; text-transform: uppercase; }
  .slot-val { font-size: 12px; font-weight: 800; color: var(--gold); margin-top: 3px; }
  .slot-divider { text-align: center; color: var(--muted); font-size: 16px; font-weight: 800; }

  .radar-stage {
    position: relative;
    width: 232px;
    height: 232px;
    margin: 6px auto 14px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .radar-ring {
    width: 100%;
    height: 100%;
    border-radius: 50%;
    background: conic-gradient(
      from 0deg,
      rgba(124, 92, 255, 0.92) 0deg var(--win-angle, 90deg),
      rgba(255, 255, 255, 0.06) var(--win-angle, 90deg) 360deg
    );
    padding: 15px;
    box-shadow: 0 0 34px rgba(124, 92, 255, 0.24);
  }

  .radar-core {
    width: 100%;
    height: 100%;
    border-radius: 50%;
    background: radial-gradient(circle at top, #171e36 0%, #0c101d 100%);
    border: 1px dashed rgba(255, 255, 255, 0.14);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }

  .radar-percent { font-size: 30px; font-weight: 900; }
  .radar-caption { font-size: 11px; color: var(--muted); margin-top: 3px; font-weight: 600; }

  .radar-needle-wrap {
    position: absolute;
    inset: 0;
    border-radius: 50%;
    transform: rotate(0deg);
    transition: transform 4.2s cubic-bezier(0.11, 0.89, 0.14, 1);
    pointer-events: none;
  }

  .radar-needle {
    position: absolute;
    top: -5px;
    left: 50%;
    transform: translateX(-50%);
    width: 0;
    height: 0;
    border-left: 10px solid transparent;
    border-right: 10px solid transparent;
    border-top: 18px solid var(--gold);
  }

  .presets-bar {
    display: grid;
    grid-template-columns: repeat(7, 1fr);
    gap: 5px;
    margin-bottom: 10px;
  }

  .preset-btn {
    background: var(--surface);
    border: 1px solid var(--border);
    color: #cbd5e1;
    border-radius: 10px;
    padding: 8px 0;
    font-size: 11px;
    font-weight: 800;
    cursor: pointer;
  }

  .preset-btn.active {
    background: rgba(124, 92, 255, 0.25);
    border-color: var(--accent);
    color: #fff;
  }

  .sub-hint { text-align: center; font-size: 11px; color: var(--muted); margin-bottom: 9px; }

  .primary-btn {
    width: 100%;
    padding: 13px 16px;
    border-radius: 15px;
    border: none;
    background: linear-gradient(90deg, #6d4aff 0%, #8b6eff 50%, #5835e8 100%);
    color: #fff;
    font-size: 14px;
    font-weight: 800;
    cursor: pointer;
    margin-bottom: 8px;
    box-shadow: 0 6px 22px rgba(124, 92, 255, 0.4);
  }

  .primary-btn:disabled { opacity: 0.48; cursor: not-allowed; }

  .ghost-btn {
    width: 100%;
    padding: 11px 14px;
    border-radius: 15px;
    background: var(--surface);
    border: 1px solid var(--border);
    color: #cbd5e1;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    margin-bottom: 10px;
  }

  .tabs-switch {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 5px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 4px;
    margin-bottom: 10px;
  }

  .tab-pill {
    padding: 8px 4px;
    text-align: center;
    font-size: 11px;
    font-weight: 800;
    color: var(--muted);
    border-radius: 11px;
    cursor: pointer;
  }

  .tab-pill.active {
    background: linear-gradient(135deg, #7c5cff, #5d3be8);
    color: #fff;
  }

  .items-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }

  .card-item {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 10px 6px;
    text-align: center;
    cursor: pointer;
  }

  .card-item.active {
    border-color: var(--gold);
    background: linear-gradient(160deg, rgba(251, 191, 36, 0.14), rgba(17, 22, 38, 0.95));
  }

  .card-item .ic { font-size: 28px; display: block; margin-bottom: 4px; }
  .card-item .nm { font-size: 10px; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .card-item .pr { font-size: 11px; font-weight: 800; color: var(--gold); margin-top: 3px; }

  .sell-mini-btn {
    margin-top: 6px;
    width: 100%;
    padding: 4px 6px;
    border-radius: 8px;
    border: 1px solid rgba(251, 191, 36, 0.4);
    background: rgba(251, 191, 36, 0.14);
    color: var(--gold);
    font-size: 10px;
    font-weight: 800;
    cursor: pointer;
  }

  .progress-panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 12px;
  }

  .progress-top { display: flex; justify-content: space-between; font-size: 12px; font-weight: 800; margin-bottom: 8px; }
  .progress-track { height: 7px; border-radius: 999px; background: rgba(255, 255, 255, 0.08); overflow: hidden; margin-bottom: 8px; }
  .progress-fill { height: 100%; width: 0%; border-radius: 999px; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }
  .progress-note { font-size: 11px; color: var(--muted); }

  /* 3 кейса в ряд как на скринах */
  .cases-row-3 {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }

  .case-tile {
    background: linear-gradient(170deg, rgba(35, 62, 118, 0.45) 0%, rgba(14, 19, 34, 0.92) 100%);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 16px;
    padding: 10px 6px;
    text-align: center;
    cursor: pointer;
    transition: transform 0.18s ease, border-color 0.2s ease, box-shadow 0.2s ease;
  }

  .case-tile.selected {
    border-color: #3b82f6;
    box-shadow: 0 0 18px rgba(59, 130, 246, 0.35);
    transform: translateY(-2px);
  }

  .case-tile-ico { font-size: 34px; margin-bottom: 4px; }
  .case-tile-title { font-size: 10px; font-weight: 900; letter-spacing: 0.2px; }
  .case-tile-price {
    display: inline-block;
    margin-top: 6px;
    background: linear-gradient(180deg, #3b82f6, #1d4ed8);
    color: #fff;
    font-size: 11px;
    font-weight: 900;
    padding: 4px 10px;
    border-radius: 9px;
  }

  .case-stage {
    background: linear-gradient(165deg, rgba(30, 58, 110, 0.42) 0%, rgba(14, 19, 34, 0.92) 100%);
    border: 1px solid rgba(96, 165, 250, 0.22);
    border-radius: 20px;
    padding: 14px;
    margin-bottom: 12px;
    text-align: center;
  }

  .case-hero-ico { font-size: 46px; }
  .case-heading { font-size: 17px; font-weight: 900; margin: 4px 0 6px; }

  .strip-viewport {
    position: relative;
    overflow: hidden;
    height: 102px;
    border-radius: 15px;
    background: rgba(7, 10, 19, 0.92);
    border: 1px solid rgba(255, 255, 255, 0.1);
    margin: 8px 0 12px;
  }

  .strip-center-marker {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 50%;
    width: 2px;
    background: var(--gold);
    z-index: 6;
  }

  .strip-track {
    display: flex;
    align-items: center;
    height: 100%;
    gap: 8px;
    padding-left: 50%;
    transform: translate3d(0, 0, 0);
    transition: transform 4.5s cubic-bezier(0.08, 0.9, 0.14, 1);
  }

  .strip-card {
    min-width: 82px;
    height: 82px;
    border-radius: 13px;
    background: linear-gradient(180deg, #1e263e 0%, #121726 100%);
    border: 1px solid rgba(255, 255, 255, 0.1);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .open-case-btn {
    background: linear-gradient(180deg, #3b82f6 0%, #1d4ed8 100%);
    color: #fff;
    border: none;
    border-radius: 13px;
    padding: 11px 28px;
    font-size: 14px;
    font-weight: 900;
    cursor: pointer;
  }

  .open-case-btn:disabled { opacity: 0.5; cursor: not-allowed; }

  .panel-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 14px;
    margin-bottom: 12px;
  }

  .profile-top { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }

  .avatar-box {
    width: 56px;
    height: 56px;
    border-radius: 16px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    font-weight: 900;
  }

  .stats-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }

  .stat-cell {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid var(--border);
    border-radius: 13px;
    padding: 10px;
    text-align: center;
  }

  .stat-label { font-size: 11px; color: var(--muted); font-weight: 600; }
  .stat-num { font-size: 18px; font-weight: 900; margin-top: 3px; }

  .ref-box {
    margin-top: 10px;
    background: rgba(0, 0, 0, 0.32);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 9px 10px;
    font-size: 11px;
    color: #cbd5e1;
    word-break: break-all;
    cursor: pointer;
  }

  .withdraw-box {
    margin-top: 10px;
    background: rgba(124, 92, 255, 0.08);
    border: 1px solid rgba(124, 92, 255, 0.25);
    border-radius: 13px;
    padding: 10px;
    font-size: 11px;
    color: #cbd5e1;
    line-height: 1.45;
  }

  .input-row { display: flex; gap: 8px; margin-top: 8px; }

  .text-input {
    width: 100%;
    background: rgba(0, 0, 0, 0.38);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 10px 12px;
    color: #fff;
    font-size: 13px;
    outline: none;
  }

  .input-row .text-input { flex: 1; }

  .gold-btn {
    background: linear-gradient(135deg, #fbbf24, #d97706);
    color: #0b0f1d;
    border: none;
    border-radius: 12px;
    padding: 0 16px;
    font-weight: 900;
    font-size: 12px;
    cursor: pointer;
  }

  .bottom-bar {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background: rgba(10, 14, 25, 0.94);
    border-top: 1px solid var(--border);
    backdrop-filter: blur(16px);
    display: flex;
    justify-content: space-around;
    padding: 8px 0 12px;
    z-index: 25;
  }

  .nav-btn {
    color: var(--muted);
    font-size: 11px;
    font-weight: 800;
    text-align: center;
    cursor: pointer;
  }

  .nav-btn.active { color: #fff; }
  .nav-btn span { display: block; font-size: 18px; margin-bottom: 2px; }

  .modal-backdrop {
    display: none;
    position: fixed;
    inset: 0;
    background: rgba(3, 6, 14, 0.78);
    backdrop-filter: blur(6px);
    z-index: 60;
    align-items: center;
    justify-content: center;
    padding: 16px;
  }

  .modal-backdrop.open { display: flex; }

  .modal-box {
    width: 100%;
    max-width: 340px;
    background: #12182b;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 22px;
    padding: 22px 18px;
    text-align: center;
  }
</style>
</head>
<body>
<div class="maint-overlay" id="maintOverlay">
  <div style="font-size:52px; margin-bottom:12px;">🛠️</div>
  <div style="font-size:20px; font-weight:900; margin-bottom:8px;">Ведутся технические работы</div>
  <div style="font-size:13px; color:#94a3b8; max-width:300px; line-height:1.45;">
    Приложение временно закрыто для всех игроков, кроме администратора. Скоро вернёмся!
  </div>
</div>

<div class="snow-layer" id="snowLayer"></div>

<div class="container">
  <div class="header">
    <div class="brand">
      <div class="brand-icon">⚡</div>
      <span>UPGRADERGIFT</span>
      <span class="santa-trigger" id="santaTrigger" title="С Новым годом!">🎅</span>
    </div>
    <div class="header-right">
      <button class="pill-btn" onclick="switchView('profile')">👤 Профиль</button>
      <div class="balance-pill">
        <span>⭐ <b id="topBalance">0</b></span>
        <button class="add-star-btn" onclick="openTopupInfo()">+</button>
      </div>
    </div>
  </div>

  <!-- АПГРЕЙДЕР -->
  <div id="view-upgrader" class="view active">
    <div class="slots-grid">
      <div class="slot-box" onclick="setSubTab('inv')">
        <div class="slot-ico" id="leftSlotIco">📦</div>
        <div class="slot-name" id="leftSlotName">Инвентарь пуст</div>
        <div class="slot-val" id="leftSlotVal">Выберите предмет</div>
      </div>
      <div class="slot-divider">›</div>
      <div class="slot-box target" onclick="setSubTab('target')">
        <div class="slot-ico" id="rightSlotIco">🎂</div>
        <div class="slot-name" id="rightSlotName">ТОРТИК</div>
        <div class="slot-val" id="rightSlotVal">50 ⭐</div>
      </div>
    </div>

    <div class="radar-stage">
      <div class="radar-ring" id="radarRing" style="--win-angle: 90deg;">
        <div class="radar-core">
          <div class="radar-percent" id="radarPercent">25.00%</div>
          <div class="radar-caption">Шанс апгрейда</div>
        </div>
      </div>
      <div class="radar-needle-wrap" id="radarNeedleWrap">
        <div class="radar-needle"></div>
      </div>
    </div>

    <div class="presets-bar">
      <button class="preset-btn" onclick="chooseTargetByMinPrice(50, this)">x2</button>
      <button class="preset-btn" onclick="chooseTargetByMinPrice(100, this)">x4</button>
      <button class="preset-btn" onclick="chooseTargetByMinPrice(150, this)">x5</button>
      <button class="preset-btn" onclick="chooseTargetByMinPrice(250, this)">x8</button>
      <button class="preset-btn" onclick="chooseTargetByMinPrice(50, this)">30%</button>
      <button class="preset-btn" onclick="chooseTargetByMinPrice(50, this)">50%</button>
      <button class="preset-btn" onclick="chooseTargetByMinPrice(25, this)">75%</button>
    </div>

    <div class="sub-hint">Выберите подарок в инвентаре или магазине</div>

    <button class="primary-btn" id="upgradeRunBtn" onclick="startUpgrade(false)">Апгрейдить подарок</button>
    <button class="ghost-btn" onclick="startUpgrade(true)">Тест вращения · без ставки и приза</button>

    <div class="tabs-switch">
      <div class="tab-pill active" id="subTab-inv" onclick="setSubTab('inv')">Инвентарь (<span id="invBadgeCount">0</span>)</div>
      <div class="tab-pill" id="subTab-target" onclick="setSubTab('target')">Цель</div>
      <div class="tab-pill" id="subTab-shop" onclick="setSubTab('shop')">Магазин</div>
    </div>

    <div class="items-grid" id="subGrid"></div>

    <button class="primary-btn" style="background: rgba(124, 92, 255, 0.2); border: 1px solid rgba(124, 92, 255, 0.45); box-shadow: none;" onclick="switchView('cases')">
      🎁 Открыть кейсы ›
    </button>

    <div class="progress-panel">
      <div class="progress-top">
        <span>❄️ Бонус за активность</span>
        <span style="color:#a78bfa">0%</span>
      </div>
      <div class="progress-track">
        <div class="progress-fill"></div>
      </div>
      <div class="progress-note">Прогресс за активность и пополнения</div>
    </div>
  </div>

  <!-- КЕЙСЫ: 3 КЕЙСА В РЯД НА ФОНЕ -->
  <div id="view-cases" class="view">
    <div style="text-align:center; font-size:11px; color:#93c5fd; font-weight:800; letter-spacing:0.6px; margin-bottom:8px;">
      ❄️ НОВОГОДНИЕ КЕЙСЫ ❄️
    </div>

    <div class="cases-row-3">
      <div class="case-tile selected" id="tile-santa" onclick="selectCase('santa')">
        <div class="case-tile-ico">🎅</div>
        <div class="case-tile-title">САНТА</div>
        <div class="case-tile-price">99 ⭐</div>
      </div>
      <div class="case-tile" id="tile-common" onclick="selectCase('common')">
        <div class="case-tile-ico">🎩</div>
        <div class="case-tile-title">ОБЫЧНЫЙ</div>
        <div class="case-tile-price">89 ⭐</div>
      </div>
      <div class="case-tile" id="tile-gta" onclick="selectCase('gta')">
        <div class="case-tile-ico">🕶️</div>
        <div class="case-tile-title">GTA</div>
        <div class="case-tile-price">199 ⭐</div>
      </div>
    </div>

    <div class="case-stage">
      <div class="case-hero-ico" id="caseHeroIco">🎅</div>
      <div class="case-heading" id="caseHeading">КЕЙС «САНТА»</div>

      <div class="strip-viewport">
        <div class="strip-center-marker"></div>
        <div class="strip-track" id="stripTrack"></div>
      </div>

      <button class="open-case-btn" id="openCaseBtn" onclick="openCase()">ОТКРЫТЬ ЗА 99 ⭐</button>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--muted); text-align:center; margin-bottom:8px;">
      ВОЗМОЖНЫЙ ДРОП ИЗ КЕЙСА
    </div>
    <div class="items-grid" id="caseDropsGrid"></div>
  </div>

  <!-- ПРОФИЛЬ -->
  <div id="view-profile" class="view">
    <div class="panel-card">
      <div class="profile-top">
        <div class="avatar-box" id="profAvatar">❄️</div>
        <div>
          <div style="font-weight:900; font-size:16px;" id="profName">Игрок</div>
          <div style="font-size:12px; color:var(--muted);" id="profHandle">@player</div>
          <div style="font-size:11px; color:var(--muted);" id="profId">ID: 0</div>
        </div>
      </div>

      <div class="stats-row">
        <div class="stat-cell">
          <div class="stat-label">Баланс</div>
          <div class="stat-num" style="color:var(--gold);"><span id="profBalance">0</span> ⭐</div>
        </div>
        <div class="stat-cell">
          <div class="stat-label">Рефералов</div>
          <div class="stat-num" id="profRefs">0</div>
        </div>
      </div>

      <div class="withdraw-box" id="withdrawStatusBox">
        <b>Условия вывода подарков:</b><br>
        • Рефералов: <b>0 / 4</b><br>
        • Пополнено: <b>0 / 43 ⭐</b>
      </div>

      <button class="primary-btn" style="margin-top:10px; margin-bottom:0;" onclick="withdrawSelectedGift()">
        🎁 Вывести выбранный подарок
      </button>

      <div style="font-size:11px; color:var(--muted); margin-top:12px; font-weight:700;">Ваша реферальная ссылка (нажмите, чтобы скопировать):</div>
      <div class="ref-box" id="refLinkBox" onclick="copyRefLink()">https://t.me/NFTGIFTUPGRADERGAME_bot?start=ref_0</div>
    </div>

    <div class="panel-card">
      <div style="font-size:12px; font-weight:800;">🎟️ Промокод</div>
      <div class="input-row">
        <input class="text-input" id="promoField" placeholder="Введите промокод">
        <button class="gold-btn" onclick="applyPromo()">Активировать ›</button>
      </div>
    </div>

    <div class="panel-card">
      <div style="display:flex; justify-content:space-between; font-size:12px; font-weight:800; margin-bottom:8px;">
        <span>🎲 Ежедневная рулетка</span>
        <span style="color:var(--muted);">24 часа</span>
      </div>
      <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:6px; margin-bottom:10px;">
        <div class="stat-cell" style="padding:8px 4px; font-size:11px;">🤍<br>Сердечко</div>
        <div class="stat-cell" style="padding:8px 4px; font-size:11px;">⭐<br>+4 Звезды</div>
        <div class="stat-cell" style="padding:8px 4px; font-size:11px; border-color:var(--accent);">⭐<br>+1 Звезда</div>
        <div class="stat-cell" style="padding:8px 4px; font-size:11px;">🤍<br>Сердечко</div>
      </div>
      <button class="primary-btn" style="margin-bottom:0;" onclick="spinDailyWheel()">Крутить рулетку</button>
    </div>
  </div>
</div>

<div class="bottom-bar">
  <div class="nav-btn active" id="nav-upgrader" onclick="switchView('upgrader')"><span>⚡</span>Апгрейд</div>
  <div class="nav-btn" id="nav-cases" onclick="switchView('cases')"><span>🎄</span>Кейсы</div>
  <div class="nav-btn" id="nav-profile" onclick="switchView('profile')"><span>👤</span>Профиль</div>
</div>

<div class="modal-backdrop" id="modalBackdrop" onclick="closeDialog()">
  <div class="modal-box" onclick="event.stopPropagation()">
    <div style="font-size:44px; margin-bottom:8px;" id="dialogEmoji">❄️</div>
    <div style="font-size:17px; font-weight:900; margin-bottom:6px;" id="dialogTitle">Уведомление</div>
    <div style="font-size:13px; color:var(--muted); margin-bottom:14px; line-height:1.4;" id="dialogBody">Текст</div>
    <button class="primary-btn" style="margin-bottom:0;" onclick="closeDialog()">Закрыть</button>
  </div>
</div>

<script>
  const ADMIN_HANDLE = "huylop";
  const MIN_REFS_WITHDRAW = 4;
  const MIN_TOPUP_WITHDRAW = 43;

  let adminAccess = false;
  let currentRig = "neutral";
  let currentUsername = "";

  const snowLayer = document.getElementById("snowLayer");
  for (let i = 0; i < 32; i++) {
    const el = document.createElement("div");
    el.className = "flake";
    el.textContent = ["❄", "❅", "❆"][i % 3];
    el.style.left = (Math.random() * 100) + "vw";
    el.style.fontSize = (10 + Math.random() * 10) + "px";
    el.style.animationDuration = (6 + Math.random() * 7) + "s";
    el.style.animationDelay = (-Math.random() * 8) + "s";
    snowLayer.appendChild(el);
  }

  let santaTapCount = 0;
  document.getElementById("santaTrigger").addEventListener("click", () => {
    santaTapCount++;
    if (santaTapCount % 5 === 0) {
      openDialog("🎅", "С Новым годом!", "Праздничный привет от Деда Мороза!");
    }
  });

  const ITEMS_CATALOG = [
    { id: "heart", name: "СЕРДЦЕ", emoji: "💖", price: 15 },
    { id: "rose", name: "РОЗА", emoji: "🌹", price: 25 },
    { id: "gift", name: "ПОДАРОК", emoji: "🎁", price: 25 },
    { id: "cake", name: "ТОРТИК", emoji: "🎂", price: 50 },
    { id: "champ", name: "ШАМПАНСКОЕ", emoji: "🍾", price: 50 },
    { id: "rocket", name: "РАКЕТА", emoji: "🚀", price: 50 },
    { id: "diamond", name: "АЛМАЗ", emoji: "💎", price: 100 },
    { id: "ring", name: "КОЛЬЦО", emoji: "💍", price: 100 },
    { id: "stocking", name: "XMAS STOCKING", emoji: "🧦", price: 424 },
    { id: "hat", name: "SANTA HAT", emoji: "🎅", price: 629 },
    { id: "globe", name: "SNOW GLOBE", emoji: "🔮", price: 834 },
    { id: "bells", name: "JINGLE BELLS", emoji: "🔔", price: 1640 },
    { id: "cookie", name: "GINGER COOKIE", emoji: "🍪", price: 1952 },
    { id: "oscar", name: "MINI OSCAR", emoji: "🏆", price: 4384 }
  ];

  const CASES_DATA = {
    santa: {
      title: "КЕЙС «САНТА»",
      icon: "🎅",
      price: 99,
      drops: [
        { name: "MINI OSCAR", emoji: "🏆", price: 4384 },
        { name: "GINGER COOKIE", emoji: "🍪", price: 1952 },
        { name: "JINGLE BELLS", emoji: "🔔", price: 1640 },
        { name: "SNOW GLOBE", emoji: "🔮", price: 834 },
        { name: "SANTA HAT", emoji: "🎅", price: 629 },
        { name: "АЛМАЗ", emoji: "💎", price: 100 },
        { name: "ТОРТ", emoji: "🎂", price: 50 },
        { name: "ПОДАРОК", emoji: "🎁", price: 25 },
        { name: "СЕРДЦЕ", emoji: "💖", price: 15 }
      ]
    },
    common: {
      title: "ОБЫЧНЫЙ КЕЙС",
      icon: "🎩",
      price: 89,
      drops: [
        { name: "LOVE CANDLE", emoji: "🕯️", price: 1027 },
        { name: "TOP HAT", emoji: "🎩", price: 852 },
        { name: "HANGING STAR", emoji: "⭐", price: 781 },
        { name: "MONEY POT", emoji: "🍯", price: 459 },
        { name: "LOL POP", emoji: "🍭", price: 425 },
        { name: "КУБОК", emoji: "🏆", price: 100 },
        { name: "РАКЕТА", emoji: "🚀", price: 50 },
        { name: "РОЗА", emoji: "🌹", price: 25 },
        { name: "СЕРДЦЕ", emoji: "💖", price: 15 }
      ]
    },
    gta: {
      title: "КЕЙС «GTA»",
      icon: "🕶️",
      price: 199,
      drops: [
        { name: "JOLLY CHIMP", emoji: "🐵", price: 1952 },
        { name: "SWAG BAG", emoji: "💰", price: 1589 },
        { name: "SNOOP CIGAR", emoji: "🚬", price: 1394 },
        { name: "LIGHT SWORD", emoji: "⚔️", price: 750 },
        { name: "SNOOP DOGG", emoji: "🐶", price: 357 },
        { name: "250 ЗВЕЗД", emoji: "⭐", price: 250 },
        { name: "КОЛЬЦО", emoji: "💍", price: 100 },
        { name: "ПОДАРОК", emoji: "🎁", price: 25 },
        { name: "РОЗА", emoji: "🌹", price: 25 }
      ]
    }
  };

  let balance = 0;
  let topupTotal = 0;
  let referralsCount = 0;
  let inventory = [];
  let selectedInvUid = null;
  let selectedTarget = ITEMS_CATALOG[3];
  let activeSubTab = "inv";
  let activeCaseId = "santa";
  let busy = false;
  let needleAngle = 0;

  const tg = window.Telegram?.WebApp;
  if (tg) {
    tg.expand();
    const u = tg.initDataUnsafe?.user;
    if (u) {
      const firstName = u.first_name || "Игрок";
      currentUsername = u.username || "";
      const handle = currentUsername ? "@" + currentUsername : "@user";
      document.getElementById("profName").textContent = firstName;
      document.getElementById("profHandle").textContent = handle;
      document.getElementById("profId").textContent = "ID: " + u.id;
      document.getElementById("profAvatar").textContent = firstName[0].toUpperCase();
      document.getElementById("refLinkBox").textContent = `https://t.me/NFTGIFTUPGRADERGAME_bot?start=ref_${u.id}`;
      if (currentUsername.toLowerCase() === ADMIN_HANDLE) {
        adminAccess = true;
      }
    }
  }

  async function syncState() {
    try {
      const resp = await fetch(`/api/state?username=${encodeURIComponent(currentUsername)}`);
      const data = await resp.json();
      if (data.maintenance && !adminAccess) {
        document.getElementById("maintOverlay").classList.add("show");
      } else {
        document.getElementById("maintOverlay").classList.remove("show");
      }
      currentRig = data.rig_mode || "neutral";
      if (typeof data.user_balance === "number") balance = data.user_balance;
      if (typeof data.user_referrals === "number") referralsCount = data.user_referrals;
      if (typeof data.user_topup === "number") topupTotal = data.user_topup;
      renderAll();
    } catch (_) {}
  }

  function renderAll() {
    document.getElementById("topBalance").textContent = balance;
    document.getElementById("profBalance").textContent = balance;
    document.getElementById("profRefs").textContent = referralsCount;
    document.getElementById("invBadgeCount").textContent = inventory.length;

    if (adminAccess) {
      document.getElementById("withdrawStatusBox").innerHTML =
        `<b>Условия вывода подарков:</b><br>Доступно без ограничений по рефералам и пополнениям.`;
    } else {
      document.getElementById("withdrawStatusBox").innerHTML =
        `<b>Условия вывода подарков:</b><br>` +
        `• Рефералов: <b>${referralsCount} / ${MIN_REFS_WITHDRAW}</b><br>` +
        `• Пополнено: <b>${topupTotal} / ${MIN_TOPUP_WITHDRAW} ⭐</b>`;
    }

    const chosenInv = inventory.find(x => x.uid === selectedInvUid);
    if (chosenInv) {
      document.getElementById("leftSlotIco").textContent = chosenInv.emoji;
      document.getElementById("leftSlotName").textContent = chosenInv.name;
      document.getElementById("leftSlotVal").textContent = chosenInv.price + " ⭐";
    } else {
      document.getElementById("leftSlotIco").textContent = "📦";
      document.getElementById("leftSlotName").textContent = "Инвентарь пуст";
      document.getElementById("leftSlotVal").textContent = "Выберите предмет";
    }

    document.getElementById("rightSlotIco").textContent = selectedTarget.emoji;
    document.getElementById("rightSlotName").textContent = selectedTarget.name;
    document.getElementById("rightSlotVal").textContent = selectedTarget.price + " ⭐";

    let chance = 25;
    if (chosenInv) {
      chance = Math.min(75, Math.max(5, Number(((chosenInv.price / selectedTarget.price) * 75).toFixed(2))));
    }
    document.getElementById("radarPercent").textContent = chance.toFixed(2) + "%";
    document.getElementById("radarRing").style.setProperty("--win-angle", ((chance / 100) * 360) + "deg");

    renderSubGrid();
  }

  function renderSubGrid() {
    const box = document.getElementById("subGrid");
    box.innerHTML = "";

    if (activeSubTab === "inv") {
      if (!inventory.length) {
        box.innerHTML = '<div style="grid-column:1/-1; text-align:center; font-size:12px; color:#94a3b8; padding:16px;">Инвентарь пуст.</div>';
        return;
      }
      inventory.forEach(item => {
        const el = document.createElement("div");
        el.className = "card-item" + (item.uid === selectedInvUid ? " active" : "");
        el.innerHTML =
          `<span class="ic">${item.emoji}</span>` +
          `<div class="nm">${item.name}</div>` +
          `<div class="pr">${item.price} ⭐</div>` +
          `<button class="sell-mini-btn">Продать +${item.price} ⭐</button>`;
        el.onclick = () => {
          selectedInvUid = item.uid;
          renderAll();
        };
        el.querySelector(".sell-mini-btn").onclick = (ev) => {
          ev.stopPropagation();
          sellGiftToBot(item.uid);
        };
        box.appendChild(el);
      });
    } else if (activeSubTab === "target") {
      ITEMS_CATALOG.forEach(item => {
        const el = document.createElement("div");
        el.className = "card-item" + (item.id === selectedTarget.id ? " active" : "");
        el.innerHTML = `<span class="ic">${item.emoji}</span><div class="nm">${item.name}</div><div class="pr">${item.price} ⭐</div>`;
        el.onclick = () => {
          selectedTarget = item;
          renderAll();
        };
        box.appendChild(el);
      });
    } else {
      ITEMS_CATALOG.slice(0, 6).forEach(item => {
        const el = document.createElement("div");
        el.className = "card-item";
        el.innerHTML = `<span class="ic">${item.emoji}</span><div class="nm">${item.name}</div><div class="pr">Купить ${item.price} ⭐</div>`;
        el.onclick = () => purchaseItem(item);
        box.appendChild(el);
      });
    }
  }

  function sellGiftToBot(uid) {
    const gift = inventory.find(x => x.uid === uid);
    if (!gift) return;
    inventory = inventory.filter(x => x.uid !== uid);
    if (selectedInvUid === uid) {
      selectedInvUid = inventory[0]?.uid || null;
    }
    balance += gift.price;
    renderAll();
    openDialog("⭐", "Подарок продан боту", `Вы продали ${gift.emoji} ${gift.name} и получили +${gift.price} ⭐ на баланс.`);
  }

  function setSubTab(tab) {
    activeSubTab = tab;
    ["inv", "target", "shop"].forEach(t => {
      document.getElementById("subTab-" + t).classList.toggle("active", t === tab);
    });
    renderSubGrid();
  }

  function chooseTargetByMinPrice(minPrice, btnEl) {
    document.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("active"));
    if (btnEl) btnEl.classList.add("active");
    selectedTarget = ITEMS_CATALOG.find(x => x.price >= minPrice) || ITEMS_CATALOG[3];
    renderAll();
  }

  function purchaseItem(item) {
    if (balance < item.price) {
      openDialog("⭐", "Недостаточно звёзд", `Для покупки нужно ${item.price} ⭐. Ваш баланс: ${balance} ⭐.`);
      return;
    }
    balance -= item.price;
    const created = { uid: Date.now() + Math.random(), name: item.name, emoji: item.emoji, price: item.price };
    inventory.push(created);
    selectedInvUid = created.uid;
    setSubTab("inv");
    renderAll();
  }

  function startUpgrade(isDemo) {
    if (busy) return;
    const chosenInv = inventory.find(x => x.uid === selectedInvUid);
    if (!isDemo && !chosenInv) {
      openDialog("📦", "Предмет не выбран", "Сначала выберите подарок в инвентаре для апгрейда.");
      return;
    }

    busy = true;
    document.getElementById("upgradeRunBtn").disabled = true;
    const needleWrap = document.getElementById("radarNeedleWrap");

    const chance = parseFloat(document.getElementById("radarPercent").textContent);
    const winDeg = (chance / 100) * 360;

    let effectiveChance = chance;
    if (currentRig === "plus") effectiveChance = Math.min(85, chance + 20);
    if (currentRig === "minus") effectiveChance = Math.max(1, chance - 20);

    // Ничего дороже 25 ⭐ не выпадает
    const success = !isDemo && (selectedTarget.price <= 25) && (Math.random() * 100 < effectiveChance);

    const finalAngle = success
      ? Math.max(4, Math.random() * Math.max(8, winDeg - 5))
      : Math.min(354, winDeg + 7 + Math.random() * 26);

    needleAngle += 1800 + (finalAngle - (needleAngle % 360));
    needleWrap.style.transform = `rotate(${needleAngle}deg)`;

    setTimeout(() => {
      busy = false;
      document.getElementById("upgradeRunBtn").disabled = false;

      if (isDemo) {
        openDialog("🎡", "Тест завершён", "Пробное вращение выполнено без списания предметов.");
        return;
      }

      inventory = inventory.filter(x => x.uid !== chosenInv.uid);
      selectedInvUid = inventory[0]?.uid || null;

      if (success) {
        const wonGift = { uid: Date.now(), name: selectedTarget.name, emoji: selectedTarget.emoji, price: selectedTarget.price };
        inventory.push(wonGift);
        selectedInvUid = wonGift.uid;
        openDialog("🎉", "Успешный апгрейд", `Вы получили ${selectedTarget.emoji} ${selectedTarget.name} (${selectedTarget.price} ⭐).`);
      } else {
        openDialog("❄️", "Не хватило совсем чуть-чуть", "Стрелка остановилась рядом с зоной успеха. Попробуйте снова.");
      }
      renderAll();
    }, 4250);
  }

  function selectCase(caseKey) {
    activeCaseId = caseKey;
    ["santa", "common", "gta"].forEach(k => {
      document.getElementById("tile-" + k).classList.toggle("selected", k === caseKey);
    });
    const info = CASES_DATA[caseKey];
    document.getElementById("caseHeroIco").textContent = info.icon;
    document.getElementById("caseHeading").textContent = info.title;
    document.getElementById("openCaseBtn").textContent = `ОТКРЫТЬ ЗА ${info.price} ⭐`;

    const dropsGrid = document.getElementById("caseDropsGrid");
    dropsGrid.innerHTML = "";
    info.drops.forEach(d => {
      const card = document.createElement("div");
      card.className = "card-item";
      card.innerHTML = `<span class="ic">${d.emoji}</span><div class="nm">${d.name}</div><div class="pr">${d.price} ⭐</div>`;
      dropsGrid.appendChild(card);
    });

    fillRouletteTrack(info.drops, null);
  }

  function pickCheapDrop(drops) {
    const minPrice = Math.min(...drops.map(x => x.price));
    const cheapestItems = drops.filter(x => x.price === minPrice);
    const upTo25 = drops.filter(x => x.price <= 25);

    const cheapestProb = currentRig === "minus" ? 0.95 : (currentRig === "plus" ? 0.65 : 0.85);
    if (Math.random() < cheapestProb || !upTo25.length) {
      return cheapestItems[Math.floor(Math.random() * cheapestItems.length)];
    }
    return upTo25[Math.floor(Math.random() * upTo25.length)];
  }

  function fillRouletteTrack(drops, prizeItem) {
    const track = document.getElementById("stripTrack");
    track.style.transition = "none";
    track.style.transform = "translate3d(0px, 0, 0)";
    track.innerHTML = "";

    for (let i = 0; i < 40; i++) {
      let item;
      if (i === 32 && prizeItem) {
        item = prizeItem;
      } else if (i === 31 || i === 33) {
        item = drops[0];
      } else {
        item = drops[Math.floor(Math.random() * drops.length)];
      }
      const slot = document.createElement("div");
      slot.className = "strip-card";
      slot.innerHTML = `<div style="font-size:28px;">${item.emoji}</div><div style="font-size:10px;font-weight:800;margin-top:4px;">${item.price} ⭐</div>`;
      track.appendChild(slot);
    }
  }

  function openCase() {
    if (busy) return;
    const info = CASES_DATA[activeCaseId];
    if (balance < info.price) {
      openDialog("⭐", "Недостаточно звёзд", `Для открытия кейса нужно ${info.price} ⭐. Ваш баланс: ${balance} ⭐.`);
      return;
    }

    balance -= info.price;
    renderAll();
    busy = true;
    document.getElementById("openCaseBtn").disabled = true;

    const prize = pickCheapDrop(info.drops);
    fillRouletteTrack(info.drops, prize);

    const track = document.getElementById("stripTrack");
    const offset = (32 * 90) + 41;

    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        track.style.transition = "transform 4.5s cubic-bezier(0.08, 0.9, 0.14, 1)";
        track.style.transform = `translate3d(-${offset}px, 0, 0)`;
      });
    });

    setTimeout(() => {
      busy = false;
      document.getElementById("openCaseBtn").disabled = false;
      const added = { uid: Date.now(), name: prize.name, emoji: prize.emoji, price: prize.price };
      inventory.push(added);
      selectedInvUid = added.uid;
      renderAll();
      openDialog(prize.emoji, "Дроп из кейса", `Вы получили ${prize.name} (${prize.price} ⭐). Предмет добавлен в инвентарь.`);
    }, 4650);
  }

  function withdrawSelectedGift() {
    const chosenInv = inventory.find(x => x.uid === selectedInvUid) || inventory[0];
    if (!chosenInv) {
      openDialog("📦", "Инвентарь пуст", "У вас нет подарков для вывода.");
      return;
    }

    if (!adminAccess) {
      if (referralsCount < MIN_REFS_WITHDRAW || topupTotal < MIN_TOPUP_WITHDRAW) {
        openDialog(
          "🔒",
          "Не выполнены условия вывода",
          `Для вывода подарков нужно минимум ${MIN_REFS_WITHDRAW} реферала (сейчас: ${referralsCount}) и пополнение на ${MIN_TOPUP_WITHDRAW} ⭐ (сейчас: ${topupTotal} ⭐).`
        );
        return;
      }
    }

    inventory = inventory.filter(x => x.uid !== chosenInv.uid);
    selectedInvUid = inventory[0]?.uid || null;
    renderAll();
    openDialog("🎁", "Заявка на вывод создана", `Подарок ${chosenInv.emoji} ${chosenInv.name} отправлен на вывод.`);
  }

  async function applyPromo() {
    const rawCode = document.getElementById("promoField").value.trim().toUpperCase();
    if (!rawCode) {
      openDialog("🎟️", "Пустое поле", "Введите промокод.");
      return;
    }
    try {
      const resp = await fetch("/api/promo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: rawCode, username: currentUsername })
      });
      const data = await resp.json();
      if (!resp.ok || !data.ok) {
        openDialog("❌", "Ошибка промокода", data.error || "Не удалось активировать промокод.");
        return;
      }
      balance = data.balance;
      renderAll();
      openDialog("🎟️", "Промокод активирован", `Начислено +${data.reward} ⭐.`);
    } catch (_) {
      openDialog("❌", "Ошибка сети", "Не удалось проверить промокод.");
    }
  }

  let wheelSpunToday = false;
  function spinDailyWheel() {
    if (wheelSpunToday) {
      openDialog("⏳", "Уже крутили", "Ежедневная рулетка доступна раз в 24 часа.");
      return;
    }
    wheelSpunToday = true;
    balance += 1;
    renderAll();
    openDialog("⭐", "Ежедневная рулетка", "Вам выпало +1 ⭐ на баланс.");
  }

  function copyRefLink() {
    const txt = document.getElementById("refLinkBox").textContent;
    navigator.clipboard?.writeText(txt);
    openDialog("🔗", "Ссылка скопирована", "Ваша реферальная ссылка скопирована.");
  }

  function openTopupInfo() {
    openDialog("⭐", "Баланс", `Текущий баланс: ${balance} ⭐ · Пополнено: ${topupTotal} ⭐.`);
  }

  function switchView(viewName) {
    ["upgrader", "cases", "profile"].forEach(v => {
      document.getElementById("view-" + v).classList.toggle("active", v === viewName);
      document.getElementById("nav-" + v).classList.toggle("active", v === viewName);
    });
    if (viewName === "cases") selectCase(activeCaseId);
  }

  function openDialog(emoji, title, body) {
    document.getElementById("dialogEmoji").textContent = emoji;
    document.getElementById("dialogTitle").textContent = title;
    document.getElementById("dialogBody").textContent = body;
    document.getElementById("modalBackdrop").classList.add("open");
  }

  function closeDialog() {
    document.getElementById("modalBackdrop").classList.remove("open");
  }

  renderAll();
  syncState();
</script>
</body>
</html>
"""


async def handle_index(request: web.Request) -> web.Response:
    return web.Response(text=HTML_PAGE, content_type="text/html", charset="utf-8")


async def handle_api_state(request: web.Request) -> web.Response:
    uname = (request.query.get("username") or "").lstrip("@").lower()
    user_bal = 0
    user_refs = 0
    user_topup = 0
    for data in users_db.values():
        if data.get("username", "").lower() == uname and uname:
            user_bal = data["balance"]
            user_refs = data["referrals"]
            user_topup = data.get("topup_total", 0)
            break
    return web.json_response({
        "maintenance": bot_state["maintenance"],
        "rig_mode": bot_state["rig_mode"],
        "bank": bot_state["bank"],
        "user_balance": user_bal,
        "user_referrals": user_refs,
        "user_topup": user_topup,
    })


async def handle_api_promo(request: web.Request) -> web.Response:
    payload = await request.json()
    code = (payload.get("code") or "").strip().upper()
    uname = (payload.get("username") or "").lstrip("@").lower()

    promo = promocodes_db.get(code)
    if not promo or promo["left"] <= 0:
        return web.json_response({"ok": False, "error": "Промокод не найден или закончился."})

    matched_uid = None
    for uid, data in users_db.items():
        if data.get("username", "").lower() == uname and uname:
            matched_uid = uid
            break

    if matched_uid is not None and matched_uid in promo["used_by"]:
        return web.json_response({"ok": False, "error": "Вы уже активировали этот промокод."})

    promo["left"] -= 1
    reward = promo["reward"]
    new_bal = reward
    if matched_uid is not None:
        promo["used_by"].add(matched_uid)
        users_db[matched_uid]["balance"] += reward
        new_bal = users_db[matched_uid]["balance"]

    return web.json_response({"ok": True, "reward": reward, "balance": new_bal})


def blocked_by_maintenance(username: str | None) -> bool:
    return bool(bot_state["maintenance"] and not is_admin(username))


@dp.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject) -> None:
    u = message.from_user
    if blocked_by_maintenance(u.username):
        await message.answer("🛠️ Ведутся технические работы. Доступ временно закрыт для всех, кроме администратора.")
        return

    ref_id: int | None = None
    if command.args and command.args.startswith("ref_"):
        raw_id = command.args.removeprefix("ref_")
        if raw_id.isdigit():
            ref_id = int(raw_id)

    user_data = ensure_user(u.id, u.username, ref_id=ref_id)
    await message.answer(
        f"❄️ <b>Добро пожаловать в UPGRADERGIFT!</b>\n\n"
        f"Ваш баланс: <b>{user_data['balance']} ⭐</b>\n"
        f"Рефералов: <b>{user_data['referrals']} / {REQUIRED_REFERRALS_FOR_WITHDRAW}</b>\n"
        f"Пополнено: <b>{user_data['topup_total']} / {REQUIRED_TOPUP_FOR_WITHDRAW} ⭐</b>\n\n"
        f"Нажмите кнопку ниже, чтобы открыть приложение 👇",
        parse_mode="HTML",
        reply_markup=user_start_keyboard(),
    )


@dp.message(Command("withdraw"))
async def cmd_withdraw(message: Message) -> None:
    u = message.from_user
    if blocked_by_maintenance(u.username):
        await message.answer("🛠️ Ведутся технические работы. Доступ временно закрыт для всех, кроме администратора.")
        return

    user_data = ensure_user(u.id, u.username)
    if is_admin(u.username):
        await message.answer("👑 <b>Вывод доступен без ограничений.</b>", parse_mode="HTML")
        return

    refs_ok = user_data["referrals"] >= REQUIRED_REFERRALS_FOR_WITHDRAW
    topup_ok = user_data["topup_total"] >= REQUIRED_TOPUP_FOR_WITHDRAW

    if not (refs_ok and topup_ok):
        await message.answer(
            f"❌ <b>Вывод подарков недоступен!</b>\n\n"
            f"Требования для вывода:\n"
            f"• Рефералов: <b>{user_data['referrals']} / {REQUIRED_REFERRALS_FOR_WITHDRAW}</b>\n"
            f"• Пополнено: <b>{user_data['topup_total']} / {REQUIRED_TOPUP_FOR_WITHDRAW} ⭐</b>",
            parse_mode="HTML",
        )
        return

    await message.answer("✅ Все условия вывода выполнены! Откройте приложение для вывода подарка.", parse_mode="HTML")


@dp.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    u = message.from_user
    ensure_user(u.id, u.username)
    if not is_admin(u.username):
        await message.answer("⛔ Доступ к админ-панели разрешён только администратору.")
        return

    await message.answer(
        format_admin_text(),
        parse_mode="HTML",
        reply_markup=admin_panel_keyboard(),
    )


@dp.callback_query(F.data.startswith("adm_"))
async def cb_admin_actions(cb: CallbackQuery) -> None:
    u = cb.from_user
    if not is_admin(u.username):
        await cb.answer("Нет доступа", show_alert=True)
        return

    action = cb.data
    if action == "adm_rig_plus":
        bot_state["rig_mode"] = "plus"
    elif action == "adm_rig_minus":
        bot_state["rig_mode"] = "minus"
    elif action == "adm_rig_zero":
        bot_state["rig_mode"] = "neutral"
    elif action == "adm_maint_on":
        bot_state["maintenance"] = True
    elif action == "adm_maint_off":
        bot_state["maintenance"] = False
    elif action == "adm_give_bal":
        admin_awaiting[u.id] = "give_balance"
        await cb.message.answer(
            "💸 Введите одним сообщением: <code>@username сумма</code> или <code>ID сумма</code>\n"
            "Средства спишутся с баланса бота и засчитаются в пополнение игрока.",
            parse_mode="HTML",
        )
        await cb.answer()
        return
    elif action == "adm_add_bank":
        admin_awaiting[u.id] = "add_bank"
        await cb.message.answer(
            "🏦 Введите число — на сколько звёзд пополнить баланс самого бота (например: <code>5000</code>):",
            parse_mode="HTML",
        )
        await cb.answer()
        return
    elif action == "adm_make_promo":
        admin_awaiting[u.id] = "create_promo"
        await cb.message.answer(
            "🎟️ Введите одним сообщением: <code>КОД СУММА КОЛ_ВО_АКТИВАЦИЙ</code>\n"
            "Например: <code>NY2026 50 10</code> (общая сумма <code>500 ⭐</code> спишется с баланса бота).",
            parse_mode="HTML",
        )
        await cb.answer()
        return
    elif action == "adm_list_promo":
        if not promocodes_db:
            await cb.message.answer("📋 Активных промокодов пока нет.")
        else:
            lines = [
                f"• <code>{code}</code> — <b>{info['reward']} ⭐</b> (осталось активаций: <b>{info['left']}</b>)"
                for code, info in promocodes_db.items()
            ]
            await cb.message.answer("📋 <b>Промокоды:</b>\n" + "\n".join(lines), parse_mode="HTML")
        await cb.answer()
        return

    await cb.message.edit_text(
        format_admin_text(),
        parse_mode="HTML",
        reply_markup=admin_panel_keyboard(),
    )
    await cb.answer("Обновлено")


@dp.message()
async def handle_messages(message: Message) -> None:
    u = message.from_user
    if blocked_by_maintenance(u.username):
        await message.answer("🛠️ Ведутся технические работы. Доступ временно закрыт для всех, кроме администратора.")
        return

    ensure_user(u.id, u.username)
    wait_mode = admin_awaiting.get(u.id)
    if not wait_mode or not is_admin(u.username) or not message.text:
        return

    txt = message.text.strip()

    if wait_mode == "add_bank":
        if not txt.isdigit() or int(txt) <= 0:
            await message.answer("❌ Введите положительное целое число.")
            return
        add_val = int(txt)
        bot_state["bank"] += add_val
        admin_awaiting.pop(u.id, None)
        await message.answer(
            f"✅ Баланс бота пополнен на <b>{add_val} ⭐</b>. Текущий баланс бота: <b>{bot_state['bank']} ⭐</b>.",
            parse_mode="HTML",
            reply_markup=admin_panel_keyboard(),
        )
        return

    if wait_mode == "give_balance":
        parts = txt.split()
        if len(parts) < 2:
            await message.answer("❌ Формат: <code>@username 100</code>", parse_mode="HTML")
            return
        target_token, amount_str = parts[0], parts[1]
        if not amount_str.isdigit() or int(amount_str) <= 0:
            await message.answer("❌ Сумма должна быть положительным целым числом.")
            return
        amount = int(amount_str)
        if bot_state["bank"] < amount:
            await message.answer(
                f"❌ Неудачно: не хватает средств на боте! На балансе бота: <b>{bot_state['bank']} ⭐</b>, требуется: <b>{amount} ⭐</b>.",
                parse_mode="HTML",
            )
            return

        found = find_user_by_target(target_token)
        if not found:
            await message.answer("❌ Игрок не найден. Он должен хотя бы раз нажать /start в боте.")
            return

        target_uid, target_data = found
        bot_state["bank"] -= amount
        target_data["balance"] += amount
        target_data["topup_total"] = target_data.get("topup_total", 0) + amount
        admin_awaiting.pop(u.id, None)
        await message.answer(
            f"✅ Выдано <b>{amount} ⭐</b> игроку <code>{target_uid}</code>.\n"
            f"Пополнено у игрока: <b>{target_data['topup_total']} ⭐</b>.\n"
            f"🏦 Остаток на балансе бота: <b>{bot_state['bank']} ⭐</b>.",
            parse_mode="HTML",
            reply_markup=admin_panel_keyboard(),
        )
        return

    if wait_mode == "create_promo":
        parts = txt.split()
        if len(parts) < 3:
            await message.answer("❌ Формат: <code>КОД СУММА КОЛ_ВО_АКТИВАЦИЙ</code>", parse_mode="HTML")
            return
        code = parts[0].upper()
        if not parts[1].isdigit() or not parts[2].isdigit():
            await message.answer("❌ Сумма и количество активаций должны быть числами.")
            return
        reward = int(parts[1])
        activations = int(parts[2])
        if reward <= 0 or activations <= 0:
            await message.answer("❌ Значения должны быть больше нуля.")
            return

        total_cost = reward * activations
        if bot_state["bank"] < total_cost:
            await message.answer(
                f"❌ Неудачно: не хватает средств на боте для создания промокода!\n"
                f"Требуется: <b>{total_cost} ⭐</b> ({reward} ⭐ × {activations}), на балансе бота: <b>{bot_state['bank']} ⭐</b>.",
                parse_mode="HTML",
            )
            return

        bot_state["bank"] -= total_cost
        promocodes_db[code] = {
            "reward": reward,
            "left": activations,
            "used_by": set(),
        }
        admin_awaiting.pop(u.id, None)
        await message.answer(
            f"✅ Промокод <code>{code}</code> создан!\n"
            f"Награда: <b>{reward} ⭐</b> · Активаций: <b>{activations}</b>\n"
            f"Списано с баланса бота: <b>{total_cost} ⭐</b> · Остаток на боте: <b>{bot_state['bank']} ⭐</b>.",
            parse_mode="HTML",
            reply_markup=admin_panel_keyboard(),
        )
        return


async def main() -> None:
    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/api/state", handle_api_state)
    app.router.add_post("/api/promo", handle_api_promo)

    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
