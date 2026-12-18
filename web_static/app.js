"use strict";
/* GAME ANK — app web ligera. Sin frameworks: páginas por pantalla,
   navegación inferior y reintentos para conexión mala. */
const view = document.getElementById("view");
const nav = document.getElementById("bottomnav");
const toastEl = document.getElementById("toast");
let account = null;
let characterId = Number(localStorage.getItem("game_ank_character") || 0) || null;
let battleHistory = [];
let lastFloat = null;
let lastEnemyHp = null;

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
      const res = await fetch(path, { ...opts, cache: "no-store" });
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
  /* Esqueleto con forma de tarjetas: la página no salta ni se ve vacía
     mientras llega la respuesta con conexión mala. */
  view.innerHTML = `<div class="skeleton" aria-label="${esc(text)}">
    <div class="sk sk-title"></div><div class="sk sk-card"></div>
    <div class="sk sk-card short"></div><div class="sk sk-card"></div></div>`;
}
function emptyState(ic, title, text, route, btn) {
  return `<div class="card center empty-state">${icon(ic, "ic-big")}
    <h3>${esc(title)}</h3><p class="muted">${esc(text)}</p>
    ${route ? `<div class="btnrow"><button class="primary" onclick="go('${route}')">${esc(btn)}</button></div>` : ""}</div>`;
}
function fail(err) {
  if (err.status === 401) { account = null; location.hash = "#/bienvenida"; route(); return; }
  view.innerHTML = `<div class="card center"><p>⚠️ ${esc(friendlyError(err))}</p>
    <div class="btnrow"><button class="primary" onclick="route()">Reintentar</button></div></div>`;
}
function bar(value, max, cls = "") {
  const pct = max > 0 ? Math.max(0, Math.min(100, value * 100 / max)) : 0;
  return `<div class="bar ${cls}"><i style="width:${pct}%"></i></div>`;
}

/* ---------- Iconos propios: un solo estilo SVG ligero ----------
   Antes cada pantalla mezclaba emojis de colores y algunos salían como
   cuadritos vacíos según el teléfono. Ahora todo concepto usa el mismo
   icono de trazo, sin descargar nada extra. */
