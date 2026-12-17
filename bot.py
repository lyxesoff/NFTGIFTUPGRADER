import zipfile
from pathlib import Path

# Reconstruct complete index.html with all requested features (free_daily inline spinner, no daily roulette in profile, NFT art)
full_html = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>UpgraderGiftGame</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
  :root {
    --bg: #080711;
    --surface: #121021;
    --surface-2: #19162e;
    --surface-3: #221e3d;
    --text: #f5f4ff;
    --muted: #8f8aa8;
    --purple: #7c5cff;
    --purple-2: #5b3df5;
    --gold: #f5b942;
    --gold-2: #ff9900;
    --green: #22c55e;
    --red: #ef4444;
    --border: rgba(255, 255, 255, 0.08);
    --border-purple: rgba(124, 92, 255, 0.45);
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  body {
    margin: 0;
    padding: 0 0 84px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at 50% -10%, #24194a 0%, var(--bg) 52%);
    color: var(--text);
    min-height: 100vh;
  }
  .app-shell { max-width: 540px; margin: 0 auto; padding: 12px 14px; }
  .top-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(18, 16, 33, 0.9);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 10px 12px;
    margin-bottom: 14px;
    backdrop-filter: blur(12px);
    position: sticky;
    top: 8px;
    z-index: 30;
  }
  .brand-badge { display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 13px; letter-spacing: 0.5px; }
  .brand-bolt { color: var(--gold); font-size: 15px; }
  .header-right { display: flex; align-items: center; gap: 8px; }
  .pill-btn {
    background: var(--surface-2);
    border: 1px solid var(--border);
    color: var(--text);
    border-radius: 999px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .pill-btn.active { border-color: var(--border-purple); background: rgba(124, 92, 255, 0.2); }
  .bal-pill {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 4px 6px 4px 11px;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 12px;
    font-weight: 800;
  }
  .bal-star { color: var(--gold); }
  .bal-plus {
    width: 22px; height: 22px; border-radius: 999px; border: none;
    background: var(--purple); color: #fff; font-weight: 800; font-size: 14px;
    cursor: pointer; display: inline-flex; align-items: center; justify-content: center;
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 14px;
    margin-bottom: 12px;
  }
  .profile-hero {
    display: flex; align-items: center; gap: 12px;
    background: linear-gradient(120deg, rgba(124, 92, 255, 0.16), rgba(18, 16, 33, 0.95) 65%);
    border: 1px solid var(--border-purple);
    border-radius: 18px; padding: 14px; margin-bottom: 12px;
  }
  .avatar-box {
    width: 58px; height: 58px; border-radius: 14px;
    background: var(--surface-2); border: 1px solid var(--border-purple);
    overflow: hidden; display: flex; align-items: center; justify-content: center;
    font-size: 24px; font-weight: 800; flex-shrink: 0;
  }
  .avatar-box img { width: 100%; height: 100%; object-fit: cover; }
  .profile-name { font-size: 18px; font-weight: 800; line-height: 1.2; }
  .profile-tag { font-size: 12px; color: var(--muted); margin-top: 2px; }
  .profile-id { font-size: 11px; color: #6f6a8a; margin-top: 2px; }
  .stats-row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 10px; }
  .stat-box {
    background: var(--surface-2); border: 1px solid var(--border);
    border-radius: 14px; padding: 12px; text-align: center;
  }
  .stat-box.gold-tint {
    background: linear-gradient(180deg, rgba(245, 185, 66, 0.14), rgba(25, 22, 46, 0.95));
    border-color: rgba(245, 185, 66, 0.35);
  }
  .stat-label { font-size: 11px; color: var(--muted); margin-bottom: 4px; }
  .stat-val { font-size: 18px; font-weight: 800; display: flex; align-items: center; justify-content: center; gap: 6px; }
  .btn-purple {
    width: 100%; border: none; border-radius: 13px;
    background: linear-gradient(90deg, var(--purple), var(--purple-2));
    color: #fff; font-weight: 800; font-size: 14px; padding: 12px 14px; cursor: pointer;
  }
  .btn-purple:disabled { opacity: 0.45; cursor: not-allowed; }
  .btn-gold {
    border: none; border-radius: 12px;
    background: linear-gradient(90deg, var(--gold), var(--gold-2));
    color: #161106; font-weight: 800; font-size: 13px; padding: 10px 14px; cursor: pointer;
  }
  .btn-gold:disabled { opacity: 0.55; cursor: not-allowed; }
  .btn-ghost {
    border: 1px solid var(--border); border-radius: 11px; background: var(--surface-2);
    color: var(--text); font-weight: 700; font-size: 12px; padding: 8px 10px; cursor: pointer;
  }
  .sec-label { font-size: 12px; color: var(--muted); font-weight: 700; margin-bottom: 8px; }
  .promo-row { display: flex; gap: 8px; }
  .input-dark {
    flex: 1; background: var(--surface-2); border: 1px solid var(--border);
    border-radius: 12px; color: var(--text); padding: 10px 12px; font-size: 13px; outline: none;
  }
  .ref-box {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px; padding: 9px 12px; font-size: 12px;
  }
  .progress-wrap { height: 8px; background: var(--surface-3); border-radius: 999px; overflow: hidden; margin: 8px 0; }
  .progress-fill { height: 100%; background: linear-gradient(90deg, var(--purple), #a78bfa); border-radius: 999px; transition: width 0.3s ease; }
  .inv-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
  .inv-card {
    background: var(--surface-2); border: 1px solid var(--border);
    border-radius: 14px; padding: 11px; display: flex; flex-direction: column; justify-content: space-between; gap: 8px;
  }
  .inv-card.selected { border-color: var(--purple); box-shadow: 0 0 0 1px var(--purple); }
  .inv-emoji { font-size: 28px; text-align: center; }
  .inv-name { font-size: 12px; font-weight: 800; text-align: center; }
  .inv-val { font-size: 11px; color: var(--gold); text-align: center; font-weight: 700; }
  .inv-actions { display: flex; gap: 6px; }
  .inv-actions button { flex: 1; padding: 6px; font-size: 11px; border-radius: 9px; }
  .hold-badge {
    font-size: 10px; color: #fbbf24; background: rgba(245, 158, 11, 0.15);
    border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 8px; padding: 4px 6px; text-align: center; font-weight: 700;
  }
  .cases-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-bottom: 12px; }
  .case-card {
    background: linear-gradient(180deg, rgba(124, 92, 255, 0.14), var(--surface) 58%);
    border: 1px solid var(--border); border-radius: 18px; padding: 12px;
    display: flex; flex-direction: column; justify-content: space-between; gap: 10px; cursor: pointer;
  }
  .case-card.selected { border-color: var(--border-purple); }
  .case-thumb {
    width: 100%; aspect-ratio: 1 / 1; border-radius: 14px; background: var(--surface-2);
    overflow: hidden; display: flex; align-items: center; justify-content: center; font-size: 46px;
  }
  .case-thumb img { width: 100%; height: 100%; object-fit: cover; }
  .case-title { font-size: 14px; font-weight: 800; }
  .case-desc { font-size: 11px; color: var(--muted); }
  .drops-chip {
    display: inline-flex; align-items: center; gap: 6px; background: var(--surface-2);
    border: 1px solid var(--border); border-radius: 10px; padding: 6px 9px; font-size: 11px; margin: 3px;
  }
  .upg-stage {
    position: relative; width: 220px; height: 220px; margin: 8px auto 14px;
    display: flex; align-items: center; justify-content: center;
  }
  .upg-ring {
    position: absolute; inset: 0; border-radius: 50%;
    background: conic-gradient(var(--purple) var(--pct, 35%), rgba(255,255,255,0.08) 0);
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
    mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
    transition: transform 2.4s cubic-bezier(0.16, 0.88, 0.24, 1);
  }
  .upg-center {
    width: 168px; height: 168px; border-radius: 50%; background: var(--surface-2);
    border: 1px solid var(--border); display: flex; flex-direction: column;
    align-items: center; justify-content: center; z-index: 2; text-align: center; padding: 10px;
  }
  .upg-pointer {
    position: absolute; top: -6px; left: 50%; transform: translateX(-50%);
    width: 0; height: 0; border-left: 9px solid transparent; border-right: 9px solid transparent;
    border-top: 16px solid var(--gold); z-index: 4;
  }
  .target-scroll { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 6px; }
  .target-chip {
    min-width: 104px; background: var(--surface-2); border: 1px solid var(--border);
    border-radius: 13px; padding: 9px; text-align: center; cursor: pointer; flex-shrink: 0;
  }
  .target-chip.selected { border-color: var(--gold); background: rgba(245, 185, 66, 0.12); }
  .bottom-nav {
    position: fixed; bottom: 0; left: 0; right: 0;
    background: rgba(13, 11, 24, 0.94); border-top: 1px solid var(--border);
    backdrop-filter: blur(14px); display: flex; justify-content: space-around;
    padding: 8px 6px calc(8px + env(safe-area-inset-bottom)); z-index: 40;
  }
  .nav-btn {
    background: none; border: none; color: var(--muted); font-size: 11px; font-weight: 700;
    display: flex; flex-direction: column; align-items: center; gap: 3px; cursor: pointer; padding: 4px 10px;
  }
  .nav-btn.active { color: var(--text); }
  .nav-btn.active .nav-ico { color: var(--purple); }
  .nav-ico { font-size: 18px; }
  .view-section { display: none; }
  .view-section.active { display: block; }
  .modal-backdrop {
    position: fixed; inset: 0; background: rgba(5, 4, 12, 0.78);
    backdrop-filter: blur(6px); display: none; align-items: center; justify-content: center;
    z-index: 60; padding: 16px;
  }
  .modal-backdrop.open { display: flex; }
  .modal-card {
    width: 100%; max-width: 420px; background: var(--surface);
    border: 1px solid var(--border-purple); border-radius: 20px; padding: 16px;
  }
  .strip-box {
    position: relative; overflow: hidden; height: 104px; border-radius: 14px;
    background: var(--surface-2); border: 1px solid var(--border); margin: 12px 0;
  }
  .strip-line {
    position: absolute; top: 0; bottom: 0; left: 50%; width: 2px;
    background: var(--gold); z-index: 3; transform: translateX(-50%);
  }
  .strip-row { display: flex; height: 100%; align-items: center; will-change: transform; }
  .strip-cell {
    min-width: 96px; height: 86px; margin: 0 4px; border-radius: 12px;
    background: var(--surface-3); border: 1px solid var(--border);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    flex-shrink: 0; font-size: 11px; padding: 4px;
  }
  .toast {
    position: fixed; top: 68px; left: 50%; transform: translateX(-50%) translateY(-16px);
    background: #1f1a38; color: #fff; border: 1px solid var(--border-purple);
    border-radius: 12px; padding: 9px 14px; font-size: 12px; font-weight: 700;
    opacity: 0; pointer-events: none; transition: all 0.25s ease; z-index: 80;
    max-width: 92vw; text-align: center;
  }
  .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
</style>
</head>
<body>
<div class="app-shell">
  <div class="top-header">
    <div class="brand-badge"><span class="brand-bolt">⚡</span><span>LOUNGE</span></div>
    <div class="header-right">
      <button class="pill-btn active" id="hdrShopBtn" onclick="switchView('shop')">🛍 Магазин</button>
      <div class="bal-pill">
        <span class="bal-star">★</span>
        <span id="hdrStars">0</span>
        <button class="bal-plus" onclick="openDepositModal()">+</button>
      </div>
    </div>
  </div>

  <!-- PROFILE VIEW -->
  <div id="view-profile" class="view-section active">
    <div class="profile-hero">
      <div class="avatar-box" id="profileAvatar">U</div>
      <div>
        <div class="profile-name" id="profileName">Player</div>
        <div class="profile-tag" id="profileTag">@player</div>
        <div class="profile-id" id="profileId">ID: 0</div>
      </div>
    </div>
    <div class="stats-row">
      <div class="stat-box gold-tint">
        <div class="stat-label">Баланс</div>
        <div class="stat-val"><span style="color:var(--gold)">★</span><span id="statStars">0</span></div>
      </div>
      <div class="stat-box">
        <div class="stat-label">Пополнено</div>
        <div class="stat-val"><span style="color:var(--gold)">★</span><span id="statDeposited">0</span></div>
      </div>
    </div>
    <div class="card">
      <button class="btn-purple" onclick="openDepositModal()">Пополнить баланс</button>
    </div>
    <div class="card">
      <div class="sec-label">Промокод</div>
      <div class="promo-row">
        <input class="input-dark" id="promoInput" placeholder="Введите промокод">
        <button class="btn-ghost" onclick="activatePromo()">Активировать</button>
      </div>
    </div>
    <div class="card">
      <div class="sec-label">Реферальная ссылка</div>
      <div class="ref-box">
        <span id="refLinkText" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">...</span>
        <button class="btn-ghost" onclick="copyRefLink()">Копировать</button>
      </div>
      <div style="font-size:11px;color:var(--muted);margin-top:6px;">Приглашено друзей: <b id="refCount">0</b></div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div class="sec-label" style="margin:0;">Бонус активности</div>
        <div style="font-size:12px;font-weight:800;color:#a78bfa;" id="activityPct">25%</div>
      </div>
      <div class="progress-wrap"><div class="progress-fill" id="activityBar" style="width:25%"></div></div>
      <button class="btn-purple" id="activityClaimBtn" onclick="claimActivity()" disabled>Забрать +10 ★</button>
    </div>
    <div class="card">
      <div class="sec-label">Инвентарь NFT (<span id="invCount">0</span>)</div>
      <div class="inv-grid" id="inventoryGrid"></div>
    </div>
  </div>

  <!-- CASES VIEW -->
  <div id="view-cases" class="view-section">
    <div class="card" id="inlineCaseSpinnerCard" style="display:none;">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px;">
        <div style="font-weight:800;font-size:14px;" id="inlineSpinnerTitle">Рулетка кейса</div>
        <button class="pill-btn" onclick="hideInlineSpinner()">✕</button>
      </div>
      <div class="strip-box" style="margin:8px 0;">
        <div class="strip-line"></div>
        <div class="strip-row" id="inlineSpinnerRow"></div>
      </div>
      <div style="font-weight:800;font-size:13px;text-align:center;min-height:20px;" id="inlineSpinnerResult"></div>
    </div>
    <div class="cases-grid" id="casesGrid"></div>
    <div class="card">
      <div class="sec-label" id="dropsPreviewTitle">Возможный дроп</div>
      <div id="dropsPreviewChips"></div>
    </div>
  </div>

  <!-- UPGRADE VIEW -->
  <div id="view-upgrade" class="view-section">
    <div class="card">
      <div class="sec-label">1. Выберите NFT из инвентаря</div>
      <div class="target-scroll" id="upgradeSourceList"></div>
    </div>
    <div class="card">
      <div class="sec-label">2. Выберите цель апгрейда</div>
      <div class="target-scroll" id="upgradeTargetList"></div>
    </div>
    <div class="card" style="text-align:center;">
      <div class="upg-stage">
        <div class="upg-pointer"></div>
        <div class="upg-ring" id="upgRing" style="--pct:35%"></div>
        <div class="upg-center">
          <div style="font-size:34px;" id="upgTargetEmoji">🎁</div>
          <div style="font-size:13px;font-weight:800;" id="upgTargetName">Цель</div>
          <div style="font-size:12px;color:var(--gold);font-weight:700;" id="upgChanceText">0%</div>
        </div>
      </div>
      <button class="btn-purple" id="upgradeBtn" onclick="runUpgrade()">Апгрейднуть</button>
      <div id="upgradeResult" style="margin-top:10px;font-size:13px;font-weight:800;"></div>
    </div>
  </div>

  <!-- SHOP VIEW -->
  <div id="view-shop" class="view-section">
    <div class="card">
      <div class="sec-label">Магазин NFT подарков</div>
      <div class="inv-grid" id="shopGrid"></div>
    </div>
  </div>
</div>

<!-- DEPOSIT MODAL -->
<div class="modal-backdrop" id="depositModal">
  <div class="modal-card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <div style="font-weight:800;font-size:16px;">Пополнение Stars</div>
      <button class="pill-btn" onclick="closeDepositModal()">✕</button>
    </div>
    <div style="font-size:12px;color:var(--muted);margin-bottom:10px;">Минимум 50 ★ через Telegram Stars.</div>
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px;">
      <button class="btn-ghost" onclick="setDepAmt(100)">100 ★</button>
      <button class="btn-ghost" onclick="setDepAmt(300)">300 ★</button>
      <button class="btn-ghost" onclick="setDepAmt(500)">500 ★</button>
    </div>
    <input class="input-dark" id="depositAmountInput" type="number" min="50" value="100" style="width:100%;margin-bottom:10px;">
    <button class="btn-purple" onclick="createStarsInvoice()">Оплатить в Telegram</button>
  </div>
</div>

<div class="toast" id="toast"></div>

<div class="bottom-nav">
  <button class="nav-btn active" data-view="profile" onclick="switchView('profile')"><span class="nav-ico">👤</span><span>Профиль</span></button>
  <button class="nav-btn" data-view="cases" onclick="switchView('cases')"><span class="nav-ico">🎁</span><span>Кейсы</span></button>
  <button class="nav-btn" data-view="upgrade" onclick="switchView('upgrade')"><span class="nav-ico">⚡</span><span>Апгрейд</span></button>
  <button class="nav-btn" data-view="shop" onclick="switchView('shop')"><span class="nav-ico">🛍</span><span>Магазин</span></button>
</div>

<script>
const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
if (tg) { tg.ready(); tg.expand(); }

const tgUser = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user)
  ? tg.initDataUnsafe.user
  : { id: 5125109958, username: "huylop", first_name: "Player", photo_url: "" };

let state = null;
let selectedCaseId = "free_daily";
let selectedUpgradeSourceUid = null;
let selectedUpgradeTargetId = null;
let isSpinning = false;
let isUpgrading = false;

function notify(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
}

function nftArt(id, emoji) {
  return `<img src="/assets/nft_${id || "gift"}.svg" alt="" style="width:28px;height:28px;border-radius:8px;object-fit:cover;" onerror="this.outerHTML='<span style=\\'font-size:24px;\\'>${emoji || "🎁"}</span>'">`;
}

function hideInlineSpinner() {
  document.getElementById("inlineCaseSpinnerCard").style.display = "none";
}

function switchView(name) {
  document.querySelectorAll(".view-section").forEach(el => el.classList.remove("active"));
  document.getElementById("view-" + name).classList.add("active");
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  document.getElementById("hdrShopBtn").classList.toggle("active", name === "shop");
  if (name === "cases") renderCasesView();
  if (name === "upgrade") renderUpgradeView();
  if (name === "shop") renderShopView();
}

async function loadState() {
  const q = new URLSearchParams({
    user_id: tgUser.id,
    username: tgUser.username || "",
    first_name: tgUser.first_name || "Player"
  });
  const res = await fetch("/api/state?" + q.toString());
  const data = await res.json();
  if (!res.ok) {
    notify(data.error || "Ошибка загрузки");
    return;
  }
  state = data;
  renderUI();
}

function getAllowedCaseDrops(activeCase) {
  if (!activeCase) return [];
  const drops = activeCase.drops || [];
  if (activeCase.id === "nft_gold") {
    return drops.filter(d => !["ring", "diamond", "cake"].includes(d.id));
  }
  return drops;
}

function renderUI() {
  if (!state) return;
  const u = state.user;
  document.getElementById("hdrStars").textContent = u.stars;
  document.getElementById("statStars").textContent = u.stars;
  document.getElementById("statDeposited").textContent = u.deposited_stars || 0;
  document.getElementById("profileName").textContent = u.first_name || "Player";
  document.getElementById("profileTag").textContent = u.username ? "@" + u.username : "Telegram User";
  document.getElementById("profileId").textContent = "ID: " + u.id;
  document.getElementById("refCount").textContent = u.referrals_count || 0;

  const botUsername = (window.__BOT_USERNAME__ || "UpgraderGiftBot");
  document.getElementById("refLinkText").textContent = `https://t.me/${botUsername}?start=ref_${u.id}`;

  const av = document.getElementById("profileAvatar");
  if (tgUser.photo_url) {
    av.innerHTML = `<img src="${tgUser.photo_url}" alt="avatar">`;
  } else {
    av.textContent = (u.first_name || "U").slice(0, 1).toUpperCase();
  }

  const pct = Math.max(0, Math.min(100, Number(u.activity_progress || 0)));
  document.getElementById("activityPct").textContent = pct + "%";
  document.getElementById("activityBar").style.width = pct + "%";
  const actBtn = document.getElementById("activityClaimBtn");
  if (u.activity_claimed) {
    actBtn.disabled = true;
    actBtn.textContent = "Бонус получен";
  } else if (pct >= 100) {
    actBtn.disabled = false;
    actBtn.textContent = "Забрать +10 ★";
  } else {
    actBtn.disabled = true;
    actBtn.textContent = `Нужно 100% (${pct}%)`;
  }

  renderInventory();
  renderCasesView();
  renderUpgradeView();
  renderShopView();
}

function renderInventory() {
  const inv = state.inventory || [];
  document.getElementById("invCount").textContent = inv.length;
  const grid = document.getElementById("inventoryGrid");
  if (!inv.length) {
    grid.innerHTML = `<div style="grid-column:1/-1;color:var(--muted);font-size:12px;text-align:center;padding:12px;">Инвентарь пуст</div>`;
    return;
  }
  grid.innerHTML = inv.map(it => {
    const isHold = it.status === "withdrawing";
    const rem = Number(it.remaining_seconds || 0);
    const days = Math.floor(rem / 86400);
    const hours = Math.floor((rem % 86400) / 3600);
    return `
      <div class="inv-card ${it.uid === selectedUpgradeSourceUid ? "selected" : ""}">
        <div>
          <div class="inv-emoji">${nftArt(it.item_id, it.emoji)}</div>
          <div class="inv-name">${it.name}</div>
          <div class="inv-val">${it.value} ★</div>
        </div>
        ${isHold
          ? `<div class="hold-badge">⏳ Вывод: ${days}д ${hours}ч</div>`
          : `<div class="inv-actions">
               <button class="btn-ghost" onclick="sellItem('${it.uid}')">Продать</button>
               <button class="btn-purple" onclick="withdrawItem('${it.uid}')">Вывод</button>
             </div>`
        }
      </div>
    `;
  }).join("");
}

function renderCasesView() {
  if (!state) return;
  const cases = state.cases || [];
  if (!cases.some(c => c.id === selectedCaseId) && cases.length) {
    selectedCaseId = cases[0].id;
  }
  const remFree = Number((state.user && state.user.free_case_remaining_seconds) || 0);
  const grid = document.getElementById("casesGrid");
  grid.innerHTML = cases.map(c => {
    const isFree = Boolean(c.is_daily || c.id === "free_daily");
    let btnLabel = `Открыть • ${c.price} ★`;
    let disabledAttr = "";
    if (isFree) {
      if (remFree > 0) {
        const h = Math.floor(remFree / 3600);
        const m = Math.floor((remFree % 3600) / 60);
        btnLabel = `Через ${h}ч ${m}м`;
        disabledAttr = "disabled style='width:100%;opacity:0.65;'";
      } else {
        btnLabel = "Открыть • БЕСПЛАТНО";
      }
    }
    return `
      <div class="case-card ${c.id === selectedCaseId ? "selected" : ""}" onclick="selectedCaseId='${c.id}'; renderCasesView();">
        <div>
          <div class="case-thumb">
            <img src="${c.image || ""}" alt="${c.title}" onerror="this.onerror=null; this.src='/assets/freecase.svg';">
          </div>
          <div class="case-title">${c.title}</div>
          <div class="case-desc">${c.subtitle || ""}</div>
        </div>
        <button class="btn-gold" style="width:100%;" ${disabledAttr} onclick="event.stopPropagation(); openCaseSpin('${c.id}')">${btnLabel}</button>
      </div>
    `;
  }).join("");

  const activeCase = cases.find(c => c.id === selectedCaseId) || cases[0];
  const drops = getAllowedCaseDrops(activeCase);
  document.getElementById("dropsPreviewTitle").textContent = activeCase ? `Возможный дроп: ${activeCase.title}` : "Возможный дроп";
  document.getElementById("dropsPreviewChips").innerHTML = drops.map(d =>
    `<span class="drops-chip">${d.kind === "stars" ? (d.emoji || "⭐") : nftArt(d.id, d.emoji)} ${d.name} • ${d.value} ★</span>`
  ).join("");
}

async function openCaseSpin(caseId) {
  if (!state || isSpinning) return;
  const activeCase = (state.cases || []).find(c => c.id === caseId);
  if (!activeCase) return;
  const isFree = Boolean(activeCase.is_daily || activeCase.id === "free_daily");
  if (!isFree && (state.user.stars || 0) < activeCase.price) {
    notify(`Недостаточно звёзд! Нужно ${activeCase.price} ★`);
    return;
  }

  isSpinning = true;
  const res = await fetch("/api/open_case", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: tgUser.id, case_id: caseId })
  });
  const data = await res.json();
  if (!res.ok) {
    isSpinning = false;
    notify(data.error || "Ошибка открытия");
    return;
  }

  const won = data.won;
  const pool = isFree ? (activeCase.spinner_props || []) : getAllowedCaseDrops(activeCase);
  const candidates = pool.length ? pool : [won];

  const card = document.getElementById("inlineCaseSpinnerCard");
  const row = document.getElementById("inlineSpinnerRow");
  const titleEl = document.getElementById("inlineSpinnerTitle");
  const resEl = document.getElementById("inlineSpinnerResult");

  card.style.display = "block";
  card.scrollIntoView({ behavior: "smooth", block: "nearest" });
  titleEl.textContent = activeCase.title;
  resEl.textContent = "Крутим барабан...";

  const winIdx = 30;
  const total = 40;
  row.style.transition = "none";
  row.style.transform = "translateX(0px)";

  let cells = "";
  for (let i = 0; i < total; i++) {
    const it = i === winIdx ? won : candidates[Math.floor(Math.random() * candidates.length)];
    const iconHtml = it.kind === "stars"
      ? `<span style="font-size:26px;">${it.emoji || "⭐"}</span>`
      : nftArt(it.id, it.emoji);
    const subLabel = it.kind === "stars" ? `+${it.value} ★` : `${it.value} ★`;
    cells += `<div class="strip-cell">${iconHtml}<span style="font-weight:700;font-size:10px;margin-top:3px;">${it.name}</span><span style="color:var(--gold);font-size:10px;">${subLabel}</span></div>`;
  }
  row.innerHTML = cells;

  const wrapW = row.parentElement.clientWidth || 320;
  const targetX = Math.max(0, winIdx * 104 - (wrapW / 2 - 52));
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      row.style.transition = "transform 2.9s cubic-bezier(0.12, 0.82, 0.2, 1)";
      row.style.transform = `translateX(-${targetX}px)`;
    });
  });

  setTimeout(() => {
    state = data.state;
    isSpinning = false;
    renderUI();
    resEl.textContent = isFree
      ? `Выпало: +${won.value} ★ (ежедневный кейс)`
      : (won.kind === "stars" ? `Выпало: +${won.value} ★` : `Выпало: ${won.emoji || "🎁"} ${won.name} (${won.value} ★)`);
  }, 3000);
}

