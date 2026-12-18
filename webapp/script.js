const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
}

const user = tg?.initDataUnsafe?.user || {
  id: 5125109958,
  username: "huylop",
  first_name: "T1moshckA",
};

const CASE_ASSETS = {
  free_daily: "/assets/freecase.png",
  nft_gold: "/assets/casenft.webp",
  case_5050: "/assets/case5050.webp",
  random_box: "/assets/caserandom.png",
};

let state = null;
let currentView = "craft";
let currentSub = "inv";
let craftUids = [];
let activeCase = null;
let spinning = false;
let invExpanded = false;
let shakeTimer = null;

const el = (id) => document.getElementById(id);

function showToast(content, title, desc, options = {}) {
  const { isNftTopDrop = false } = options;
  const box = el("toastBox");
  const iconEl = el("toastIcon");
  if (shakeTimer) { clearTimeout(shakeTimer); shakeTimer = null; }
  box.classList.toggle("top-drop", Boolean(isNftTopDrop));
  iconEl.classList.remove("shake-2s");
  if (typeof content === "object" && content !== null) {
    iconEl.innerHTML = mediaHtml(content, 76);
    attachImgFallbacks(iconEl);
  } else {
    iconEl.textContent = content || "🎁";
  }
  el("toastTitle").textContent = title;
  el("toastDesc").textContent = desc;
  el("toast").classList.add("show");
  if (isNftTopDrop) {
    void iconEl.offsetWidth;
    iconEl.classList.add("shake-2s");
    shakeTimer = setTimeout(() => iconEl.classList.remove("shake-2s"), 2000);
  }
}

el("toastOk").onclick = () => {
  if (shakeTimer) { clearTimeout(shakeTimer); shakeTimer = null; }
  el("toastIcon").classList.remove("shake-2s");
  el("toastBox").classList.remove("top-drop");
  el("toast").classList.remove("show");
};

function safeEmoji(item) { return item?.id === "heart_box" ? "❤️" : (item?.emoji || "🎁"); }

function mediaHtml(item, size = 34) {
  const fb = safeEmoji(item);
  if (item && item.image) {
    return `<img src="${item.image}" alt="${item.name || ""}" style="width:${size}px;height:${size}px;object-fit:cover;border-radius:10px;" data-fallback="${fb}" />`;
  }
  return fb;
}

function attachImgFallbacks(root) {
  if (!root) return;
  root.querySelectorAll("img[data-fallback]").forEach((img) => {
    img.addEventListener("error", () => {
      const span = document.createElement("span");
      span.textContent = img.dataset.fallback || "🎁";
      img.replaceWith(span);
    }, { once: true });
  });
}

function setView(v) {
  currentView = v;
  document.querySelectorAll(".view").forEach((node) => node.classList.toggle("active", node.id === `view-${v}`));
  document.querySelectorAll(".nav-btn").forEach((btn) => btn.classList.toggle("active", btn.dataset.view === v));
}

document.querySelectorAll(".nav-btn").forEach((b) => (b.onclick = () => setView(b.dataset.view)));
el("hdrProfileBtn").onclick = () => setView("profile");
el("hdrPlusBtn").onclick = () => el("depositModal").classList.add("open");
el("closeDepositBtn").onclick = () => el("depositModal").classList.remove("open");

document.querySelectorAll(".dep-preset").forEach((b) => { b.onclick = () => { el("depCustomInp").value = b.dataset.amt; }; });

async function payStars(amount) {
  const amt = Math.max(30, Number(amount || 30));
  const r = await fetch("/api/create_invoice", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: user.id, amount: amt }),
  });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Пополнение", d.error || "Минимум 30 ⭐");
  el("depositModal").classList.remove("open");
  if (tg?.openInvoice) tg.openInvoice(d.invoice_link, (st) => { if (st === "paid") setTimeout(loadState, 800); });
  else window.open(d.invoice_link, "_blank");
}

el("depPayBtn").onclick = () => payStars(el("depCustomInp").value);

async function loadState() {
  const r = await fetch(`/api/state?user_id=${user.id}&username=${encodeURIComponent(user.username || "")}&first_name=${encodeURIComponent(user.first_name || "")}`);
  state = await r.json();
  renderAll();
}

