"use strict";
/* GAME ANK — app web ligera. Sin frameworks: páginas por pantalla,
   navegación inferior y reintentos para conexión mala. */
const view = document.getElementById("view");
const nav = document.getElementById("bottomnav");
const toastEl = document.getElementById("toast");
let account = null;
let characterId = Number(localStorage.getItem("game_ank_character") || 0) || null;
let battleLog = "";

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}
function toast(msg) {
  toastEl.textContent = msg;
  toastEl.hidden = false;
  clearTimeout(toastEl._t);
  toastEl._t = setTimeout(() => { toastEl.hidden = true; }, 4200);
}
async function api(path, options = {}, retries = 2) {
  const opts = {
    method: options.method || "GET",
    headers: { "X-Game-Ank": "1" },
    credentials: "same-origin"
  };
  if (options.body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(options.body);
  }
  let lastError;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const res = await fetch(path, opts);
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const err = new Error(data.error || "Algo falló. Inténtalo de nuevo.");
        err.status = res.status;
        throw err;
      }
      return data;
    } catch (err) {
      lastError = err;
      if (err.status) throw err;               // error del servidor: no reintentar
      if (attempt < retries) await new Promise(r => setTimeout(r, 900 * (attempt + 1)));
    }
  }
  throw new Error("Sin conexión. Revisa tus datos y vuelve a intentarlo.");
}
function loading(text = "Cargando…") {
  view.innerHTML = `<div class="card center"><span class="spin"></span> <span class="muted">${esc(text)}</span></div>`;
}
function fail(err) {
  if (err.status === 401) { renderLogin(); return; }
  view.innerHTML = `<div class="card center"><p>⚠️ ${esc(err.message)}</p>
    <div class="btnrow"><button class="primary" onclick="route()">Reintentar</button></div></div>`;
}
function bar(value, max, cls = "") {
  const pct = max > 0 ? Math.max(0, Math.min(100, value * 100 / max)) : 0;
  return `<div class="bar ${cls}"><i style="width:${pct}%"></i></div>`;
}
function character() {
  if (!account) return null;
  return account.characters.find(c => c.id === characterId) || account.characters[0] || null;
}
function setCharacter(id) {
  characterId = id;
  localStorage.setItem("game_ank_character", String(id));
}
function syncChrome(routeName) {
  const c = character();
  document.getElementById("top-character").innerHTML = c
    ? `${esc(c.display_name)} · Nv ${c.level}<br>🪙 ${c.gold} · ❤️ ${c.hp}/${c.max_hp}` : "";
  nav.hidden = !account;
  nav.querySelectorAll("button").forEach(b =>
    b.classList.toggle("active", b.dataset.route === routeName));
}
nav.addEventListener("click", e => {
  const btn = e.target.closest("button[data-route]");
  if (btn) location.hash = "#/" + btn.dataset.route;
});
window.go = route => { location.hash = "#/" + route; };

/* ---------- Entrada ---------- */
function renderLogin() {
  account = null;
  syncChrome("");
  view.innerHTML = `
    <div class="card center">
      <h1>⚔️ GAME ANK</h1>
      <p>El mismo mundo, tus mismos personajes, sin pasar por Telegram.</p>
      <p class="muted">1. Abre el bot en Telegram y envía <b>/app</b>.<br>
      2. Escribe aquí el código que te dé.</p>
      <input id="code" class="code" placeholder="XXXX-XXXX" autocomplete="one-time-code"
             autocapitalize="characters" maxlength="12">
      <div class="btnrow"><button class="primary" id="enter">Entrar al mundo</button></div>
      <p class="small muted">El código vale 10 minutos y solo sirve una vez.
      No necesitas contraseña nueva.</p>
    </div>`;
  const input = document.getElementById("code");
  const enter = async () => {
    const code = input.value.trim();
    if (!code) { toast("Escribe el código que te dio el bot."); return; }
    loading("Enlazando tu cuenta…");
    try {
      await api("/api/auth/link", { method: "POST", body: { code } }, 0);
      await loadAccount();
      location.hash = "#/inicio";
      route();
    } catch (err) {
      renderLogin();
      toast(err.message);
    }
  };
  document.getElementById("enter").onclick = enter;
  input.addEventListener("keydown", e => { if (e.key === "Enter") enter(); });
  input.focus();
}

