<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>UPGRADERGIFT — Новогоднее обновление</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg-main: #090812;
      --bg-card: #121022;
      --bg-card-2: #191630;
      --bg-input: #0e0c1b;
      --border: rgba(142, 114, 255, 0.22);
      --border-bright: rgba(168, 130, 255, 0.55);
      --purple: #7c4dff;
      --purple-glow: rgba(124, 77, 255, 0.45);
      --gold: #ffc83d;
      --gold-dark: #e09f1f;
      --blue-btn: #2589ff;
      --green: #2ee58f;
      --red: #ff4f6d;
      --text: #ffffff;
      --text-muted: #9892b8;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      -webkit-tap-highlight-color: transparent;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Inter, sans-serif;
    }

    body {
      background: radial-gradient(circle at 50% -10%, #24194d 0%, #090812 58%);
      color: var(--text);
      min-height: 100vh;
      overflow-x: hidden;
      padding-bottom: 36px;
    }

    /* Снежинки на фоне */
    #snow-canvas {
      position: fixed;
      inset: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
      z-index: 1;
    }

    .app-container {
      position: relative;
      z-index: 2;
      max-width: 460px;
      margin: 0 auto;
      padding: 12px 14px;
    }

    /* Шапка */
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: rgba(18, 16, 34, 0.92);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 10px 12px;
      backdrop-filter: blur(12px);
      margin-bottom: 12px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 7px;
      font-weight: 900;
      font-size: 14px;
      letter-spacing: 0.5px;
      cursor: pointer;
      user-select: none;
    }

    .brand-bolt {
      color: var(--gold);
      font-size: 17px;
      filter: drop-shadow(0 0 8px rgba(255, 200, 61, 0.6));
    }

    .ny-badge {
      background: linear-gradient(135deg, #ff3b5c, #ff8f3b);
      color: #fff;
      font-size: 9px;
      font-weight: 800;
      padding: 2px 6px;
      border-radius: 999px;
      text-transform: uppercase;
      letter-spacing: 0.4px;
    }

    .topbar-right {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .profile-pill {
      display: flex;
      align-items: center;
      gap: 6px;
      background: var(--bg-card-2);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 6px 11px;
      border-radius: 12px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: 0.2s;
    }

    .profile-pill.active {
      border-color: var(--purple);
      background: rgba(124, 77, 255, 0.22);
    }

    .balance-pill {
      display: flex;
      align-items: center;
      gap: 6px;
      background: var(--bg-card-2);
      border: 1px solid rgba(255, 200, 61, 0.35);
      padding: 4px 5px 4px 10px;
      border-radius: 12px;
      font-size: 13px;
      font-weight: 800;
      color: var(--gold);
    }

    .plus-btn {
      width: 24px;
      height: 24px;
      border-radius: 8px;
      border: none;
      background: linear-gradient(135deg, #8b5cf6, #6d28d9);
      color: #fff;
      font-size: 16px;
      font-weight: 800;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      box-shadow: 0 0 12px var(--purple-glow);
    }

    /* Экраны */
    .screen {
      display: none;
      animation: fadeIn 0.2s ease;
    }

    .screen.active {
      display: block;
    }

    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(4px); }
      to { opacity: 1; transform: translateY(0); }
    }

    /* Верхние 2 слота апгрейдера */
    .upgrade-slots {
      display: grid;
      grid-template-columns: 1fr 22px 1fr;
      align-items: center;
      gap: 6px;
      margin-bottom: 14px;
    }

    .slot-box {
      background: linear-gradient(180deg, rgba(35, 28, 68, 0.85) 0%, rgba(18, 16, 34, 0.95) 100%);
      border: 1px solid var(--border);
      border-radius: 16px;
      height: 112px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 10px;
      cursor: pointer;
      position: relative;
      transition: 0.2s;
    }

    .slot-box:hover {
      border-color: var(--border-bright);
    }

    .slot-icon {
      font-size: 30px;
      margin-bottom: 6px;
      filter: drop-shadow(0 4px 10px rgba(0, 0, 0, 0.4));
    }

    .slot-title {
      font-size: 12px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.4px;
    }

    .slot-sub {
      font-size: 11px;
      color: var(--text-muted);
      margin-top: 2px;
    }

    .slot-price {
      font-size: 12px;
      font-weight: 800;
      color: var(--gold);
      margin-top: 3px;
    }

    .slot-arrow {
      text-align: center;
      color: var(--text-muted);
      font-size: 16px;
      font-weight: 700;
    }

    /* Колесо апгрейдера */
    .wheel-wrap {
      position: relative;
      width: 236px;
      height: 236px;
      margin: 6px auto 16px;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .wheel-outer {
      width: 224px;
      height: 224px;
      border-radius: 50%;
      background: radial-gradient(circle, #181430 56%, #0d0b1a 100%);
      border: 2px solid rgba(139, 92, 246, 0.35);
      box-shadow: 0 0 38px rgba(124, 77, 255, 0.22), inset 0 0 24px rgba(0, 0, 0, 0.7);
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .wheel-progress {
      position: absolute;
      inset: 8px;
      border-radius: 50%;
      background: conic-gradient(from 180deg, #8b5cf6 0deg, #ec4899 var(--deg, 0deg), rgba(255, 255, 255, 0.06) var(--deg, 0deg));
      -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 10px), #000 calc(100% - 9px));
      mask: radial-gradient(farthest-side, transparent calc(100% - 10px), #000 calc(100% - 9px));
    }

    .wheel-ticks {
      position: absolute;
      inset: 14px;
      border-radius: 50%;
      border: 2px dashed rgba(255, 255, 255, 0.16);
    }

    .wheel-center {
      width: 144px;
      height: 144px;
      border-radius: 50%;
      background: #100e20;
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      z-index: 2;
      box-shadow: inset 0 0 20px rgba(124, 77, 255, 0.18);
    }

    .wheel-percent {
      font-size: 30px;
      font-weight: 900;
      letter-spacing: -0.5px;
    }

    .wheel-label {
      font-size: 11px;
      color: var(--text-muted);
      margin-top: 2px;
    }

    .pointer-arm {
      position: absolute;
      inset: 0;
      transform: rotate(0deg);
      transition: transform 3.4s cubic-bezier(0.12, 0.85, 0.18, 1);
      z-index: 4;
      pointer-events: none;
    }

    .pointer-triangle {
      position: absolute;
      bottom: 8px;
      left: 50%;
      transform: translateX(-50%);
      width: 0;
      height: 0;
      border-left: 9px solid transparent;
      border-right: 9px solid transparent;
      border-bottom: 16px solid var(--gold);
      filter: drop-shadow(0 0 8px rgba(255, 200, 61, 0.9));
    }

    /* Множители */
    .multipliers {
      display: grid;
      grid-template-columns: repeat(7, 1fr);
      gap: 5px;
      margin-bottom: 10px;
    }

    .mult-btn {
      background: var(--bg-card-2);
      border: 1px solid var(--border);
      color: var(--text-muted);
      border-radius: 10px;
      padding: 8px 0;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
      transition: 0.18s;
    }

    .mult-btn.active,
    .mult-btn:hover {
      background: rgba(124, 77, 255, 0.25);
      border-color: var(--purple);
      color: #fff;
    }

    .hint-text {
      text-align: center;
      font-size: 11px;
      color: var(--text-muted);
      margin-bottom: 10px;
    }

    /* Кнопки действий */
    .btn-primary {
      width: 100%;
      padding: 13px;
      border-radius: 14px;
      border: 1px solid var(--border-bright);
      background: linear-gradient(135deg, #2b2254 0%, #1d173b 100%);
      color: #fff;
      font-size: 14px;
      font-weight: 800;
      cursor: pointer;
      margin-bottom: 8px;
      transition: 0.2s;
      box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
    }

    .btn-primary.glow {
      background: linear-gradient(135deg, #7c4dff 0%, #5b21b6 100%);
      box-shadow: 0 6px 22px var(--purple-glow);
    }

    .btn-primary:active {
      transform: scale(0.98);
    }

    .btn-secondary {
      width: 100%;
      padding: 11px;
      border-radius: 14px;
      border: 1px solid var(--border);
      background: rgba(18, 16, 34, 0.9);
      color: var(--text-muted);
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      margin-bottom: 12px;
    }

    /* Переключатель вкладок */
    .tabs-bar {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 4px;
      margin-bottom: 10px;
    }

    .tab-btn {
      padding: 9px 6px;
      border-radius: 10px;
      border: none;
      background: transparent;
      color: var(--text-muted);
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
      transition: 0.2s;
    }

    .tab-btn.active {
      background: linear-gradient(135deg, #7c4dff, #5b21b6);
      color: #fff;
      box-shadow: 0 4px 12px var(--purple-glow);
    }

    .tab-panel {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 12px;
      margin-bottom: 12px;
    }

    /* Карточка бонуса за активность */
    .activity-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 13px;
      margin-bottom: 12px;
    }

    .activity-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 13px;
      font-weight: 800;
      margin-bottom: 8px;
    }

    .progress-track {
      width: 100%;
      height: 7px;
      background: #1d1a36;
      border-radius: 999px;
      overflow: hidden;
      margin-bottom: 10px;
    }

    .progress-fill {
      height: 100%;
      width: 25%;
      background: linear-gradient(90deg, #7c4dff, #c084fc);
      border-radius: 999px;
      transition: width 0.3s ease;
    }

    .activity-bottom {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 11px;
      color: var(--text-muted);
    }

    .claim-mini-btn {
      background: var(--bg-card-2);
      border: 1px solid rgba(255, 200, 61, 0.35);
      color: var(--gold);
      padding: 6px 12px;
      border-radius: 10px;
      font-size: 12px;
      font-weight: 800;
      cursor: pointer;
    }

    /* Магазин и Кейсы */
    .cases-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-bottom: 14px;
    }

    .case-card {
      background: linear-gradient(180deg, #1d2547 0%, #111326 100%);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 10px 6px;
      text-align: center;
      cursor: pointer;
      transition: 0.2s;
      position: relative;
      overflow: hidden;
    }

    .case-card.selected {
      border-color: #38bdf8;
      box-shadow: 0 0 18px rgba(56, 189, 248, 0.35);
      transform: translateY(-2px);
    }

    .case-tag {
      font-size: 8px;
      font-weight: 800;
      color: #93c5fd;
      text-transform: uppercase;
      margin-bottom: 4px;
    }

    .case-art {
      font-size: 36px;
      margin: 4px 0;
      filter: drop-shadow(0 4px 10px rgba(0, 0, 0, 0.5));
    }

    .case-name {
      font-size: 11px;
      font-weight: 900;
      text-transform: uppercase;
      margin-bottom: 6px;
    }

    .case-price-badge {
      display: inline-block;
      background: linear-gradient(180deg, #3b9eff 0%, #1d6ce0 100%);
      color: #fff;
      font-size: 11px;
      font-weight: 900;
      padding: 4px 10px;
      border-radius: 10px;
      box-shadow: 0 3px 10px rgba(37, 137, 255, 0.4);
    }

    /* Рулетка открытия кейса */
    .roulette-box {
      background: linear-gradient(180deg, #131c36 0%, #0d1021 100%);
      border: 1px solid rgba(56, 189, 248, 0.35);
      border-radius: 18px;
      padding: 14px 10px;
      margin-bottom: 14px;
      position: relative;
      overflow: hidden;
    }

    .roulette-window {
      position: relative;
      overflow: hidden;
      border-radius: 12px;
      background: rgba(8, 10, 22, 0.8);
      padding: 10px 0;
      margin-bottom: 12px;
      border: 1px solid rgba(255, 255, 255, 0.08);
    }

    .roulette-marker-top,
    .roulette-marker-bottom {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      width: 0;
      height: 0;
      z-index: 5;
    }

    .roulette-marker-top {
      top: 0;
      border-left: 7px solid transparent;
      border-right: 7px solid transparent;
      border-top: 9px solid #38bdf8;
    }

    .roulette-marker-bottom {
      bottom: 0;
      border-left: 7px solid transparent;
      border-right: 7px solid transparent;
      border-bottom: 9px solid #38bdf8;
    }

    .roulette-track {
      display: flex;
      gap: 8px;
      will-change: transform;
      padding-left: 50%;
    }

    .r-item {
      flex: 0 0 84px;
      height: 88px;
      border-radius: 12px;
      background: #181c33;
      border: 1px solid rgba(255, 255, 255, 0.1);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 4px;
    }

    .r-item.gold { border-color: rgba(255, 200, 61, 0.6); background: radial-gradient(circle, rgba(255, 200, 61, 0.18), #181c33); }
    .r-item.purple { border-color: rgba(168, 85, 247, 0.6); background: radial-gradient(circle, rgba(168, 85, 247, 0.18), #181c33); }
    .r-item.green { border-color: rgba(46, 229, 143, 0.5); background: radial-gradient(circle, rgba(46, 229, 143, 0.14), #181c33); }

    .r-emoji { font-size: 30px; margin-bottom: 4px; }
    .r-price { font-size: 10px; font-weight: 800; color: var(--gold); }

    .open-case-btn {
      width: 100%;
      padding: 13px;
      border-radius: 999px;
      border: none;
      background: linear-gradient(90deg, #2589ff, #1d6ce0);
      color: #fff;
      font-size: 14px;
      font-weight: 900;
      cursor: pointer;
      box-shadow: 0 6px 20px rgba(37, 137, 255, 0.45);
    }

    .open-case-btn:disabled {
      opacity: 0.55;
      cursor: not-allowed;
    }

    /* Сетка возможного дропа */
    .drop-title {
      text-align: center;
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 1px;
      color: #93c5fd;
      text-transform: uppercase;
      margin: 12px 0 10px;
    }

    .drops-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }

    .drop-card {
      background: #14172b;
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-radius: 14px;
      padding: 10px 6px;
      text-align: center;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: space-between;
    }

    .drop-card.glow-gold { box-shadow: inset 0 0 18px rgba(255, 200, 61, 0.16); }
    .drop-card.glow-purple { box-shadow: inset 0 0 18px rgba(168, 85, 247, 0.18); }
    .drop-card.glow-green { box-shadow: inset 0 0 18px rgba(46, 229, 143, 0.16); }

    .drop-emoji { font-size: 30px; margin-bottom: 6px; }
    .drop-name { font-size: 9px; font-weight: 800; text-transform: uppercase; line-height: 1.2; margin-bottom: 6px; color: #e2e8f0; }
    .drop-badge {
      background: rgba(37, 137, 255, 0.22);
      border: 1px solid rgba(56, 189, 248, 0.4);
      color: #fff;
      font-size: 10px;
      font-weight: 800;
      padding: 2px 8px;
      border-radius: 8px;
    }

    /* Инвентарь */
    .inv-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }

    .inv-item {
      background: var(--bg-card-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 8px;
      text-align: center;
      cursor: pointer;
    }

    .inv-item.selected {
      border-color: var(--gold);
      box-shadow: 0 0 12px rgba(255, 200, 61, 0.3);
    }

    .sell-btn {
      margin-top: 5px;
      width: 100%;
      background: rgba(46, 229, 143, 0.16);
      border: 1px solid rgba(46, 229, 143, 0.4);
      color: var(--green);
      font-size: 10px;
      font-weight: 800;
      padding: 3px 0;
      border-radius: 6px;
      cursor: pointer;
    }

    /* Профиль */
    .profile-card {
      background: linear-gradient(135deg, #1c1738 0%, #110f24 100%);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 14px;
      margin-bottom: 12px;
    }

    .profile-header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 12px;
    }

    .avatar {
      width: 54px;
      height: 54px;
      border-radius: 14px;
      background: linear-gradient(135deg, #7c4dff, #ec4899);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 24px;
      font-weight: 900;
      overflow: hidden;
      border: 1px solid var(--border-bright);
    }

    .avatar img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .stat-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-bottom: 10px;
    }

    .stat-box {
      background: rgba(14, 12, 27, 0.85);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px;
    }

    .stat-label { font-size: 11px; color: var(--text-muted); }
    .stat-val { font-size: 18px; font-weight: 900; margin-top: 2px; }

    .input-row {
      display: flex;
      gap: 8px;
      margin-top: 6px;
      margin-bottom: 12px;
    }

    .dark-input {
      flex: 1;
      background: var(--bg-input);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 12px;
      color: #fff;
      font-size: 13px;
      outline: none;
    }

    .gold-btn {
      background: linear-gradient(135deg, #ffd24c, #f59e0b);
      color: #161104;
      border: none;
      border-radius: 12px;
      padding: 0 14px;
      font-size: 12px;
      font-weight: 900;
      cursor: pointer;
    }

    .preset-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
      margin-top: 8px;
    }

    .preset-btn {
      background: var(--bg-card-2);
      border: 1px solid var(--border);
      color: var(--gold);
      padding: 9px 0;
      border-radius: 10px;
      font-size: 12px;
      font-weight: 800;
      cursor: pointer;
    }

    /* Модальное окно */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(4, 3, 12, 0.82);
      backdrop-filter: blur(6px);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 16px;
      z-index: 50;
    }

    .modal-backdrop.open {
      display: flex;
    }

    .modal-box {
      width: 100%;
      max-width: 390px;
      background: #141129;
      border: 1px solid var(--border-bright);
      border-radius: 20px;
      padding: 18px;
      box-shadow: 0 18px 50px rgba(0, 0, 0, 0.7);
    }

    .modal-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
    }

    .close-modal {
      background: rgba(255, 255, 255, 0.08);
      border: none;
      color: #fff;
      width: 28px;
      height: 28px;
      border-radius: 8px;
      cursor: pointer;
      font-weight: 800;
    }

    /* Тост уведомлений */
    .toast {
      position: fixed;
      bottom: 20px;
      left: 50%;
      transform: translateX(-50%) translateY(80px);
      background: #1e193d;
      border: 1px solid var(--border-bright);
      color: #fff;
      padding: 10px 16px;
      border-radius: 12px;
      font-size: 13px;
      font-weight: 700;
      z-index: 100;
      transition: transform 0.28s ease;
      box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
      white-space: nowrap;
    }

    .toast.show {
      transform: translateX(-50%) translateY(0);
    }
  </style>
</head>
<body>
  <canvas id="snow-canvas"></canvas>

  <div class="app-container">
    <!-- Верхняя шапка -->
    <header class="topbar">
      <div class="brand" id="logo-easter-egg" title="Нажми 5 раз для новогодней пасхалки">
        <span class="brand-bolt">⚡</span>
        <span>UPGRADERGIFT</span>
        <span class="ny-badge">❄️ 2027</span>
      </div>
      <div class="topbar-right">
        <button class="profile-pill" id="nav-profile-btn" onclick="switchMainScreen('profile')">👤 Профиль</button>
        <div class="balance-pill">
          <span>★ <span id="balance-val">0</span></span>
          <button class="plus-btn" onclick="openTopupModal()">+</button>
        </div>
      </div>
    </header>

    <!-- ЭКРАН 1: АПГРЕЙДЕР -->
    <main id="screen-upgrader" class="screen active">
      <div class="upgrade-slots">
        <div class="slot-box" onclick="setBottomTab('inventory')">
          <div class="slot-icon" id="left-slot-icon">📦</div>
          <div class="slot-title" id="left-slot-name">Инвентарь пуст</div>
          <div class="slot-sub" id="left-slot-sub">Нажми, чтобы выбрать</div>
        </div>
        <div class="slot-arrow">›</div>
        <div class="slot-box" onclick="openTargetModal()">
          <div class="slot-icon" id="right-slot-icon">🎂</div>
          <div class="slot-title" id="right-slot-name">ТОРТИК</div>
          <div class="slot-price" id="right-slot-price">50 ★</div>
        </div>
      </div>

      <!-- Колесо шансов -->
      <div class="wheel-wrap">
        <div class="wheel-outer">
          <div class="wheel-progress" id="wheel-progress"></div>
          <div class="wheel-ticks"></div>
          <div class="wheel-center">
            <div class="wheel-percent" id="wheel-percent">0.00%</div>
            <div class="wheel-label" id="wheel-status">Нет предмета</div>
          </div>
          <div class="pointer-arm" id="pointer-arm">
            <div class="pointer-triangle"></div>
          </div>
        </div>
      </div>

      <!-- Множители -->
      <div class="multipliers">
        <button class="mult-btn" onclick="selectMultiplier(2, this)">x2</button>
        <button class="mult-btn" onclick="selectMultiplier(4, this)">x4</button>
        <button class="mult-btn" onclick="selectMultiplier(5, this)">x5</button>
        <button class="mult-btn" onclick="selectMultiplier(8, this)">x8</button>
        <button class="mult-btn" onclick="selectChancePreset(30, this)">30%</button>
        <button class="mult-btn" onclick="selectChancePreset(50, this)">50%</button>
        <button class="mult-btn" onclick="selectChancePreset(75, this)">75%</button>
      </div>

      <div class="hint-text" id="upgrader-hint">Выбери подарок в инвентаре или открой кейс</div>

      <button class="btn-primary glow" id="upgrade-action-btn" onclick="runUpgrade(false)">Прокачать подарок</button>
      <button class="btn-secondary" onclick="runUpgrade(true)">Тест вращения · без ставки и приза</button>

      <!-- Вкладки внизу апгрейдера -->
      <div class="tabs-bar">
        <button class="tab-btn active" id="tab-btn-inventory" onclick="setBottomTab('inventory')">Инвентарь (<span id="inv-count">0</span>)</button>
        <button class="tab-btn" id="tab-btn-target" onclick="setBottomTab('target')">Цель</button>
        <button class="tab-btn" id="tab-btn-shop" onclick="setBottomTab('shop')">Магазин</button>
      </div>

      <div class="tab-panel" id="bottom-tab-content"></div>

      <button class="btn-primary" onclick="switchMainScreen('cases')">🎁 Открыть новогодние кейсы ›</button>

      <!-- Бонус за активность -->
      <div class="activity-card">
        <div class="activity-top">
          <span>❄️ Бонус за активность</span>
          <span style="color: #a78bfa;" id="activity-pct">25%</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" id="activity-fill"></div>
        </div>
        <div class="activity-bottom">
          <span>Прогресс за активность и пополнения</span>
          <button class="claim-mini-btn" onclick="claimActivityBonus()">Забрать +10 ★</button>
        </div>
      </div>
    </main>

    <!-- ЭКРАН 2: НОВОГОДНИЕ КЕЙСЫ -->
    <section id="screen-cases" class="screen">
      <button class="btn-secondary" onclick="switchMainScreen('upgrader')" style="margin-bottom: 10px;">← Назад в Апгрейдер</button>

      <div class="cases-grid">
        <div class="case-card selected" id="case-card-santa" onclick="selectCase('santa')">
          <div class="case-tag">Новогодний</div>
          <div class="case-art">🎅</div>
          <div class="case-name">САНТА</div>
          <div class="case-price-badge">99 ★</div>
        </div>
        <div class="case-card" id="case-card-regular" onclick="selectCase('regular')">
          <div class="case-tag">Классика</div>
          <div class="case-art">🎩</div>
          <div class="case-name">ОБЫЧНЫЙ КЕЙС</div>
          <div class="case-price-badge">89 ★</div>
        </div>
        <div class="case-card" id="case-card-gta" onclick="selectCase('gta')">
          <div class="case-tag">Лимитка</div>
          <div class="case-art">🐸</div>
          <div class="case-name">GTA</div>
          <div class="case-price-badge">199 ★</div>
        </div>
      </div>

      <!-- Рулетка прокрутки кейса -->
      <div class="roulette-box">
        <div class="roulette-window">
          <div class="roulette-marker-top"></div>
          <div class="roulette-marker-bottom"></div>
          <div class="roulette-track" id="roulette-track"></div>
        </div>
        <button class="open-case-btn" id="open-case-btn" onclick="spinCase()">ОТКРЫТЬ ЗА 99 ★</button>
      </div>

      <div class="drop-title">ВОЗМОЖНЫЙ ДРОП КЕЙСА «<span id="current-case-title">САНТА</span>»</div>
      <div class="drops-grid" id="drops-grid"></div>
    </section>

    <!-- ЭКРАН 3: ПРОФИЛЬ И РЕФЕРАЛЫ -->
    <section id="screen-profile" class="screen">
      <button class="btn-secondary" onclick="switchMainScreen('upgrader')" style="margin-bottom: 10px;">← Назад в игру</button>

      <div class="profile-card">
        <div class="profile-header">
          <div class="avatar" id="profile-avatar">❄️</div>
          <div>
            <div style="font-size: 16px; font-weight: 900;" id="profile-name">Зимний Игрок</div>
            <div style="font-size: 12px; color: var(--text-muted);" id="profile-username">@winter_gifter</div>
            <div style="font-size: 11px; color: #7c759e; margin-top: 2px;">ID: <span id="profile-id">5125109958</span></div>
          </div>
        </div>

        <div class="stat-row">
          <div class="stat-box">
            <div class="stat-label">Баланс</div>
            <div class="stat-val" style="color: var(--gold);"><span id="profile-balance">0</span> ★</div>
          </div>
          <div class="stat-box">
            <div class="stat-label">Рефералов</div>
            <div class="stat-val" id="profile-refs">0</div>
          </div>
        </div>

        <div style="font-size: 11px; color: var(--text-muted); text-align: center; padding: 6px; background: rgba(255,255,255,0.03); border-radius: 10px;">
          Вывод своих подарков без условий по рефералам и пополнению
        </div>
      </div>

      <!-- Промокод -->
      <div class="tab-panel">
        <div style="font-size: 12px; font-weight: 800;">Промокод</div>
        <div class="input-row">
          <input type="text" class="dark-input" id="promo-input" placeholder="Введи код (например: NEWYEAR2027)" />
          <button class="gold-btn" onclick="activatePromo()">Активировать ›</button>
        </div>

        <div style="font-size: 12px; font-weight: 800;">Реферальная ссылка</div>
        <div class="input-row">
          <input type="text" class="dark-input" id="ref-link-input" readonly value="https://t.me/UpgraderGiftGame_bot?start=ref_5125109958" />
          <button class="profile-pill" onclick="copyRefLink()">📋</button>
        </div>
        <button class="btn-primary glow" onclick="checkReferralRewards()">🎁 Проверить награды за друзей</button>
      </div>

      <!-- Пополнение Telegram Stars -->
      <div class="tab-panel">
        <div style="display: flex; justify-content: space-between; font-size: 12px; font-weight: 800;">
          <span>⭐ Пополнение Telegram Stars (мин. 20 ★)</span>
          <span style="color: var(--gold);">Пополнено: <span id="deposited-val">0</span> ★</span>
        </div>
        <div class="preset-grid">
          <button class="preset-btn" onclick="openTopupModal(20)">+20 ★</button>
          <button class="preset-btn" onclick="openTopupModal(50)">+50 ★</button>
          <button class="preset-btn" onclick="openTopupModal(150)">+150 ★</button>
          <button class="preset-btn" onclick="openTopupModal(500)">+500 ★</button>
        </div>
      </div>
    </section>
  </div>

  <!-- МОДАЛЬНОЕ ОКНО: ПОПОЛНЕНИЕ ОТ 20 STARS -->
  <div class="modal-backdrop" id="topup-modal">
    <div class="modal-box">
      <div class="modal-head">
        <div style="font-size: 16px; font-weight: 900;">⭐ Пополнение Telegram Stars</div>
        <button class="close-modal" onclick="closeModal('topup-modal')">✕</button>
      </div>
      <p style="font-size: 12px; color: var(--text-muted); line-height: 1.45; margin-bottom: 12px;">
        Оплата проходит официально через встроенные звёзды Telegram (<b>XTR</b>). Минимальная сумма пополнения — <b>20 ★</b>.
      </p>
      <div class="preset-grid" style="margin-bottom: 10px;">
        <button class="preset-btn" onclick="setTopupAmount(20)">20 ★</button>
        <button class="preset-btn" onclick="setTopupAmount(50)">50 ★</button>
        <button class="preset-btn" onclick="setTopupAmount(150)">150 ★</button>
        <button class="preset-btn" onclick="setTopupAmount(500)">500 ★</button>
      </div>
      <input type="number" id="topup-amount-input" class="dark-input" style="width: 100%; margin-bottom: 10px;" min="20" value="20" placeholder="Минимум 20 ★" />
      <button class="btn-primary glow" onclick="confirmTopupStars()">Оплатить через Telegram Stars</button>
    </div>
  </div>

  <!-- МОДАЛЬНОЕ ОКНО: ПАСХАЛКА ДЕДА МОРОЗА -->
  <div class="modal-backdrop" id="santa-easter-modal">
    <div class="modal-box" style="text-align: center;">
      <div class="modal-head">
        <div style="font-size: 15px; font-weight: 900; color: var(--gold);">🎅 Секретный Дед Мороз!</div>
        <button class="close-modal" onclick="closeModal('santa-easter-modal')">✕</button>
      </div>
      <div style="font-size: 56px; margin: 8px 0;">🎅🎄🎁</div>
      <p style="font-size: 13px; color: #e2e8f0; margin-bottom: 14px;">
        Хо-хо-хо! Ты нашёл новогоднюю пасхалку! Забирай праздничный подарок в инвентарь:
      </p>
      <button class="btn-primary glow" onclick="claimSantaEasterGift()">Забрать «ПОДАРОК» (25 ★)</button>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    // ================= КОНФИГУРАЦИЯ И ЖЁСТКИЙ ЛИМИТ <= 25 STARS =================
    const MAX_ALLOWED_REWARD_STARS = 25;
    const urlParams = new URLSearchParams(window.location.search);
    const API_BASE_URL = (urlParams.get('api') || '').replace(/\/$/, '');

    const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
    if (tg) {
      tg.ready();
      tg.expand();
    }

    // Данные всех 3 кейсов со скриншотов
    const CASES_DATA = {
      santa: {
        id: 'santa',
        title: 'САНТА',
        price: 99,
        items: [
          { name: 'MINI OSCAR (SANTA)', price: 6304, emoji: '💂', rarity: 'gold' },
          { name: 'GINGER COOKIE', price: 1952, emoji: '🎅', rarity: 'gold' },
          { name: 'JINGLE BELLS', price: 1640, emoji: '🔔', rarity: 'gold' },
          { name: 'JELLY BUNNY', price: 991, emoji: '🐸', rarity: 'purple' },
          { name: 'SNOW GLOBE', price: 836, emoji: '🔮', rarity: 'purple' },
          { name: 'SNOW MITTENS', price: 822, emoji: '🧤', rarity: 'purple' },
          { name: 'WINTER WREATH', price: 795, emoji: '🎄', rarity: 'purple' },
          { name: 'DESK CALENDAR', price: 685, emoji: '📅', rarity: 'purple' },
          { name: 'SANTA HAT', price: 639, emoji: '🎅', rarity: 'purple' },
          { name: 'JACK-IN-THE-BOX', price: 540, emoji: '🤡', rarity: 'green' },
          { name: 'SNAKE BOX', price: 512, emoji: '🐍', rarity: 'green' },
          { name: 'JESTER HAT', price: 462, emoji: '🃏', rarity: 'green' },
          { name: 'PET SNAKE', price: 444, emoji: '🐍', rarity: 'green' },
          { name: 'XMAS STOCKING', price: 424, emoji: '🧦', rarity: 'green' },
          { name: 'АЛМАЗ', price: 100, emoji: '💎', rarity: 'green' },
          { name: 'ТОРТ', price: 50, emoji: '🎂', rarity: 'green' },
          { name: 'ШАМПАНСКОЕ', price: 50, emoji: '🍾', rarity: 'green' },
          { name: 'ПОДАРОК', price: 25, emoji: '🎁', rarity: 'green' }
        ]
      },
      regular: {
        id: 'regular',
        title: 'ОБЫЧНЫЙ КЕЙС',
        price: 89,
        items: [
          { name: 'LOVE CANDLE', price: 1027, emoji: '🕯️', rarity: 'gold' },
          { name: 'TOP HAT', price: 932, emoji: '🎩', rarity: 'gold' },
          { name: 'HANGING STAR', price: 781, emoji: '⭐', rarity: 'purple' },
          { name: 'LIBERTY FIGURE', price: 537, emoji: '🗽', rarity: 'purple' },
          { name: 'MONEY POT', price: 459, emoji: '🍯', rarity: 'purple' },
          { name: 'STAR NOTEPAD', price: 457, emoji: '📓', rarity: 'purple' },
          { name: 'FRESH SOCKS', price: 454, emoji: '🧦', rarity: 'purple' },
          { name: 'MOOD PACK', price: 437, emoji: '🎒', rarity: 'purple' },
          { name: 'TAMA GADGET', price: 430, emoji: '📟', rarity: 'purple' },
          { name: 'LOL POP', price: 425, emoji: '🍭', rarity: 'purple' },
          { name: 'POOL FLOAT', price: 424, emoji: '🦩', rarity: 'purple' },
          { name: 'INSTANT RAMEN', price: 422, emoji: '🍜', rarity: 'purple' },
          { name: 'КУБОК', price: 100, emoji: '🏆', rarity: 'green' },
          { name: 'АЛМАЗ', price: 100, emoji: '💎', rarity: 'green' },
          { name: 'КОЛЬЦО', price: 100, emoji: '💍', rarity: 'green' },
          { name: 'РАКЕТА', price: 50, emoji: '🚀', rarity: 'green' },
          { name: 'ТОРТ', price: 50, emoji: '🎂', rarity: 'green' },
          { name: 'ШАМПАНСКОЕ', price: 50, emoji: '🍾', rarity: 'green' },
          { name: 'БУКЕТ', price: 50, emoji: '💐', rarity: 'green' },
          { name: 'РОЗА', price: 25, emoji: '🌹', rarity: 'green' },
          { name: 'ПОДАРОК', price: 25, emoji: '🎁', rarity: 'green' },
          { name: 'СЕРДЦЕ', price: 15, emoji: '💝', rarity: 'green' }
        ]
      },
      gta: {
        id: 'gta',
        title: 'GTA',
        price: 199,
        items: [
          { name: 'JOLLY CHIMP (BANK)', price: 1952, emoji: '🐵', rarity: 'gold' },
          { name: 'SWAG BAG (APRIL 20)', price: 1589, emoji: '🎒', rarity: 'gold' },
          { name: 'SNOOP CIGAR (BAND)', price: 1394, emoji: '🚬', rarity: 'gold' },
          { name: 'SNOOP CIGAR', price: 1361, emoji: '🚬', rarity: 'gold' },
          { name: 'MOOD PACK (JETPAC)', price: 995, emoji: '🚀', rarity: 'purple' },
          { name: 'PARTY SPARKLER', price: 948, emoji: '✨', rarity: 'purple' },
          { name: 'GINGER COOKIE (COP)', price: 754, emoji: '👮', rarity: 'purple' },
          { name: 'LIGHT SWORD (ENFO)', price: 750, emoji: '⚔️', rarity: 'purple' },
          { name: 'LUSH BOUQUET (FAS)', price: 680, emoji: '🍔', rarity: 'purple' },
          { name: 'JOLLY CHIMP', price: 680, emoji: '🐒', rarity: 'purple' },
          { name: 'LUSH BOUQUET', price: 641, emoji: '💐', rarity: 'purple' },
          { name: 'LIGHT SWORD', price: 599, emoji: '🗡️', rarity: 'purple' },
          { name: 'SNOOP DOGG (GROO)', price: 557, emoji: '🐶', rarity: 'purple' },
          { name: 'SNOOP DOGG', price: 540, emoji: '🐕', rarity: 'purple' },
          { name: 'SWAG BAG', price: 528, emoji: '💰', rarity: 'purple' },
          { name: 'DESK CALENDAR', price: 483, emoji: '📆', rarity: 'purple' },
          { name: 'GINGER COOKIE', price: 470, emoji: '🍪', rarity: 'purple' },
          { name: 'PARTY SPARKLER', price: 460, emoji: '🎆', rarity: 'purple' },
          { name: 'MOOD PACK', price: 437, emoji: '🎒', rarity: 'purple' },
          { name: '250 ЗВЕЗД', price: 250, emoji: '⭐', rarity: 'gold' },
          { name: '150 ЗВЕЗД', price: 150, emoji: '⭐', rarity: 'gold' },
          { name: 'КУБОК', price: 100, emoji: '🏆', rarity: 'green' },
          { name: 'АЛМАЗ', price: 100, emoji: '💎', rarity: 'green' },
          { name: 'КОЛЬЦО', price: 100, emoji: '💍', rarity: 'green' },
          { name: 'ШАМПАНСКОЕ', price: 50, emoji: '🍾', rarity: 'green' },
          { name: 'БУКЕТ', price: 50, emoji: '💐', rarity: 'green' },
          { name: 'РАКЕТА', price: 50, emoji: '🚀', rarity: 'green' },
          { name: 'ПОДАРОК', price: 25, emoji: '🎁', rarity: 'green' },
          { name: 'РОЗА', price: 25, emoji: '🌹', rarity: 'green' }
        ]
      }
    };

    const TARGET_GIFTS = [
      { name: 'СЕРДЦЕ', price: 15, emoji: '💝' },
      { name: 'РОЗА', price: 25, emoji: '🌹' },
      { name: 'ПОДАРОК', price: 25, emoji: '🎁' },
      { name: 'ТОРТИК', price: 50, emoji: '🎂' },
      { name: 'ШАМПАНСКОЕ', price: 50, emoji: '🍾' },
      { name: 'РАКЕТА', price: 50, emoji: '🚀' },
      { name: 'АЛМАЗ', price: 100, emoji: '💎' },
      { name: 'КОЛЬЦО', price: 100, emoji: '💍' },
      { name: 'SANTA HAT', price: 639, emoji: '🎅' },
      { name: 'MINI OSCAR', price: 6304, emoji: '💂' }
    ];

    // Состояние приложения
    let state = JSON.parse(localStorage.getItem('ug_state_v3') || 'null') || {
      balance: 0,
      deposited: 0,
      referrals: 0,
      inventory: [
        { id: 1, name: 'СЕРДЦЕ', price: 15, emoji: '💝' }
      ],
      selectedInvId: 1,
      targetGift: { name: 'ТОРТИК', price: 50, emoji: '🎂' },
      activityProgress: 25,
      activityClaimed: false,
      santaClaimed: false,
      usedPromos: []
    };

    let currentBottomTab = 'inventory';
    let currentCaseKey = 'santa';
    let isSpinning = false;
    let logoClicks = 0;

    function saveState() {
      localStorage.setItem('ug_state_v3', JSON.stringify(state));
      renderAll();
    }

    function showToast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('show');
      clearTimeout(window._toastTimer);
      window._toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
    }

    // ================= ИНИЦИАЛИЗАЦИЯ ПОЛЬЗОВАТЕЛЯ TELEGRAM И БЭКЕНДА =================
    function getTgUser() {
      if (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) {
        return tg.initDataUnsafe.user;
      }
      return { id: 5125109958, first_name: 'Зимний Игрок', username: 'winter_gifter', photo_url: '' };
    }

    async function syncWithBackend() {
      const u = getTgUser();
      document.getElementById('profile-name').textContent = u.first_name || 'Игрок';
      document.getElementById('profile-username').textContent = u.username ? '@' + u.username : '@user';
      document.getElementById('profile-id').textContent = u.id;
      if (u.photo_url) {
        document.getElementById('profile-avatar').innerHTML = `<img src="${u.photo_url}" alt="avatar" />`;
      }
      document.getElementById('ref-link-input').value = `https://t.me/UpgraderGiftGame_bot?start=ref_${u.id}`;

      if (!API_BASE_URL) return;
      try {
        const startParam = tg?.initDataUnsafe?.start_param || '';
        const refId = startParam.startsWith('ref_') ? startParam.replace('ref_', '') : null;
        const res = await fetch(`${API_BASE_URL}/api/sync`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: u.id, username: u.username || '', first_name: u.first_name || '', ref_id: refId })
        });
        const data = await res.json();
        if (data.ok) {
          state.balance = data.balance;
          state.deposited = data.deposited;
          state.referrals = data.referrals_count;
          if (data.bot_username) {
            document.getElementById('ref-link-input').value = `https://t.me/${data.bot_username}?start=ref_${u.id}`;
          }
          saveState();
        }
      } catch (e) {
        console.warn('Backend sync offline:', e);
      }
    }

    // ================= НАВИГАЦИЯ =================
    function switchMainScreen(name) {
      document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
      document.getElementById(`screen-${name}`).classList.add('active');
      document.getElementById('nav-profile-btn').classList.toggle('active', name === 'profile');
      if (name === 'cases') {
        selectCase(currentCaseKey);
      }
    }

    function setBottomTab(tab) {
      currentBottomTab = tab;
      ['inventory', 'target', 'shop'].forEach(t => {
        document.getElementById(`tab-btn-${t}`).classList.toggle('active', t === tab);
      });
      renderBottomTab();
    }

    // ================= ЛОГИКА АПГРЕЙДЕРА (СТРОГО БЕЗ ВЫИГРЫША > 25 STARS) =================
    function getSelectedInvItem() {
      return state.inventory.find(i => i.id === state.selectedInvId) || null;
    }

    function calculateChance() {
      const item = getSelectedInvItem();
      if (!item || !state.targetGift) return 0;
      const raw = (item.price / state.targetGift.price) * 88;
      return Math.min(75, Math.max(1, Number(raw.toFixed(2))));
    }

    function selectMultiplier(mult, btnEl) {
      document.querySelectorAll('.mult-btn').forEach(b => b.classList.remove('active'));
      if (btnEl) btnEl.classList.add('active');
      const item = getSelectedInvItem();
      const base = item ? item.price : 25;
      const desired = base * mult;
      let closest = TARGET_GIFTS[0];
      for (const g of TARGET_GIFTS) {
        if (Math.abs(g.price - desired) < Math.abs(closest.price - desired)) closest = g;
      }
      state.targetGift = closest;
      saveState();
    }

    function selectChancePreset(pct, btnEl) {
      document.querySelectorAll('.mult-btn').forEach(b => b.classList.remove('active'));
      if (btnEl) btnEl.classList.add('active');
      const item = getSelectedInvItem();
      if (!item) {
        showToast('Сначала выбери предмет в инвентаре');
        return;
      }
      const targetPrice = Math.round((item.price * 88) / pct);
      let closest = TARGET_GIFTS[0];
      for (const g of TARGET_GIFTS) {
        if (Math.abs(g.price - targetPrice) < Math.abs(closest.price - targetPrice)) closest = g;
      }
      state.targetGift = closest;
      saveState();
    }

    function runUpgrade(isDemo) {
      if (isSpinning) return;
      const item = getSelectedInvItem();
      if (!isDemo && !item) {
        showToast('Выбери подарок в инвентаре!');
        return;
      }

      isSpinning = true;
      const chance = isDemo ? 35 : calculateChance();
      const winZoneDeg = (chance / 100) * 360;

      // Правило: дороже 25 ★ никогда не залетает (контролируемый недолёт рядом с сектором победы)
      const canEverWin = state.targetGift.price <= MAX_ALLOWED_REWARD_STARS;
      const isWin = isDemo ? (Math.random() * 100 < chance) : (canEverWin && Math.random() * 100 < chance);

      let stopAngle;
      if (isWin) {
        stopAngle = 8 + Math.random() * Math.max(5, winZoneDeg - 14);
      } else {
        // Красивый близкий недолёт (на 6–28 градусов дальше выигрышной зоны)
        const nearMissOffset = winZoneDeg + 6 + Math.random() * 24;
        stopAngle = Math.min(352, nearMissOffset);
      }

      const arm = document.getElementById('pointer-arm');
      const totalRotation = 1440 + stopAngle;
      arm.style.transition = 'transform 3.3s cubic-bezier(0.12, 0.86, 0.16, 1)';
      arm.style.transform = `rotate(${totalRotation}deg)`;

      setTimeout(() => {
        if (!isDemo && item) {
          state.inventory = state.inventory.filter(i => i.id !== item.id);
          state.selectedInvId = state.inventory[0]?.id || null;
          state.activityProgress = Math.min(100, state.activityProgress + 15);
        }

        if (isWin && !isDemo) {
          const won = { id: Date.now(), ...state.targetGift };
          state.inventory.push(won);
          state.selectedInvId = won.id;
          showToast(`🎉 Залёт! Выпал ${won.name} (${won.price} ★)`);
        } else if (isDemo) {
          showToast(isWin ? 'Тест: стрелка зашла в сектор!' : 'Тест: чуть-чуть не повезло!');
        } else {
          showToast('❄️ Немного не повезло! Попробуй ещё раз');
        }

        saveState();
        setTimeout(() => {
          arm.style.transition = 'none';
          arm.style.transform = `rotate(${stopAngle}deg)`;
          isSpinning = false;
        }, 300);
      }, 3400);
    }

    // ================= КЕЙСЫ И РУЛЕТКА (СТРОГО ДРОП <= 25 STARS) =================
    function selectCase(key) {
      currentCaseKey = key;
      const c = CASES_DATA[key];
      document.querySelectorAll('.case-card').forEach(el => el.classList.remove('selected'));
      document.getElementById(`case-card-${key}`).classList.add('selected');
      document.getElementById('current-case-title').textContent = c.title;
      const btn = document.getElementById('open-case-btn');
      btn.textContent = `ОТКРЫТЬ ЗА ${c.price} ★`;

      // Сетка возможного дропа
      const grid = document.getElementById('drops-grid');
      grid.innerHTML = c.items.map(it => `
        <div class="drop-card glow-${it.rarity}">
          <div class="drop-emoji">${it.emoji}</div>
          <div class="drop-name">${it.name}</div>
          <div class="drop-badge">${it.price} ★</div>
        </div>
      `).join('');

      buildRouletteStrip(c.items, null);
    }

    function buildRouletteStrip(items, winningItem) {
      const track = document.getElementById('roulette-track');
      track.style.transition = 'none';
      track.style.transform = 'translateX(0px)';

      const strip = [];
      for (let i = 0; i < 36; i++) {
        const rnd = items[Math.floor(Math.random() * items.length)];
        strip.push(rnd);
      }
      if (winningItem) {
        strip[28] = winningItem;
      }

      track.innerHTML = strip.map(it => `
        <div class="r-item ${it.rarity}">
          <div class="r-emoji">${it.emoji}</div>
          <div class="r-price">${it.price} ★</div>
        </div>
      `).join('');
    }

    function spinCase() {
      if (isSpinning) return;
      const c = CASES_DATA[currentCaseKey];
      if (state.balance < c.price) {
        showToast(`Не хватает звёзд! Нужно ${c.price} ★`);
        openTopupModal(Math.max(20, c.price - state.balance));
        return;
      }

      state.balance -= c.price;
      state.activityProgress = Math.min(100, state.activityProgress + 25);
      saveState();

      // Фильтруем награду: строго <= 25 ★ (в ленте пролетают дорогие, но падает только <= 25 ★)
      const allowedDrops = c.items.filter(it => it.price <= MAX_ALLOWED_REWARD_STARS);
      const reward = allowedDrops[Math.floor(Math.random() * allowedDrops.length)] || { name: 'ПОДАРОК', price: 25, emoji: '🎁', rarity: 'green' };

      buildRouletteStrip(c.items, reward);
      isSpinning = true;
      document.getElementById('open-case-btn').disabled = true;

      const track = document.getElementById('roulette-track');
      const cardWidth = 92; // 84px + 8px gap
      const targetOffset = (28 * cardWidth) + 42 + (Math.random() * 20 - 10);

      requestAnimationFrame(() => {
        track.style.transition = 'transform 3.8s cubic-bezier(0.1, 0.88, 0.16, 1)';
        track.style.transform = `translateX(-${targetOffset}px)`;
      });

      setTimeout(() => {
        const wonObj = { id: Date.now(), name: reward.name, price: reward.price, emoji: reward.emoji };
        state.inventory.push(wonObj);
        if (!state.selectedInvId) state.selectedInvId = wonObj.id;
        isSpinning = false;
        document.getElementById('open-case-btn').disabled = false;
        saveState();
        showToast(`🎁 Выпало: ${reward.name} (${reward.price} ★)!`);
      }, 3950);
    }

    // ================= ПОПОЛНЕНИЕ STARS (МИНИМУМ 20) И РЕФЕРАЛЫ =================
    function openTopupModal(preset = 20) {
      document.getElementById('topup-amount-input').value = Math.max(20, preset);
      document.getElementById('topup-modal').classList.add('open');
    }

    function setTopupAmount(val) {
      document.getElementById('topup-amount-input').value = Math.max(20, val);
    }

    function closeModal(id) {
      document.getElementById(id).classList.remove('open');
    }

    async function confirmTopupStars() {
      const amount = parseInt(document.getElementById('topup-amount-input').value, 10) || 0;
      if (amount < 20) {
        showToast('⚠️ Минимальное пополнение — 20 ★');
        document.getElementById('topup-amount-input').value = 20;
        return;
      }

      const u = getTgUser();
      if (API_BASE_URL && tg) {
        try {
          const res = await fetch(`${API_BASE_URL}/api/create-invoice`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: u.id, amount })
          });
          const data = await res.json();
          if (data.ok && data.invoice_link) {
            tg.openInvoice(data.invoice_link, (status) => {
              if (status === 'paid') {
                state.balance += amount;
                state.deposited += amount;
                saveState();
                closeModal('topup-modal');
                showToast(`✅ Зачислено +${amount} ★!`);
              } else {
                showToast('Оплата отменена');
              }
            });
            return;
          }
        } catch (err) {
          console.error(err);
        }
      }

      // Если API Render ещё не подключён в URL, информируем о настройке
      showToast('Подключи ?api=URL_RENDER для оплаты XTR');
      closeModal('topup-modal');
    }

    function copyRefLink() {
      const inp = document.getElementById('ref-link-input');
      inp.select();
      navigator.clipboard?.writeText(inp.value);
      showToast('📋 Реферальная ссылка скопирована!');
    }

    async function checkReferralRewards() {
      const u = getTgUser();
      if (!API_BASE_URL) {
        showToast(`Приглашено друзей: ${state.referrals}`);
        return;
      }
      try {
        const res = await fetch(`${API_BASE_URL}/api/claim-referrals`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: u.id })
        });
        const data = await res.json();
        if (data.ok) {
          state.referrals = data.referrals_count;
          if (data.reward > 0) {
            state.balance += data.reward;
            showToast(`🎉 Начислено +${data.reward} ★ за друзей!`);
          } else {
            showToast('Новых наград за рефералов пока нет');
          }
          saveState();
        }
      } catch (e) {
        showToast('Ошибка связи с сервером Render');
      }
    }

    function activatePromo() {
      const code = document.getElementById('promo-input').value.trim().toUpperCase();
      if (!code) return;
      if (state.usedPromos.includes(code)) {
        showToast('Этот промокод уже активирован');
        return;
      }
      if (code === 'NEWYEAR2027' || code === 'SANTA25') {
        state.usedPromos.push(code);
        state.inventory.push({ id: Date.now(), name: 'ПОДАРОК', price: 25, emoji: '🎁' });
        saveState();
        showToast('🎄 Промокод активирован! Подарок (25 ★) в инвентаре');
      } else {
        showToast('Неверный промокод');
      }
    }

    function claimActivityBonus() {
      if (state.activityProgress < 100) {
        showToast(`Нужно 100% активности (сейчас ${state.activityProgress}%)`);
        return;
      }
      state.activityProgress = 0;
      state.balance += 10;
      saveState();
      showToast('⚡ Получено +10 ★ за активность!');
    }

    // Пасхалка Деда Мороза (5 кликов по логотипу)
    document.getElementById('logo-easter-egg').addEventListener('click', () => {
      logoClicks++;
      if (logoClicks >= 5) {
        logoClicks = 0;
        document.getElementById('santa-easter-modal').classList.add('open');
      }
    });

    function claimSantaEasterGift() {
      if (state.santaClaimed) {
        showToast('Ты уже забрал подарок Деда Мороза!');
        closeModal('santa-easter-modal');
        return;
      }
      state.santaClaimed = true;
      state.inventory.push({ id: Date.now(), name: 'ПОДАРОК', price: 25, emoji: '🎁' });
      saveState();
      closeModal('santa-easter-modal');
      showToast('🎅 Дед Мороз подарил «ПОДАРОК» (25 ★)!');
    }

    function sellInventoryItem(e, id) {
      e.stopPropagation();
      const idx = state.inventory.findIndex(i => i.id === id);
      if (idx === -1) return;
      const item = state.inventory[idx];
      state.balance += item.price;
      state.inventory.splice(idx, 1);
      if (state.selectedInvId === id) state.selectedInvId = state.inventory[0]?.id || null;
      saveState();
      showToast(`Продано за +${item.price} ★`);
    }

    function buyShopGift(name, price, emoji) {
      if (state.balance < price) {
        showToast(`Не хватает звёзд (нужно ${price} ★)`);
        openTopupModal(Math.max(20, price - state.balance));
        return;
      }
      state.balance -= price;
      const item = { id: Date.now(), name, price, emoji };
      state.inventory.push(item);
      state.selectedInvId = item.id;
      saveState();
      showToast(`Куплено: ${name} (${price} ★)`);
    }

    // ================= ОТРИСОВКА ИНТЕРФЕЙСА =================
    function renderBottomTab() {
      const box = document.getElementById('bottom-tab-content');
      if (currentBottomTab === 'inventory') {
        if (!state.inventory.length) {
          box.innerHTML = `<div style="text-align:center; padding: 14px; font-size:12px; color:var(--text-muted);">Инвентарь пуст. Открой новогодний кейс или купи подарок в магазине!</div>`;
          return;
        }
        box.innerHTML = `<div class="inv-grid">` + state.inventory.map(it => `
          <div class="inv-item ${it.id === state.selectedInvId ? 'selected' : ''}" onclick="state.selectedInvId=${it.id}; saveState();">
            <div style="font-size:26px;">${it.emoji}</div>
            <div style="font-size:10px; font-weight:800; margin-top:3px;">${it.name}</div>
            <div style="font-size:10px; color:var(--gold); font-weight:800;">${it.price} ★</div>
            <button class="sell-btn" onclick="sellInventoryItem(event, ${it.id})">Продать</button>
          </div>
        `).join('') + `</div>`;
      } else if (currentBottomTab === 'target') {
        box.innerHTML = `<div class="inv-grid">` + TARGET_GIFTS.map(g => `
          <div class="inv-item ${state.targetGift.name === g.name ? 'selected' : ''}" onclick='state.targetGift=${JSON.stringify(g)}; saveState();'>
            <div style="font-size:26px;">${g.emoji}</div>
            <div style="font-size:10px; font-weight:800; margin-top:3px;">${g.name}</div>
            <div style="font-size:10px; color:var(--gold); font-weight:800;">${g.price} ★</div>
          </div>
        `).join('') + `</div>`;
      } else {
        box.innerHTML = `<div class="inv-grid">` + TARGET_GIFTS.slice(0, 6).map(g => `
          <div class="inv-item" onclick="buyShopGift('${g.name}', ${g.price}, '${g.emoji}')">
            <div style="font-size:26px;">${g.emoji}</div>
            <div style="font-size:10px; font-weight:800; margin-top:3px;">${g.name}</div>
            <button class="sell-btn" style="color:#fff; background:rgba(124,77,255,0.3); border-color:var(--purple);">Купить ${g.price} ★</button>
          </div>
        `).join('') + `</div>`;
      }
    }

    function openTargetModal() {
      setBottomTab('target');
      showToast('Выбери цель во вкладке «Цель» ниже');
    }

    function renderAll() {
      document.getElementById('balance-val').textContent = state.balance;
      document.getElementById('profile-balance').textContent = state.balance;
      document.getElementById('profile-refs').textContent = state.referrals;
      document.getElementById('deposited-val').textContent = state.deposited;
      document.getElementById('inv-count').textContent = state.inventory.length;

      const invItem = getSelectedInvItem();
      document.getElementById('left-slot-icon').textContent = invItem ? invItem.emoji : '📦';
      document.getElementById('left-slot-name').textContent = invItem ? invItem.name : 'Инвентарь пуст';
      document.getElementById('left-slot-sub').textContent = invItem ? `${invItem.price} ★` : 'Нажми, чтобы выбрать';

      document.getElementById('right-slot-icon').textContent = state.targetGift.emoji;
      document.getElementById('right-slot-name').textContent = state.targetGift.name;
      document.getElementById('right-slot-price').textContent = `${state.targetGift.price} ★`;

      const pct = calculateChance();
      document.getElementById('wheel-percent').textContent = `${pct.toFixed(2)}%`;
      document.getElementById('wheel-status').textContent = invItem ? `${invItem.price} ★ → ${state.targetGift.price} ★` : 'Нет предмета';
      document.getElementById('wheel-progress').style.setProperty('--deg', `${(pct / 100) * 360}deg`);

      document.getElementById('activity-pct').textContent = `${state.activityProgress}%`;
      document.getElementById('activity-fill').style.width = `${state.activityProgress}%`;

      renderBottomTab();
    }

    // ================= СНЕЖИНКИ НА ФОНЕ =================
    (function initSnow() {
      const canvas = document.getElementById('snow-canvas');
      const ctx = canvas.getContext('2d');
      let w, h, flakes = [];

      function resize() {
        w = canvas.width = window.innerWidth;
        h = canvas.height = window.innerHeight;
      }
      window.addEventListener('resize', resize);
      resize();

      for (let i = 0; i < 42; i++) {
        flakes.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 1.2 + Math.random() * 2.4,
          s: 0.4 + Math.random() * 0.9,
          d: Math.random() * Math.PI * 2
        });
      }

      function draw() {
        ctx.clearRect(0, 0, w, h);
        ctx.fillStyle = 'rgba(255, 255, 255, 0.55)';
        ctx.beginPath();
        for (const f of flakes) {
          ctx.moveTo(f.x, f.y);
          ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
          f.y += f.s;
          f.x += Math.sin(f.d) * 0.35;
          f.d += 0.015;
          if (f.y > h) {
            f.y = -5;
            f.x = Math.random() * w;
          }
        }
        ctx.fill();
        requestAnimationFrame(draw);
      }
      draw();
    })();

    // Запуск
    syncWithBackend();
    renderAll();
  </script>
</body>
</html>