const ICON_PATHS = {
  home: '<path d="M4 11l8-7 8 7v9h-6v-6H10v6H4z"/>',
  bag: '<path d="M6 8h12l-1 12H7z"/><path d="M9 8a3 3 0 0 1 6 0"/>',
  swords: '<path d="M5 4l11 11M19 4L8 15"/><path d="M4 16l4 4M20 16l-4 4M14 5l5-1-1 5M10 5L5 4l1 5"/>',
  sword: '<path d="M5 19L16 8M14 4l6 6-9 3-3-9z"/><path d="M4 16l4 4"/>',
  scroll: '<path d="M7 4h11v13a3 3 0 0 1-3 3H7z"/><path d="M7 4a3 3 0 0 0 0 6h11M10 9h5M10 13h5"/>',
  menu: '<path d="M5 7h14M5 12h14M5 17h14"/>',
  heart: '<path d="M12 20s-7-4.5-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.5-9 9-9 9z"/>',
  coin: '<circle cx="12" cy="12" r="8"/><path d="M12 7v10M15 9.5c-.6-1-5.4-1-5.4 1.2 0 2.6 5.8 1.3 5.8 3.8 0 2.2-4.8 2.2-5.4 1"/>',
  shield: '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/>',
  spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
  check: '<path d="M5 13l4 4L19 7"/>',
  lock: '<rect x="6" y="11" width="12" height="9" rx="2"/><path d="M9 11V8a3 3 0 0 1 6 0v3"/>',
  crown: '<path d="M4 18h16M5 18l-1-9 5 4 3-7 3 7 5-4-1 9z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.5 5.5l1.5 1.5M17 17l1.5 1.5M18.5 5.5L17 7M7 17l-1.5 1.5"/>',
  wind: '<path d="M4 9h10a3 3 0 1 0-3-3M3 13h14a3 3 0 1 1-3 3M5 17h6"/>',
  mountain: '<path d="M3 19l6-11 4 6 3-4 5 9z"/>',
  music: '<path d="M9 18V6l10-2v11"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="16.5" cy="15" r="2.5"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
  leaf: '<path d="M5 19C5 11 10 5 20 4c0 10-5 15-13 15"/><path d="M5 19c2-6 6-10 11-12"/>',
  wave: '<path d="M3 10c3-3 6-3 9 0s6 3 9 0M3 16c3-3 6-3 9 0s6 3 9 0"/>',
  paw: '<circle cx="7" cy="9" r="2"/><circle cx="12" cy="6.5" r="2"/><circle cx="17" cy="9" r="2"/><path d="M12 12c3.5 0 6 2.5 6 5 0 1.8-1.4 3-3.2 3-1 0-1.7-.4-2.8-.4s-1.8.4-2.8.4C7.4 20 6 18.8 6 17c0-2.5 2.5-5 6-5z"/>',
  flame: '<path d="M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 1.5 2 2 3 2-.5-2 0-4 0-6z"/>',
  moon: '<path d="M20 15A8.5 8.5 0 1 1 9 4a7 7 0 0 0 11 11z"/>',
  hammer: '<path d="M13 5l6 6M10 3l7 7-3 3-7-7z"/><path d="M11 10L4 17l3 3 7-7"/>',
  bolt: '<path d="M13 3L5 13h5l-1 8 8-10h-5z"/>',
  orb: '<circle cx="12" cy="11" r="6"/><path d="M8 20h8M10 17l-1 3M14 17l1 3"/>',
  candle: '<path d="M12 3c1.2 1.6 1.2 3 0 4.5C10.8 6 10.8 4.6 12 3z"/><path d="M9 11h6v9H9zM12 7.5V11"/>',
  skull: '<path d="M6 16v-4a6 6 0 1 1 12 0v4l-2 1v3h-8v-3z"/><circle cx="9.5" cy="13" r="1.3"/><circle cx="14.5" cy="13" r="1.3"/>',
  gem: '<path d="M7 4h10l3 5-8 11L4 9z"/><path d="M4 9h16M12 20L9 9l2-5M12 20l3-11-2-5"/>',
  compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5L13 13l-4.5 2.5L11 11z"/>',
  castle: '<path d="M5 21V9h3V5h3v4h2V5h3v4h3v12z"/><path d="M10 21v-5a2 2 0 0 1 4 0v5"/>',
  people: '<circle cx="9" cy="9" r="3.5"/><path d="M3.5 20c.5-3.5 2.7-5 5.5-5s5 1.5 5.5 5M16 6a3.5 3.5 0 0 1 0 6.5M17.5 15.3c1.8.6 2.7 2 3 4.7"/>',
  market: '<path d="M4 9l1.5-5h13L20 9a3.5 3.5 0 0 1-7 0 3.5 3.5 0 0 1-7 0 3.5 3.5 0 0 1-2 0z"/><path d="M6 12v8h12v-8M10 20v-5h4v5"/>',
  bank: '<path d="M4 9l8-5 8 5M5 9v9M10 9v9M14 9v9M19 9v9M3 20h18"/>',
  star: '<path d="M12 4l2.3 4.9 5.2.7-3.8 3.6 1 5.2-4.7-2.6-4.7 2.6 1-5.2L4.5 9.6l5.2-.7z"/>',
  warn: '<path d="M12 4L3 20h18z"/><path d="M12 10v5M12 17.8v.2"/>',
  run: '<circle cx="14" cy="5" r="2"/><path d="M13 8l-3 4 3 3-1 6M10 12l-4 2M13 15l4 2 1 4M13 9l4 2 3-1"/>',
  potion: '<path d="M10 3h4M11 3v5l-4.5 7A4 4 0 0 0 10 21h4a4 4 0 0 0 3.5-6L13 8V3"/><path d="M8.5 15h7"/>',
  helm: '<path d="M5 18v-5a7 7 0 0 1 14 0v5M5 18h14M12 6v12M5 14h14"/>',
  amulet: '<path d="M6 4a7 7 0 0 0 12 0"/><path d="M12 12l3 4-3 4-3-4z"/>',
  cloak: '<path d="M9 4h6l2 16-5-3-5 3z"/><path d="M9 4a3 3 0 0 0 6 0"/>',
  chest: '<path d="M8 5l4 3 4-3 3 3-2 3v9H7v-9L5 8z"/>',
  gloves: '<path d="M8 12V6a2 2 0 0 1 4 0V5a2 2 0 0 1 4 0v7c0 5-2 8-5 8s-5-2-5-6v-1a2 2 0 0 1 2-1z"/>',
  legs: '<path d="M8 4h8l1 16h-4l-1-10-1 10H7z"/>',
  boots: '<path d="M8 4v10l-3 3v3h8v-4l-2-2V4zM15 4v8l4 3v5h-5"/>',
  ring: '<circle cx="12" cy="15" r="5.5"/><path d="M9 7l3-3 3 3-3 3z"/>',
  book: '<path d="M6 4h13v16H6z"/><path d="M6 4v16M10 9h5M10 13h5"/>',
  calendar: '<rect x="4" y="6" width="16" height="14" rx="2"/><path d="M4 10h16M8 4v4M16 4v4"/>',
  gear: '<circle cx="12" cy="12" r="3.5"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  search: '<circle cx="10.8" cy="10.8" r="6.6"/><path d="m16 16 5 5"/>',
  users: '<circle cx="8" cy="9" r="3"/><circle cx="16.5" cy="9.5" r="2.5"/><path d="M2.5 20c.4-3.5 2.2-5.3 5.5-5.3s5.1 1.8 5.5 5.3M14 15.1c2.6-.5 5.8.9 6.2 4.9"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12.5h5"/>',
  bed: '<path d="M3 19V6M3 15h18v4M3 11h18v4M7 11V8a2 2 0 0 1 4 0v3M13 11V9a2 2 0 0 1 4 0v2"/>',
  box: '<path d="m4 8 8-4 8 4v10l-8 4-8-4z"/><path d="m4 8 8 4 8-4M12 12v10M8 6l8 4"/>',
  history: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  eye: '<path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6z"/><circle cx="12" cy="12" r="3"/>'
};
function icon(name, cls = "") {
  const path = ICON_PATHS[name] || ICON_PATHS.spark;
  return `<svg class="ic ${cls}" viewBox="0 0 24 24" fill="none" ` +
    `stroke="currentColor" stroke-width="1.8" stroke-linecap="round" ` +
    `stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
}
const FACTION_ICONS = { pacto: "shield", legion: "swords" };
const RACE_ICONS = {
  auralis: "sun", brumarios: "wind", keldran: "mountain", nymari: "music",
  odrakai: "target", silvar: "leaf", thaleri: "wave", varkh: "paw",
  dravari: "flame", umbrios: "moon", xelkar: "hammer", morvani: "wave",
  zhurai: "wind", kharvek: "shield"
};
const CLASS_ICONS = {
  bastion: "shield", juramentado: "spark", rastreador: "target",
  duelista: "sword", luminar: "sun", tempestario: "bolt",
  arcanista: "orb", vinculador: "candle", guardaverde: "leaf",
  sepulcral: "skull"
};
const SLOT_ICON_NAMES = {
  head: "helm", amulet: "amulet", cloak: "cloak", chest: "chest",
  hands: "gloves", weapon: "sword", offhand: "shield", legs: "legs",
  feet: "boots", ring: "ring"
};
function factionIcon(id) { return icon(FACTION_ICONS[id] || "shield"); }
function raceIcon(id) { return icon(RACE_ICONS[id] || "compass"); }
function classIcon(id) { return icon(CLASS_ICONS[id] || "sword"); }
function slotIcon(slot) { return icon(SLOT_ICON_NAMES[slot] || "bag"); }
function itemIcon(item) {
  if (!item) return icon("bag");
  if (item.kind === "weapon") return icon("sword");
  if (item.kind === "armor") return slotIcon(item.slot);
  if (item.kind === "accessory") return icon("gem");
  if (item.kind === "material") return icon("gem");
  if (item.kind === "consumable") return icon("potion");
  return slotIcon(item.slot);
}
/* Retrato con hueco reservado: degradado oscuro detrás, sin fondo blanco
   pelado y sin saltos mientras la imagen carga. */
function portrait(src, alt, cls = "") {
  if (!src) return `<div class="portrait portrait-empty ${cls}">${icon("shield", "ic-big")}</div>`;
  return `<div class="portrait ${cls}"><img src="${src}" alt="${esc(alt || "")}" ` +
    `loading="lazy" onload="this.classList.add('ready')"></div>`;
}
document.querySelectorAll("[data-icon]").forEach(el => {
  el.innerHTML = icon(el.dataset.icon);
});

function character() {
  if (!account) return null;
  return account.characters.find(c => c.id === characterId) || account.characters[0] || null;
}
function setCharacter(id) {
  characterId = id;
  localStorage.setItem("game_ank_character", String(id));
}
/* Insignias: lo pendiente se ve sin entrar en cada página, como en los
   juegos de texto que viven de la rutina diaria. Se guardan en el
   teléfono y se refrescan cuando una página carga sus datos. */
let badges = {};
try { badges = JSON.parse(localStorage.getItem("game_ank_badges") || "{}"); } catch (e) { badges = {}; }
function setBadge(key, n) {
  badges[key] = Math.max(0, Number(n) || 0);
  try { localStorage.setItem("game_ank_badges", JSON.stringify(badges)); } catch (e) {}
  renderBadges();
}
function renderBadges() {
  const totals = { misiones: badges.misiones || 0,
    mas: (badges.amigos || 0) + (badges.eventos || 0) +
         (badges.grupo || 0) + (badges.gremio || 0) };
  nav.querySelectorAll("[data-badge]").forEach(el => {
    const n = totals[el.dataset.badge] || 0;
    el.hidden = !n;
    el.textContent = n > 9 ? "9+" : String(n);
  });
}
function badgePill(n) {
  return n ? `<span class="pill-badge">${n > 9 ? "9+" : n}</span>` : "";
}
const NO_NAV_ROUTES = ["bienvenida", "entrar", "registro", "verificar",
  "recuperar", "crear", "crear/raza", "crear/clase", "crear/nombre",
  "personajes"];
function syncChrome(routeName) {
  const c = character();
  document.getElementById("top-character").innerHTML = c
    ? `${esc(c.display_name)} · Nv ${c.level}<br>${icon("coin")} ${c.gold} · ${icon("heart")} ${c.hp}/${c.max_hp}` : "";
  /* La barra inferior solo existe cuando ya hay personaje y se está
     jugando: nada de Mochila/Explorar en la portada ni creando. */
  nav.hidden = !c || NO_NAV_ROUTES.includes(routeName);
  document.body.classList.toggle("no-nav", nav.hidden);
  const MAS_ROUTES = ["mercado", "mazmorra", "grupo", "gremio", "amigos",
    "eventos", "configuracion", "admin", "profesiones"];
  const active = routeName === "equipo" ? "mochila"
    : MAS_ROUTES.includes(routeName) ? "mas" : routeName;
  renderBadges();
  nav.querySelectorAll("button").forEach(b =>
    b.classList.toggle("active", b.dataset.route === active));
}
/* Una sola fuente de estado: cualquier página que reciba datos frescos
   del personaje (combate, mochila, detalle) actualiza la cabecera con
   los mismos números que muestra ella. */
function updateCharacterState(patch, routeName) {
  const c = character();
  if (c && patch) {
    ["hp", "max_hp", "gold", "level", "xp", "xp_next"].forEach(k => {
      if (patch[k] !== undefined && patch[k] !== null) c[k] = patch[k];
    });
  }
  syncChrome(routeName || (location.hash.replace(/^#\//, "") || "inicio"));
}
nav.addEventListener("click", e => {
  const btn = e.target.closest("button[data-route]");
  if (btn) location.hash = "#/" + btn.dataset.route;
});
window.go = route => { location.hash = "#/" + route; };

/* ---------- Entrada: inicio, entrar y registro, cada uno su página ---------- */
let authStatus = { email_registration: true, beta_open_registration: true, password_reset: false, google_login: false };
let authNotice = "";

async function loadAccount() {
  account = await api("/api/me");
  const c = character();
  if (c) setCharacter(c.id);
  return account;
}
function friendlyError(err) {
  const msg = (err && err.message) || "";
  if (!msg || /is not defined|is not a function|Cannot read|Failed to fetch|NetworkError|Load failed/i.test(msg)) {
    return "Algo falló al entrar. Cierra la app, ábrela de nuevo e inténtalo otra vez.";
  }
  return msg;
}
async function enterApp() {
  await loadAccount();
  location.hash = "#/inicio";
  route();
}

function authShell(title, body) {
  account = null;
  syncChrome("entrar");
  view.innerHTML = `
    <div class="card">
      <p class="small"><a href="#/bienvenida">← Volver al inicio</a></p>
      <h1 class="screen-title">${title}</h1>
      <div id="auth-msg">${authNotice ? `<div class="alert" role="alert">${esc(authNotice)}</div>` : ""}</div>
      ${body}
    </div>`;
  authNotice = "";
}
function authHelpers() {
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const showMsg = msg => {
    const box = document.getElementById("auth-msg");
    if (box) box.innerHTML = `<div class="alert" role="alert">${esc(msg)}</div>`;
    toast(msg);
    window.scrollTo(0, 0);
  };
  const busy = (id, text) => {
    const el = document.getElementById(id);
    if (el) { el.disabled = true; el.innerHTML = `<span class="spin"></span> ${esc(text)}`; }
  };
  const checkEmailPass = () => {
    if (!val("email").trim()) { showMsg("Escribe tu correo."); return false; }
    if (!val("password")) { showMsg("Escribe tu contraseña."); return false; }
    return true;
  };
  return { val, wire, showMsg, busy, checkEmailPass };
}
function activatingNotice() {
  return `
    <div class="alert" role="alert"><b>Versión beta:</b> crea tu cuenta
    con cualquier correo y contraseña y entra a jugar al momento, sin
    códigos ni verificación. Guarda bien tu contraseña.</div>`;
}
function passwordField(id, autocomplete, hintId) {
  return `<div class="pass-wrap"><input id="${id}" type="password"
    autocomplete="${autocomplete}" placeholder="Tu contraseña">
    <button type="button" class="pass-eye" aria-label="Mostrar contraseña"
      onclick="togglePassword('${id}', this)">${icon("eye")}</button></div>
    ${hintId ? `<p class="small muted" id="${hintId}">Mínimo 8 caracteres.</p>` : ""}`;
}
window.togglePassword = (id, btn) => {
  const el = document.getElementById(id);
  if (!el) return;
  el.type = el.type === "password" ? "text" : "password";
  btn.classList.toggle("on", el.type === "text");
};
function wirePasswordHint() {
  const el = document.getElementById("password");
  const hint = document.getElementById("password-hint");
  if (!el || !hint) return;
  el.addEventListener("input", () => {
    const ok = el.value.length >= 8;
    hint.innerHTML = ok ? `${icon("check")} Contraseña válida.`
      : `Mínimo 8 caracteres · llevas ${el.value.length}.`;
    hint.classList.toggle("ok-text", ok);
  });
}
function googleButton() { return ""; }
function wireGooglePending(showMsg) {}

function pageBienvenida() {
  account = null;
  syncChrome("bienvenida");
  view.innerHTML = `
    <div class="card center hero">
      <div class="hero-gem">${icon("gem", "ic-big")}</div>
      <h1 class="screen-title">GAME ANK</h1>
      <p class="hero-sub">La Gema que no debía despertar</p>
      <p>Un MMORPG de texto en el mundo de <b>Alderyn</b>: dos facciones,
      catorce razas y diez clases, misiones, mazmorras, mercado, gremios
      y combates por turnos, pensado para tu teléfono y para conexiones
      difíciles.</p>
      <div class="btnrow">
        <button class="primary" onclick="go('registro')">Crear cuenta</button>
        <button onclick="go('entrar')">Entrar</button>
      </div>
      <p class="small muted">Tu cuenta vive en la app: una cuenta por correo, sin pasar por Telegram. Versión beta.</p>
    </div>
    <div class="card">
      <h2>${icon("book")} La historia</h2>
      <p>La Hermandad del Umbral encontró <b>Ankara, la Gema Primordial</b>,
      bajo una ciudad que no aparecía en ningún mapa. La gema respondía a la
      voluntad de quien la tocaba. La discusión sobre qué hacer con ella se
      volvió ruptura, la ruptura guerra, y en la <b>Noche de las Dos
      Auroras</b> Ankara se partió en dos.</p>
      <p>De las cenizas nacieron dos caminos. Ninguna bandera decide por sí
      sola quién tiene razón. Tu historia comienza ahora.</p>
    </div>
    <div class="faction-grid">
      <div class="faction-card faction-pacto">
        <h3>${factionIcon("pacto")} El Pacto</h3>
        <p class="small">Quiere contener el poder de Ankara antes de que
        vuelva a romper el mundo.</p>
      </div>
      <div class="faction-card faction-legion">
        <h3>${factionIcon("legion")} La Legión</h3>
        <p class="small">Quiere dominar ese poder para proteger a los
        suyos de quien venga a tomarlo.</p>
      </div>
    </div>
    <div class="grid">
      <div class="card"><h3>${icon("compass")} Crea tu héroe</h3>
        <p class="muted small">Elige facción, raza con su historia y clase
        con su explicación, paso a paso.</p></div>
      <div class="card"><h3>${icon("scroll")} Vive la campaña</h3>
        <p class="muted small">Misiones, contrato diario y regiones hasta
        el nivel 40.</p></div>
      <div class="card"><h3>${icon("castle")} Entra en la mazmorra</h3>
        <p class="muted small">Expediciones con jefe, informe y
        recompensas.</p></div>
      <div class="card"><h3>${icon("people")} Juega acompañado</h3>
        <p class="muted small">Grupos, gremios, amigos, mercado y
        eventos.</p></div>
    </div>
    <div class="card center">
      <p>¿Listo para entrar en Alderyn?</p>
      <div class="btnrow">
        <button class="primary" onclick="go('registro')">Crear mi cuenta</button>
        <button onclick="go('entrar')">Ya tengo cuenta</button>
      </div>
    </div>`;
}

function pageEntrar() {
  const savedEmail = esc(window._pendingEmail || "");
  authShell("Entrar", `
    ${googleButton()}
    <label>Correo</label>
    <input id="email" type="email" autocomplete="email" value="${savedEmail}" placeholder="tu.correo@ejemplo.com">
    <label>Contraseña</label>
    ${passwordField("password", "current-password")}
    <div class="btnrow"><button class="primary" id="login">Entrar al mundo</button></div>
    <p class="small muted"><a href="#" id="forgot">Olvidé mi contraseña</a></p>
    <p class="small muted">¿Todavía no tienes cuenta?
      <a href="#/registro">Crea tu cuenta</a>.</p>
    <p class="small muted">🧪 Versión beta: entras con tu correo y tu
    contraseña, sin códigos.</p>`);
  const { val, wire, showMsg, busy, checkEmailPass } = authHelpers();
  wireGooglePending(showMsg);
  wire("login", async () => {
    if (!checkEmailPass()) return;
    window._pendingEmail = val("email").trim();
    busy("login", "Entrando…");
    try {
      await api("/api/auth/login", { method: "POST",
        body: { email: val("email"), password: val("password") } }, 0);
      await enterApp();
    } catch (err) { authNotice = friendlyError(err); pageEntrar(); }
  });
  wire("forgot", async e => {
    e.preventDefault();
    const email = val("email").trim();
    if (!authStatus.password_reset) {
      showMsg("En esta versión beta la recuperación de contraseña por correo no está disponible. Guarda bien tu contraseña; si la olvidas, crea una cuenta nueva.");
      return;
    }
    if (!email) { showMsg("Escribe tu correo y vuelve a tocar «Olvidé mi contraseña»."); return; }
    window._pendingEmail = email;
    busy("login", "Enviando código…");
    try {
      const res = await api("/api/auth/reset/request", { method: "POST",
        body: { email } }, 0);
      authNotice = res.message;
      location.hash = "#/recuperar";
      route();
    } catch (err) { authNotice = friendlyError(err); pageEntrar(); }
  });
}

function pageRegistro() {
  const savedEmail = esc(window._pendingEmail || "");
  authShell("Crear cuenta", `
    <p class="muted">Crea tu cuenta con <b>cualquier correo</b> y una
    contraseña, y entra a jugar al momento. <b>Una cuenta por correo.</b></p>
    ${googleButton()}
    <label>Correo</label>
    <input id="email" type="email" autocomplete="email" value="${savedEmail}" placeholder="tu.correo@ejemplo.com">
    <label>Contraseña</label>
    ${passwordField("password", "new-password", "password-hint")}
    <label>Código de referido <span class="muted small">(opcional)</span></label>
    <input id="signup-referral" maxlength="20" autocomplete="off"
      autocapitalize="characters" placeholder="Si alguien te invitó, escribe su código">
    <p class="small muted">Si usas un código válido, quedará asociado a tu cuenta.
    Si no tienes uno, déjalo vacío y continúa normalmente.</p>
    <p class="small muted">🧪 Versión beta, sin códigos de verificación.
    Guarda bien tu contraseña.</p>
    <div class="btnrow"><button class="primary" id="register">Crear mi cuenta</button></div>
    <p class="small muted">¿Ya tienes cuenta? <a href="#/entrar">Entra
    aquí</a>: crearla otra vez no borra ni cambia tu cuenta ni tus
    personajes.</p>`);
  const { val, wire, showMsg, busy, checkEmailPass } = authHelpers();
  wireGooglePending(showMsg);
  wirePasswordHint();
  wire("register", async () => {
    if (!checkEmailPass()) return;
    if (val("password").length < 8) {
      showMsg("La contraseña debe tener al menos 8 caracteres."); return;
    }
    window._pendingEmail = val("email").trim();
    busy("register", "Creando tu cuenta…");
    try {
      const created = await api("/api/auth/register", { method: "POST",
        body: { email: val("email"), password: val("password"),
          referral_code: val("signup-referral").trim().toUpperCase() } }, 0);
      toast(created.referral_registered
        ? "🎉 Cuenta creada. ¡Tu referido quedó vinculado!"
        : "🎉 Cuenta creada. Bienvenido a Alderyn.");
      await enterApp();
    } catch (err) {
      // Cuenta ya existente u otro aviso: se ve grande y claro, y la
      // cuenta que ya tienes queda intacta.
      authNotice = friendlyError(err);
      pageRegistro();
    }
  });
}

function pageCodigo(mode) {
  const savedEmail = esc(window._pendingEmail || "");
  const isVerify = mode === "verify";
  authShell(isVerify ? "Verifica tu Gmail" : "Contraseña nueva", `
    <p class="muted">${isVerify
      ? "Te enviamos un código a tu Gmail. Escríbelo para activar tu cuenta y crear tu primer personaje."
      : "Si ese Gmail tiene cuenta, te enviamos un código para crear una contraseña nueva."}</p>
    <label>Correo</label>
    <input id="email" type="email" autocomplete="email" value="${savedEmail}">
    <label>Código de 6 números</label>
    <input id="code" class="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" placeholder="123456">
    ${isVerify ? "" : `<label>Contraseña nueva (mínimo 8 caracteres)</label>
    <input id="password" type="password" autocomplete="new-password">`}
    <div class="btnrow"><button class="primary" id="confirm">${isVerify ? "Activar mi cuenta" : "Cambiar contraseña"}</button></div>
    ${isVerify ? `<p class="small muted">¿No llegó? Revisa el spam o
      <a href="#" id="resend">pide otro código</a>.</p>` : ""}`);
  const { val, wire, showMsg, busy } = authHelpers();
  wire("confirm", async () => {
    if (!val("email").trim()) { showMsg("Escribe tu correo."); return; }
    if (!val("code").trim()) { showMsg("Escribe el código de 6 números."); return; }
    if (!isVerify && val("password").length < 8) {
      showMsg("La contraseña debe tener al menos 8 caracteres."); return;
    }
    window._pendingEmail = val("email").trim();
    busy("confirm", "Comprobando el código…");
    try {
      if (isVerify) {
        await api("/api/auth/verify", { method: "POST",
          body: { email: val("email"), code: val("code") } }, 0);
        toast("🎉 Cuenta activada. Bienvenido a Alderyn.");
        await enterApp();
      } else {
        const res = await api("/api/auth/reset/confirm", { method: "POST",
          body: { email: val("email"), code: val("code"),
                  password: val("password") } }, 0);
        authNotice = res.message;
        location.hash = "#/entrar";
        route();
      }
    } catch (err) { authNotice = friendlyError(err); pageCodigo(mode); }
  });
  wire("resend", async e => {
    e.preventDefault();
    busy("confirm", "Enviando otro código…");
    try {
      const res = await api("/api/auth/resend", { method: "POST",
        body: { email: val("email") } }, 0);
      authNotice = res.message;
      pageCodigo("verify");
    } catch (err) { authNotice = friendlyError(err); pageCodigo("verify"); }
  });
}

/* ---------- Inicio / personajes ---------- */
async function pageInicio() {
  loading();
  await loadAccount();
  const c = character();
  if (!c) {
    syncChrome("inicio");
    view.innerHTML = `<div class="card center"><h1 class="screen-title">Bienvenido a Alderyn</h1>
      <p>Todavía no tienes personaje en esta cuenta. Crearlo es rápido:</p>
      <div class="steps"><span>1 · Facción</span><span>2 · Raza</span>
        <span>3 · Clase</span><span>4 · Nombre</span></div>
      <div class="btnrow"><button class="primary" onclick="go('crear')">Crear personaje</button></div></div>`;
    return;
  }
  const [detail, questData] = await Promise.all([
    api(`/api/characters/${c.id}`),
    api(`/api/characters/${c.id}/quests`).catch(() => null)
  ]);
  updateCharacterState(detail, "inicio");
  const abilities = detail.abilities.filter(a =>
    !detail.skill || a.id !== detail.skill.id);
  const daily = questData && questData.daily;
  const readyQuests = questData
    ? questData.quests.filter(q => q.ready).length : 0;
  const pending = readyQuests + (daily && daily.ready ? 1 : 0);
  if (questData) setBadge("misiones", pending);
  const todayRows = [];
  if (detail.battle) todayRows.push(
    `<button class="today-row primary-row" onclick="go('explorar')">
      ${icon("swords")}<span class="grow">Combate activo contra
      <b>${esc(detail.battle.enemy.name)}</b></span><span>Seguir ›</span></button>`);
  if (daily) todayRows.push(
    `<button class="today-row" onclick="go('misiones')">${icon("sun")}
      <span class="grow">Contrato diario
      <b>${daily.progress}/${daily.target_count}</b>
      ${daily.status === "completed" ? "· hecho hoy"
        : daily.ready ? "· recompensa lista" : ""}</span>
      ${daily.ready ? badgePill(1) : "<span>›</span>"}</button>`);
  if (readyQuests) todayRows.push(
    `<button class="today-row" onclick="go('misiones')">${icon("scroll")}
      <span class="grow"><b>${readyQuests}</b> misión${readyQuests > 1 ? "es" : ""}
      lista${readyQuests > 1 ? "s" : ""} para entregar</span>${badgePill(readyQuests)}</button>`);
  if (!todayRows.length) todayRows.push(
    `<button class="today-row" onclick="go('explorar')">${icon("compass")}
      <span class="grow">Nada pendiente: sal a explorar y sube de nivel.</span>
      <span>›</span></button>`);
  const shortcuts = [
    ["explorar", "swords", "Combatir"],
    ["misiones", "sun", "Diario"],
    ["mazmorra", "castle", "Mazmorra"],
    ["mercado", "market", "Mercado"]
  ];
  const groups = [
    ["Jugar", [
      ["explorar", "swords", "Explorar", "Combate por turnos."],
      ["misiones", "scroll", "Misiones", "Campaña y contrato diario."],
      ["mazmorra", "castle", "Mazmorra", "Expediciones y jefe."],
      ["eventos", "calendar", "Eventos", "Agenda e inscripción."]
    ]],
    ["Tu héroe", [
      ["equipo", "shield", "Mi equipo", "Piezas puestas y retrato."],
      ["mochila", "bag", "Mochila", "Inventario y banco."],
      ["mercado", "market", "Mercado", "Compra y vende objetos."],
      ["configuracion", "gear", "Configuración", "Correo y contraseña."]
    ]],
    ["Comunidad", [
      ["grupo", "people", "Grupo", "Equipo de hasta 5 y chat."],
      ["gremio", "shield", "Gremio", "Hasta 30, rangos y chat."],
      ["amigos", "people", "Amigos", "Solicitudes y referidos."],
      ["mas", "menu", "Todo lo demás", "Atajos y tu cuenta."]
    ]]
  ];
  view.innerHTML = `
    <div class="card hero-card">
      ${portrait(detail.class_art, detail.class_name)}
      <div>
        <div class="row"><h1 class="grow">${esc(detail.display_name)}</h1>
          <span class="chip gold">Nivel ${detail.level}</span></div>
        <p class="muted">${raceIcon(detail.race_id)} ${esc(detail.race_name)} ·
          ${classIcon(detail.class_id)} ${esc(detail.class_name)} ·
          ${esc(detail.faction_name)}</p>
        <p>${icon("heart")} ${detail.hp}/${detail.max_hp}
          <span class="muted small">(+${detail.regen_per_minute}/min fuera de combate)</span></p>
        ${bar(detail.hp, detail.max_hp)}
        <p>${icon("star")} XP <b>${detail.xp}/${detail.xp_next}</b>
          <span class="muted small">para el nivel ${detail.level + 1}</span></p>
        ${bar(detail.xp, detail.xp_next, "xp")}
        <p><span class="chip gold">${icon("coin")} ${detail.gold} oro</span>
           <span class="chip">${icon("sword")} Ataque ${detail.attack}</span>
           <span class="chip">${icon("shield")} Defensa ${detail.defense}</span></p>
      </div>
    </div>
    <div class="card today-card">
      <h2>${icon("sun")} Hoy</h2>
      ${todayRows.join("")}
    </div>
    <div class="shortcut-row">
      ${shortcuts.map(([route, ic, title]) => `
        <button class="shortcut" onclick="go('${route}')">${icon(ic)}
          <span>${title}</span>${route === "misiones" ? badgePill(pending) : ""}</button>`).join("")}
    </div>
    ${groups.map(([title, items]) => `
      <h2>${title}</h2>
      <div class="access-grid">
        ${items.map(([route, ic, name, sub]) => `
          <div class="card tap access-card" onclick="go('${route}')">
            <h3>${icon(ic)} ${name}</h3><p class="muted small">${sub}</p></div>`).join("")}
      </div>`).join("")}
    <div class="btnrow"><button onclick="go('personajes')">${icon("users")} Tus personajes (${account.characters.length})</button></div>
    <h2>Habilidades</h2>
    <div class="card">
      ${detail.skill ? `<p>${icon("sword")} <b>${esc(detail.skill.name)}</b>
        <span class="muted small">(técnica básica)</span></p>` : ""}
      ${abilities.map(a => `<p>${icon("spark")} <b>${esc(a.name)}</b>
        <span class="muted small">recarga ${a.cooldown} rondas${a.heal ? ` · ${icon("heart")} +${a.heal}` : ""}</span><br>
        <span class="small">${esc(a.description || "")}</span></p>`).join("")}
      ${detail.locked_abilities.map(a => `<p class="muted">${icon("lock")} ${esc(a.name)}
        <span class="small">· nivel ${a.unlock_level}</span></p>`).join("")}
    </div>`;
}

window.pickCharacter = id => { setCharacter(id); go("inicio"); };

/* Selección de personajes: página propia, sin barra inferior. */
async function pagePersonajes() {
  await loadAccount();
  const c = character();
  syncChrome("personajes");
  view.innerHTML = `
    <p><a href="#/inicio">← Volver al inicio</a></p>
    <h1 class="screen-title">Tus personajes</h1>
    ${account.characters.map(ch => `
      <div class="card character-card ${ch.id === c.id ? "current" : "tap"}" ${ch.id === c.id ? "" : `onclick="pickCharacter(${ch.id})"`}>
        <div class="row"><div class="grow"><b>${esc(ch.display_name)}</b>
          <div class="muted small">${raceIcon(ch.race_id)} ${esc(ch.race_name)} ·
            ${classIcon(ch.class_id)} ${esc(ch.class_name)}</div></div>
        <span class="chip">${ch.id === c.id ? "En juego" : "Nivel " + ch.level}</span></div>
      </div>`).join("")}
    <div class="btnrow"><button class="primary" onclick="go('crear')">${icon("plus")} Crear otro personaje</button></div>`;
}

/* ---------- Crear personaje, página a página ----------
   1 facción → 2 raza (con su historia) → 3 clase (con su explicación)
   → 4 nombre y resumen. Volver atrás no pierde lo elegido: la selección
   vive en memoria y en sessionStorage por si la página se recarga. */
let creationCatalog = null;
let creation = loadCreation();

function loadCreation() {
  try {
    return JSON.parse(sessionStorage.getItem("game_ank_creation") || "{}");
  } catch (e) { return {}; }
}
function saveCreation() {
  try { sessionStorage.setItem("game_ank_creation", JSON.stringify(creation)); }
  catch (e) {}
}
function clearCreation() {
  creation = {};
  try { sessionStorage.removeItem("game_ank_creation"); } catch (e) {}
}
async function catalog() {
  if (!creationCatalog) creationCatalog = await api("/api/catalog/creation");
  return creationCatalog;
}
function creationHead(step, title, subtitle) {
  const labels = ["Facción", "Raza", "Clase", "Nombre"];
  return `
    <p class="small muted">Crear personaje · Paso ${step} de 4</p>
    <div class="steps">${labels.map((label, i) =>
      `<span class="${i + 1 === step ? "on" : i + 1 < step ? "done" : ""}">${i + 1}. ${label}</span>`).join("")}</div>
    <div class="bar xp"><i style="width:${step * 25}%"></i></div>
    <h1 class="screen-title">${title}</h1>
    <p class="muted">${subtitle}</p>`;
}
function pickCard(selected, onclick, inner, extraCls = "") {
  return `<div class="card pick ${extraCls} ${selected ? "selected" : ""}" onclick="${onclick}"
    role="button" aria-pressed="${selected ? "true" : "false"}">${inner}
    ${selected ? `<p class="picked">${icon("check")} Elegido</p>` : ""}</div>`;
}
/* Perfil cualitativo de clase para comparar de un vistazo. No son
   valores de juego: salen del rol declarado de cada clase. */
function classProfile(cls) {
  const role = (cls.role || "").toLowerCase();
  const has = word => role.includes(word);
  const bars = [
    ["Defensa", has("defensa") ? 90 : has("híbrido") ? 55 : 35],
    ["Daño", has("daño") ? 90 : has("híbrido") ? 60 : 45],
    ["Apoyo", (has("apoyo") || has("sanación")) ? 90 : has("control") ? 60 : 30]
  ];
  return bars.map(([label, value]) =>
    `<div class="statbar"><span>${label}</span>${bar(value, 100, "profile")}</div>`).join("");
}
window.pickFaction = id => {
  if (creation.faction_id !== id) {
    creation = { faction_id: id };
  }
  saveCreation();
  route();
};
window.pickRace = id => {
  if (creation.race_id !== id) {
    creation.race_id = id;
    delete creation.class_id;
  }
  saveCreation();
  route();
};
window.pickClass = id => {
  creation.class_id = id;
  saveCreation();
  route();
};

async function pageCrear(step = 1) {
  loading();
  const data = await catalog();
  syncChrome("crear");
  const faction = data.factions.find(f => f.id === creation.faction_id);
  const race = faction
    ? (data.races[faction.id] || []).find(r => r.id === creation.race_id) : null;
  const cls = race
    ? data.classes.find(c => c.id === creation.class_id &&
        race.compatible_classes.includes(c.id)) : null;
  if (step > 1 && !faction) { location.hash = "#/crear"; return; }
  if (step > 2 && !race) { location.hash = "#/crear/raza"; return; }
  if (step > 3 && !cls) { location.hash = "#/crear/clase"; return; }

  if (step === 1) {
    view.innerHTML = `
      ${creationHead(1, "Elige tu facción",
        "Dos caminos, una misma herida. Ninguna facción es completamente buena ni completamente malvada: elige las ideas que quieras defender.")}
      ${data.factions.map(f => pickCard(f.id === creation.faction_id,
        `pickFaction('${f.id}')`, `
        <h2>${factionIcon(f.id)} ${esc(f.name)}</h2>
        <p><i>«${esc(f.motto)}»</i></p>
        <p>${esc(f.description)}</p>
        <details class="more" onclick="event.stopPropagation()">
          <summary>Leer su historia</summary>
          <p>${esc(f.story || "")}</p>
          <p class="small"><span class="chip gold">${esc(f.path || "")}</span></p>
        </details>
        <div class="race-chips">${(data.races[f.id] || []).map(r =>
          `<span class="race-chip">${raceIcon(r.id)} ${esc(r.name)}</span>`).join("")}</div>`,
        "faction-" + f.id)).join("")}
      <div class="sticky-actions">
        <button onclick="go('inicio')">${icon("back")} Volver</button>
        <button class="primary" ${faction ? "" : "disabled"}
          onclick="go('crear/raza')">Continuar: elegir raza</button>
      </div>
      ${faction ? "" : `<p class="small muted center">Toca una facción para elegirla.</p>`}`;
    return;
  }

  if (step === 2) {
    const className = id => {
      const found = data.classes.find(c => c.id === id);
      return found ? `<span class="race-chip">${classIcon(found.id)} ${esc(found.name)}</span>` : id;
    };
    view.innerHTML = `
      ${creationHead(2, `Elige tu raza · ${esc(faction.name)}`,
        "Compara talento y clases de un vistazo; toca una raza para elegirla y abre su historia si quieres leerla.")}
      <div class="race-grid">
      ${(data.races[faction.id] || []).map(r => pickCard(
        r.id === creation.race_id, `pickRace('${r.id}')`, `
        <div class="race-head"><span class="race-emblem">${raceIcon(r.id)}</span>
          <h2>${esc(r.name)}</h2></div>
        <p class="talent">${icon("spark")} ${esc(r.talent)}</p>
        <div class="race-chips">${r.compatible_classes.map(className).join("")}</div>
        <details class="more" onclick="event.stopPropagation()">
          <summary>Historia y descripción</summary>
          <p class="small">${esc(r.description)}</p>
          <p class="small">${esc(r.history || "")}</p>
        </details>`, "race-card")).join("")}
      </div>
      <div class="sticky-actions">
        <button onclick="go('crear')">${icon("back")} Facción</button>
        <button class="primary" ${race ? "" : "disabled"}
          onclick="go('crear/clase')">Continuar: elegir clase</button>
      </div>
      ${race ? "" : `<p class="small muted center">Toca una raza para elegirla.</p>`}`;
    return;
  }

  if (step === 3) {
    const classes = data.classes.filter(c =>
      race.compatible_classes.includes(c.id));
    view.innerHTML = `
      ${creationHead(3, `Elige tu clase · ${esc(race.name)}`,
        "Estas son las clases que tu raza puede usar. Compara su perfil y toca la tuya.")}
      ${classes.map(c => pickCard(c.id === creation.class_id,
        `pickClass('${c.id}')`, `
        <div class="class-card">
          ${portrait(c.art, c.name)}
          <div>
            <h2>${classIcon(c.id)} ${esc(c.name)}</h2>
            <p><span class="chip gold">${esc(c.role)}</span></p>
            ${classProfile(c)}
            <p class="small">${esc(c.description)}</p>
          </div>
        </div>
        <details class="more" onclick="event.stopPropagation()">
          <summary>Cómo se juega y en grupo</summary>
          <p class="small">${esc(c.explanation || "")}</p>
          <p class="small"><b>Cómo se juega:</b> ${esc(c.playstyle || "")}</p>
          <p class="small"><b>En grupo:</b> ${esc(c.group_role || "")}</p>
        </details>`)).join("")}
      <div class="sticky-actions">
        <button onclick="go('crear/raza')">${icon("back")} Raza</button>
        <button class="primary" ${cls ? "" : "disabled"}
          onclick="go('crear/nombre')">Continuar: nombre</button>
      </div>
      ${cls ? "" : `<p class="small muted center">Toca una clase para elegirla.</p>`}`;
    return;
  }

  view.innerHTML = `
    ${creationHead(4, "Nombre y resumen",
      "Así empezará tu historia. Revisa tu elección y ponle nombre a tu héroe.")}
    <div class="card">
      <div class="slot"><span class="muted">Facción</span>
        <b>${factionIcon(faction.id)} ${esc(faction.name)}</b></div>
      <div class="slot"><span class="muted">Raza</span>
        <b>${raceIcon(race.id)} ${esc(race.name)}</b></div>
      <div class="slot"><span class="muted">Talento racial</span>
        <span>${esc(race.talent)}</span></div>
      <div class="slot"><span class="muted">Clase</span>
        <b>${classIcon(cls.id)} ${esc(cls.name)}</b></div>
      <div class="slot"><span class="muted">Rol</span>
        <span>${esc(cls.role)}</span></div>
      <p class="small muted">${esc(cls.playstyle || "")}</p>
    </div>
    <div class="card">
      <div id="create-msg"></div>
      <label>Nombre de tu héroe</label>
      <input id="name" maxlength="20" autocomplete="off"
        placeholder="Nombre de tu héroe" value="${esc(creation.name || "")}">
      <p class="small muted">Entre 3 y 20 caracteres: letras, números,
      espacios, guiones o guiones bajos. La palabra ANK es un nombre
      reservado del propietario.</p>
      <div class="btnrow">
        <button onclick="go('crear/clase')">← Clase</button>
        <button class="primary" id="create">Crear personaje</button>
      </div>
    </div>`;
  const nameEl = document.getElementById("name");
  nameEl.oninput = () => { creation.name = nameEl.value; saveCreation(); };
  document.getElementById("create").onclick = async () => {
    const btn = document.getElementById("create");
    const name = nameEl.value.trim();
    const showMsg = msg => {
      document.getElementById("create-msg").innerHTML =
        `<div class="alert" role="alert">${esc(msg)}</div>`;
      toast(msg);
      window.scrollTo(0, 0);
    };
    if (name.length < 3) { showMsg("El nombre debe tener al menos 3 caracteres."); return; }
    btn.disabled = true;
    btn.innerHTML = `<span class="spin"></span> Creando tu héroe…`;
    try {
      const created = await api("/api/characters", { method: "POST", body: {
        name, faction_id: faction.id, race_id: race.id, class_id: cls.id
      } }, 0);
      clearCreation();
      setCharacter(created.id);
      await loadAccount();
      toast(`${created.name} ha llegado a Alderyn.`);
      go("inicio");
    } catch (err) {
      btn.disabled = false;
      btn.textContent = "Crear personaje";
      showMsg(friendlyError(err));
    }
  };
}

/* ---------- Ficha de objeto (hoja desplegable) ----------
   Patrón clásico de MMORPG, diseño propio de GAME ANK: al tocar un
   objeto sube desde abajo un contenedor con toda su información en
   orden fijo: nombre por rareza, tipo y ranura, daño/armadura,
   atributos, nivel requerido, comparación con lo equipado, historia,
   valor y acciones. */
const sheetItems = new Map();
let sheetSeq = 0;
function registerSheetItem(item, actions, extra = "") {
  const key = "s" + (++sheetSeq);
  sheetItems.set(key, { item, actions, extra });
  return key;
}
window.closeSheet = () => {
  document.getElementById("sheet").hidden = true;
  document.getElementById("sheet-backdrop").hidden = true;
};
window.openItemSheet = key => {
  const entry = sheetItems.get(key);
  if (!entry) return;
  const { item, actions, extra } = entry;
  const c = character();
  const levelOk = !c || c.level >= item.level;
  const change = (item.attack_change !== undefined) ? `
    <div class="sheet-compare">
      <p class="small muted">Frente a lo que llevas puesto
        (<b>${esc(item.equipped_name)}</b>):</p>
      <p><span class="stat ${item.attack_change >= 0 ? "up" : "down"}">
        ${icon("sword")} Ataque ${item.attack_change >= 0 ? "+" : ""}${item.attack_change}</span>
      <span class="stat ${item.defense_change >= 0 ? "up" : "down"}">
        ${icon("shield")} Defensa ${item.defense_change >= 0 ? "+" : ""}${item.defense_change}</span></p>
    </div>` : "";
  const sheet = document.getElementById("sheet");
  sheet.innerHTML = `
    <div class="sheet-grab" onclick="closeSheet()"></div>
    <button class="sheet-close" onclick="closeSheet()" aria-label="Cerrar">✕</button>
    <div class="sheet-head">
      ${item.art ? `<img class="sheet-art" src="${item.art}" alt="">`
        : `<div class="sheet-icon rarity-border-${item.rarity}">${itemIcon(item)}</div>`}
      <div class="grow">
        <h2 class="sheet-name rarity-${item.rarity}">${esc(item.name)}${item.quantity > 1 ? ` <span class="muted">×${item.quantity}</span>` : ""}</h2>
        <p class="small muted">${esc(item.rarity_name || "")} · ${esc(item.kind_name || "Objeto")}</p>
        <p class="small"><span class="chip">${esc(item.slot_name || "")}</span></p>
      </div>
    </div>
    <div class="sheet-stats">
      ${item.attack ? `<p class="sheet-big">${icon("sword")} +${item.attack} <span class="muted small">de ataque</span></p>` : ""}
      ${item.defense ? `<p class="sheet-big">${icon("shield")} +${item.defense} <span class="muted small">de defensa</span></p>` : ""}
      ${item.attack ? `<p class="stat up">+${item.attack} Ataque</p>` : ""}
      ${item.defense ? `<p class="stat up">+${item.defense} Defensa</p>` : ""}
      <p class="${levelOk ? "muted" : "req-bad"} small">Nivel requerido: ${item.level}${levelOk ? "" : " (todavía no llegas)"}</p>
    </div>
    ${change}
    ${extra}
    ${item.description ? `<p class="sheet-flavor">«${esc(item.description)}»</p>` : ""}
    <p class="small muted">Valor: <span class="gold-text">${icon("coin")} ${item.price} de oro</span></p>
    <div class="btnrow">${actions}</div>`;
  document.getElementById("sheet-backdrop").hidden = false;
  sheet.hidden = false;
  sheet.scrollTop = 0;
};
function itemRow(item, actions, extra = "") {
  const key = registerSheetItem(item, actions, extra);
  const kindLabel = ({
    weapon: "Arma", armor: "Armadura", accessory: "Accesorio",
    material: "Material", consumable: "Consumible"
  })[item.kind] || "Objeto";
  const stats = [
    item.attack ? `${icon("sword")} +${item.attack} ataque` : "",
    item.defense ? `${icon("shield")} +${item.defense} defensa` : ""
  ].filter(Boolean).join(" · ");
  const level = item.level ? `Nivel ${item.level}` : "";
  const detail = [item.slot_name || kindLabel, level, stats].filter(Boolean).join(" · ");
  return `<button class="item-row" onclick="openItemSheet('${key}')">
    <span class="item-row-icon rarity-border-${item.rarity} item-kind-${item.kind || "other"}">${itemIcon(item)}</span>
    <span class="grow item-row-main">
      <b class="rarity-${item.rarity}">${esc(item.name)}</b>${item.quantity > 1 ? ` <span class="muted">×${item.quantity}</span>` : ""}
      <span class="small muted item-row-sub">${detail}</span>
    </span>
    <span class="muted">›</span>
  </button>`;
}
function itemCard(item, actions) { return itemRow(item, actions); }

let mochilaFilter = "todo";
window.setMochilaFilter = filter => { mochilaFilter = filter; route(); };
async function pageMochila() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/inventory`);
  updateCharacterState(data.character, "mochila");
  const filters = [["todo", "Todo"], ["weapon", "Armas"],
    ["armor", "Armadura"], ["accessory", "Accesorios"],
    ["material", "Materiales"], ["consumable", "Consumibles"]];
  const shown = mochilaFilter === "todo" ? data.items
    : data.items.filter(item => item.kind === mochilaFilter);
  const pieces = data.items.reduce((n, item) => n + item.quantity, 0);
  view.innerHTML = `
    <h1 class="screen-title">${icon("bag")} Mochila</h1>
    <p class="muted">${esc(data.character.display_name)} ·
    ${icon("coin")} ${data.character.gold} oro ·
    <b>${data.items.length} objetos</b> (${pieces} piezas).
    Toca un objeto para ver su ficha y compararlo con lo equipado.</p>
    <div class="filter-row">${filters.map(([id, label]) =>
      `<button class="${mochilaFilter === id ? "on" : ""}"
        onclick="setMochilaFilter('${id}')">${label}</button>`).join("")}</div>
    ${shown.length ? shown.map(item => itemCard(item, `
      <div class="btnrow">
        ${item.kind === "consumable"
          ? `<button class="primary" onclick="useItem('${item.item_id}')">Usar</button>`
          : item.slot
            ? `<button class="primary" onclick="equipItem('${item.item_id}')">Equipar</button>` : ""}
        <button onclick="sellItem('${item.item_id}', ${item.quantity}, ${item.price})">Vender</button>
        <button onclick="moveItem('${item.item_id}', true)">Al banco</button>
      </div>`)).join("")
      : `<div class="card center muted">${data.items.length
          ? "No tienes objetos de este tipo en la mochila."
          : "Tu mochila está vacía. Explora y completa misiones para conseguir equipo."}</div>`}
    <div class="btnrow"><button class="primary" onclick="go('equipo')">
      ${icon("shield")} Ver mi equipo puesto</button></div>
    <h2>${icon("bank")} Banco</h2>
    <p class="muted small">El banco guarda objetos a salvo fuera de tu
    mochila: lo que dejes aquí no se pierde y puedes recogerlo cuando
    quieras. Tienes <b>${data.bank.length} objetos</b> guardados.</p>
    ${data.bank.length ? data.bank.map(item => itemCard(item, `
      <div class="btnrow"><button class="primary" onclick="moveItem('${item.item_id}', false)">A la mochila</button></div>`)).join("")
      : `<div class="card center muted">El banco está vacío. Desde la ficha de un objeto puedes enviarlo aquí con «Al banco».</div>`}`;
}