async function loadAccount() {
  account = await api("/api/me");
  const c = character();
  if (c) setCharacter(c.id);
  return account;
}

/* ---------- Inicio / personajes ---------- */
async function pageInicio() {
  loading();
  await loadAccount();
  syncChrome("inicio");
  const c = character();
  if (!c) {
    view.innerHTML = `<div class="card center"><h1>Bienvenido a Alderyn</h1>
      <p>Todavía no tienes personaje en esta cuenta.</p>
      <div class="btnrow"><button class="primary" onclick="go('crear')">Crear personaje</button></div></div>`;
    return;
  }
  const detail = await api(`/api/characters/${c.id}`);
  const xpPct = detail.xp_next ? detail.xp : 0;
  view.innerHTML = `
    <div class="card">
      <div class="row"><div class="grow">
        <h1>${esc(detail.display_name)}</h1>
        <p class="muted">${detail.race_icon} ${esc(detail.race_name)} ·
          ${detail.class_icon} ${esc(detail.class_name)} · ${esc(detail.faction_name)}</p>
      </div><span class="chip gold">Nivel ${detail.level}</span></div>
      <p>❤️ ${detail.hp}/${detail.max_hp} <span class="muted small">(+${detail.regen_per_minute}/min fuera de combate)</span></p>
      ${bar(detail.hp, detail.max_hp)}
      <p>✨ XP ${detail.xp}/${detail.xp_next}</p>${bar(xpPct, detail.xp_next, "xp")}
      <p><span class="chip gold">🪙 ${detail.gold} oro</span>
         <span class="chip">⚔️ Ataque ${detail.attack}</span>
         <span class="chip">🛡️ Defensa ${detail.defense}</span></p>
      ${detail.battle ? `<div class="btnrow"><button class="primary" onclick="go('explorar')">
        ⚔️ Tienes un combate activo contra ${esc(detail.battle.enemy.name)}</button></div>` : ""}
    </div>
    <div class="grid">
      <div class="card tap" onclick="go('explorar')"><h3>⚔️ Explorar</h3><p class="muted small">Combate por turnos en tu región.</p></div>
      <div class="card tap" onclick="go('misiones')"><h3>📜 Misiones</h3><p class="muted small">Campaña y contrato diario.</p></div>
      <div class="card tap" onclick="go('mochila')"><h3>🎒 Mochila</h3><p class="muted small">Inventario, equipo y banco.</p></div>
      <div class="card tap" onclick="go('mercado')"><h3>🏪 Mercado</h3><p class="muted small">Compra y vende con otros jugadores.</p></div>
    </div>
    ${account.characters.length > 1 || true ? `
    <h2>Tus personajes</h2>
    ${account.characters.map(ch => `
      <div class="card ${ch.id === c.id ? "" : "tap"}" ${ch.id === c.id ? "" : `onclick="pickCharacter(${ch.id})"`}>
        <div class="row"><div class="grow"><b>${esc(ch.display_name)}</b>
          <div class="muted small">${ch.race_icon} ${esc(ch.race_name)} · ${ch.class_icon} ${esc(ch.class_name)}</div></div>
        <span class="chip">${ch.id === c.id ? "En juego" : "Nivel " + ch.level}</span></div>
      </div>`).join("")}
    <div class="btnrow"><button onclick="go('crear')">➕ Crear otro personaje</button></div>` : ""}
    <h2>Habilidades</h2>
    <div class="card">
      <p>✨ <b>${esc(detail.skill.name)}</b> <span class="muted small">(técnica básica)</span></p>
      ${detail.abilities.map(a => `<p>✨ <b>${esc(a.name)}</b>
        <span class="muted small">recarga ${a.cooldown} rondas${a.heal ? ` · ❤️ +${a.heal}` : ""}</span><br>
        <span class="small">${esc(a.description || "")}</span></p>`).join("")}
      ${detail.locked_abilities.map(a => `<p class="muted">🔒 ${esc(a.name)}
        <span class="small">· nivel ${a.unlock_level}</span></p>`).join("")}
    </div>`;
}
window.pickCharacter = id => { setCharacter(id); route(); };

