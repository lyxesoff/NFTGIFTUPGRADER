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
  random_box: "/assets/caserandom.png",
};

let state = null;
let currentView = "upgrade";
let currentSub = "inv";
let selectedInvUid = "";
let selectedTargetId = "cake";
let activeCase = null;
let spinning = false;
let invExpanded = false;

const el = (id) => document.getElementById(id);

const showToast = (icon, title, desc) => {
  el("toastIcon").textContent = icon;
  el("toastTitle").textContent = title;
  el("toastDesc").textContent = desc;
  el("toast").classList.add("show");
};

el("toastOk").onclick = () => el("toast").classList.remove("show");

function safeEmoji(item) {
  if (item?.id === "heart_box") return "❤️";
  return item?.emoji || "🎁";
}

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
el("chooseShopBtn").onclick = () => {
  currentSub = "shop";
  renderSubtab();
};

document.querySelectorAll(".dep-preset").forEach((b) => {
  b.onclick = () => {
    el("depCustomInp").value = b.dataset.amt;
  };
});

async function payStars(amount) {
  const amt = Math.max(30, Number(amount || 30));
  const r = await fetch("/api/create_invoice", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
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
  const r = await fetch(
    `/api/state?user_id=${user.id}&username=${encodeURIComponent(user.username || "")}&first_name=${encodeURIComponent(user.first_name || "")}`
  );
  state = await r.json();
  renderAll();
}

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

  const navAdmin = el("navAdminBtn");
  const bottomNav = el("bottomNav");
  if (u.is_admin) {
    navAdmin.style.display = "block";
    bottomNav.classList.add("has-admin");
  } else {
    navAdmin.style.display = "none";
    bottomNav.classList.remove("has-admin");
  }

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

  const selItem = stored.find((i) => i.uid === selectedInvUid) || null;
  el("leftSlotLabel").textContent = selItem ? `${selItem.name} (${selItem.value} ⭐)` : "Инвентарь пуст";

  const target = (state.shop_items || []).find((t) => t.id === selectedTargetId) || state.shop_items?.[0];
  if (target) {
    selectedTargetId = target.id;
    el("rightSlotArt").innerHTML = mediaHtml(target, 42);
    attachImgFallbacks(el("rightSlotArt"));
    el("rightSlotName").textContent = target.name;
    el("rightSlotVal").textContent = `${target.value} ⭐`;
  }

  const baseVal = selItem ? selItem.value : 0;
  const pct = baseVal > 0 && target ? Math.max(5, Math.min(85, (baseVal / target.value) * 78)) : 0;
  el("ringBg").style.setProperty("--pct", `${pct}%`);
  el("ringPct").textContent = `${pct.toFixed(2)}%`;
  el("ringSub").textContent = selItem ? `Ставка ${baseVal} ⭐` : "Нет предмета";

  renderSubtab();
  renderCases();
  renderProfileInventory();
  renderAdmin();
}

function renderAdmin() {
  if (!state?.user?.is_admin) return;
  el("admTechBtn").textContent = state.maintenance ? "ON" : "OFF";
  el("admPromoList").innerHTML = (state.admin_promos || [])
    .map((p) => `<div class="promo-chip"><b>${p.code}</b><span>+${p.reward} ⭐ • ${p.uses}/${p.max_uses}</span></div>`)
    .join("");
}

el("admGiveBtn").onclick = async () => {
  const targetId = Number(el("admTargetInp").value || user.id);
  const amount = Number(el("admAmountInp").value || 0);
  const r = await fetch("/api/admin/give", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ admin_id: user.id, target_id: targetId, amount }),
  });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Админ", d.error || "Ошибка");
  state = d.state;
  renderAll();
  showToast("⭐", "Выдано", `+${amount} ⭐`);
};

el("admPromoBtn").onclick = async () => {
  const code = el("admPromoCodeInp").value.trim().toUpperCase();
  const reward = Number(el("admPromoRewardInp").value || 0);
  const maxUses = Number(el("admPromoMaxInp").value || 100);
  const r = await fetch("/api/admin/promo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ admin_id: user.id, code, reward, max_uses: maxUses }),
  });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Промокод", d.error || "Ошибка");
  el("admPromoCodeInp").value = "";
  state = d.state;
  renderAll();
  showToast("🏷", "Создано", `Промокод ${d.code} (+${d.reward} ⭐)`);
};