window.useItem = async itemId => {
  closeSheet();
  try {
    const res = await api(`/api/characters/${character().id}/use-item`,
      { method: "POST", body: { item_id: itemId } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.equipItem = async itemId => {
  closeSheet();
  try {
    await api(`/api/characters/${character().id}/equip`,
      { method: "POST", body: { item_id: itemId } }, 0);
    toast("Objeto equipado.");
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.unequipItem = async slot => {
  closeSheet();
  try {
    await api(`/api/characters/${character().id}/unequip`,
      { method: "POST", body: { slot } }, 0);
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.moveItem = async (itemId, toBank) => {
  closeSheet();
  try {
    await api(`/api/characters/${character().id}/move-item`,
      { method: "POST", body: { item_id: itemId, quantity: 1, to_bank: toBank } }, 0);
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.sellItem = async (itemId, owned, suggested) => {
  closeSheet();
  const quantity = Number(prompt(`¿Cuántos vendes? Tienes ${owned}.`, "1"));
  if (!quantity) return;
  const price = Number(prompt("Precio total en oro (comisión 5%):", String(suggested * quantity)));
  if (!price) return;
  try {
    const res = await api(`/api/characters/${character().id}/market/sell`,
      { method: "POST", body: { item_id: itemId, quantity, price } }, 0);
    toast(res.message);
    go("mercado");
  } catch (err) { toast(friendlyError(err)); }
};


/* ---------- Mi equipo: ranuras a los lados, retrato en el centro ---------- */
const LEFT_SLOTS = ["head", "amulet", "cloak", "chest", "hands"];
const RIGHT_SLOTS = ["weapon", "offhand", "legs", "feet", "ring"];
function equipSlot(slot) {
  if (!slot.item) {
    return `<button class="equip-slot empty" onclick="go('mochila')"
      aria-label="${esc(slot.slot_name)} vacío, ir a la mochila">
      <span class="equip-icon">${slotIcon(slot.slot)}</span>
      <span class="equip-slot-name">${esc(slot.slot_name)}</span>
    </button>`;
  }
  const key = registerSheetItem(slot.item,
    `<button class="danger" onclick="unequipItem('${slot.slot}')">Quitar pieza</button>
     <button onclick="closeSheet();go('mochila')">Buscar otra en la mochila</button>`,
    `<p class="small muted">Pieza puesta en: ${esc(slot.slot_name)}</p>`);
  return `<button class="equip-slot rarity-border-${slot.item.rarity}"
    onclick="openItemSheet('${key}')"
    aria-label="${esc(slot.slot_name)}: ${esc(slot.item.name)}">
    <span class="equip-icon">${slotIcon(slot.slot)}</span>
    <span class="equip-slot-name rarity-${slot.item.rarity}">${esc(slot.item.name)}</span>
  </button>`;
}
async function pageEquipo() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const [detail, data] = await Promise.all([
    api(`/api/characters/${c.id}`),
    api(`/api/characters/${c.id}/inventory`),
  ]);
  updateCharacterState(detail, "equipo");
  const bySlot = {};
  data.equipment.forEach(slot => { bySlot[slot.slot] = slot; });
  const column = ids => `<div class="equip-col">${ids.map(id =>
    bySlot[id] ? equipSlot(bySlot[id]) : "").join("")}</div>`;
  view.innerHTML = `
    <h1 class="screen-title">${icon("shield")} Mi equipo</h1>
    <p class="muted small">Toca una pieza para ver su ficha completa.
    Toca un hueco vacío para buscar en tu mochila.</p>
    <div class="card equip-stage">
      ${column(LEFT_SLOTS)}
      <div class="equip-center">
        ${portrait(detail.class_art, detail.class_name)}
        <p class="equip-name">${esc(detail.display_name)}</p>
        <p class="small muted">${raceIcon(detail.race_id)} ${esc(detail.race_name)} ·
          ${classIcon(detail.class_id)} ${esc(detail.class_name)}<br>
          ${esc(detail.faction_name)} · Nivel ${detail.level}</p>
      </div>
      ${column(RIGHT_SLOTS)}
    </div>
    <div class="card">
      <h3>Tus atributos</h3>
      <div class="slot"><span class="muted">${icon("heart")} Salud</span>
        <b>${detail.hp}/${detail.max_hp}</b></div>
      <div class="slot"><span class="muted">${icon("sword")} Ataque</span>
        <b>${detail.attack}</b><span class="small muted">base ${detail.base_attack}
        + equipo ${detail.equipment_attack_bonus}</span></div>
      <div class="slot"><span class="muted">${icon("shield")} Defensa</span>
        <b>${detail.defense}</b><span class="small muted">base ${detail.base_defense}
        + equipo ${detail.equipment_defense_bonus}</span></div>
      <div class="slot"><span class="muted">Piezas puestas</span>
        <b>${detail.equipment_piece_count} de ${data.equipment.length}</b></div>
      <div class="slot"><span class="muted">${icon("coin")} Oro</span><b>${detail.gold}</b></div>
    </div>
    <div class="btnrow">
      <button onclick="go('mochila')">${icon("bag")} Ir a la mochila</button>
      <button onclick="go('mercado')">${icon("market")} Mercado</button>
    </div>`;
}

/* ---------- Explorar / combate ---------- */
function enemyThumb(e) {
  if (e.art) return `<div class="enemy-thumb"><img src="${e.art}" alt="" loading="lazy"></div>`;
  const name = e.rank === "boss" ? "crown" : e.rank === "elite" ? "warn" : "paw";
  return `<div class="enemy-thumb">${icon(name)}</div>`;
}
function rankLabel(e) {
  return e.rank === "boss" ? `${icon("crown")} Jefe`
    : e.rank === "elite" ? `${icon("warn")} Élite` : "Normal";
}
async function pageExplorar() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/explore`);
  const prof = await api(`/api/characters/${c.id}/professions`).catch(() => null);
  updateCharacterState(data.character || data, "explorar");
  if (data.battle) { renderBattle(data.battle); return; }
  view.innerHTML = `
    <h1 class="screen-title">${icon("swords")} Explorar</h1>
    <div class="zone-head">
      <span class="zone-ic">${icon("compass")}</span>
      <p>${icon("heart")} <b>${data.hp}/${data.max_hp}</b>
      <span class="muted small">· recuperas +${data.regen_per_minute} por minuto fuera de combate</span></p>
      ${bar(data.hp, data.max_hp)}
      <p class="small muted">Enemigos de tu región y tu rango de nivel.
      Nivel recomendado: el de cada enemigo; si te supera, pega más fuerte.</p>
    </div>
    <div class="card inn-card">
      <h3>${icon("bed")} Posada del Refugio</h3>
      <p class="small muted">Recupera toda tu salud fuera de combate. Cuesta 5 oro por nivel de personaje (mínimo 10).</p>
      <div class="btnrow"><button ${data.hp >= data.max_hp ? "disabled" : ""}
        class="primary" onclick="restAtInn()">Descansar · ${Math.max(10, (c.level || 1) * 5)} oro</button></div>
    </div>
    ${prof && prof.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> ·
      +${prof.active_buffs.attack_bonus} ataque · +${prof.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${prof.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${prof && prof.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${prof.skinning_pending
      ? `: <b>${esc(prof.skinning_pending.enemy_name)}</b> · da ${esc(prof.skinning_pending.resource)}
      (Desuello ${prof.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : prof && prof.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(prof.skinning_pending.enemy_name)}</b>: con Desuello
      ${prof.skinning_pending.skill_required} da ${esc(prof.skinning_pending.resource)}.</p>
      <div class="btnrow"><button onclick="go('profesiones')">🛠️ Aprender Desuello</button></div></div>` : ""}
    ${prof && prof.nodes.length ? `<div class="btnrow">
      <button onclick="go('profesiones')">⛏️ Recolección: ${prof.nodes.filter(n => n.available).length} puntos disponibles</button></div>` : ""}
    ${battleHistory.length ? `<div class="log battle-history">${battleHistory.map(
      line => `<p>${esc(line)}</p>`).join("")}</div>` : ""}
    ${data.enemies.map(e => `
      <div class="card enemy-card">
        ${enemyThumb(e)}
        <div>
          <div class="row"><b class="grow">${esc(e.name)}</b>
            <span class="chip">${rankLabel(e)} · Nv ${e.level}</span></div>
          <p class="muted small">${esc(e.description)}</p>
          <p><span class="chip">${icon("star")} +${e.xp_reward || 0} XP</span>
             <span class="chip gold">${icon("coin")} +${e.gold_reward || 0} oro</span>
             <span class="chip">${icon("heart")} ${e.hp} salud</span>
             ${e.skinning ? `<span class="chip">🐾 Desuello ${e.skinning.skill_required}: ${esc(e.skinning.resource)}</span>` : ""}</p>
          <div class="btnrow"><button class="primary" onclick="startFight('${e.enemy_id}')">Combatir</button></div>
        </div>
      </div>`).join("")}`;
}
window.restAtInn = async () => {
  try {
    const res = await api(`/api/characters/${character().id}/rest`,
      { method: "POST", body: {} }, 0);
    if (res.character) updateCharacterState(res.character, "explorar");
    toast(res.message);
    await loadAccount();
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.skinCorpse = async () => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/skin`,
      { method: "POST", body: {} }, 0);
    toast(res.message + (res.skill_up ? ` Desuello ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
function renderBattle(battle) {
  const c = character();
  updateCharacterState({ hp: battle.player_hp, max_hp: battle.player_max_hp },
    "explorar");
  const e = battle.enemy;
  const abilities = battle.abilities.filter(a =>
    !battle.skill || a.id !== battle.skill.id);
  const floatFor = who => lastFloat && lastFloat[who]
    ? `<span class="float-dmg ${lastFloat[who] > 0 ? "heal" : ""}">${
        lastFloat[who] > 0 ? "+" : ""}${lastFloat[who]}</span>` : "";
  view.innerHTML = `
    <h1 class="screen-title">${icon("swords")} Combate · Ronda ${battle.round}</h1>
    <div class="card">
      <div class="versus">
        <div class="fighter ${lastFloat && lastFloat.player < 0 ? "shake" : ""}">
          ${floatFor("player")}
          ${portrait(c && c.class_art, c ? c.class_name : "")}
          <p class="fighter-name">${c ? esc(c.display_name) : "Tú"}</p>
          <p class="small">${icon("heart")} <b>${battle.player_hp}/${battle.player_max_hp}</b></p>
          ${bar(battle.player_hp, battle.player_max_hp)}
        </div>
        <span class="vs">VS</span>
        <div class="fighter ${lastFloat && lastFloat.enemy < 0 ? "shake" : ""}">
          ${floatFor("enemy")}
          ${e.art ? portrait(e.art, e.name)
            : `<div class="portrait portrait-empty">${icon(
                e.rank === "boss" ? "crown" : e.rank === "elite" ? "warn" : "paw",
                "ic-big")}</div>`}
          <p class="fighter-name">${esc(e.name)}</p>
          <p class="small">${rankLabel(e)} · Nv ${e.level || "?"} ·
            ${icon("heart")} <b>${battle.enemy_hp}/${battle.enemy_max_hp}</b></p>
          ${bar(battle.enemy_hp, battle.enemy_max_hp, "enemy")}
        </div>
      </div>
      ${battleHistory.length ? `<div class="log battle-history" id="battle-history">${
        battleHistory.map(line => `<p>${esc(line)}</p>`).join("")}</div>` : ""}
      ${battle.enemy_gone
        ? `<p class="muted">Este enemigo ya no existe en el catálogo.</p>
           <div class="btnrow"><button class="danger" onclick="fleeFight()">Cerrar encuentro</button></div>`
        : `<div class="ability-grid">
             <button class="primary" onclick="fightAction('attack')">${icon("sword")} Atacar</button>
             ${battle.skill ? `<button onclick="fightAction('skill')">${icon("spark")} ${esc(battle.skill.name)}</button>` : ""}
             ${abilities.map(a => `
               <button onclick="fightAction('${a.id}')">${icon("spark")} ${esc(a.name)}
                 <span class="small muted">cada ${a.cooldown} rondas${a.heal ? ` · ${icon("heart")}+${a.heal}` : ""}</span>
               </button>`).join("")}
             <button class="ghost" onclick="fleeFight()">${icon("run")} Huir</button>
           </div>`}
    </div>`;
  const historyEl = document.getElementById("battle-history");
  if (historyEl) historyEl.scrollTop = historyEl.scrollHeight;
  lastFloat = null;
  lastEnemyHp = battle.enemy_hp;
}
window.startFight = async enemyId => {
  try {
    battleHistory = [];
    const res = await api(`/api/characters/${character().id}/fight/start`,
      { method: "POST", body: { enemy_id: enemyId } }, 0);
    if (res.message) battleHistory.push(res.message.replace(/^[^A-Za-zÁÉÍÓÚ¡]+/, ""));
    renderBattle(res.battle);
  } catch (err) { toast(friendlyError(err)); route(); }
};
window.fightAction = async action => {
  const before = character();
  const prevPlayerHp = before ? before.hp : null;
  try {
    const res = await api(`/api/characters/${character().id}/fight/action`,
      { method: "POST", body: { action } }, 0);
    if (res.log) battleHistory.push(res.log);
    if (res.character) updateCharacterState(res.character, "explorar");
    if (res.outcome === "active" && res.battle) {
      lastFloat = {
        player: prevPlayerHp === null ? 0 : res.battle.player_hp - prevPlayerHp,
        enemy: lastEnemyHp === null ? 0 : res.battle.enemy_hp - lastEnemyHp
      };
      renderBattle(res.battle);
    } else if (res.outcome === "won") {
      battleHistory.push(`Victoria · +${res.xp_reward} XP · +${res.gold_reward} monedas`
        + (res.level_up ? ` · ¡Nivel ${res.character.level}!` : "")
        + (res.drop ? ` · Botín: ${res.drop.name} (míralo en tu mochila)` : ""));
      (res.quest_updates || []).forEach(q =>
        battleHistory.push(`${q.title}: ${q.progress}/${q.count}`));
      await loadAccount();
      route();
    } else {
      battleHistory.push("Te han llevado de vuelta al Refugio. Tu salud quedó en 0 y se regenera fuera de combate.");
      await loadAccount();
      route();
    }
  } catch (err) { toast(friendlyError(err)); route(); }
};
window.fleeFight = async () => {
  try {
    const res = await api(`/api/characters/${character().id}/fight/flee`,
      { method: "POST", body: {} }, 0);
    if (res.character) updateCharacterState(res.character, "explorar");
    if (res.message) battleHistory.push(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); route(); }
};

/* ---------- Misiones ---------- */
async function pageMisiones() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/quests`);
  setBadge("misiones", data.quests.filter(q => q.ready).length +
    (data.daily && data.daily.ready ? 1 : 0));
  syncChrome("misiones");
  const daily = data.daily;
  const visible = data.quests.filter(q =>
    q.status === "active" || (q.unlocked && q.status !== "completed"));
  const locked = data.quests.filter(q => !q.unlocked && q.status !== "completed");
  const done = data.quests.filter(q => q.status === "completed");
  view.innerHTML = `
    <h1 class="screen-title">${icon("scroll")} Misiones</h1>
    ${daily ? `<div class="card daily-contract-card">
      <h3>${icon("sun")} Contrato diario</h3>
      ${daily.enemy ? `<p>${daily.enemy.icon} <b>${esc(daily.enemy.name)}</b> · Nivel ${daily.enemy.level}</p>` : ""}
      ${bar(daily.progress, daily.target_count, "xp")}
      <p>Progreso: <b>${daily.progress}/${daily.target_count}</b> ·
         Recompensa: +${daily.xp_reward} XP · +${daily.gold_reward} oro
         ${daily.item_reward ? `· 🎁 ${esc(daily.item_reward.name)}` : ""}</p>
      ${daily.status === "completed" ? `<p class="muted">✅ Ya completaste el encargo de hoy.</p>`
        : daily.ready ? `<div class="btnrow"><button class="primary" onclick="claimDaily()">Reclamar recompensa</button></div>`
        : daily.enemy ? `<div class="btnrow"><button onclick="startFight('${daily.enemy.enemy_id}');go('explorar')">⚔️ Cazar objetivo</button></div>` : ""}
    </div>` : ""}
    ${visible.map(q => questCard(q)).join("")}
    ${locked.length ? `<h2>${icon("lock")} Próximas</h2>${locked.slice(0, 6).map(q => `
      <div class="card quest-locked"><b>${esc(q.title)}</b>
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
  return `<div class="card quest-card ${q.ready ? "quest-ready" : q.status === "active" ? "quest-active" : "quest-available"}">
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
  } catch (err) { toast(friendlyError(err)); }
};
window.questChoice = async (questId, choiceId) => {
  try {
    const res = await api(`/api/characters/${character().id}/quests/choice`,
      { method: "POST", body: { quest_id: questId, choice_id: choiceId } }, 0);
    toast(res.message.split("\n")[0].slice(0, 140));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.claimDaily = async () => {
  try {
    const res = await api(`/api/characters/${character().id}/daily/claim`,
      { method: "POST", body: {} }, 0);
    toast(`🏆 +${res.xp_reward} XP · +${res.gold_reward} oro`);
    await loadAccount();
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Mercado ---------- */
async function pageMercado() {
  const c = character();
  if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/market`);
  syncChrome("mas");
  const inv = data.inventory || [];
  const merchants = data.npc_merchants || [];
  const orders = data.npc_orders || [];
  const npcRows = inv.filter(i => i.npc_prices).map(i => itemRow(i,
    merchants.map(m => `<button onclick="marketNpcSell('${esc(i.item_id)}','${esc(m.id)}',${i.quantity},${i.npc_prices[m.id]})">${m.icon} 🪙 ${i.npc_prices[m.id]}</button>`).join(""),
    `<p class="small muted">Mejor precio NPC: ${i.npc_best ? `${i.npc_best.icon} ${esc(i.npc_best.npc_name)} a 🪙 ${i.npc_best.unit_price} c/u` : "—"}</p>`)).join("");
  view.innerHTML = `
    <h1 class="screen-title">${icon("market")} Mercado</h1>
    <p class="muted">Tu oro: <b>🪙 ${data.character.gold}</b> · Comisión de venta 5% ·
    las ofertas caducan a las 72 horas.</p>
    <h2 class="market-section-title">${icon("gem")} Ofertas de jugadores</h2>
    ${data.listings.length ? data.listings.map(l => itemRow(l.item, `
      ${l.mine
        ? `<button class="danger" onclick="marketCancel(${l.listing_id})">Retirar oferta</button>`
        : `<button class="primary" onclick="marketBuy(${l.listing_id}, ${l.price})">Comprar por 🪙 ${l.price}</button>`}`,
      `<p class="small muted">Vende: ${esc(l.seller_name)}${l.mine ? " (tú)" : ""} ·
        Precio de la oferta: <b class="gold-text">🪙 ${l.price}</b>${l.quantity > 1 ? ` · ×${l.quantity}` : ""}</p>`)).join("")
      : emptyState("market", "Todavía no hay ofertas",
          "Sé el primero: vende un objeto de tu mochila y otros jugadores lo verán aquí.",
          "mochila", "Vender desde la mochila")}
    ${data.listings.length ? `<div class="btnrow"><button onclick="go('mochila')">${icon("bag")} Vender desde la mochila</button></div>` : ""}
    <h2 class="market-section-title">${icon("market")} Mercado NPC</h2>
    <p class="muted small">Los comerciantes compran cualquier objeto vendible de tu mochila al instante.
      Hoy vendiste <b>${data.npc_sales_today}/${data.npc_daily_limit}</b> unidades por 🪙 ${data.npc_gold_today}.</p>
    <div class="card npc-orders-card">
      <h3>${icon("calendar")} Pedidos del día</h3>
      ${orders.length ? orders.map(o => {
        const have = inv.find(i => i.item_id === o.item_id);
        const qty = have ? Math.min(have.quantity, o.remaining) : 0;
        return `<div class="row"><div class="grow"><b>${o.npc_icon} ${esc(o.npc_name)}</b> busca
          ${esc(o.item_name)} ×${o.remaining}
          <div class="small">Paga <b class="gold-text">🪙 ${o.unit_price}</b> c/u · quedan ${o.remaining}/${o.quantity}
          · hasta ${esc((o.expires_at || "").slice(11, 16))} UTC</div></div>
          ${qty ? `<button class="primary" onclick="marketNpcOrder(${o.order_id},'${esc(o.npc_id)}','${esc(o.item_id)}',${qty})">Vender ${qty} (🪙 ${qty * o.unit_price})</button>`
                : `<span class="chip">No tienes ese objeto</span>`}</div>`;
      }).join("") : `<p class="muted small">Hoy no hay pedidos especiales; los comerciantes siguen comprando tu mochila abajo.</p>`}
    </div>
    <div class="card npc-merchants-card"><h3>${icon("people")} Comerciantes</h3>
      ${merchants.map(m => `<p class="small"><b>${m.icon} ${esc(m.name)}</b> · ${esc(m.title)} —
        ${esc(m.greeting)} <span class="muted">Base ${m.rate_percent}% · +${m.bonus_percent}% en ${esc(m.specialty)}</span></p>`).join("")}
      <p class="small muted">Venta directa limitada a ${data.npc_daily_limit} objetos por personaje y día UTC.</p>
    </div>
    <h2 class="market-section-title">${icon("bag")} Vender a NPC desde la mochila</h2>
    ${npcRows || `<div class="card center muted">No tienes objetos vendibles en la mochila.</div>`}`;
}
window.marketNpcSell = async (itemId, npcId, owned, unitPrice) => {
  const raw = prompt(`¿Cuántas unidades vender al NPC? Tienes ${owned} · ${unitPrice} oro c/u`, "1");
  if (raw === null) return;
  const qty = Number(raw);
  if (!Number.isInteger(qty) || qty < 1 || qty > owned) { toast("Cantidad no válida."); return; }
  try {
    const res = await api(`/api/characters/${character().id}/market/npc-sell`,
      { method: "POST", body: { item_id: itemId, quantity: qty, npc_id: npcId } }, 0);
    toast(`✅ ${res.message}`);
    await loadAccount();
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.marketNpcOrder = async (orderId, npcId, itemId, quantity) => {
  if (!confirm(`¿Vender ${quantity} unidad(es) a este pedido NPC?`)) return;
  try {
    const res = await api(`/api/characters/${character().id}/market/npc-sell`,
      { method: "POST", body: { item_id: itemId, quantity, npc_id: npcId, order_id: orderId } }, 0);
    toast(`✅ ${res.message}`);
    await loadAccount();
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.marketBuy = async (listingId, price) => {
  if (!confirm(`¿Comprar por ${price} de oro?`)) return;
  closeSheet();
  try {
    const res = await api(`/api/characters/${character().id}/market/buy`,
      { method: "POST", body: { listing_id: listingId } }, 0);
    toast(`✅ Compraste ${res.item.name}.`);
    await loadAccount();
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.marketCancel = async listingId => {
  closeSheet();
  try {
    const res = await api(`/api/characters/${character().id}/market/cancel`,
      { method: "POST", body: { listing_id: listingId } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Mazmorra, grupo, gremio, amigos, eventos, administración ---------- */
async function act(path, body, after) {
  try {
    const res = await api(path, { method: "POST", body: body || {} }, 0);
    if (res.message) toast(res.message);
    if (after) await after(res); else route();
    return res;
  } catch (err) { toast(friendlyError(err)); return null; }
}
function chatCard(messages, sendFn) {
  return `<h2 class="chat-section-title">${icon("chat")} Chat</h2><div class="card chat-panel">
    ${messages.length ? messages.map(m =>
      `<div class="chat-message"><b class="chat-sender">${esc(m.sender_name)}</b><p>${esc(m.message)}</p></div>`).join("")
      : `<p class="muted small">Sin mensajes todavía.</p>`}
    <input id="chat-text" maxlength="400" placeholder="Escribe un mensaje…">
    <div class="btnrow"><button class="primary" onclick="${sendFn}()">Enviar</button></div>
  </div>`;
}
function memberRows(members, extra) {
  return members.map(m => `<div class="card member-card"><div class="row">
    <div class="grow"><b>${esc(m.name)}</b>
      <div class="muted small">${esc(m.class_name)} · Nivel ${m.level}</div></div>
    <span class="chip">${esc(m.role_name || "")}</span></div>
    ${extra ? extra(m) : ""}</div>`).join("");
}

async function pageMazmorra() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api("/api/characters/" + c.id + "/dungeon");
  syncChrome("mas");
  const comp = data.party_composition || { counts: { tank: 0, healer: 0, damage: 0, support: 0 }, issues: [] };
  const counts = comp.counts || {};
  const partyStatus = data.party_ready
    ? (comp.ideal ? "Composición equilibrada" : "Grupo válido, pero falta daño recomendado")
    : "Grupo todavía no preparado";
  const issueList = (comp.issues || []).map(x => '<li>' + esc(x) + '</li>').join("");
  const partyCard = '<div class="card party-composition-card"><h2>Composición de mazmorra</h2>'
    + '<p class="small muted">Se necesitan exactamente 5 jugadores: 1 Tanque y 1 Sanador obligatorios. La composición ideal añade 3 DPS.</p>'
    + '<div class="row wrap">'
    + '<span class="chip">🛡️ Tanques: ' + (counts.tank || 0) + '</span>'
    + '<span class="chip">💚 Sanadores: ' + (counts.healer || 0) + '</span>'
    + '<span class="chip">⚔️ DPS: ' + (counts.damage || 0) + '</span>'
    + '<span class="chip">✨ Apoyo: ' + (counts.support || 0) + '</span></div>'
    + '<p><b>' + partyStatus + '</b></p>'
    + (data.group ? '<p class="small muted">Grupo: ' + data.group.members.length + '/5 · ' + data.group.members.map(m => esc(m.name) + ' (' + esc(m.role_name || "DPS") + ')').join(' · ') + '</p>'
      : '<p class="small muted">No tienes grupo. Crea uno e invita a cuatro amigos desde la página Grupo.</p>')
    + (issueList ? '<ul class="small">' + issueList + '</ul>' : "")
    + (data.party_ready && !comp.ideal
      ? '<p class="small muted">Daño del grupo reducido a ' + Math.round((comp.damage_multiplier || 1) * 100) + '%. La expedición será más larga y peligrosa.</p>'
      : data.party_ready ? '<p class="small muted">Tanque y sanador cubren la supervivencia; tres DPS mantienen el ritmo de daño.</p>' : "")
    + '</div>';
  const renderActivity = (d, worldBoss = false) => {
    const buttons = d.difficulties.map(m => {
      const enabled = m.unlocked && data.party_ready;
      const label = enabled ? (worldBoss ? "⚔️ Desafiar" : "⚔️ Entrar") : (!m.unlocked ? "🔒" : "⛔");
      return '<button class="' + (enabled ? "primary" : "") + '" ' + (enabled ? "" : "disabled")
        + ' onclick="dungeonRun(\'' + esc(d.id) + '\',\'' + m.id + '\',\'' + esc(m.name) + '\')">'
        + label + ' ' + esc(m.name) + ' (Nv ' + m.min_level + ')</button>';
    }).join("");
    return '<div class="card dungeon-card' + (worldBoss ? ' world-boss-card' : '') + '">'
      + (d.art ? '<img class="art" src="' + esc(d.art) + '" alt="' + esc(d.boss_name) + '" loading="lazy">' : "")
      + '<h2>' + esc(d.icon || "🏰") + ' ' + esc(d.name) + '</h2>'
      + '<p>' + esc(d.description) + '</p>'
      + '<p class="small muted">Jefe: <b>' + esc(d.boss_name) + '</b> · desde nivel ' + d.min_level
      + ' · grupo obligatorio de 5.</p><div class="btnrow">' + buttons + '</div></div>';
  };
  view.innerHTML = '<h1 class="screen-title">' + icon("castle") + ' Mazmorras y jefes de mundo</h1>'
    + '<p class="muted">' + esc(data.character.display_name) + ' · Nivel ' + data.character.level
    + ' · ❤️ ' + data.character.hp + '/' + data.character.max_hp + '</p>'
    + partyCard
    + '<div class="card"><p>🎁 Recompensas de mazmorra de hoy: <b>'
    + Math.min(data.rewards_today ?? 0, data.rewards_limit ?? 4) + '/' + (data.rewards_limit ?? 4) + '</b> · '
    + ((data.rewards_today ?? 0) >= (data.rewards_limit ?? 4)
      ? 'Ya cobraste las recompensas completas de hoy; las siguientes dan la mitad.'
      : 'Las primeras cuatro victorias del día dan recompensa completa.') + '</p></div>'
    + data.pending_rewards.map(r => '<div class="card dungeon-reward-card"><p>🎁 <b>' + esc(r.dungeon_name)
      + '</b> · +' + r.xp + ' XP · +' + r.gold + ' oro' + (r.item ? ' · ' + esc(r.item.name) : '')
      + '</p><div class="btnrow"><button class="primary" onclick="dungeonClaim(' + r.run_id + ')">Reclamar</button></div></div>').join("")
    + '<h2>🏰 Mazmorras por nivel (1–60)</h2>'
    + '<p class="small muted">Cada nivel tiene su propia expedición con enemigos normales, un élite y un guardián final.</p>'
    + data.dungeons.map(d => renderActivity(d, false)).join("")
    + '<h2>🌋 Jefes de mundo</h2>'
    + '<p class="small muted">Encuentros de alto nivel. Exigen la misma composición de cinco y castigan los grupos sin tanque, sanador o daño suficiente.</p>'
    + (data.world_bosses || []).map(d => renderActivity(d, true)).join("")
    + '<div id="dungeon-result"></div>';
}

window.dungeonRun = async (dungeonId, difficulty, modeName) => {
  if (!confirm(`¿Entrar en dificultad ${modeName}? La expedición consume salud.`)) return;
  const res = await act(`/api/characters/${character().id}/dungeon/run`,
    { dungeon_id: dungeonId, difficulty }, async () => {});
  if (!res) return;
  await loadAccount(); syncChrome("mas");
  document.getElementById("dungeon-result").innerHTML = `<div class="card">
    <h2>${res.success ? icon("crown") : icon("skull")} ${res.success ? "Victoria" : "Derrota"} · ${esc(res.dungeon_name)} (${esc(res.difficulty_name)})</h2>
    ${res.encounters.map(e => `<p>${e.rank === "boss" ? "👑" : "⚔️"} ${esc(e.enemy_name)}:
      ${e.outcome === "won" ? "superado" : "no superado"} (${e.rounds} rondas)</p>`).join("")}
    ${res.rewards.map(r => `<p class="small">• <b>${esc(r.name)}</b>${r.mine ? " (tú)" : ""} ·
      ❤️ ${r.hp_remaining} · +${r.xp} XP · +${r.gold} oro${r.item ? ` · 🎁 ${esc(r.item.name)}` : ""}</p>`).join("")}
    ${res.success ? "" : `<p class="muted small">Sin botín ni experiencia en derrota.</p>`}
    ${res.success ? `<p class="muted small">Las primeras cuatro victorias del día dan recompensa completa; después, la mitad de experiencia y oro.</p>` : ""}
    <div class="btnrow"><button onclick="route()">Volver a mazmorras</button>
    <button onclick="go('inicio')">Inicio</button></div></div>`;
  document.getElementById("dungeon-result").scrollIntoView();
};
window.dungeonClaim = runId =>
  act(`/api/characters/${character().id}/dungeon/claim`, { run_id: runId },
      async () => { await loadAccount(); route(); });

async function pageGrupo() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/group`);
  setBadge("grupo", data.invites.length);
  syncChrome("mas");
  const g = data.group;
  view.innerHTML = `<h1 class="screen-title">${icon("people")} Grupo</h1>
    ${data.invites.map(i => `<div class="card group-invite-card"><p>📩 <b>${esc(i.leader_name)}</b> te invita a su grupo.</p>
      <div class="btnrow"><button class="primary" onclick="groupAccept(${i.group_id})">Unirme</button></div></div>`).join("")}
    ${g ? `${memberRows(g.members)}
      <div class="card group-role-card"><h3>Roles del grupo</h3>
        <p class="small muted">El rol de mazmorra lo determina la clase de cada personaje. No se puede cubrir un puesto de tanque o sanador eligiendo otro botón.</p>
        <div class="stack">${g.members.map(m => `<div class="row between"><b>${esc(m.name)}</b><span class="chip">${esc(m.role_name || "DPS")}</span></div>`).join("")}</div>
      </div>
      ${g.is_leader ? `<div class="card"><h3>Invitar amigo</h3>
        ${data.friends.filter(f => f.username).map(f =>
          `<div class="btnrow"><button onclick="groupInvite('${esc(f.username)}')">
            📩 @${esc(f.username)}</button></div>`).join("")
          || `<p class="muted small">Añade amigos primero (página Amigos).</p>`}</div>` : ""}
      ${chatCard(data.messages, "groupChat")}
      <div class="btnrow"><button onclick="go('mazmorra')">🏰 Ir a la mazmorra</button>
      <button class="danger" onclick="groupLeave()">Salir del grupo</button></div>`
    : `<div class="card center empty-state">${icon("people", "ic-big")}
      <h3>Juega acompañado</h3>
      <p class="muted">En grupo entráis juntos a la mazmorra y tenéis chat
      propio. Crea uno e invita a tus amigos (máx. 5).</p>
      <div class="btnrow"><button class="primary" onclick="groupCreate()">Crear grupo</button>
      <button onclick="go('amigos')">Ver amigos</button></div></div>`}`;
}
window.groupCreate = () => act(`/api/characters/${character().id}/group/create`);
window.groupInvite = username =>
  act(`/api/characters/${character().id}/group/invite`, { username }, async () => {});
window.groupAccept = groupId =>
  act(`/api/characters/${character().id}/group/accept`, { group_id: groupId });
window.groupLeave = () => { if (confirm("¿Salir del grupo? Si eres líder, el grupo se cierra."))
  act(`/api/characters/${character().id}/group/leave`); };
window.groupRole = role =>
  act(`/api/characters/${character().id}/group/role`, { role });
window.groupChat = () => {
  const text = document.getElementById("chat-text").value.trim();
  if (text) act(`/api/characters/${character().id}/group/chat`, { message: text });
};

async function pageGremio() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const q = new URLSearchParams(location.hash.split("?")[1] || "").get("q") || "";
  const data = await api(`/api/characters/${c.id}/guild${q ? "?q=" + encodeURIComponent(q) : ""}`);
  setBadge("gremio", data.invites.length);
  syncChrome("mas");
  const g = data.guild;
  const officer = g && (g.my_role === "leader" || g.my_role === "officer");
  const donateItems = (data.inventory || []).filter(i => !i.bound_to_crafter && i.quantity > 0);
  const bankItems = g ? (g.bank_items || []) : [];
  const events = data.events || [];
  const bankLog = data.bank_log || [];
  const leaderboard = data.leaderboard || [];
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Gremio</h1>
    ${data.invites.map(i => `<div class="card guild-invite-card"><p>📩 Invitación al gremio <b>${esc(i.guild_name)}</b>.</p>
      <div class="btnrow"><button class="primary" onclick="guildAccept(${i.guild_id})">Unirme</button></div></div>`).join("")}
    ${g ? `<div class="card guild-hall-card"><h2>${esc(g.name)}</h2>
        <p class="small">🏰 Nivel <b>${g.level}</b> · ${g.xp}${g.next_level_xp ? `/${g.next_level_xp}` : ""} XP
          ${g.next_level_xp ? "" : "· nivel máximo"}</p>
        ${bar(g.xp - g.current_level_xp, Math.max(1, (g.next_level_xp || g.xp) - g.current_level_xp), "xp")}
        <p class="muted small">${g.members.length}/${g.member_limit} miembros · tu rol: ${esc(g.my_role_name)} ·
          +${g.event_reward_bonus_percent}% oro en eventos de gremio</p>
        <p class="small">${g.perks.map(p => "• " + esc(p)).join("<br>")}</p></div>
      <div class="card guild-notice-card"><h3>${icon("book")} Aviso del gremio</h3>
        <p>${g.notice ? esc(g.notice) : `<span class="muted small">Sin aviso.</span>`}</p>
        ${officer ? `<input id="guild-notice" maxlength="200" placeholder="Aviso para los miembros" value="${esc(g.notice)}">
        <div class="btnrow"><button onclick="guildSaveNotice()">Guardar aviso</button></div>` : ""}</div>
      <h2>${icon("swords")} Eventos de gremio</h2>
      ${events.length ? events.map(e => `<div class="card guild-event-card">
        <h3>${e.status === "active" ? icon("swords") : e.status === "completed" ? icon("crown") : icon("close")} ${esc(e.title)}</h3>
        ${e.description ? `<p class="small">${esc(e.description)}</p>` : ""}
        <p class="small muted">${esc(e.goal_type_name)} · ${e.goal_progress}/${e.goal_target} ·
          ${e.participant_count} apuntado(s) · termina ${esc((e.ends_at || "").slice(0, 16))} UTC</p>
        ${bar(e.goal_progress, e.goal_target, "xp")}
        <p class="small">🎁 Recompensa por participante: 🪙 ${e.reward_gold} · +${e.reward_guild_xp} XP de gremio
          ${e.status === "completed" ? `· repartida a ${e.rewarded_count}` : ""}</p>
        <div class="btnrow">
          ${e.status === "active" ? (e.joined ? `<span class="chip">✅ Apuntado</span>`
            : `<button class="primary" onclick="guildEventJoin(${e.id})">Apuntarme</button>`) : ""}
          ${e.can_cancel ? `<button class="danger" onclick="guildEventCancel(${e.id})">Cancelar evento</button>` : ""}
        </div></div>`).join("")
        : `<div class="card muted small">Sin eventos de gremio todavía.${officer ? " Crea uno abajo." : " El líder o un oficial puede crear uno."}</div>`}
      ${officer ? `<div class="card guild-event-create-card"><h3>${icon("plus")} Crear evento de gremio</h3>
        <input id="gev-title" maxlength="60" placeholder="Título (3-60)">
        <input id="gev-desc" maxlength="500" placeholder="Descripción">
        <div class="row"><select id="gev-type">
          <option value="donation">Donar oro al banco</option>
          <option value="dungeon">Completar mazmorras</option></select>
          <input id="gev-target" type="number" min="1" value="100" placeholder="Objetivo">
          <input id="gev-hours" type="number" min="1" max="168" value="72" placeholder="Horas"></div>
        <p class="small muted">Donación: 100-1.000.000 de oro. Mazmorras: 1-50 completadas. Hasta 3 eventos activos.</p>
        <div class="btnrow"><button class="primary" onclick="guildEventCreate()">Publicar evento</button></div></div>` : ""}
      <div class="card guild-bank-card"><h3>${icon("bank")} Banco del gremio</h3>
        <p>Oro: <b class="gold-text">🪙 ${g.bank_gold}</b></p>
        <input id="guild-gold" type="number" min="10" placeholder="Oro a donar (mín. 10)">
        <div class="btnrow"><button class="primary" onclick="guildDonateGold()">💰 Donar oro</button>
        ${officer ? `<button onclick="guildTakeGold()">Retirar oro</button>` : ""}</div>
        <p class="small muted">Cada 10 de oro donado da 1 XP de gremio y avanza los eventos de donación.</p>
        <h3>${icon("box")} Objetos en el banco</h3>
        ${bankItems.length ? bankItems.map(b => `<div class="row"><div class="grow"><b>${esc(b.item.name)}</b> ×${b.quantity}</div>
          ${officer ? `<button onclick="guildTakeItem('${esc(b.item.item_id)}',${b.quantity})">Retirar</button>` : ""}</div>`).join("")
          : `<p class="muted small">El banco de objetos está vacío.</p>`}
        <h3>Donar objeto de tu mochila</h3>
        ${donateItems.length ? donateItems.map(i => `<div class="row"><div class="grow">${esc(i.name)} ×${i.quantity}</div>
          <button onclick="guildDonateItem('${esc(i.item_id)}',${i.quantity})">📦 Donar</button></div>`).join("")
          : `<p class="muted small">No tienes objetos donables.</p>`}
      </div>
      <div class="card guild-ledger-card"><h3>${icon("scroll")} Movimientos del banco</h3>
        ${bankLog.length ? bankLog.map(l => `<p class="small">${l.action === "deposit" ? "⬆️" : "⬇️"}
          <b>${esc(l.character_name)}</b> ${l.action === "deposit" ? "donó" : "retiró"}
          ${l.kind === "gold" ? `🪙 ${l.amount}` : `📦 ${esc(l.item_id || "objeto")} ×${l.amount}`}
          <span class="muted">${esc((l.created_at || "").slice(0, 16))}</span></p>`).join("")
          : `<p class="muted small">Sin movimientos.</p>`}</div>
      <h2 class="guild-members-title">${icon("users")} Miembros</h2>
      ${memberRows(g.members, m => `<p class="small muted">Aportes: ${m.contribution_xp} XP · 🪙 ${m.donated_gold} · 📦 ${m.donated_items}
          ${(g.my_role === "leader" || g.my_role === "officer") && m.id !== c.id && m.guild_role !== "leader" ? `<span class="btnrow">
          ${g.my_role === "leader" ? (m.guild_role === "officer"
            ? `<button onclick="guildRole(${m.id},'member')">Quitar oficial</button>`
            : `<button onclick="guildRole(${m.id},'officer')">Hacer oficial</button>`) : ""}
          <button class="danger" onclick="guildKick(${m.id},'${esc(m.name)}')">Expulsar</button></span>` : ""}</p>`)}
      ${g.my_role !== "member" ? `<div class="card guild-invite-friends-card"><h3>Invitar amigo</h3>
        ${data.friends.filter(f => f.username).map(f =>
          `<div class="btnrow"><button onclick="guildInvite('${esc(f.username)}')">
            📩 @${esc(f.username)}</button></div>`).join("")
          || `<p class="muted small">Añade amigos primero (página Amigos).</p>`}</div>` : ""}
      ${chatCard(data.messages, "guildChat")}
      <div class="btnrow"><button class="danger" onclick="guildLeave()">Salir del gremio</button></div>
      <div class="card guild-ranking-card"><h3>${icon("crown")} Ranking de gremios</h3>
        ${leaderboard.map(l => `<p class="small">#${l.rank} <b>${esc(l.name)}</b> · Nv. ${l.level} ·
          ${l.member_count}/${l.member_limit} miembros · ${l.xp} XP</p>`).join("") || `<p class="muted small">Sin gremios.</p>`}</div>`
    : `<div class="card guild-create-card"><h3>Crear tu gremio</h3>
        <input id="guild-name" maxlength="24" placeholder="Nombre (3-24 caracteres)">
        <div class="btnrow"><button class="primary" onclick="guildCreate()">Crear gremio</button></div></div>
      <div class="card guild-search-card"><h3>Buscar gremios</h3>
        <input id="guild-q" maxlength="24" placeholder="Nombre…" value="${esc(q)}">
        <div class="btnrow"><button onclick="guildSearch()">Buscar</button></div></div>
      ${data.public_guilds.map(pg => `<div class="card guild-list-card"><div class="row">
        <div class="grow"><b>${esc(pg.name)}</b>
          <div class="muted small">Líder ${esc(pg.leader_name)} · Nv. ${pg.level} · ${pg.member_count}/${pg.member_limit}</div></div>
        <button class="primary" onclick="guildJoin(${pg.id})">Unirme</button></div></div>`).join("")
        || `<div class="card center muted">No hay gremios con plazas libres ahora.</div>`}
      ${leaderboard.length ? `<div class="card guild-ranking-card"><h3>${icon("crown")} Ranking de gremios</h3>
        ${leaderboard.map(l => `<p class="small">#${l.rank} <b>${esc(l.name)}</b> · Nv. ${l.level} ·
          ${l.member_count}/${l.member_limit} miembros · ${l.xp} XP</p>`).join("")}</div>` : ""}`}`;
}
window.guildCreate = () => {
  const name = document.getElementById("guild-name").value.trim();
  if (name) act(`/api/characters/${character().id}/guild/create`, { name });
};
window.guildSearch = () => {
  const q = document.getElementById("guild-q").value.trim();
  location.hash = "#/gremio" + (q ? "?q=" + encodeURIComponent(q) : "");
  route();
};
window.guildJoin = guildId =>
  act(`/api/characters/${character().id}/guild/join`, { guild_id: guildId });
window.guildInvite = username =>
  act(`/api/characters/${character().id}/guild/invite`, { username }, async () => {});
window.guildAccept = guildId =>
  act(`/api/characters/${character().id}/guild/accept`, { guild_id: guildId });
window.guildLeave = () => { if (confirm("¿Salir del gremio?"))
  act(`/api/characters/${character().id}/guild/leave`); };
window.guildRole = (targetId, role) =>
  act(`/api/characters/${character().id}/guild/member-role`,
      { target_character_id: targetId, role });
window.guildKick = (targetId, name) => { if (confirm(`¿Expulsar a ${name}?`))
  act(`/api/characters/${character().id}/guild/kick`,
      { target_character_id: targetId }); };
window.guildChat = () => {
  const text = document.getElementById("chat-text").value.trim();
  if (text) act(`/api/characters/${character().id}/guild/chat`, { message: text });
};
window.guildSaveNotice = () => {
  const notice = document.getElementById("guild-notice").value.trim();
  act(`/api/characters/${character().id}/guild/notice`, { notice });
};
window.guildDonateGold = () => {
  const amount = Number(document.getElementById("guild-gold").value);
  if (!Number.isInteger(amount) || amount < 10) { toast("Mínimo 10 de oro."); return; }
  act(`/api/characters/${character().id}/guild/donate-gold`, { amount },
      async () => { await loadAccount(); });
};
window.guildTakeGold = () => {
  const raw = prompt("¿Cuánto oro retirar del banco del gremio?", "10");
  if (raw === null) return;
  const amount = Number(raw);
  if (!Number.isInteger(amount) || amount < 1) { toast("Cantidad no válida."); return; }
  act(`/api/characters/${character().id}/guild/take-gold`, { amount },
      async () => { await loadAccount(); });
};
window.guildDonateItem = (itemId, owned) => {
  const raw = prompt(`¿Cuántas unidades donar? Tienes ${owned}`, "1");
  if (raw === null) return;
  const quantity = Number(raw);
  if (!Number.isInteger(quantity) || quantity < 1 || quantity > owned) { toast("Cantidad no válida."); return; }
  act(`/api/characters/${character().id}/guild/donate-item`, { item_id: itemId, quantity });
};
window.guildTakeItem = (itemId, stored) => {
  const raw = prompt(`¿Cuántas unidades retirar? Hay ${stored}`, "1");
  if (raw === null) return;
  const quantity = Number(raw);
  if (!Number.isInteger(quantity) || quantity < 1 || quantity > stored) { toast("Cantidad no válida."); return; }
  act(`/api/characters/${character().id}/guild/take-item`, { item_id: itemId, quantity });
};
window.guildEventCreate = () => act(`/api/characters/${character().id}/guild/events`, {
  title: document.getElementById("gev-title").value.trim(),
  description: document.getElementById("gev-desc").value.trim(),
  goal_type: document.getElementById("gev-type").value,
  goal_target: Number(document.getElementById("gev-target").value || 100),
  duration_hours: Number(document.getElementById("gev-hours").value || 72),
});
window.guildEventJoin = eventId =>
  act(`/api/characters/${character().id}/guild/events/join`, { event_id: eventId });
window.guildEventCancel = eventId => { if (confirm("¿Cancelar este evento de gremio?"))
  act(`/api/characters/${character().id}/guild/events/cancel`, { event_id: eventId }); };

window.friendsTab = window.friendsTab || "list";
window.friendsTabSet = tab => {
  window.friendsTab = tab === "search" ? "search" : "list";
  pageAmigos();
};

async function pageAmigos(silent = false) {
  if (!silent) loading();
  // El emisor ve la aceptación del otro sin salir y volver a entrar.
  const data = await api("/api/friends?refresh=" + Date.now());
  setBadge("amigos", data.requests.length);
  syncChrome("mas");
  const playerName = p => esc(p.character_name || p.display_name || p.first_name || p.username || "Jugador");
  const tabButtons = '<div class="btnrow friends-tabs">'
    + '<button class="' + (window.friendsTab === "list" ? "primary" : "") + '" onclick="friendsTabSet(\\'list\\')">👥 Mis amigos (' + data.friends.length + ')</button>'
    + '<button class="' + (window.friendsTab === "search" ? "primary" : "") + '" onclick="friendsTabSet(\\'search\\')">🔎 Buscar amigos</button>'
    + (window.friendsTab === "list" ? '<button onclick="friendsRefresh()">↻ Actualizar</button>' : "")
    + '</div>';
  const requests = data.requests.length ? '<h2>' + icon("book") + ' Solicitudes recibidas</h2>'
    + data.requests.map(r => '<div class="card row between friend-request-card">'
      + '<div><b>' + playerName(r) + '</b><p class="small muted">Quiere agregarte a sus amigos.</p></div>'
      + '<button class="primary" onclick="friendAccept(\\'' + esc(r.identifier) + '\\')">✓ Aceptar</button>'
      + '</div>').join("") : "";
  const friends = data.friends.length ? data.friends.map(f => '<div class="card row between friend-card">'
      + '<div><b>' + playerName(f) + '</b><p class="small muted">Amigo</p></div>'
      + '<span class="chip">✓ Conectados como amigos</span></div>').join("")
    : '<div class="card center muted">Todavía no tienes amigos. Entra en «Buscar amigos» para encontrar jugadores.</div>';
  const search = '<div class="card friend-search-panel">'
      + '<p class="small muted">Busca por nombre del personaje. También puedes buscar por username.</p>'
      + '<div class="btnrow"><input id="friend-name" maxlength="40" placeholder="Nombre del jugador..." onkeydown="if(event.key===\\'Enter\\') friendSearch()">'
      + '<button class="primary" onclick="friendSearch()" aria-label="Buscar amigos">' + icon("search") + ' Buscar</button></div>'
      + '<div id="friend-search-results" class="stack"></div></div>';
  view.innerHTML = '<h1 class="screen-title">' + icon("people") + ' Amigos</h1>' + tabButtons
    + (window.friendsTab === "list"
      ? requests + '<h2>' + icon("people") + ' Mis amigos</h2>' + friends
        + '<div class="card referral-card"><h3>' + icon("gem") + ' Tu código de referido</h3>'
        + '<div class="code-box"><b>' + esc(data.referral_code || "—") + '</b>'
        + '<button onclick="copyReferral(\\'' + esc(data.referral_code || "") + '\\')">Copiar</button></div>'
        + '<p class="small muted">Comparte tu código. Si alguien se registra con él y llega al nivel 5, ambos reciben 100 monedas.</p></div>'
      : '<h2>' + icon("search") + ' Encontrar jugadores</h2>' + search);
  if (!window.friendsPollTimer) {
    window.friendsPollTimer = setInterval(() => {
      if (document.visibilityState === "visible"
          && document.body.dataset.page === "amigos"
          && window.friendsTab !== "search") {
        pageAmigos(true).catch(() => {});
      }
    }, 15000);
  }
}
window.friendsRefresh = () => pageAmigos(true);

window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="60" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 60),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="40" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 40),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="60" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 60),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="40" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 40),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="60" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 60),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="40" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 40),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="60" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 60),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
window.copyReferral = async code => {
  if (!code) return;
  try { await navigator.clipboard.writeText(code); toast("Código copiado."); }
  catch (e) { toast("Tu código es " + code); }
};
window.friendSearch = async () => {
  const input = document.getElementById("friend-name");
  const results = document.getElementById("friend-search-results");
  const query = input?.value.trim() || "";
  if (!results) return;
  if (query.length < 2) { toast("Escribe al menos 2 caracteres."); return; }
  results.innerHTML = '<p class="small muted">Buscando jugadores...</p>';
  try {
    const data = await api("/api/friends/search?q=" + encodeURIComponent(query));
    if (!data.results.length) {
      results.innerHTML = '<div class="card center muted">No encontramos jugadores con ese nombre.</div>';
      return;
    }
    results.innerHTML = data.results.map(p => {
      const status = p.status;
      const identifier = esc(p.identifier || p.character_name || "");
      const action = status === "friends" ? '<span class="chip">✓ Ya son amigos</span>'
        : status === "pending_sent" ? '<span class="chip">Solicitud enviada</span>'
        : status === "pending_received"
          ? '<button class="primary" onclick="friendAccept(\'' + identifier + '\')">✓ Aceptar</button>'
          : '<button class="primary" onclick="friendRequest(\'' + identifier + '\')">Añadir amigo</button>';
      return '<div class="card row between friend-search-result-card"><div><b>' + esc(p.character_name || p.display_name || "Jugador") + '</b></div><div>' + action + '</div></div>';
    }).join("");
  } catch (err) {
    results.innerHTML = '<p class="small">' + esc(friendlyError(err)) + '</p>';
  }
};
window.friendRequest = identifier => {
  const value = identifier || document.getElementById("friend-name")?.value.trim();
  if (value) act("/api/friends/request", { username: value }, async () => {
    window.friendsTab = "list";
    await loadAccount(); await pageAmigos();
  });
};
window.friendAccept = identifier => act("/api/friends/accept", { username: identifier }, async () => {
  window.friendsTab = "list";
  await loadAccount(); await pageAmigos();
});

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  setBadge("eventos", data.events.filter(e => !e.joined).length);
  syncChrome("mas");
  view.innerHTML = `<h1 class="screen-title">${icon("calendar")} Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card event-card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : emptyState("calendar", "Sin eventos por ahora",
          "Cuando la administración publique uno, aparecerá aquí y verás el aviso en Más.",
          "explorar", "Mientras tanto, a explorar")}
    ${data.can_manage ? `<div class="card event-create-card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="60">
      <input id="ev-max" type="number" value="40" min="1" max="60">
      <input id="ev-cap" type="number" value="100" min="1" max="500"></div>
      <p class="small muted">Nivel mínimo · máximo · plazas. Fecha con zona horaria.</p>
      <div class="btnrow"><button class="primary" onclick="eventCreate()">Publicar</button></div></div>` : ""}`;
}
window.eventJoin = eventId =>
  act(`/api/characters/${character().id}/events/join`, { event_id: eventId });
window.eventClose = eventId => act("/api/events/close", { event_id: eventId });
window.eventCreate = () => act("/api/events", {
  title: document.getElementById("ev-title").value.trim(),
  description: document.getElementById("ev-desc").value.trim(),
  starts_at: document.getElementById("ev-when").value.trim(),
  min_level: Number(document.getElementById("ev-min").value || 1),
  max_level: Number(document.getElementById("ev-max").value || 40),
  capacity: Number(document.getElementById("ev-cap").value || 100)
});

function adminKey() {
  return (crypto.randomUUID ? crypto.randomUUID()
    : "web-" + Date.now() + "-" + Math.random().toString(16).slice(2));
}
async function pageAdmin() {
  loading();
  const data = await api("/api/admin");
  syncChrome("mas");
  const can = p => data.permissions.includes(p);
  view.innerHTML = `<h1 class="screen-title">${icon("shield")} Administración</h1>
    <p class="muted">Tu rango: <b>${esc(data.rank)}</b> · ${data.accounts.length} cuentas.
    Toda acción pide motivo y queda auditada, igual que en el bot.</p>
    ${data.accounts.map(a => `<details class="item">
      <summary><span><b>${a.username ? "@" + esc(a.username) : esc(a.first_name || "Sin username")}</b>
        ${a.rank ? `<span class="chip gold">${esc(a.rank)}</span>` : ""}
        ${a.suspended ? `<span class="chip">⛔ suspendida</span>` : ""}</span>
        <span class="chip">${a.characters.length} pers.</span></summary>
      <div class="body">
        <p class="small muted">ID Telegram: ${a.telegram_id}</p>
        ${a.characters.map(ch => `<p class="small">🧙 <b>${esc(ch.name)}</b> (ID ${ch.id}) ·
          Nv ${ch.level} · XP ${ch.xp} · 🪙 ${ch.gold}</p>
          ${can("economy") ? `<div class="btnrow">
            <button onclick="adminEconomy(${ch.id},'gold')">🪙 Oro ±</button>
            <button onclick="adminEconomy(${ch.id},'xp')">✨ XP +</button>
            <button onclick="adminItem(${ch.id})">🎁 Objeto ±</button></div>` : ""}`).join("")
          || `<p class="small muted">Sin personajes.</p>`}
        <div class="btnrow">
          ${can("suspend") ? (a.suspended
            ? `<button class="primary" onclick="adminSuspension(${a.telegram_id},false)">Reactivar cuenta</button>`
            : `<button class="danger" onclick="adminSuspension(${a.telegram_id},true)">Suspender cuenta</button>`) : ""}
          ${can("ranks") ? `<button onclick="adminRank(${a.telegram_id})">Cambiar rango</button>` : ""}
        </div>
      </div></details>`).join("")}
    ${data.audit.length ? `<h2>${icon("history")} Auditoría reciente</h2><div class="card">
      ${data.audit.map(e => `<p class="small muted">${esc(e.created_at || "")} ·
        <b>${esc(e.action)}</b> · ${esc(e.reason || "")}</p>`).join("")}</div>` : ""}`;
  window._adminItems = data.items;
  window._adminRanks = data.ranks;
}
function adminReason() {
  const reason = prompt("Motivo (queda en la auditoría):");
  return reason && reason.trim() ? reason.trim() : null;
}
window.adminSuspension = (targetId, suspended) => {
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/suspension",
      { target_id: targetId, suspended, reason, key: adminKey() });
};
window.adminRank = targetId => {
  const rank = prompt(`Rango nuevo (${(window._adminRanks || []).join(", ")}); vacío = quitar rango:`);
  if (rank === null) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/rank",
      { target_id: targetId, rank: rank.trim() || null, reason, key: adminKey() });
};
window.adminEconomy = (characterId, kind) => {
  const amount = prompt(kind === "gold"
    ? "Oro: positivo = recompensa, negativo = retiro:"
    : "XP a entregar (positivo):");
  if (amount === null || !Number(amount)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/" + kind, kind === "gold"
    ? { character_id: characterId, delta: Number(amount), reason, key: adminKey() }
    : { character_id: characterId, amount: Number(amount), reason, key: adminKey() });
};
window.adminItem = characterId => {
  const itemId = prompt("ID del objeto (ej. " +
    ((window._adminItems || [])[0] || {}).id + "):");
  if (!itemId) return;
  const delta = prompt("Cantidad: positivo = entregar, negativo = retirar:");
  if (delta === null || !Number(delta)) return;
  const reason = adminReason(); if (!reason) return;
  act("/api/admin/item", { character_id: characterId, item_id: itemId.trim(),
    delta: Number(delta), reason, key: adminKey(), location: "inventory" });
};


/* ---------- Configuración / gestión de cuenta ---------- */
function sessionLabel(ua) {
  if (/Android/i.test(ua)) return "📱 Android";
  if (/iPhone|iPad/i.test(ua)) return "📱 iPhone/iPad";
  if (/Windows/i.test(ua)) return "💻 Windows";
  if (/Mac/i.test(ua)) return "💻 Mac";
  return "📱 Dispositivo";
}
async function pageConfiguracion() {
  loading();
  const st = await api("/api/settings");
  syncChrome("mas");
  const gmailReady = st.email_registration;
  const when = ts => new Date(ts * 1000).toLocaleString("es", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  view.innerHTML = `
    <h1 class="screen-title">${icon("gear")} Configuración</h1>
    <div class="card account-section account-email-section">
      <h3>${icon("book")} Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">🧪 Beta</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes correo enlazado.</p>`}

      ${gmailReady && !st.email ? `
        <label>Tu correo</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@ejemplo.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi correo</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="primary" id="change-email">Cambiar correo</button></div>
        </details>
        <details><summary>Desvincular correo</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular correo</button></div>
        </details>` : ""}
    </div>
    <div class="card account-section account-password-section">
      <h3>${icon("lock")} Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Aún no tienes contraseña. Crea una para entrar con tu correo.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu correo.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card account-section account-telegram-section">
      <h3>${icon("chat")} Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu correo.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu correo y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    ${account && account.rank ? "" : `<details class="card more">
      <summary>${icon("crown")} Propietario</summary>
      <p class="small muted">Solo para el dueño del juego: escribe el código
      privado de propietario para reclamar el rango Owner en esta cuenta.</p>
      <label>Código de propietario</label>
      <input id="owner-claim-code" type="password" autocomplete="off">
      <div class="btnrow"><button id="claim-owner">Reclamar Owner</button></div>
    </details>`}
    <div class="card account-section account-sessions-section">
      <h3>${icon("shield")} Sesiones activas</h3>
      ${st.sessions.map(ses => `
        <div class="row"><div class="grow">
          <b>${sessionLabel(ses.user_agent)}</b>${ses.current ? " · este dispositivo" : ""}
          <div class="muted small">Desde el ${when(ses.created_at)} ·
            última vez ${when(ses.last_seen_at)}</div>
        </div>${ses.current ? "" :
          `<button class="danger" onclick="closeSession('${ses.id}')">Cerrar</button>`}
        </div>`).join("") || `<p class="muted">Sin sesiones.</p>`}
      ${st.sessions.length > 1 ? `<div class="btnrow">
        <button id="close-others">Cerrar las demás sesiones</button></div>` : ""}
    </div>`;
  const val = id => (document.getElementById(id) || {}).value || "";
  const wire = (id, fn) => { const el = document.getElementById(id); if (el) el.onclick = fn; };
  const act2 = async (path, body, reload = true) => {
    try {
      const res = await api(path, { method: "POST", body }, 0);
      toast(res.message || "Hecho.");
      if (reload) route();
    } catch (err) { toast(friendlyError(err)); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu correo?"))
      act2("/api/settings/email/unlink", { password: val("unlink-password") });
  });
  wire("change-pass", () => act2("/api/settings/password",
    { current_password: val("current-password"),
      new_password: val("new-password") }));
  wire("unlink-telegram", () => {
    if (confirm("¿Seguro que quieres desvincular Telegram de tu cuenta?"))
      act2("/api/settings/telegram/unlink",
        { password: val("tg-unlink-password") });
  });
  wire("claim-owner", () => act2("/api/settings/claim-owner",
    { code: val("owner-claim-code") }));
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(friendlyError(err)); }
};

/* ---------- Más ---------- */
async function pageProfesiones() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/professions`);
  updateCharacterState(data.character, "mas");
  const productLine = r => {
    const pr = r.product || {};
    const bits = [];
    if (pr.kind === "weapon" || pr.kind === "armor" || pr.kind === "accessory") {
      bits.push(`⚔️ +${pr.attack} ataque · 🛡️ +${pr.defense} defensa`);
    }
    if (pr.effect) bits.push(pr.effect);
    return bits.join(" · ");
  };
  const gainText = { naranja: "sube casi siempre", amarillo: "sube a veces",
    verde: "sube rara vez", gris: "ya no sube", bloqueado: "bloqueado" };
  const profCard = p => {
    if (!p.learned) return `<div class="card profession-card profession-unlearned">
      <h3>${p.icon} ${esc(p.name)}</h3>
      <p class="small">${esc(p.description)}</p>
      <p class="muted small">${esc(p.feeds)}${p.kind === "secondary"
        ? " · Secundaria gratuita, no ocupa hueco."
        : " · Ocupa uno de tus dos huecos."}</p>
      <div class="btnrow"><button class="primary"
        onclick="profAction('learn','${p.id}')">Aprender gratis</button></div></div>`;
    const canRank = p.next_rank_cost && p.skill >= p.cap;
    const nextRankHint = !p.next_rank_cost
      ? "Rango máximo alcanzado (Maestro)."
      : canRank ? ""
        : `Llega a ${p.cap} de habilidad para subir de rango (cuesta ${p.next_rank_cost} oro).`;
    return `<div class="card profession-card profession-learned">
      <div class="row"><h3 class="grow">${p.icon} ${esc(p.name)}</h3>
        <span class="chip">${esc(p.rank)} · ${p.skill}/${p.cap}</span></div>
      ${bar(p.skill, p.cap, "xp")}
      ${nextRankHint ? `<p class="muted small">${nextRankHint}</p>` : ""}
      <div class="btnrow">
        ${canRank ? `<button class="primary" onclick="profAction('rank','${p.id}')">Subir de rango · ${p.next_rank_cost} oro</button>` : ""}
        ${p.kind === "gathering" && p.tool_cost
          ? `<button onclick="profAction('tool','${p.id}')">Mejorar herramienta · ${p.tool_cost} oro</button>` : ""}
        <button class="ghost danger-text" onclick="forgetProfession('${p.id}','${esc(p.name)}')">Olvidar</button>
      </div>
      ${p.kind === "gathering" ? `<p class="muted small">${esc(p.tool_name)} (nivel ${p.tool_tier}/3):
        cada nivel mejora la calidad y la posibilidad de recursos raros${p.tool_maxed ? " · al máximo" : ""}.</p>` : ""}
      ${(p.recipes || []).length ? `<h4>Recetas</h4>
        <p class="muted small">Fabricar con color cálido sube más la habilidad. 🟠 casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
        ${p.recipes.filter(r => r.color !== "bloqueado").map(r => `
          <div class="row recipe-row"><div class="grow"><b>${r.color_icon} ${esc(r.name)}</b>
            <span class="muted small">· habilidad ${r.skill_required}</span>
            ${productLine(r) ? `<div class="small">${esc(productLine(r))}</div>` : ""}
            <div class="muted small">${r.materials.map(m =>
              `${m.owned >= m.needed ? "" : "⚠️ "}${esc(m.name)} ${m.owned}/${m.needed}`).join(" · ")}</div></div>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',1)">Fabricar</button>
            <button ${r.can_craft ? "" : "disabled"}
              onclick="craftRecipe('${r.id}',5)">×5</button></div>`).join("")}
        ${p.recipes.some(r => r.color === "bloqueado")
          ? `<p class="muted small">🔒 ${p.recipes.filter(r => r.color === "bloqueado").length} recetas por desbloquear subiendo habilidad.</p>` : ""}` : ""}
    </div>`;
  };
  view.innerHTML = `<h1 class="screen-title">${icon("hammer")} Profesiones</h1>
    <div class="card profession-guide-card">
      <h3>Cómo funciona</h3>
      <p class="small"><b>1.</b> Aprende <b>hasta dos</b> profesiones gratis; Cocina no ocupa hueco.</p>
      <p class="small"><b>2.</b> Recolecta en los puntos de tu profesión (cada intento puede dar material y subir habilidad). Con Desuello, derrota bestias en Explorar y pulsa <b>Despellejar</b>.</p>
      <p class="small"><b>3.</b> Fabrica recetas: el equipo se equipa en la Mochila, los consumibles se usan desde la Mochila (curan o dan bonos) y los materiales se venden en el Mercado.</p>
      <p class="muted small">Colores de habilidad: 🟠 sube casi siempre · 🟡 a veces · 🟢 rara vez · ⚪ ya no sube.</p>
    </div>
    ${data.active_buffs ? `<div class="card"><p>✨ <b>Bonos activos</b> · +${data.active_buffs.attack_bonus} ataque · +${data.active_buffs.defense_bonus} defensa
      <span class="muted small">· quedan ${data.active_buffs.minutes_left} min</span></p></div>` : ""}
    ${data.can_skin ? `<div class="card"><p>🐾 Cadáver reciente${data.skinning_pending
      ? `: <b>${esc(data.skinning_pending.enemy_name)}</b> · da ${esc(data.skinning_pending.resource)} (Desuello ${data.skinning_pending.skill_required})` : ""}.</p>
      <div class="btnrow"><button class="primary" onclick="skinCorpse()">Despellejar</button></div></div>`
    : data.skinning_pending ? `<div class="card"><p>🐾 Derrotaste a
      <b>${esc(data.skinning_pending.enemy_name)}</b> y su piel se pierde sin Desuello.
      Aprende Desuello para despellejar bestias: da ${esc(data.skinning_pending.resource)} (habilidad ${data.skinning_pending.skill_required}).</p>
      <div class="btnrow"><button class="primary" onclick="profAction('learn','desuello')">Aprender Desuello gratis</button></div></div>` : ""}
    ${data.professions.map(profCard).join("")}
    ${(data.skinning_guide || []).length ? `<h2>${icon("paw")} Guía de Desuello</h2>
      <p class="muted small">Qué animal da qué recurso. Al derrotar una bestia
      aparece Despellejar en Explorar; las de fin de región piden más habilidad.
      Además del recurso propio sale el material común de la región, a veces
      el raro y carne para Cocina si el animal es comestible.</p>
      ${data.skinning_guide.map(g => `<div class="card skinning-region-card">
        <h3>${esc(g.region_name)}</h3>
        ${g.beasts.map(b => `<div class="row"><div class="grow">
          <b>${b.icon} ${esc(b.name)}</b> <span class="muted small">Nv ${b.level}</span>
          <div class="muted small">Da <b>${esc(b.resource)}</b> + ${esc(b.common)}
          · raro: ${esc(b.rare)}${b.meat ? " · carne 🍖" : ""}</div></div>
          <span class="chip">Desuello ${b.skill_required}</span></div>`).join("")}
      </div>`).join("")}` : ""}
    ${data.nodes.length ? `<h2>${icon("hammer")} Puntos de recolección</h2>
      <p class="muted small">Cada personaje tiene sus propias cargas. La recolección básica siempre entrega materiales; mejorar herramienta y habilidad aumenta la posibilidad de recursos raros.</p>
      ${data.nodes.map(n => `<div class="card gather-node-card">
        <div class="row"><b class="grow">${esc(n.name)}</b>
          <span class="chip">${esc(n.region_name)}</span></div>
        <p class="muted small">${esc(n.profession_name)} ${n.skill_required}
          ${n.color_icon} ${gainText[n.color] || ""}
          · cargas ${n.charges_left}/${n.charges}${n.danger ? " · ⚠️ zona con enemigos" : ""}</p>
        <div class="btnrow"><button class="${n.available ? "primary" : ""}"
          ${n.available ? "" : "disabled"} onclick="gatherNode('${n.id}')">
          ${n.locked ? `🔒 Necesitas ${n.skill_required} de habilidad`
            : n.available ? `Recolectar (${n.charges_left}/${n.charges})`
            : n.seconds_to_respawn ? `Agotado · vuelve en ${n.respawn_minutes} min`
            : "Agotado, vuelve en unos minutos"}
        </button></div></div>`).join("")}` : ""}`;
}
window.profAction = async (kind, professionId) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/${kind}`,
      { method: "POST", body: { profession_id: professionId } }, 0);
    toast(res.message); route();
  } catch (err) { toast(friendlyError(err)); }
};
window.forgetProfession = async (professionId, name) => {
  if (!confirm(`¿Olvidar ${name}? Pierdes toda la habilidad subida.`)) return;
  window.profAction("forget", professionId);
};
window.gatherNode = async nodeId => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/gather`,
      { method: "POST", body: { node_id: nodeId } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};
window.craftRecipe = async (recipeId, quantity) => {
  try {
    const res = await api(`/api/characters/${character().id}/professions/craft`,
      { method: "POST", body: { recipe_id: recipeId, quantity } }, 0);
    toast(res.message + (res.skill_up ? ` Habilidad ${res.skill}.` : ""));
    route();
  } catch (err) { toast(friendlyError(err)); }
};

async function pageMas() {
  syncChrome("mas");
  const rank = account && account.rank;
  const card = (route, ic, title, sub, badge) => `
    <div class="card tap access-card" onclick="go('${route}')">
      <h3>${icon(ic)} ${title} ${badgePill(badge || 0)}</h3>
      <p class="muted small">${sub}</p></div>`;
  view.innerHTML = `
    <h1 class="screen-title">Más</h1>
    <h2>Aventura</h2>
    <div class="access-grid">
      ${card("mazmorra", "castle", "Mazmorra", "Expediciones y jefe.")}
      ${card("eventos", "calendar", "Eventos", "Agenda e inscripción.", badges.eventos)}
      ${card("mercado", "market", "Mercado", "Compra y vende objetos.")}
      ${card("explorar", "swords", "Explorar", "Combate por turnos.")}
      ${card("profesiones", "gear", "Profesiones", "2 oficios + Cocina: recolecta, despelleja y fabrica.")}
      ${card("mochila", "bag", "Mochila", "Equipo, materiales y pociones.")}
    </div>
    <h2>Comunidad</h2>
    <div class="access-grid">
      ${card("grupo", "people", "Grupo", "Equipo de hasta 5 y su chat.", badges.grupo)}
      ${card("gremio", "shield", "Gremio", "Hasta 30, rangos y chat.", badges.gremio)}
      ${card("amigos", "people", "Amigos", "Solicitudes y referidos.", badges.amigos)}
      ${card("misiones", "scroll", "Misiones", "Campaña y contrato diario.", badges.misiones)}
    </div>
    <h2>Tu cuenta</h2>
    <div class="access-grid">
      ${card("configuracion", "gear", "Configuración", "Correo, contraseña y sesiones.")}
      ${rank ? card("admin", "crown", "Administración", "Tu rango: " + esc(rank) + ".")
        : card("inicio", "home", "Inicio", "Tu héroe y lo de hoy.")}
    </div>
    <p class="center small muted">Tu cuenta y tus personajes viven en la app,
    con tu correo.</p>
    <div class="btnrow"><button class="ghost danger-text" onclick="logout()">Cerrar sesión en este teléfono</button></div>`;
}
window.logout = async () => {
  try { await api("/api/auth/logout", { method: "POST", body: {} }, 0); } catch (e) {}
  account = null;
  location.hash = "#/bienvenida";
  route();
};

/* ---------- Router ---------- */
const PAGES = {
  "": pageInicio, "inicio": pageInicio,
  "mochila": pageMochila, "equipo": pageEquipo, "explorar": pageExplorar,
  "misiones": pageMisiones, "mercado": pageMercado, "mas": pageMas,
  "mazmorra": pageMazmorra, "grupo": pageGrupo, "gremio": pageGremio,
  "amigos": pageAmigos, "eventos": pageEventos, "admin": pageAdmin,
  "configuracion": pageConfiguracion, "personajes": pagePersonajes,
  "profesiones": pageProfesiones
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": pageEntrar,
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
  document.body.dataset.page = (name || "inicio").replace(/\//g, "-");
  view.dataset.page = document.body.dataset.page;
  if (!account) {
    try { await loadAccount(); } catch (err) { account = null; }
  }
  if (!account) {
    try { authStatus = await api("/api/auth/status", {}, 0); } catch (e) {}
    const page = PUBLIC_PAGES[name] || pageBienvenida;
    try { page(); } catch (err) { fail(err); }
    window.scrollTo(0, 0);
    return;
  }
  if (PUBLIC_PAGES[name]) { location.hash = "#/inicio"; return; }
  try {
    if (CREATION_STEPS[name]) await pageCrear(CREATION_STEPS[name]);
    else await (PAGES[name] || pageInicio)();
  } catch (err) { fail(err); }
  window.scrollTo(0, 0);
};
const NOTICE_MESSAGES = {
  "cuenta-suspendida": "Esta cuenta está suspendida.",
  "demasiados-intentos": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo."
};
(function readNoticeCookie() {
  const match = document.cookie.match(/(?:^|; )game_ank_notice=([^;]*)/);
  if (!match) return;
  document.cookie = "game_ank_notice=; Max-Age=0; Path=/";
  const message = NOTICE_MESSAGES[decodeURIComponent(match[1])];
  if (message) { authNotice = message; location.hash = "#/entrar"; }
})();
window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/app/sw.js").catch(() => {});
}
route();