function renderUpgradeView() {
  if (!state) return;
  const stored = (state.inventory || []).filter(x => x.status !== "withdrawing");
  const catalog = (state.catalog || []).slice().sort((a, b) => a.value - b.value);

  if (!stored.some(x => x.uid === selectedUpgradeSourceUid)) {
    selectedUpgradeSourceUid = stored[0] ? stored[0].uid : null;
  }
  const src = stored.find(x => x.uid === selectedUpgradeSourceUid) || null;
  const validTargets = src ? catalog.filter(t => t.value > src.value) : catalog;
  if (!validTargets.some(t => t.id === selectedUpgradeTargetId)) {
    selectedUpgradeTargetId = validTargets[0] ? validTargets[0].id : null;
  }
  const tgt = validTargets.find(t => t.id === selectedUpgradeTargetId) || null;

  document.getElementById("upgradeSourceList").innerHTML = stored.length
    ? stored.map(it => `
        <div class="target-chip ${it.uid === selectedUpgradeSourceUid ? "selected" : ""}" onclick="selectedUpgradeSourceUid='${it.uid}'; renderUpgradeView();">
          <div>${nftArt(it.item_id, it.emoji)}</div>
          <div style="font-size:11px;font-weight:800;">${it.name}</div>
          <div style="font-size:10px;color:var(--gold);">${it.value} ★</div>
        </div>
      `).join("")
    : `<div style="color:var(--muted);font-size:12px;">Нет доступных NFT для апгрейда</div>`;

  document.getElementById("upgradeTargetList").innerHTML = validTargets.map(it => `
    <div class="target-chip ${it.id === selectedUpgradeTargetId ? "selected" : ""}" onclick="selectedUpgradeTargetId='${it.id}'; renderUpgradeView();">
      <div>${nftArt(it.id, it.emoji)}</div>
      <div style="font-size:11px;font-weight:800;">${it.name}</div>
      <div style="font-size:10px;color:var(--gold);">${it.value} ★</div>
    </div>
  `).join("");

  const chance = (src && tgt) ? Math.max(5, Math.min(85, (src.value / tgt.value) * 95)) : 0;
  document.getElementById("upgRing").style.setProperty("--pct", chance + "%");
  document.getElementById("upgTargetEmoji").innerHTML = tgt ? nftArt(tgt.id, tgt.emoji) : "🎁";
  document.getElementById("upgTargetName").textContent = tgt ? tgt.name : "Цель";
  document.getElementById("upgChanceText").textContent = chance.toFixed(1) + "%";
  document.getElementById("upgradeBtn").disabled = !(src && tgt) || isUpgrading;
}