el("admTechBtn").onclick = async () => {
  const nextVal = !state?.maintenance;
  const r = await fetch("/api/admin/tech", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ admin_id: user.id, enabled: nextVal }),
  });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Техработы", d.error || "Ошибка");
  state = d.state;
  renderAll();
  showToast("🛠", "Техработы", nextVal ? "Включено" : "Выключено");
};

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
    subContent.innerHTML = `<div class="grid-3">` + stored.map((it) => `
      <div class="art-card ${it.uid === selectedInvUid ? "selected" : ""}" onclick="pickInv('${it.uid}')">
        <div class="art-img">${mediaHtml(it, 52)}</div>
        <div style="font-size:11px;font-weight:800;">${it.name}</div>
        <div style="font-size:11px;color:#facc15;">${it.value} ⭐</div>
      </div>`).join("") + `</div>`;
  } else if (currentSub === "target") {
    subContent.innerHTML = `<div class="grid-3">` + shop.map((t) => `
      <div class="art-card ${t.id === selectedTargetId ? "selected" : ""}" onclick="pickTarget('${t.id}')">
        <div class="art-img">${mediaHtml(t, 52)}</div>
        <div style="font-size:11px;font-weight:800;">${t.name}</div>
        <div style="font-size:11px;color:#facc15;">${t.value} ⭐</div>
      </div>`).join("") + `</div>`;
  } else {
    subContent.innerHTML = `<div class="grid-3">` + shop.map((t) => `
      <div class="art-card" onclick="buyShop('${t.id}')">
        <div class="art-img">${mediaHtml(t, 52)}</div>
        <div style="font-size:11px;font-weight:800;">${t.name}</div>
        <div style="font-size:11px;color:#4ade80;">Купить ${t.value} ⭐</div>
      </div>`).join("") + `</div>`;
  }
  attachImgFallbacks(subContent);
}

window.pickInv = (uid) => { selectedInvUid = selectedInvUid === uid ? "" : uid; renderAll(); };
window.pickTarget = (id) => { selectedTargetId = id; renderAll(); };
window.buyShop = async (id) => {
  const r = await fetch("/api/buy_item", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: user.id, item_id: id }) });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Магазин", d.error || "Ошибка");
  state = d.state; renderAll(); showToast("🎁", "Куплено", `${d.item.name} добавлен в инвентарь`);
};

document.querySelectorAll(".subtab").forEach((b) => (b.onclick = () => { currentSub = b.dataset.sub; renderSubtab(); }));

document.querySelectorAll(".preset-btn").forEach((b) => {
  b.onclick = () => {
    document.querySelectorAll(".preset-btn").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    const shop = state?.shop_items || [];
    const stored = (state?.inventory || []).filter((i) => i.status === "stored");
    const base = stored.find((i) => i.uid === selectedInvUid)?.value || 100;
    if (b.dataset.mult && shop.length) {
      const goal = base * Number(b.dataset.mult);
      const closest = shop.reduce((a, c) => (Math.abs(c.value - goal) < Math.abs(a.value - goal) ? c : a), shop[0]);
      if (closest) selectedTargetId = closest.id;
    }
    renderAll();
  };
});

el("testSpinBtn").onclick = () => {
  if (spinning) return;
  spinning = true;
  const ringBg = el("ringBg");
  ringBg.style.transition = "transform 1.1s cubic-bezier(0.2, 0.85, 0.25, 1)";
  ringBg.style.transform = "rotate(720deg)";
  setTimeout(() => { ringBg.style.transition = "none"; ringBg.style.transform = "rotate(0deg)"; spinning = false; }, 1150);
};

el("runUpgradeBtn").onclick = async () => {
  const r = await fetch("/api/upgrade", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: user.id, target_id: selectedTargetId, item_uid: selectedInvUid, extra_stars: 0 }),
  });
  const d = await r.json();
  if (!r.ok) return showToast("⚠️", "Апгрейд", d.error || "Ошибка");
  selectedInvUid = ""; state = d.state; renderAll();
  if (d.won && d.item) showToast("🎉", "Успех!", `Вы получили ${d.item.name} (${d.chance}%)`);
  else showToast("💔", "Неудача", `Шанс был ${d.chance}%`);
};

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
    return `
      <div class="art-card" onclick="openCase('${c.id}')">
        <div class="case-art-img"><img src="${src}" alt="${c.title || "Case"}" loading="lazy" /></div>
        <div style="font-size:12px;font-weight:800;">${c.title}</div>
        <div style="font-size:11px;color:#93c5fd;margin-top:3px;">${c.badge}</div>
      </div>`;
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
  dropsGrid.innerHTML = [...pool].sort((a, b) => b.value - a.value).map((d) => `
    <div class="art-card">
      <div class="art-img">${mediaHtml(d, 52)}</div>
      <div style="font-size:10px;font-weight:800;">${d.name}</div>
      <div style="font-size:11px;color:#facc15;">${d.value} ⭐</div>
    </div>`).join("");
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
    const list = Array.from({ length: 42 }, (_, i) => (i === winIdx ? d.won : pool[Math.floor(Math.random() * pool.length)]));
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
    showToast(safeEmoji(d.won), d.won.name, (d.won.kind === "stars" ? `+${d.won.value} ⭐` : `Ценность: ${d.won.value} ⭐`) + extra);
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

document.querySelectorAll(".ug-quick-btn:not(.dep-preset)").forEach((b) => {
  b.onclick = () => payStars(b.dataset.amt);
});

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
        ? `<div style="display:flex;gap:4px;margin-top:6px;">
            <button class="preset-btn" style="flex:1;" onclick="sellInv('${it.uid}')">Продать</button>
            <button class="preset-btn" style="flex:1;" onclick="wdInv('${it.uid}')">Вывод</button>
           </div>`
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