function renderCraftSlots(stored) {
  const map = new Map(stored.map((it) => [it.uid, it]));
  craftUids = craftUids.filter((uid) => map.has(uid)).slice(0, 9);
  let totalValue = 0;
  const grid = el("craftSlotsGrid");
  grid.innerHTML = Array.from({ length: 9 }, (_, i) => {
    const uid = craftUids[i];
    const it = uid ? map.get(uid) : null;
    if (it) totalValue += Number(it.value || 0);
    if (!it) {
      return `<div class="craft-slot" onclick="focusCraftInv()"><span class="craft-slot-num">${i + 1}</span><div style="font-size:20px;opacity:0.55;">＋</div><div style="font-size:10px;color:var(--muted);margin-top:2px;">Пусто</div></div>`;
    }
    return `<div class="craft-slot filled" onclick="removeCraftUid('${it.uid}')"><span class="craft-slot-num">${i + 1}</span><div style="font-size:34px;line-height:1;">${mediaHtml(it, 42)}</div><div style="font-size:10px;font-weight:800;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%;">${it.name}</div><div style="font-size:10px;color:#facc15;">${it.value} ⭐</div></div>`;
  }).join("");
  attachImgFallbacks(grid);
  el("craftCount").textContent = `${craftUids.length} / 9 (мин. 3)`;
  el("craftDepositVal").textContent = `${totalValue} ⭐`;
  el("runCraftBtn").disabled = spinning || craftUids.length < 3;
}

window.focusCraftInv = () => { currentSub = "inv"; renderSubtab(); el("subContent")?.scrollIntoView({ behavior: "smooth", block: "nearest" }); };
window.removeCraftUid = (uid) => { if (!spinning) { craftUids = craftUids.filter((x) => x !== uid); renderAll(); } };
el("clearCraftBtn").onclick = () => { if (!spinning) { craftUids = []; renderAll(); } };

el("runCraftBtn").onclick = async () => {
  if (spinning || craftUids.length < 3) return;
  spinning = true;
  el("runCraftBtn").disabled = true;
  try {
    const r = await fetch("/api/craft", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: user.id, item_uids: craftUids }),
    });
    const d = await r.json();
    if (!r.ok) return showToast("⚠️", "Крафт", d.error || "Ошибка");
    craftUids = [];
    state = d.state;
    renderAll();
    const won = d.won;
    const isTop = Boolean(d.is_top_drop || won.value >= Number(d.total_value || 0));
    const rangeTxt = d.min_floor ? ` • от ${d.min_floor} ⭐` : "";
    showToast(won, isTop ? "ТОП КРАФТ" : "КРАФТ ГОТОВ", `Депозит: ${d.total_value} ⭐ → ${won.name} (${won.value} ⭐)${rangeTxt}`, { isNftTopDrop: isTop });
  } finally {
    spinning = false;
    renderCraftSlots((state?.inventory || []).filter((i) => i.status === "stored"));
  }
};

function renderAll() {
  if (!state) return;
  const u = state.user;
  el("balVal").textContent = u.stars;
  el("caseBal").textContent = u.stars;
  el("ugStars").textContent = u.stars;
  el("ugRefs").textContent = u.referrals ?? 0;
  el("ugName").textContent = u.first_name || "Игрок";
  el("ugHandle").textContent = `@${u.username || "player"}`;
  el("ugId").textContent = `ID: ${u.id}`;
  el("ugRefInp").value = u.referral_link || "";
  el("ugDepVal").textContent = u.deposited_stars ?? 0;
  el("ugMinDepVal").textContent = u.min_deposit ?? 30;
  const avatar = el("ugAvatar");
  if (user?.photo_url) avatar.innerHTML = `<img src="${user.photo_url}" alt="avatar" style="width:100%;height:100%;object-fit:cover;" />`;
  else avatar.textContent = (u.first_name || "T")[0].toUpperCase();
  el("actPct").textContent = `${u.activity_progress}%`;
  el("actFill").style.width = `${u.activity_progress}%`;
  el("claimActBtn").textContent = u.activity_claimed ? "Получено ✓" : "Забрать +10 ⭐";
  const stored = (state.inventory || []).filter((i) => i.status === "stored");
  el("subInvBtn").textContent = `Инвентарь (${stored.length})`;
  el("profInvTitle").textContent = `📦 Инвентарь (${state.inventory.length})`;
  el("profInvHint").textContent = invExpanded ? "Скрыть ⌃" : (state.inventory.length ? "Открыть ⌄" : "Пусто ⌄");
  renderCraftSlots(stored);
  renderSubtab();
  renderCases();
  renderProfileInventory();
}