async function runUpgrade() {
  if (isUpgrading || !selectedUpgradeSourceUid || !selectedUpgradeTargetId) return;
  isUpgrading = true;
  document.getElementById("upgradeBtn").disabled = true;
  document.getElementById("upgradeResult").textContent = "Крутим...";

  const res = await fetch("/api/upgrade", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: tgUser.id,
      source_uid: selectedUpgradeSourceUid,
      target_id: selectedUpgradeTargetId
    })
  });
  const data = await res.json();
  if (!res.ok) {
    isUpgrading = false;
    notify(data.error || "Ошибка апгрейда");
    renderUpgradeView();
    return;
  }

  const ring = document.getElementById("upgRing");
  const deg = (data.success ? 35 : 215) + 720;
  ring.style.transition = "transform 2.2s cubic-bezier(0.16, 0.88, 0.24, 1)";
  ring.style.transform = `rotate(${deg}deg)`;

  setTimeout(() => {
    state = data.state;
    isUpgrading = false;
    ring.style.transition = "none";
    ring.style.transform = "rotate(0deg)";
    document.getElementById("upgradeResult").textContent = data.success
      ? `🎉 Успех! Получен ${data.target.name}`
      : "❌ Неудачно, предмет сгорел";
    renderUI();
  }, 2250);
}

