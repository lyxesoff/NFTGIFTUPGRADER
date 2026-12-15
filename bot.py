import asyncio
import os
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

TOKEN = os.getenv("BOT_TOKEN")
# Render автоматично передає зовнішню адресу сервісу у змінну RENDER_EXTERNAL_URL
WEBAPP_URL = os.getenv("RENDER_EXTERNAL_URL", "https://nftgiftupgrader.onrender.com")

if not TOKEN:
    raise RuntimeError("Не знайдено BOT_TOKEN у змінних середовища!")

bot = Bot(token=TOKEN)
dp = Dispatcher()

HTML_PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>UpgraderGiftGame — Новогоднее обновление</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
  :root {
    --bg: #0b0e17;
    --card: rgba(20, 24, 38, 0.88);
    --card-border: rgba(255, 255, 255, 0.08);
    --purple: #6c47ff;
    --purple-glow: rgba(108, 71, 255, 0.45);
    --gold: #f5b942;
    --text: #ffffff;
    --muted: #8b93a7;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; user-select: none; }
  body {
    background: radial-gradient(circle at top, #18233c 0%, #0b0e17 65%);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
    padding: 12px 12px 80px;
    position: relative;
  }
  /* Снежинки */
  .snow-container { position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 1; overflow: hidden; }
  .snowflake {
    position: absolute; top: -10px; color: #fff; opacity: 0.75; font-size: 12px;
    animation: fall linear infinite;
  }
  @keyframes fall {
    0% { transform: translateY(-10px) rotate(0deg); }
    100% { transform: translateY(105vh) rotate(360deg); }
  }

  .app { position: relative; z-index: 2; max-width: 440px; margin: 0 auto; }

  /* Шапка */
  .topbar {
    display: flex; align-items: center; justify-content: space-between;
    background: var(--card); border: 1px solid var(--card-border);
    border-radius: 16px; padding: 10px 12px; margin-bottom: 12px;
    backdrop-filter: blur(10px);
  }
  .logo { display: flex; align-items: center; gap: 6px; font-weight: 800; font-size: 14px; letter-spacing: 0.5px; }
  .logo span.bolt { color: var(--gold); }
  .santa-badge {
    font-size: 18px; cursor: pointer; transition: transform 0.2s;
    filter: drop-shadow(0 0 6px rgba(255,80,80,0.6));
  }
  .santa-badge:active { transform: scale(1.3) rotate(-15deg); }
  .top-actions { display: flex; align-items: center; gap: 8px; }
  .btn-pill {
    background: rgba(255,255,255,0.06); border: 1px solid var(--card-border);
    color: #fff; border-radius: 12px; padding: 6px 10px; font-size: 12px; font-weight: 600;
    cursor: pointer; display: flex; align-items: center; gap: 5px;
  }
  .balance-box {
    display: flex; align-items: center; gap: 6px;
    background: rgba(245, 185, 66, 0.12); border: 1px solid rgba(245, 185, 66, 0.35);
    border-radius: 12px; padding: 4px 6px 4px 10px; font-size: 13px; font-weight: 700; color: var(--gold);
  }
  .plus-btn {
    background: var(--purple); color: #fff; border: none; border-radius: 8px;
    width: 22px; height: 22px; font-weight: 800; cursor: pointer;
  }

  /* Экраны */
  .screen { display: none; }
  .screen.active { display: block; }

  /* Апгрейдер слоты */
  .slots-row { display: grid; grid-template-columns: 1fr 16px 1fr; align-items: center; gap: 6px; margin-bottom: 14px; }
  .slot-card {
    background: linear-gradient(145deg, rgba(45,35,85,0.55), rgba(18,22,35,0.9));
    border: 1px solid var(--card-border); border-radius: 16px; height: 112px;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 8px; cursor: pointer; position: relative;
  }
  .slot-card.right { background: linear-gradient(145deg, rgba(65,50,25,0.35), rgba(18,22,35,0.9)); }
  .slot-emoji { font-size: 34px; margin-bottom: 4px; }
  .slot-title { font-size: 11px; font-weight: 700; text-transform: uppercase; }
  .slot-price { font-size: 11px; color: var(--gold); font-weight: 700; margin-top: 2px; }
  .arrow-mid { text-align: center; color: var(--muted); font-weight: 700; }

  /* Колесо апгрейда */
  .wheel-wrap {
    position: relative; width: 220px; height: 220px; margin: 6px auto 14px;
    display: flex; align-items: center; justify-content: center;
  }
  .wheel-ring {
    width: 100%; height: 100%; border-radius: 50%;
    background: conic-gradient(var(--purple) 0deg var(--win-deg, 90deg), rgba(255,255,255,0.07) var(--win-deg, 90deg) 360deg);
    padding: 14px; box-shadow: 0 0 30px rgba(108, 71, 255, 0.25);
    position: relative;
  }
  .wheel-inner {
    width: 100%; height: 100%; border-radius: 50%;
    background: #111524; border: 2px dashed rgba(255,255,255,0.12);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
  }
  .wheel-percent { font-size: 28px; font-weight: 800; }
  .wheel-sub { font-size: 11px; color: var(--muted); margin-top: 2px; }
  .pointer-orbit {
    position: absolute; top: 0; left: 0; width: 100%; height: 100%;
    transition: transform 3.8s cubic-bezier(0.12, 0.85, 0.18, 1);
  }
  .pointer-arrow {
    position: absolute; top: -6px; left: 50%; transform: translateX(-50%);
    width: 0; height: 0;
    border-left: 9px solid transparent; border-right: 9px solid transparent;
    border-top: 16px solid var(--gold);
    filter: drop-shadow(0 0 6px var(--gold));
  }

  /* Кнопки множителей */
  .multi-row { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; margin-bottom: 10px; }
  .multi-btn {
    background: var(--card); border: 1px solid var(--card-border); color: #cfd6e6;
    border-radius: 10px; padding: 7px 0; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  .multi-btn.active { background: var(--purple); color: #fff; border-color: #9378ff; }

  .hint-text { text-align: center; font-size: 11px; color: var(--muted); margin-bottom: 8px; }

  .main-btn {
    width: 100%; padding: 13px; border-radius: 14px; border: none;
    background: linear-gradient(90deg, #5c38f5, #7d5aff); color: #fff;
    font-size: 14px; font-weight: 700; cursor: pointer; margin-bottom: 8px;
    box-shadow: 0 4px 18px var(--purple-glow);
  }
  .main-btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .sec-btn {
    width: 100%; padding: 11px; border-radius: 14px;
    background: var(--card); border: 1px solid var(--card-border);
    color: #cfd6e6; font-size: 12px; font-weight: 600; cursor: pointer; margin-bottom: 12px;
  }

  /* Вкладки внизу апгрейдера */
  .sub-tabs {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px;
    background: var(--card); padding: 4px; border-radius: 14px; border: 1px solid var(--card-border);
    margin-bottom: 10px;
  }
  .sub-tab {
    padding: 8px 4px; text-align: center; font-size: 12px; font-weight: 600;
    border-radius: 10px; color: var(--muted); cursor: pointer;
  }
  .sub-tab.active { background: var(--purple); color: #fff; }

  /* Сетка предметов / кейсов */
  .grid-items { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 12px; }
  .item-card {
    background: var(--card); border: 1px solid var(--card-border); border-radius: 14px;
    padding: 10px 6px; text-align: center; cursor: pointer; position: relative;
  }
  .item-card.selected { border-color: var(--gold); box-shadow: 0 0 12px rgba(245,185,66,0.3); }
  .item-card .emoji { font-size: 28px; display: block; margin-bottom: 4px; }
  .item-card .name { font-size: 10px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .item-card .price { font-size: 11px; color: var(--gold); font-weight: 700; margin-top: 3px; }

  /* Бонус за активность */
  .activity-card {
    background: var(--card); border: 1px solid var(--card-border); border-radius: 16px; padding: 12px;
  }
  .act-top { display: flex; justify-content: space-between; font-size: 12px; font-weight: 700; margin-bottom: 8px; }
  .bar-bg { height: 6px; background: rgba(255,255,255,0.08); border-radius: 4px; overflow: hidden; margin-bottom: 8px; }
  .bar-fill { height: 100%; width: 25%; background: linear-gradient(90deg, #6c47ff, #b366ff); }
  .act-bot { display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--muted); }
  .claim-mini {
    background: rgba(245, 185, 66, 0.16); border: 1px solid rgba(245, 185, 66, 0.4);
    color: var(--gold); border-radius: 10px; padding: 5px 10px; font-weight: 700; cursor: pointer;
  }

  /* Кейсы */
  .case-banner {
    background: linear-gradient(160deg, #1d355e 0%, #13192b 100%);
    border: 1px solid rgba(100, 170, 255, 0.25); border-radius: 18px;
    padding: 14px; margin-bottom: 12px; text-align: center;
  }
  .case-title { font-size: 18px; font-weight: 900; letter-spacing: 0.5px; margin: 6px 0; }
  .case-open-btn {
    background: linear-gradient(180deg, #2b90ff, #1765d8); color: #fff; border: none;
    border-radius: 12px; padding: 10px 26px; font-size: 15px; font-weight: 800; cursor: pointer;
    box-shadow: 0 4px 15px rgba(23, 101, 216, 0.5);
  }
  /* Лента прокрутки кейса */
  .roulette-box {
    position: relative; overflow: hidden; background: rgba(10,13,22,0.9);
    border: 1px solid var(--card-border); border-radius: 14px; height: 96px; margin: 10px 0;
  }
  .roulette-line {
    position: absolute; top: 0; bottom: 0; left: 50%; width: 2px; background: var(--gold); z-index: 5;
    box-shadow: 0 0 8px var(--gold);
  }
  .roulette-track {
    display: flex; align-items: center; height: 100%; gap: 8px; padding-left: 50%;
    transition: transform 4s cubic-bezier(0.1, 0.88, 0.15, 1);
  }
  .r-slot {
    min-width: 78px; height: 78px; border-radius: 12px; background: #181e30;
    border: 1px solid rgba(255,255,255,0.08); display: flex; flex-direction: column;
    align-items: center; justify-content: center; flex-shrink: 0;
  }

  /* Профиль */
  .profile-card {
    background: var(--card); border: 1px solid var(--card-border); border-radius: 18px;
    padding: 14px; margin-bottom: 12px;
  }
  .prof-head { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
  .avatar {
    width: 54px; height: 54px; border-radius: 14px; background: linear-gradient(135deg, #6c47ff, #2b90ff);
    display: flex; align-items: center; justify-content: center; font-size: 26px; font-weight: 800;
  }
  .prof-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .stat-box { background: rgba(255,255,255,0.04); border-radius: 12px; padding: 10px; text-align: center; }
  .promo-row { display: flex; gap: 8px; margin-top: 8px; }
  .promo-input {
    flex: 1; background: rgba(0,0,0,0.35); border: 1px solid var(--card-border);
    border-radius: 12px; padding: 10px; color: #fff; font-size: 13px;
  }
  .promo-btn {
    background: var(--gold); color: #111; border: none; border-radius: 12px;
    padding: 0 16px; font-weight: 800; cursor: pointer;
  }

  /* Ежедневная рулетка */
  .daily-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin: 10px 0; }
  .daily-slot {
    background: rgba(255,255,255,0.04); border: 1px solid var(--card-border);
    border-radius: 12px; padding: 10px 4px; text-align: center; font-size: 11px;
  }
  .daily-slot.win { border-color: var(--purple); background: rgba(108,71,255,0.22); }

  /* Нижняя навигация */
  .bottom-nav {
    position: fixed; bottom: 0; left: 0; right: 0; background: rgba(14, 17, 28, 0.95);
    border-top: 1px solid var(--card-border); display: flex; justify-content: space-around;
    padding: 8px 0 12px; z-index: 20; backdrop-filter: blur(12px);
  }
  .nav-item { color: var(--muted); font-size: 11px; font-weight: 700; text-align: center; cursor: pointer; }
  .nav-item.active { color: #fff; }
  .nav-item span { display: block; font-size: 18px; margin-bottom: 2px; }

  /* Модальное окно */
  .modal-bg {
    display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.75);
    z-index: 50; align-items: center; justify-content: center; padding: 16px;
  }
  .modal-bg.show { display: flex; }
  .modal-card {
    background: #161b2c; border: 1px solid rgba(255,255,255,0.14); border-radius: 20px;
    padding: 20px; max-width: 340px; width: 100%; text-align: center;
  }
</style>
</head>
<body>
<div class="snow-container" id="snow"></div>

<div class="app">
  <!-- Верхняя панель -->
  <div class="topbar">
    <div class="logo">
      <span class="bolt">⚡</span> UPGRADERGIFT
      <span class="santa-badge" id="santaEgg" title="С Новым Годом!">🎅</span>
    </div>
    <div class="top-actions">
      <button class="btn-pill" onclick="switchScreen('profile')">👤 Профиль</button>
      <div class="balance-box">
        <span>⭐ <b id="balText">150</b></span>
        <button class="plus-btn" onclick="openTopup()">+</button>
      </div>
    </div>
  </div>

  <!-- ЭКРАН 1: АПГРЕЙДЕР -->
  <div id="screen-upgrader" class="screen active">
    <div class="slots-row">
      <div class="slot-card" onclick="setSubTab('inv')">
        <div class="slot-emoji" id="mySlotEmoji">📦</div>
        <div class="slot-title" id="mySlotName">Инвентарь пуст</div>
        <div class="slot-price" id="mySlotPrice">Выбери предмет</div>
      </div>
      <div class="arrow-mid">›</div>
      <div class="slot-card right" onclick="setSubTab('target')">
        <div class="slot-emoji" id="targetEmoji">🎂</div>
        <div class="slot-title" id="targetName">ТОРТИК</div>
        <div class="slot-price" id="targetPrice">50 ⭐</div>
      </div>
    </div>

    <div class="wheel-wrap">
      <div class="wheel-ring" id="wheelRing" style="--win-deg: 90deg;">
        <div class="wheel-inner">
          <div class="wheel-percent" id="chanceText">25.00%</div>
          <div class="wheel-sub" id="wheelSubText">Шанс апгрейда</div>
        </div>
      </div>
      <div class="pointer-orbit" id="pointerOrbit">
        <div class="pointer-arrow"></div>
      </div>
    </div>

    <div class="multi-row">
      <button class="multi-btn" onclick="selectPreset(50, 2)">x2</button>
      <button class="multi-btn" onclick="selectPreset(100, 4)">x4</button>
      <button class="multi-btn" onclick="selectPreset(150, 5)">x5</button>
      <button class="multi-btn" onclick="selectPreset(250, 8)">x8</button>
      <button class="multi-btn" onclick="selectPreset(50, 30)">30%</button>
      <button class="multi-btn" onclick="selectPreset(50, 50)">50%</button>
      <button class="multi-btn" onclick="selectPreset(25, 75)">75%</button>
    </div>

    <div class="hint-text" id="hintText">Выбери подарок в инвентаре или магазине</div>

    <button class="main-btn" id="upgradeBtn" onclick="runUpgrade(false)">Апгрейдить подарок</button>
    <button class="sec-btn" onclick="runUpgrade(true)">Тест вращения · без ставки и приза</button>

    <div class="sub-tabs">
      <div class="sub-tab active" id="tab-inv" onclick="setSubTab('inv')">Инвентарь (<span id="invCount">0</span>)</div>
      <div class="sub-tab" id="tab-target" onclick="setSubTab('target')">Цель</div>
      <div class="sub-tab" id="tab-shop" onclick="setSubTab('shop')">Магазин</div>
    </div>

    <div class="grid-items" id="subGrid"></div>

    <button class="main-btn" style="background: rgba(108,71,255,0.22); border: 1px solid rgba(108,71,255,0.5);" onclick="switchScreen('cases')">
      🎁 Открыть новогодние кейсы ›
    </button>

    <div class="activity-card">
      <div class="act-top">
        <span>🎄 Бонус за активность</span>
        <span style="color:#9d7fff">25%</span>
      </div>
      <div class="bar-bg"><div class="bar-fill"></div></div>
      <div class="act-bot">
        <span>Прогресс за активность и пополнения</span>
        <button class="claim-mini" onclick="claimActivity()">Забрать +10 ⭐</button>
      </div>
    </div>
  </div>

  <!-- ЭКРАН 2: КЕЙСЫ (КАК НА СКРИНАХ) -->
  <div id="screen-cases" class="screen">
    <div style="text-align:center; font-size:12px; color:#8ec5ff; font-weight:800; margin-bottom:8px;">
      ❄️ НОВОГОДНЯЯ ОБНОВА · КЕЙСЫ ❄️
    </div>

    <!-- Выбор кейса -->
    <div class="sub-tabs">
      <div class="sub-tab active" id="cTab-santa" onclick="selectCase('santa')">🎅 САНТА (99⭐)</div>
      <div class="sub-tab" id="cTab-common" onclick="selectCase('common')">🎩 ОБЫЧНЫЙ (89⭐)</div>
      <div class="sub-tab" id="cTab-gta" onclick="selectCase('gta')">🕶️ GTA (199⭐)</div>
    </div>

    <div class="case-banner">
      <div style="font-size:48px;" id="caseIcon">🎅</div>
      <div class="case-title" id="caseTitle">КЕЙС «САНТА»</div>
      <div style="font-size:11px; color:#a9c4eb; margin-bottom:10px;">Шанс выбить редкий новогодний подарок!</div>

      <div class="roulette-box">
        <div class="roulette-line"></div>
        <div class="roulette-track" id="rouletteTrack"></div>
      </div>

      <button class="case-open-btn" id="openCaseBtn" onclick="openCurrentCase()">ОТКРЫТЬ ЗА 99 ⭐</button>
    </div>

    <div style="font-size:12px; font-weight:700; color:var(--muted); margin-bottom:8px; text-align:center;">
      ВОЗМОЖНЫЙ ДРОП ИЗ КЕЙСА
    </div>
    <div class="grid-items" id="caseDropGrid"></div>
  </div>

  <!-- ЭКРАН 3: ПРОФИЛЬ -->
  <div id="screen-profile" class="screen">
    <div class="profile-card">
      <div class="prof-head">
        <div class="avatar" id="userAva">❄️</div>
        <div>
          <div style="font-weight:800; font-size:16px;" id="userName">Игрок</div>
          <div style="font-size:12px; color:var(--muted);" id="userHandle">@player</div>
          <div style="font-size:11px; color:var(--muted);" id="userId">ID: 000000</div>
        </div>
      </div>
      <div class="prof-stats">
        <div class="stat-box">
          <div style="font-size:11px; color:var(--muted);">Баланс</div>
          <div style="font-size:18px; font-weight:800; color:var(--gold); margin-top:2px;"><span id="profBal">150</span> ⭐</div>
        </div>
        <div class="stat-box">
          <div style="font-size:11px; color:var(--muted);">Рефералов</div>
          <div style="font-size:18px; font-weight:800; margin-top:2px;">3</div>
        </div>
      </div>
      <div style="font-size:11px; color:var(--muted); text-align:center; margin-top:10px; background:rgba(255,255,255,0.03); padding:7px; border-radius:10px;">
        Вывод своих подарков без условий по рефералам и пополнению
      </div>
    </div>

    <div class="profile-card">
      <div style="font-size:12px; font-weight:700;">🎟️ Промокод</div>
      <div class="promo-row">
        <input class="promo-input" id="promoInput" placeholder="Введи код (напр. SANTA2026)">
        <button class="promo-btn" onclick="activatePromo()">Активировать ›</button>
      </div>
    </div>

    <div class="profile-card">
      <div style="display:flex; justify-content:space-between; font-size:12px; font-weight:700;">
        <span>🎲 Ежедневная рулетка</span>
        <span style="color:var(--muted);">24 часа</span>
      </div>
      <div class="daily-grid" id="dailyGrid">
        <div class="daily-slot">🤍<br>Сердечко</div>
        <div class="daily-slot">⭐<br>+4 Звезды</div>
        <div class="daily-slot win">⭐<br>+1 Звезда</div>
        <div class="daily-slot">🤍<br>Сердечко</div>
      </div>
      <button class="main-btn" onclick="spinDaily()">Крутить рулетку</button>
    </div>
  </div>
</div>

<!-- Нижнее меню -->
<div class="bottom-nav">
  <div class="nav-item active" id="nav-upgrader" onclick="switchScreen('upgrader')"><span>⚡</span>Апгрейд</div>
  <div class="nav-item" id="nav-cases" onclick="switchScreen('cases')"><span>🎄</span>Кейсы</div>
  <div class="nav-item" id="nav-profile" onclick="switchScreen('profile')"><span>👤</span>Профиль</div>
</div>

<!-- Модалка -->
<div class="modal-bg" id="modalBg" onclick="closeModal()">
  <div class="modal-card" onclick="event.stopPropagation()">
    <div style="font-size:44px; margin-bottom:8px;" id="modalEmoji">🎁</div>
    <div style="font-size:17px; font-weight:800; margin-bottom:6px;" id="modalTitle">Результат</div>
    <div style="font-size:13px; color:var(--muted); margin-bottom:14px;" id="modalText">Описание</div>
    <button class="main-btn" onclick="closeModal()">Отлично</button>
  </div>
</div>

<script>
  const tg = window.Telegram?.WebApp;
  if (tg) {
    tg.expand();
    const u = tg.initDataUnsafe?.user;
    if (u) {
      document.getElementById('userName').innerText = u.first_name || 'Игрок';
      document.getElementById('userHandle').innerText = u.username ? '@' + u.username : '@user';
      document.getElementById('userId').innerText = 'ID: ' + u.id;
      document.getElementById('userAva').innerText = (u.first_name || 'И')[0].toUpperCase();
    }
  }

  // Снежинки
  const snowEl = document.getElementById('snow');
  for (let i = 0; i < 28; i++) {
    const s = document.createElement('div');
    s.className = 'snowflake';
    s.innerText = ['❄', '❅', '❆'][i % 3];
    s.style.left = Math.random() * 100 + 'vw';
    s.style.animationDuration = (5 + Math.random() * 7) + 's';
    s.style.animationDelay = (Math.random() * 5) + 's';
    s.style.fontSize = (10 + Math.random() * 10) + 'px';
    snowEl.appendChild(s);
  }

  // Пасхалка Деда Мороза (5 кликов по 🎅)
  let santaClicks = 0;
  let santaClaimed = false;
  document.getElementById('santaEgg').addEventListener('click', () => {
    santaClicks++;
    if (santaClicks >= 5 && !santaClaimed) {
      santaClaimed = true;
      balance += 25;
      updateUI();
      showModal('🎅', 'Секретная пасхалка Деда Мороза!', 'Хо-хо-хо! Ты нашёл тайник Деда Мороза и получил +25 ⭐ на баланс!');
    }
  });

  // База предметов
  const ALL_TARGETS = [
    { id: 'heart', name: 'СЕРДЦЕ', emoji: '💖', price: 15 },
    { id: 'rose', name: 'РОЗА', emoji: '🌹', price: 25 },
    { id: 'gift', name: 'ПОДАРОК', emoji: '🎁', price: 25 },
    { id: 'cake', name: 'ТОРТИК', emoji: '🎂', price: 50 },
    { id: 'champ', name: 'ШАМПАНСКОЕ', emoji: '🍾', price: 50 },
    { id: 'rocket', name: 'РАКЕТА', emoji: '🚀', price: 50 },
    { id: 'diamond', name: 'АЛМАЗ', emoji: '💎', price: 100 },
    { id: 'ring', name: 'КОЛЬЦО', emoji: '💍', price: 100 },
    { id: 'xmas_sock', name: 'XMAS STOCKING', emoji: '🧦', price: 424 },
    { id: 'santa_hat', name: 'SANTA HAT', emoji: '🎅', price: 629 },
    { id: 'snow_globe', name: 'SNOW GLOBE', emoji: '🔮', price: 834 },
    { id: 'jingle', name: 'JINGLE BELLS', emoji: '🔔', price: 1640 },
    { id: 'cookie', name: 'GINGER COOKIE', emoji: '🍪', price: 1952 },
    { id: 'oscar', name: 'MINI OSCAR', emoji: '🏆', price: 4384 }
  ];

  // Кейсы как на скринах (но реальный дроп строго <= 25 ⭐!)
  const CASES = {
    santa: {
      title: 'КЕЙС «САНТА»',
      icon: '🎅',
      price: 99,
      displayDrops: [
        { name: 'MINI OSCAR', emoji: '🏆', price: 4384 },
        { name: 'GINGER COOKIE', emoji: '🍪', price: 1952 },
        { name: 'JINGLE BELLS', emoji: '🔔', price: 1640 },
        { name: 'SNOW GLOBE', emoji: '🔮', price: 834 },
        { name: 'SANTA HAT', emoji: '🎅', price: 629 },
        { name: 'АЛМАЗ', emoji: '💎', price: 100 },
        { name: 'ТОРТ', emoji: '🎂', price: 50 },
        { name: 'ПОДАРОК', emoji: '🎁', price: 25 },
        { name: 'СЕРДЦЕ', emoji: '💖', price: 15 }
      ]
    },
    common: {
      title: 'ОБЫЧНЫЙ КЕЙС',
      icon: '🎩',
      price: 89,
      displayDrops: [
        { name: 'LOVE CANDLE', emoji: '🕯️', price: 1027 },
        { name: 'TOP HAT', emoji: '🎩', price: 852 },
        { name: 'HANGING STAR', emoji: '⭐', price: 781 },
        { name: 'MONEY POT', emoji: '🍯', price: 459 },
        { name: 'LOL POP', emoji: '🍭', price: 425 },
        { name: 'КУБОК', emoji: '🏆', price: 100 },
        { name: 'РАКЕТА', emoji: '🚀', price: 50 },
        { name: 'РОЗА', emoji: '🌹', price: 25 },
        { name: 'СЕРДЦЕ', emoji: '💖', price: 15 }
      ]
    },
    gta: {
      title: 'КЕЙС «GTA»',
      icon: '🕶️',
      price: 199,
      displayDrops: [
        { name: 'JOLLY CHIMP', emoji: '🐵', price: 1952 },
        { name: 'SWAG BAG', emoji: '💰', price: 1589 },
        { name: 'SNOOP CIGAR', emoji: '🚬', price: 1394 },
        { name: 'LIGHT SWORD', emoji: '⚔️', price: 750 },
        { name: 'SNOOP DOGG', emoji: '🐶', price: 357 },
        { name: '250 ЗВЕЗД', emoji: '⭐', price: 250 },
        { name: 'КОЛЬЦО', emoji: '💍', price: 100 },
        { name: 'ПОДАРОК', emoji: '🎁', price: 25 },
        { name: 'РОЗА', emoji: '🌹', price: 25 }
      ]
    }
  };

  let balance = 250;
  let inventory = [
    { uid: 1, name: 'СЕРДЦЕ', emoji: '💖', price: 15 },
    { uid: 2, name: 'РОЗА', emoji: '🌹', price: 25 }
  ];
  let selectedInvUid = 1;
  let selectedTarget = ALL_TARGETS[3]; // ТОРТИК 50⭐
  let currentSubTab = 'inv';
  let currentCaseKey = 'santa';
  let isSpinning = false;
  let currentRotation = 0;

  function updateUI() {
    document.getElementById('balText').innerText = balance;
    document.getElementById('profBal').innerText = balance;
    document.getElementById('invCount').innerText = inventory.length;

    const myItem = inventory.find(x => x.uid === selectedInvUid);
    if (myItem) {
      document.getElementById('mySlotEmoji').innerText = myItem.emoji;
      document.getElementById('mySlotName').innerText = myItem.name;
      document.getElementById('mySlotPrice').innerText = myItem.price + ' ⭐';
    } else {
      document.getElementById('mySlotEmoji').innerText = '📦';
      document.getElementById('mySlotName').innerText = 'Инвентарь пуст';
      document.getElementById('mySlotPrice').innerText = 'Выбери предмет';
    }

    document.getElementById('targetEmoji').innerText = selectedTarget.emoji;
    document.getElementById('targetName').innerText = selectedTarget.name;
    document.getElementById('targetPrice').innerText = selectedTarget.price + ' ⭐';

    // Расчет визуального шанса
    let chance = 25;
    if (myItem) {
      chance = Math.min(75, Math.max(5, Number(((myItem.price / selectedTarget.price) * 80).toFixed(2))));
    }
    document.getElementById('chanceText').innerText = chance.toFixed(2) + '%';
    const deg = (chance / 100) * 360;
    document.getElementById('wheelRing').style.setProperty('--win-deg', deg + 'deg');

    renderSubGrid();
  }

  function renderSubGrid() {
    const grid = document.getElementById('subGrid');
    grid.innerHTML = '';
    if (currentSubTab === 'inv') {
      if (inventory.length === 0) {
        grid.innerHTML = '<div style="grid-column:1/-1; text-align:center; font-size:12px; color:#8b93a7; padding:16px;">Инвентарь пуст. Купи подарок в магазине или открой кейс!</div>';
        return;
      }
      inventory.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card' + (item.uid === selectedInvUid ? ' selected' : '');
        div.innerHTML = `<span class="emoji">${item.emoji}</span><div class="name">${item.name}</div><div class="price">${item.price} ⭐</div>`;
        div.onclick = () => { selectedInvUid = item.uid; updateUI(); };
        grid.appendChild(div);
      });
    } else if (currentSubTab === 'target') {
      ALL_TARGETS.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card' + (item.id === selectedTarget.id ? ' selected' : '');
        div.innerHTML = `<span class="emoji">${item.emoji}</span><div class="name">${item.name}</div><div class="price">${item.price} ⭐</div>`;
        div.onclick = () => { selectedTarget = item; updateUI(); };
        grid.appendChild(div);
      });
    } else if (currentSubTab === 'shop') {
      ALL_TARGETS.slice(0, 6).forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card';
        div.innerHTML = `<span class="emoji">${item.emoji}</span><div class="name">${item.name}</div><div class="price">Купить ${item.price} ⭐</div>`;
        div.onclick = () => buyItem(item);
        grid.appendChild(div);
      });
    }
  }

  function setSubTab(tab) {
    currentSubTab = tab;
    ['inv', 'target', 'shop'].forEach(t => {
      document.getElementById('tab-' + t).classList.toggle('active', t === tab);
    });
    renderSubGrid();
  }

  function selectPreset(price, mult) {
    const found = ALL_TARGETS.find(x => x.price >= price) || ALL_TARGETS[3];
    selectedTarget = found;
    updateUI();
  }

  function buyItem(item) {
    if (balance < item.price) {
      showModal('⚠️', 'Недостаточно звёзд', 'Пополни баланс или активируй промокод SANTA2026!');
      return;
    }
    balance -= item.price;
    const newItem = { uid: Date.now() + Math.random(), name: item.name, emoji: item.emoji, price: item.price };
    inventory.push(newItem);
    selectedInvUid = newItem.uid;
    setSubTab('inv');
    updateUI();
  }

  // АПГРЕЙД С ЖЕСТКИМ ЛИМИТОМ (НИЧЕГО ДОРОЖЕ 25 ⭐ НЕ ВЫПАДАЕТ!)
  function runUpgrade(isTest) {
    if (isSpinning) return;
    const myItem = inventory.find(x => x.uid === selectedInvUid);
    if (!isTest && !myItem) {
      showModal('📦', 'Выбери предмет', 'Сначала выбери подарок из инвентаря для апгрейда!');
      return;
    }

    isSpinning = true;
    document.getElementById('upgradeBtn').disabled = true;

    const chance = parseFloat(document.getElementById('chanceText').innerText);
    const winDeg = (chance / 100) * 360;

    // Если цель дороже 25 ⭐ — гарантированный "обидный" промах сразу за чертой выигрыша!
    const canWin = !isTest && (selectedTarget.price <= 25) && (Math.random() * 100 < chance);

    let stopAngle;
    if (canWin) {
      stopAngle = Math.max(5, Math.random() * (winDeg - 5));
    } else {
      // Останавливаемся чуть-чуть дальше фиолетовой зоны (эффект "почти зашло!")
      const nearMissOffset = 6 + Math.random() * 28;
      stopAngle = Math.min(352, winDeg + nearMissOffset);
    }

    currentRotation += 1440 + (stopAngle - (currentRotation % 360));
    const orbit = document.getElementById('pointerOrbit');
    orbit.style.transform = `rotate(${currentRotation}deg)`;

    setTimeout(() => {
      isSpinning = false;
      document.getElementById('upgradeBtn').disabled = false;

      if (isTest) {
        showModal('🎡', 'Тестовое вращение', 'Это был пробный запуск без списания предмета.');
        return;
      }

      // Удаляем старый предмет
      inventory = inventory.filter(x => x.uid !== myItem.uid);
      selectedInvUid = inventory[0]?.uid || null;

      if (canWin) {
        const wonObj = { uid: Date.now(), name: selectedTarget.name, emoji: selectedTarget.emoji, price: selectedTarget.price };
        inventory.push(wonObj);
        selectedInvUid = wonObj.uid;
        showModal('🎉', 'Успешный апгрейд!', `Поздравляем! Ты выбил ${selectedTarget.emoji} ${selectedTarget.name} (${selectedTarget.price} ⭐)!`);
      } else {
        showModal('❄️', 'Совсем чуть-чуть не хватило!', `Стрелка остановилась рядом с зоной выигрыша. Попробуй ещё раз!`);
      }
      updateUI();
    }, 3900);
  }

  // ЛОГИКА КЕЙСОВ (ВИЗУАЛ ДОРОГОЙ, ДРОП СТРОГО <= 25 ⭐)
  function selectCase(key) {
    currentCaseKey = key;
    ['santa', 'common', 'gta'].forEach(k => {
      document.getElementById('cTab-' + k).classList.toggle('active', k === key);
    });
    const c = CASES[key];
    document.getElementById('caseIcon').innerText = c.icon;
    document.getElementById('caseTitle').innerText = c.title;
    document.getElementById('openCaseBtn').innerText = `ОТКРЫТЬ ЗА ${c.price} ⭐`;

    const grid = document.getElementById('caseDropGrid');
    grid.innerHTML = '';
    c.displayDrops.forEach(d => {
      const div = document.createElement('div');
      div.className = 'item-card';
      div.innerHTML = `<span class="emoji">${d.emoji}</span><div class="name">${d.name}</div><div class="price">${d.price} ⭐</div>`;
      grid.appendChild(div);
    });

    buildRouletteStrip(c.displayDrops, null);
  }

  function buildRouletteStrip(drops, guaranteedWin) {
    const track = document.getElementById('rouletteTrack');
    track.style.transition = 'none';
    track.style.transform = 'translateX(0px)';
    track.innerHTML = '';

    for (let i = 0; i < 36; i++) {
      // На 28-й позиции ставим гарантированный приз <= 25 ⭐, а рядом — дорогие для красоты
      let item;
      if (i === 28 && guaranteedWin) {
        item = guaranteedWin;
      } else if (i === 27 || i === 29) {
        item = drops[0]; // Рядом пролетает самый дорогой приз!
      } else {
        item = drops[Math.floor(Math.random() * drops.length)];
      }
      const el = document.createElement('div');
      el.className = 'r-slot';
      el.innerHTML = `<div style="font-size:26px;">${item.emoji}</div><div style="font-size:9px;font-weight:700;margin-top:3px;">${item.price} ⭐</div>`;
      track.appendChild(el);
    }
  }

  function openCurrentCase() {
    if (isSpinning) return;
    const c = CASES[currentCaseKey];
    if (balance < c.price) {
      showModal('⚠️', 'Недостаточно звёзд', `Для открытия нужно ${c.price} ⭐.`);
      return;
    }

    balance -= c.price;
    updateUI();
    isSpinning = true;
    document.getElementById('openCaseBtn').disabled = true;

    // Выбираем приз строго не дороже 25 ⭐
    const cheapPool = c.displayDrops.filter(d => d.price <= 25);
    const wonItem = cheapPool[Math.floor(Math.random() * cheapPool.length)];

    buildRouletteStrip(c.displayDrops, wonItem);

    const track = document.getElementById('rouletteTrack');
    const slotWidth = 86; // 78px + 8px gap
    const targetOffset = (28 * slotWidth) + 39;

    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        track.style.transition = 'transform 4s cubic-bezier(0.1, 0.88, 0.15, 1)';
        track.style.transform = `translateX(-${targetOffset}px)`;
      });
    });

    setTimeout(() => {
      isSpinning = false;
      document.getElementById('openCaseBtn').disabled = false;
      const newObj = { uid: Date.now(), name: wonItem.name, emoji: wonItem.emoji, price: wonItem.price };
      inventory.push(newObj);
      selectedInvUid = newObj.uid;
      updateUI();
      showModal(wonItem.emoji, 'Твой выигрыш из кейса!', `Выпал предмет: ${wonItem.name} (${wonItem.price} ⭐). Он добавлен в инвентарь!`);
    }, 4150);
  }

  // Профиль и бонусы
  let usedPromos = new Set();
  function activatePromo() {
    const code = document.getElementById('promoInput').value.trim().toUpperCase();
    if (!code) return;
    if (usedPromos.has(code)) {
      showModal('ℹ️', 'Уже активирован', 'Этот промокод уже был использован.');
      return;
    }
    if (code === 'SANTA2026' || code === 'NEWYEAR') {
      usedPromos.add(code);
      balance += 100;
      updateUI();
      showModal('🎄', 'Промокод активирован!', 'Тебе начислено +100 ⭐ к новогоднему празднику!');
    } else {
      showModal('❌', 'Неверный код', 'Попробуй новогодний промокод SANTA2026');
    }
  }

  let dailyUsed = false;
  function spinDaily() {
    if (dailyUsed) {
      showModal('⏳', 'Уже получено', 'Возвращайся через 24 часа за новым вращением!');
      return;
    }
    dailyUsed = true;
    balance += 4;
    updateUI();
    showModal('⭐', 'Ежедневный бонус', 'Тебе выпало +4 ⭐ на баланс!');
  }

  let actClaimed = false;
  function claimActivity() {
    if (actClaimed) return;
    actClaimed = true;
    balance += 10;
    updateUI();
    showModal('⚡', 'Бонус за активность', '+10 ⭐ добавлено на баланс!');
  }

  function openTopup() {
    showModal('⭐', 'Пополнение баланса', 'Для пополнения звёзд используй новогодний промокод SANTA2026 в профиле или приглашай друзей!');
  }

  function switchScreen(name) {
    ['upgrader', 'cases', 'profile'].forEach(s => {
      document.getElementById('screen-' + s).classList.toggle('active', s === name);
      document.getElementById('nav-' + s).classList.toggle('active', s === name);
    });
    if (name === 'cases') selectCase(currentCaseKey);
  }

  function showModal(emoji, title, text) {
    document.getElementById('modalEmoji').innerText = emoji;
    document.getElementById('modalTitle').innerText = title;
    document.getElementById('modalText').innerText = text;
    document.getElementById('modalBg').classList.add('show');
  }

  function closeModal() {
    document.getElementById('modalBg').classList.remove('show');
  }

  updateUI();
</script>
</body>
</html>
"""


async def handle_index(request: web.Request) -> web.Response:
    return web.Response(text=HTML_PAGE, content_type="text/html", charset="utf-8")


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🎄 Играть в UPGRADERGIFT",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )
    await message.answer(
        "🎅 <b>Добро пожаловать в UPGRADERGIFT!</b>\n\n"
        "❄️ Новогоднее обновление уже доступно:\n"
        "• Апгрейдер подарков с круговым радаром\n"
        "• Новые кейсы: <b>САНТА</b>, <b>ОБЫЧНЫЙ</b> и <b>GTA</b>\n"
        "• Промокод на старт: <code>SANTA2026</code>\n\n"
        "Нажми кнопку ниже, чтобы открыть игру 👇",
        parse_mode="HTML",
        reply_markup=kb,
    )


async def main() -> None:
    app = web.Application()
    app.router.add_get("/", handle_index)

    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