function renderSubtab() {
  document.querySelectorAll(".subtab").forEach((b) => b.classList.toggle("active", b.dataset.sub === currentSub));
  const stored = (state.inventory || []).filter((i) => i.status === "stored");
  const shop = state.shop_items || [];
  const subContent = el("subContent");
  if (currentSub === "inv") {
    if (!stored.length) {
      subContent.innerHTML = `<div style="text-align:center;color:var(--muted);font-size:13px;padding:10px;">Инвентарь пуст — откройте кейс или купите подарок в магазине</div>`;
      return;
    }
    subContent.innerHTML = `<div class="grid-3">` + stored.map((it) => {
      const inCraft = craftUids.includes(it.uid);
      return `<div class="art-card ${inCraft ? "selected" : ""}" onclick="toggleCraftUid('${it.uid}')"><div class="art-img">${mediaHtml(it, 52)}</div><div style="font-size:11px;font-weight:800;">${it.name}</div><div style="font-size:11px;color:#facc15;">${it.value} ⭐</div></div>`;
    }).join("") + `</div>`;
  } else {
    subContent.innerHTML = `<div class="grid-3">` + shop.map((t) => `<div class="art-card" onclick="buyShop('${t.id}')"><div class="art-img">${mediaHtml(t, 52)}</div><div style="font-size:11px;font-weight:800;">${t.name}</div><div style="font-size:11px;color:#4ade80;">Купить ${t.value} ⭐</div></div>`).join("") + `</div>`;
  }
  attachImgFallbacks(subContent);
}

window.toggleCraftUid = (uid) => {
  if (spinning) return;
  if (craftUids.includes(uid)) craftUids = craftUids.filter((x) => x !== uid);
  else {
    if (craftUids.length >= 9) return showToast("⚠️", "Крафт", "Максимум 9 слотов");
    craftUids.push(uid);
  }
  renderAll();
};

window.buyShop = async (id) => {
  const r = await fetch("/api/buy_item", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id, item_id: id }) });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Магазин", d.error || "Ошибка");
  state = d.state; renderAll(); showToast(d.item, "Куплено", `${d.item.name} добавлен в инвентарь`, { isNftTopDrop: true });
};

document.querySelectorAll(".subtab").forEach((b) => (b.onclick = () => { currentSub = b.dataset.sub; renderSubtab(); }));

el("claimActBtn").onclick = async () => {
  const r = await fetch("/api/claim_activity", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id }) });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Бонус", d.error || "Недоступно");
  state = d.state; renderAll(); showToast("⭐", "Бонус получен", "+10 ⭐ на баланс");
};

function renderCases() {
  const grid = el("casesGrid");
  const cases = state?.cases || [];
  grid.innerHTML = cases.map((c) => {
    const src = CASE_ASSETS[c.id] || c.image || "";
    return `<div class="art-card" onclick="openCase('${c.id}')"><div class="case-art-img"><img src="${src}" alt="${c.title || "Case"}" loading="lazy" /></div><div style="font-size:12px;font-weight:800;">${c.title}</div><div style="font-size:11px;color:#93c5fd;margin-top:3px;">${c.badge}</div></div>`;
  }).join("");
  grid.querySelectorAll("img").forEach((img) => {
    img.addEventListener("error", () => { if (img.parentElement) img.parentElement.innerHTML = `<span style="font-size:42px;">🎁</span>`; }, { once: true });
  });
}

window.openCase = (id) => {
  activeCase = (state.cases || []).find((c) => c.id === id);
  if (!activeCase) return;
  el("caseModalTitle").textContent = activeCase.title;
  el("openCaseBtn").textContent = activeCase.price === 0 ? "ОТКРЫТЬ БЕСПЛАТНО" : `ОТКРЫТЬ ЗА ${activeCase.price} ⭐`;
  const rTrack = el("rTrack");
  rTrack.style.transition = "none"; rTrack.style.transform = "translateX(0px)";
  const pool = activeCase.drops || [];
  rTrack.innerHTML = Array.from({ length: 42 }, (_, i) => `<div class="r-card">${mediaHtml(pool[i % pool.length], 76)}</div>`).join("");
  attachImgFallbacks(rTrack);
  const dropsGrid = el("caseDropsGrid");
  dropsGrid.innerHTML = [...pool].sort((a, b) => b.value - a.value).map((d) => `<div class="art-card"><div class="art-img">${mediaHtml(d, 52)}</div><div style="font-size:10px;font-weight:800;">${d.name}</div><div style="font-size:11px;color:#facc15;">${d.value} ⭐</div></div>`).join("");
  attachImgFallbacks(dropsGrid);
  el("caseModal").classList.add("open");
};

el("closeCaseBtn").onclick = () => { if (!spinning) el("caseModal").classList.remove("open"); };