function renderShopView() {
  if (!state) return;
  const items = state.shop_items || state.catalog || [];
  document.getElementById("shopGrid").innerHTML = items.map(it => `
    <div class="inv-card">
      <div>
        <div class="inv-emoji">${nftArt(it.id, it.emoji)}</div>
        <div class="inv-name">${it.name}</div>
        <div class="inv-val">${it.value} ★</div>
      </div>
      <button class="btn-purple" style="padding:7px;font-size:11px;" onclick="buyShopItem('${it.id}')">Купить</button>
    </div>
  `).join("");
}

async function buyShopItem(itemId) {
  const res = await fetch("/api/buy_shop", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: tgUser.id, item_id: itemId })
  });
  const data = await res.json();
  if (!res.ok) { notify(data.error || "Ошибка покупки"); return; }
  state = data.state;
  renderUI();
  notify(`Куплено: ${data.bought.name}`);
}

async function sellItem(uid) {
  const res = await fetch("/api/sell", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: tgUser.id, item_uid: uid })
  });
  const data = await res.json();
  if (!res.ok) { notify(data.error || "Ошибка продажи"); return; }
  state = data.state;
  renderUI();
  notify(`Продано за +${data.sold_stars} ★`);
}

async function withdrawItem(uid) {
  const res = await fetch("/api/withdraw", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: tgUser.id, item_uid: uid })
  });
  const data = await res.json();
  if (!res.ok) { notify(data.error || "Ошибка вывода"); return; }
  state = data.state;
  renderUI();
  notify("Поставлено на 7-дневный вывод");
}