/* ---------- Crear personaje ---------- */
async function pageCrear() {
  loading();
  const catalog = await api("/api/catalog/creation");
  syncChrome("inicio");
  view.innerHTML = `
    <h1>Crear personaje</h1>
    <div class="card">
      <label>Facción</label>
      <select id="faction">${catalog.factions.map(f =>
        `<option value="${f.id}">${f.icon} ${esc(f.name)} — ${esc(f.motto)}</option>`).join("")}</select>
      <label>Raza</label><select id="race"></select>
      <p id="race-desc" class="small muted"></p>
      <label>Clase</label><select id="cls"></select>
      <p id="cls-desc" class="small muted"></p>
      <label>Nombre</label>
      <input id="name" maxlength="20" placeholder="Nombre de tu héroe">
      <div class="btnrow"><button class="primary" id="create">Crear personaje</button>
      <button onclick="go('inicio')">Volver</button></div>
    </div>`;
  const factionEl = document.getElementById("faction");
  const raceEl = document.getElementById("race");
  const clsEl = document.getElementById("cls");
  const fillClasses = () => {
    const race = catalog.races[factionEl.value].find(r => r.id === raceEl.value);
    document.getElementById("race-desc").textContent =
      race ? `${race.description} ${race.talent}` : "";
    const classes = catalog.classes.filter(c => race && race.compatible_classes.includes(c.id));
    clsEl.innerHTML = classes.map(c =>
      `<option value="${c.id}">${c.icon} ${esc(c.name)} — ${esc(c.role)}</option>`).join("");
    fillClassDesc();
  };
  const fillClassDesc = () => {
    const cls = catalog.classes.find(c => c.id === clsEl.value);
    document.getElementById("cls-desc").textContent = cls ? cls.description : "";
  };
  const fillRaces = () => {
    raceEl.innerHTML = catalog.races[factionEl.value].map(r =>
      `<option value="${r.id}">${r.icon} ${esc(r.name)}</option>`).join("");
    fillClasses();
  };
  factionEl.onchange = fillRaces;
  raceEl.onchange = fillClasses;
  clsEl.onchange = fillClassDesc;
  fillRaces();
  document.getElementById("create").onclick = async () => {
    try {
      const created = await api("/api/characters", { method: "POST", body: {
        name: document.getElementById("name").value,
        faction_id: factionEl.value, race_id: raceEl.value, class_id: clsEl.value
      } }, 0);
      setCharacter(created.id);
      toast(`🎉 ${created.name} ha llegado a Alderyn.`);
      go("inicio");
    } catch (err) { toast(err.message); }
  };
}