el("openCaseBtn").onclick = async () => {
  if (spinning || !activeCase) return;
  spinning = true; el("openCaseBtn").disabled = true;
  try {
    const r = await fetch("/api/open_case", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id, case_id: activeCase.id }) });
    const d = await r.json();
    if (!r.ok) return showToast("⚠️", "Кейс", d.error || "Ошибка");
    const pool = activeCase.drops || [];
    const winIdx = 32;
    const won = d.won || { emoji: "💨", name: "НИЧЕГО", value: 0, kind: "none" };
    const list = Array.from({ length: 42 }, (_, i) => (i === winIdx ? won : pool[Math.floor(Math.random() * pool.length)]));
    const rTrack = el("rTrack");
    rTrack.style.transition = "none"; rTrack.style.transform = "translateX(0px)";
    rTrack.innerHTML = list.map((it) => `<div class="r-card">${mediaHtml(it, 76)}</div>`).join("");
    attachImgFallbacks(rTrack);
    const offset = -(winIdx * 114 + 52);
    requestAnimationFrame(() => {
      rTrack.style.transition = "transform 3.6s cubic-bezier(0.12, 0.85, 0.16, 1)";
      rTrack.style.transform = `translateX(${offset}px)`;
    });
    await new Promise((res) => setTimeout(res, 3750));
    state = d.state; renderAll();
    const extra = d.easter_egg ? `\n${d.easter_egg}` : "";
    const isNft = won.kind === "nft";
    const desc = d.no_drop ? "В этом кейсе дроп отключён" : (won.kind === "stars" ? `+${won.value} ⭐` : `Ценность: ${won.value} ⭐`);
    showToast(isNft ? won : safeEmoji(won), won.name, desc + extra, { isNftTopDrop: isNft });
  } finally { spinning = false; el("openCaseBtn").disabled = false; }
};

el("ugPromoBtn").onclick = async () => {
  const code = el("ugPromoInp").value.trim();
  const r = await fetch("/api/redeem_promo", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id, code }) });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Промокод", d.error || "Ошибка");
  el("ugPromoInp").value = ""; state = d.state; renderAll(); showToast("🎉", "Активировано", `+${d.reward} ⭐`);
};

el("ugCopyRefBtn").onclick = () => { navigator.clipboard?.writeText(el("ugRefInp").value); showToast("📋", "Скопировано", "Реферальная ссылка скопирована"); };
el("ugShareRefBtn").onclick = () => {
  const url = encodeURIComponent(el("ugRefInp").value);
  const shareUrl = `https://t.me/share/url?url=${url}&text=${encodeURIComponent("Залетай в UPGRADERGIFT!")}`;
  if (tg?.openTelegramLink) tg.openTelegramLink(shareUrl);
  else window.open(shareUrl, "_blank");
};

el("ugCheckRefsBtn").onclick = async () => {
  const r = await fetch("/api/check_referrals", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id }) });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Рефералы", d.error || "Ошибка");
  state = d.state; renderAll(); showToast("🎁", "Награды за друзей", d.message || `Рефералов: ${state.user.referrals}`);
};

document.querySelectorAll(".ug-quick-btn:not(.dep-preset)").forEach((b) => { b.onclick = () => payStars(b.dataset.amt); });
el("profInvToggle").onclick = () => { invExpanded = !invExpanded; renderProfileInventory(); };

function renderProfileInventory() {
  const listEl = el("profInvList");
  el("profInvHint").textContent = invExpanded ? "Скрыть ⌃" : (state.inventory.length ? "Открыть ⌄" : "Пусто ⌄");
  if (!invExpanded) { listEl.innerHTML = ""; return; }
  if (!state.inventory.length) { listEl.innerHTML = `<div style="color:var(--muted);font-size:12px;">Пусто</div>`; return; }
  listEl.innerHTML = `<div class="grid-3">` + state.inventory.map((it) => `
    <div class="art-card">
      <div class="art-img">${mediaHtml(it, 52)}</div>
      <div style="font-size:10px;font-weight:800;">${it.name}</div>
      <div style="font-size:10px;color:#facc15;">${it.value} ⭐</div>
      ${it.status === "stored"
        ? `<div style="display:flex;gap:4px;margin-top:6px;"><button class="preset-btn" style="flex:1;" onclick="sellInv('${it.uid}')">Продать</button><button class="preset-btn" style="flex:1;" onclick="wdInv('${it.uid}')">Вывод</button></div>`
        : `<div style="font-size:10px;color:#fbbf24;margin-top:6px;">Вывод (~${Math.ceil((it.remaining_seconds || 0) / 3600)}ч)</div>`}
    </div>`).join("") + `</div>`;
  attachImgFallbacks(listEl);
}

window.sellInv = async (uid) => {
  const r = await fetch("/api/sell_item", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id, item_uid: uid }) });
  const d = await r.json();
  if (r.ok) { state = d.state; renderAll(); showToast("⭐", "Продано", `+${d.sold_stars} ⭐`); }
};

window.wdInv = async (uid) => {
  const r = await fetch("/api/withdraw_item", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id, item_uid: uid }) });
  const d = await r.json();
  if (r.ok) { state = d.state; renderAll(); showToast("📦", "Вывод", "Поставлено в очередь (7 дней)"); }
};

loadState();