async function activatePromo() {
  const code = document.getElementById("promoInput").value.trim();
  if (!code) return;
  const res = await fetch("/api/promo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: tgUser.id, code })
  });
  const data = await res.json();
  if (!res.ok) { notify(data.error || "Ошибка промокода"); return; }
  state = data.state;
  document.getElementById("promoInput").value = "";
  renderUI();
  notify(`Промокод активирован: +${data.bonus} ★`);
}

async function claimActivity() {
  const res = await fetch("/api/claim_activity", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: tgUser.id })
  });
  const data = await res.json();
  if (!res.ok) { notify(data.error || "Ошибка"); return; }
  state = data.state;
  renderUI();
  notify(`Получено +${data.bonus} ★`);
}

function copyRefLink() {
  const txt = document.getElementById("refLinkText").textContent;
  navigator.clipboard?.writeText(txt);
  notify("Ссылка скопирована");
}

function openDepositModal() { document.getElementById("depositModal").classList.add("open"); }
function closeDepositModal() { document.getElementById("depositModal").classList.remove("open"); }
function setDepAmt(v) { document.getElementById("depositAmountInput").value = v; }

async function createStarsInvoice() {
  const amount = parseInt(document.getElementById("depositAmountInput").value || "0", 10);
  if (amount < 50) { notify("Минимум 50 ★"); return; }
  const res = await fetch("/api/create_invoice", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: tgUser.id, amount })
  });
  const data = await res.json();
  if (!res.ok) { notify(data.error || "Ошибка счёта"); return; }
  closeDepositModal();
  if (tg && tg.openInvoice) {
    tg.openInvoice(data.invoice_link, status => {
      if (status === "paid") { setTimeout(loadState, 1200); notify("Оплата прошла!"); }
    });
  } else {
    window.open(data.invoice_link, "_blank");
  }
}

loadState();
</script>
</body>
</html>
"""

bot_code = Path("bot.py").read_text(encoding="utf-8") if Path("bot.py").exists() else None
if not bot_code:
    # Fallback minimal reference if not present in cwd
    bot_code = "# See bot.py in previous turn\n"

Path("webapp/index.html").write_text(full_html, encoding="utf-8")

zip_name = "UpgraderGiftGame-bundle-v2.zip"
with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("bot.py", bot_code)
    zf.writestr("webapp/index.html", full_html)
    assets_dir = Path("webapp/assets")
    if assets_dir.exists():
        for p in sorted(assets_dir.iterdir()):
            if p.is_file():
                zf.write(p, f"webapp/assets/{p.name}")

print("Created", zip_name)