/* ---------- Mochila / inventario ---------- */
function itemCard(item, actions) {
  const change = (item.attack_change !== undefined)
    ? `<span class="chip">⚔️ ${item.attack_change >= 0 ? "+" : ""}${item.attack_change}</span>
       <span class="chip">🛡️ ${item.defense_change >= 0 ? "+" : ""}${item.defense_change}</span>
       <span class="small muted">frente a ${esc(item.equipped_name)}</span>` : "";
  return `<details class="item">
    <summary><span>${item.rarity_icon || ""} <b class="rarity-${item.rarity}">${esc(item.name)}</b>
      ${item.quantity > 1 ? ` ×${item.quantity}` : ""}</span>
      <span class="muted small">${esc(item.slot_name || "")}</span></summary>
    <div class="body">
      ${item.art ? `<img class="art" src="${item.art}" alt="${esc(item.name)}" loading="lazy">` : ""}
      <p><span class="chip">${esc(item.rarity_name || "")}</span>
         <span class="chip">Nivel ${item.level}</span>
         <span class="chip">⚔️ +${item.attack}</span>
         <span class="chip">🛡️ +${item.defense}</span>
         <span class="chip gold">🪙 ${item.price}</span></p>
      <p>${change}</p>
      ${actions}
    </div>
  </details>`;
}
async function pageMochila() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/inventory`);
  syncChrome("mochila");
  view.innerHTML = `
    <h1>🎒 Mochila</h1>
    <p class="muted">${esc(data.character.display_name)} · 🪙 ${data.character.gold} oro.
    Toca un objeto para ver su ficha y compararlo con lo equipado.</p>
    ${data.items.length ? data.items.map(item => itemCard(item, `
      <div class="btnrow">
        <button class="primary" onclick="equipItem('${item.item_id}')">Equipar</button>
        <button onclick="sellItem('${item.item_id}', ${item.quantity}, ${item.price})">Vender</button>
        <button onclick="moveItem('${item.item_id}', true)">Al banco</button>
      </div>`)).join("") : `<div class="card center muted">Tu mochila está vacía.</div>`}
    <h2>🛡️ Equipo puesto</h2>
    <div class="card">
      ${data.equipment.map(slot => `<div class="slot">
        <span class="muted">${esc(slot.slot_name)}</span>
        ${slot.item ? `<span class="grow" style="text-align:right">
            <b class="rarity-${slot.item.rarity}">${esc(slot.item.name)}</b>
            <span class="small muted">⚔️+${slot.item.attack} 🛡️+${slot.item.defense}</span></span>
          <button onclick="unequipItem('${slot.slot}')">Quitar</button>`
        : `<span class="muted">— vacío —</span>`}
      </div>`).join("")}
    </div>
    <h2>🏦 Banco</h2>
    ${data.bank.length ? data.bank.map(item => itemCard(item, `
      <div class="btnrow"><button class="primary" onclick="moveItem('${item.item_id}', false)">A la mochila</button></div>`)).join("")
      : `<div class="card center muted">El banco está vacío.</div>`}`;
}
window.equipItem = async itemId => {
  try {
    await api(`/api/characters/${character().id}/equip`,
      { method: "POST", body: { item_id: itemId } }, 0);
    toast("Objeto equipado.");
    route();
  } catch (err) { toast(err.message); }
};
window.unequipItem = async slot => {
  try {
    await api(`/api/characters/${character().id}/unequip`,
      { method: "POST", body: { slot } }, 0);
    route();
  } catch (err) { toast(err.message); }
};
window.moveItem = async (itemId, toBank) => {
  try {
    await api(`/api/characters/${character().id}/move-item`,
      { method: "POST", body: { item_id: itemId, quantity: 1, to_bank: toBank } }, 0);
    route();
  } catch (err) { toast(err.message); }
};
window.sellItem = async (itemId, owned, suggested) => {
  const quantity = Number(prompt(`¿Cuántos vendes? Tienes ${owned}.`, "1"));
  if (!quantity) return;
  const price = Number(prompt("Precio total en oro (comisión 5%):", String(suggested * quantity)));
  if (!price) return;
  try {
    const res = await api(`/api/characters/${character().id}/market/sell`,
      { method: "POST", body: { item_id: itemId, quantity, price } }, 0);
    toast(res.message);
    go("mercado");
  } catch (err) { toast(err.message); }
};

/* ---------- Explorar / combate ---------- */
async function pageExplorar() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/explore`);
  syncChrome("explorar");
  if (data.battle) { renderBattle(data.battle); return; }
  view.innerHTML = `
    <h1>⚔️ Explorar</h1>
    <div class="card"><p>❤️ ${data.hp}/${data.max_hp}
      <span class="muted small">· recuperas +${data.regen_per_minute} por minuto fuera de combate</span></p>
      ${bar(data.hp, data.max_hp)}</div>
    ${battleLog ? `<div class="log">${esc(battleLog)}</div>` : ""}
    ${data.enemies.map(e => `
      <div class="card">
        ${e.art ? `<img class="art" src="${e.art}" alt="${esc(e.name)}" loading="lazy">` : ""}
        <div class="row"><div class="grow"><b>${e.icon} ${esc(e.name)}</b>
          <div class="muted small">${esc(e.description)}</div></div>
          <span class="chip">${e.rank === "boss" ? "👑 Jefe" : e.rank === "elite" ? "⚠️ Élite" : "Normal"} · Nv ${e.level}</span></div>
        <div class="btnrow"><button class="primary" onclick="startFight('${e.enemy_id}')">Combatir</button></div>
      </div>`).join("")}`;
}
function renderBattle(battle) {
  syncChrome("explorar");
  const e = battle.enemy;
  view.innerHTML = `
    <h1>${e.icon || "⚔️"} ${esc(e.name)}</h1>
    ${e.art ? `<img class="art" src="${e.art}" alt="${esc(e.name)}">` : ""}
    <div class="card">
      <p>❤️ Enemigo: <b>${battle.enemy_hp}/${battle.enemy_max_hp}</b></p>
      ${bar(battle.enemy_hp, battle.enemy_max_hp, "enemy")}
      <p>❤️ Tú: <b>${battle.player_hp}/${battle.player_max_hp}</b> · Ronda ${battle.round}</p>
      ${bar(battle.player_hp, battle.player_max_hp)}
      ${battleLog ? `<div class="log">${esc(battleLog)}</div>` : ""}
      ${battle.enemy_gone
        ? `<p class="muted">Este enemigo ya no existe en el catálogo.</p>
           <div class="btnrow"><button class="danger" onclick="fleeFight()">Cerrar encuentro</button></div>`
        : `<div class="btnrow">
             <button class="primary" onclick="fightAction('attack')">⚔️ Atacar</button>
             <button onclick="fightAction('skill')">✨ ${esc(battle.skill.name)}</button>
           </div>
           ${battle.abilities.map(a => `
             <div class="btnrow"><button onclick="fightAction('${a.id}')">
               ✨ ${esc(a.name)} <span class="small muted">cada ${a.cooldown} rondas${a.heal ? ` · ❤️+${a.heal}` : ""}</span>
             </button></div>`).join("")}
           <div class="btnrow"><button class="ghost" onclick="fleeFight()">🏃 Huir</button></div>`}
    </div>`;
}
window.startFight = async enemyId => {
  try {
    battleLog = "";
    const res = await api(`/api/characters/${character().id}/fight/start`,
      { method: "POST", body: { enemy_id: enemyId } }, 0);
    battleLog = res.message;
    renderBattle(res.battle);
  } catch (err) { toast(err.message); route(); }
};
window.fightAction = async action => {
  try {
    const res = await api(`/api/characters/${character().id}/fight/action`,
      { method: "POST", body: { action } }, 0);
    battleLog = res.log;
    if (res.outcome === "active" && res.battle) {
      renderBattle(res.battle);
    } else if (res.outcome === "won") {
      battleLog += `\n\n🏆 Victoria · +${res.xp_reward} XP · +${res.gold_reward} monedas`
        + (res.level_up ? `\n🎉 ¡Nivel ${res.character.level}!` : "")
        + (res.drop ? `\n🎁 Botín: ${res.drop.name} (míralo en tu mochila)` : "")
        + (res.quest_updates || []).map(q =>
            `\n📜 ${q.title}: ${q.progress}/${q.count}`).join("");
      await loadAccount();
      route();
    } else {
      battleLog += "\n\nTe han llevado de vuelta al Refugio. Tu salud quedó en 0 y se regenera fuera de combate.";
      await loadAccount();
      route();
    }
  } catch (err) { toast(err.message); route(); }
};
window.fleeFight = async () => {
  try {
    const res = await api(`/api/characters/${character().id}/fight/flee`,
      { method: "POST", body: {} }, 0);
    battleLog = res.message;
    route();
  } catch (err) { toast(err.message); route(); }
};

/* ---------- Misiones ---------- */
async function pageMisiones() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/quests`);
  syncChrome("misiones");
  const daily = data.daily;
  const visible = data.quests.filter(q =>
    q.status === "active" || (q.unlocked && q.status !== "completed"));
  const locked = data.quests.filter(q => !q.unlocked && q.status !== "completed");
  const done = data.quests.filter(q => q.status === "completed");
  view.innerHTML = `
    <h1>📜 Misiones</h1>
    ${daily ? `<div class="card">
      <h3>🌞 Contrato diario</h3>
      ${daily.enemy ? `<p>${daily.enemy.icon} <b>${esc(daily.enemy.name)}</b> · Nivel ${daily.enemy.level}</p>` : ""}
      <p>Progreso: <b>${daily.progress}/${daily.target_count}</b> ·
         Recompensa: +${daily.xp_reward} XP · +${daily.gold_reward} oro
         ${daily.item_reward ? `· 🎁 ${esc(daily.item_reward.name)}` : ""}</p>
      ${daily.status === "completed" ? `<p class="muted">✅ Ya completaste el encargo de hoy.</p>`
        : daily.ready ? `<div class="btnrow"><button class="primary" onclick="claimDaily()">Reclamar recompensa</button></div>`
        : daily.enemy ? `<div class="btnrow"><button onclick="startFight('${daily.enemy.enemy_id}');go('explorar')">⚔️ Cazar objetivo</button></div>` : ""}
    </div>` : ""}
    ${visible.map(q => questCard(q)).join("")}
    ${locked.length ? `<h2>🔒 Próximas</h2>${locked.slice(0, 6).map(q => `
      <div class="card"><b>${esc(q.title)}</b>
      <span class="muted small">· requiere nivel ${q.level} o completar la anterior</span></div>`).join("")}` : ""}
    ${done.length ? `<p class="muted center">✅ ${done.length} misiones completadas</p>` : ""}`;
}
function questCard(q) {
  let actions = "";
  if (!q.status) {
    actions = `<div class="btnrow"><button class="primary" onclick="questPost('accept','${q.quest_id}')">📜 Aceptar</button></div>`;
  } else if (q.ready) {
    actions = `<div class="btnrow"><button class="primary" onclick="questPost('report','${q.quest_id}')">✅ Entregar y cobrar</button></div>`;
  } else if (q.type === "investigate" && q.stage === 0) {
    actions = `<div class="btnrow"><button class="primary" onclick="questPost('investigate','${q.quest_id}')">🔎 Investigar</button></div>`;
  } else if (q.type === "investigate" && q.stage === 1) {
    actions = `<p>${esc(q.investigate || "")}</p><div class="btnrow">` +
      (q.choices || []).map(ch =>
        `<button onclick="questChoice('${q.quest_id}','${ch.id}')">${esc(ch.label)}</button>`).join("") +
      `</div>`;
  } else if (q.type === "hunt" && q.enemy_id) {
    actions = `<div class="btnrow"><button onclick="startFight('${q.enemy_id}');go('explorar')">⚔️ Cazar</button></div>`;
  }
  return `<div class="card">
    <div class="row"><b>${q.status === "active" ? "🟢" : "🆕"} ${esc(q.title)}</b>
      <span class="chip">Nv ${q.level}</span></div>
    <p class="small">${esc(q.summary)}</p>
    ${q.objective ? `<p class="small muted">🎯 ${esc(q.objective)}</p>` : ""}
    ${q.type === "hunt" && q.status ? `<p>Progreso: <b>${q.progress}/${q.count}</b></p>${bar(q.progress, q.count, "xp")}` : ""}
    <p><span class="chip">+${q.xp} XP</span><span class="chip gold">+${q.gold} oro</span>
    ${q.items.map(i => `<span class="chip">🎁 ${esc(i.name)}</span>`).join("")}</p>
    ${actions}
  </div>`;
}
window.questPost = async (kind, questId) => {
  try {
    const res = await api(`/api/characters/${character().id}/quests/${kind}`,
      { method: "POST", body: { quest_id: questId } }, 0);
    if (res.message) toast(res.message.split("\n")[0].slice(0, 140));
    if (kind === "report") await loadAccount();
    route();
  } catch (err) { toast(err.message); }
};
window.questChoice = async (questId, choiceId) => {
  try {
    const res = await api(`/api/characters/${character().id}/quests/choice`,
      { method: "POST", body: { quest_id: questId, choice_id: choiceId } }, 0);
    toast(res.message.split("\n")[0].slice(0, 140));
    route();
  } catch (err) { toast(err.message); }
};
window.claimDaily = async () => {
  try {
    const res = await api(`/api/characters/${character().id}/daily/claim`,
      { method: "POST", body: {} }, 0);
    toast(`🏆 +${res.xp_reward} XP · +${res.gold_reward} oro`);
    await loadAccount();
    route();
  } catch (err) { toast(err.message); }
};

/* ---------- Mercado ---------- */
async function pageMercado() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/market`);
  syncChrome("mas");
  view.innerHTML = `
    <h1>🏪 Mercado</h1>
    <p class="muted">Tu oro: <b>🪙 ${data.character.gold}</b> · Comisión de venta 5% ·
    las ofertas caducan a las 72 horas.</p>
    ${data.listings.length ? data.listings.map(l => `
      <details class="item">
        <summary><span>${l.item.rarity_icon} <b class="rarity-${l.item.rarity}">${esc(l.item.name)}</b>
          ${l.quantity > 1 ? ` ×${l.quantity}` : ""}</span>
          <span class="chip gold">🪙 ${l.price}</span></summary>
        <div class="body">
          <p class="small muted">Vende: ${esc(l.seller_name)}${l.mine ? " (tú)" : ""} ·
            ${esc(l.item.slot_name)} · Nivel ${l.item.level} ·
            ⚔️+${l.item.attack} 🛡️+${l.item.defense}</p>
          <div class="btnrow">${l.mine
            ? `<button class="danger" onclick="marketCancel(${l.listing_id})">Retirar oferta</button>`
            : `<button class="primary" onclick="marketBuy(${l.listing_id}, ${l.price})">Comprar por 🪙 ${l.price}</button>`}
          </div>
        </div>
      </details>`).join("")
      : `<div class="card center muted">No hay ofertas ahora mismo. Vende algo desde tu mochila.</div>`}
    <div class="btnrow"><button onclick="go('mochila')">🎒 Vender desde la mochila</button></div>`;
}
window.marketBuy = async (listingId, price) => {
  if (!confirm(`¿Comprar por ${price} de oro?`)) return;
  try {
    const res = await api(`/api/characters/${character().id}/market/buy`,
      { method: "POST", body: { listing_id: listingId } }, 0);
    toast(`✅ Compraste ${res.item.name}.`);
    await loadAccount();
    route();
  } catch (err) { toast(err.message); }
};
window.marketCancel = async listingId => {
  try {
    const res = await api(`/api/characters/${character().id}/market/cancel`,
      { method: "POST", body: { listing_id: listingId } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(err.message); }
};

/* ---------- Más ---------- */
async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  view.innerHTML = `
    <h1>Más</h1>
    <div class="grid">
      <div class="card tap" onclick="go('mercado')"><h3>🏪 Mercado</h3><p class="muted small">Compra y vende objetos.</p></div>
      <div class="card"><h3>🗺️ Mazmorra y comunidad</h3><p class="muted small">Llegan en la siguiente entrega de la app; mientras, están en el bot.</p></div>
    </div>
    <div class="card">
      <p class="small muted">La app y el bot comparten cuenta y personajes:
      lo que hagas aquí se ve en Telegram y al revés.</p>
      <div class="btnrow"><button class="danger" onclick="logout()">Cerrar sesión en este teléfono</button></div>
    </div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  renderLogin();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio, "crear": pageCrear,
  "mochila": pageMochila, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas
};
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  try {
    if (!account) await loadAccount();
  } catch (err) {
    renderLogin();
    return;
  }
  const page = PAGES[name] || pageInicio;
  try { await page(); } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
