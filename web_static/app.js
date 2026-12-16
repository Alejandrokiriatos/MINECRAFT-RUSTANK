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
  if (err.status === 401) { account = null; location.hash = "#/bienvenida"; route(); return; }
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

/* ---------- Entrada: inicio, entrar y registro, cada uno su página ---------- */
let authStatus = { email_registration: false, google_login: false };
let authNotice = "";

async function enterApp() {
  await loadAccount();
  location.hash = "#/inicio";
  route();
}

function authShell(title, body) {
  account = null;
  syncChrome("");
  view.innerHTML = `
    <div class="card">
      <p class="small"><a href="#/bienvenida">← Volver al inicio</a></p>
      <h1>${title}</h1>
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
    if (!val("email").trim()) { showMsg("Escribe tu correo Gmail."); return false; }
    if (!val("password")) { showMsg("Escribe tu contraseña."); return false; }
    return true;
  };
  return { val, wire, showMsg, busy, checkEmailPass };
}
function activatingNotice() {
  if (authStatus.email_registration) return "";
  if (authStatus.google_login) return `
    <div class="alert" role="alert">✅ <b>Ya puedes entrar con Google</b>
    tocando el botón de abajo, sin contraseña. El código por correo se
    está activando todavía.</div>`;
  return `
    <div class="alert" role="alert">📧 <b>Falta un paso del propietario
    para crear cuentas nuevas:</b> conectar «Entrar con Google» o el
    envío de códigos por correo. Si ya tienes cuenta, entra con tu Gmail
    y tu contraseña; si eres nuevo, vuelve en un rato.</div>`;
}
function googleButton() {
  if (authStatus.google_login) return `
    <div class="btnrow"><a class="google-btn" href="/api/auth/google/start">
      <span class="google-g">G</span> Entrar con Google</a></div>
    <p class="small muted center">Con tu Gmail de siempre, sin contraseña
    nueva. Una cuenta por Gmail.</p>`;
  return `
    <div class="btnrow"><button class="google-btn" id="google-pending">
      <span class="google-g">G</span> Entrar con Google</button></div>`;
}
function wireGooglePending(showMsg) {
  const el = document.getElementById("google-pending");
  if (el) el.onclick = () => showMsg(
    "Entrar con Google falta conectarlo: es un paso único del " +
    "propietario en Google y Render. Mientras tanto, si ya tienes " +
    "cuenta entra con tu Gmail y tu contraseña.");
}

function pageBienvenida() {
  account = null;
  syncChrome("");
  view.innerHTML = `
    <div class="card center hero">
      <div class="hero-icon">⚔️</div>
      <h1>GAME ANK</h1>
      <p class="hero-sub">La Gema que no debía despertar</p>
      <p>Un MMORPG de texto en el mundo de <b>Alderyn</b>: dos facciones,
      catorce razas y diez clases, misiones, mazmorras, mercado, gremios
      y combates por turnos, pensado para tu teléfono y para conexiones
      difíciles.</p>
      <div class="btnrow">
        <button class="primary" onclick="go('registro')">Crear cuenta</button>
        <button onclick="go('entrar')">Entrar</button>
      </div>
      ${googleButton()}
      <p class="small muted">Tu cuenta vive en la app, con tu Gmail:
      una cuenta por correo, sin pasar por Telegram.</p>
    </div>
    <div class="card">
      <h2>🌌 La historia</h2>
      <p>La Hermandad del Umbral encontró <b>Ankara, la Gema Primordial</b>,
      bajo una ciudad que no aparecía en ningún mapa. La gema respondía a la
      voluntad de quien la tocaba. La discusión sobre qué hacer con ella se
      volvió ruptura, la ruptura guerra, y en la <b>Noche de las Dos
      Auroras</b> Ankara se partió en dos.</p>
      <p>De las cenizas nacieron dos caminos: <b>🛡️ el Pacto</b>, que quiere
      contener su poder, y <b>⚔️ la Legión</b>, que quiere dominarlo para
      proteger a los suyos. Ninguna bandera decide por sí sola quién tiene
      razón. Tu historia comienza ahora.</p>
    </div>
    <div class="grid">
      <div class="card"><h3>🧭 Crea tu héroe</h3>
        <p class="muted small">Elige facción, raza con su historia y clase
        con su explicación, paso a paso.</p></div>
      <div class="card"><h3>📜 Vive la campaña</h3>
        <p class="muted small">Misiones, contrato diario y regiones hasta
        el nivel 40.</p></div>
      <div class="card"><h3>🏰 Entra en la mazmorra</h3>
        <p class="muted small">Expediciones con jefe, informe y
        recompensas.</p></div>
      <div class="card"><h3>👥 Juega acompañado</h3>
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
    ${activatingNotice()}
    <label>Correo Gmail</label>
    <input id="email" type="email" autocomplete="email" value="${savedEmail}" placeholder="tu.correo@gmail.com">
    <label>Contraseña</label>
    <input id="password" type="password" autocomplete="current-password">
    <div class="btnrow"><button class="primary" id="login">Entrar al mundo</button></div>
    <p class="small muted"><a href="#" id="forgot">Olvidé mi contraseña</a></p>
    <p class="small muted">¿Todavía no tienes cuenta?
      <a href="#/registro">Crea tu cuenta con tu Gmail</a>.</p>`);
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
    } catch (err) { authNotice = err.message; pageEntrar(); }
  });
  wire("forgot", async e => {
    e.preventDefault();
    const email = val("email").trim();
    if (!email) { showMsg("Escribe tu Gmail y vuelve a tocar «Olvidé mi contraseña»."); return; }
    window._pendingEmail = email;
    if (!authStatus.email_registration) {
      showMsg(authStatus.google_login
        ? "El código por correo se está activando; mientras tanto entra con Google tocando el botón de arriba."
        : "Falta un paso del propietario para enviar códigos por correo. Vuelve en un rato para recuperar tu contraseña.");
      return;
    }
    busy("login", "Enviando código…");
    try {
      const res = await api("/api/auth/reset/request", { method: "POST",
        body: { email } }, 0);
      authNotice = res.message;
      location.hash = "#/recuperar";
      route();
    } catch (err) { authNotice = err.message; pageEntrar(); }
  });
}

function pageRegistro() {
  const savedEmail = esc(window._pendingEmail || "");
  authShell("Crear cuenta", `
    <p class="muted">Crea tu cuenta con tu Gmail. Te enviaremos un código
    para comprobar que el correo es tuyo: <b>una cuenta por Gmail</b>, así
    nadie se crea decenas de cuentas con correos inventados.</p>
    ${googleButton()}
    ${activatingNotice()}
    <label>Correo Gmail</label>
    <input id="email" type="email" autocomplete="email" value="${savedEmail}" placeholder="tu.correo@gmail.com">
    <label>Contraseña (mínimo 8 caracteres)</label>
    <input id="password" type="password" autocomplete="new-password">
    <div class="btnrow"><button class="primary" id="register">Crear mi cuenta</button></div>
    <p class="small muted">¿Ya tienes cuenta? <a href="#/entrar">Entra con
    tu Gmail</a>: crearla otra vez no borra ni cambia tu cuenta ni tus
    personajes.</p>`);
  const { val, wire, showMsg, busy, checkEmailPass } = authHelpers();
  wireGooglePending(showMsg);
  wire("register", async () => {
    if (!checkEmailPass()) return;
    if (val("password").length < 8) {
      showMsg("La contraseña debe tener al menos 8 caracteres."); return;
    }
    window._pendingEmail = val("email").trim();
    if (!authStatus.email_registration) {
      showMsg(authStatus.google_login
        ? "El código por correo se está activando, pero ya puedes crear tu cuenta tocando «Entrar con Google» aquí arriba."
        : "Falta un paso del propietario para crear cuentas nuevas: conectar «Entrar con Google» o el envío de códigos. Tu cuenta no se ha creado todavía.");
      return;
    }
    busy("register", "Creando tu cuenta…");
    try {
      const res = await api("/api/auth/register", { method: "POST",
        body: { email: val("email"), password: val("password") } }, 0);
      toast(res.message);
      authNotice = res.message;
      location.hash = "#/verificar";
      route();
    } catch (err) {
      // Cuenta ya existente u otro aviso: se ve grande y claro, y la
      // cuenta que ya tienes queda intacta.
      authNotice = err.message;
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
    <label>Correo Gmail</label>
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
    if (!val("email").trim()) { showMsg("Escribe tu correo Gmail."); return; }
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
    } catch (err) { authNotice = err.message; pageCodigo(mode); }
  });
  wire("resend", async e => {
    e.preventDefault();
    busy("confirm", "Enviando otro código…");
    try {
      const res = await api("/api/auth/resend", { method: "POST",
        body: { email: val("email") } }, 0);
      authNotice = res.message;
      pageCodigo("verify");
    } catch (err) { authNotice = err.message; pageCodigo("verify"); }
  });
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
      <div class="card tap" onclick="go('mochila')"><h3>🎒 Mochila</h3><p class="muted small">Inventario y banco.</p></div>
      <div class="card tap" onclick="go('equipo')"><h3>🛡️ Mi equipo</h3><p class="muted small">Tus piezas puestas y tu retrato.</p></div>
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
    <h1>${title}</h1>
    <p class="muted">${subtitle}</p>`;
}
function pickCard(selected, onclick, inner) {
  return `<div class="card pick ${selected ? "selected" : ""}" onclick="${onclick}"
    role="button" aria-pressed="${selected ? "true" : "false"}">${inner}
    ${selected ? `<p class="picked">✅ Elegido</p>` : ""}</div>`;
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
  syncChrome("inicio");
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
        <h2>${f.icon} ${esc(f.name)}</h2>
        <p><i>«${esc(f.motto)}»</i></p>
        <p>${esc(f.description)}</p>
        <p>${esc(f.story || "")}</p>
        <p class="small"><span class="chip gold">${esc(f.path || "")}</span></p>
        <p class="small muted">Razas: ${(data.races[f.id] || []).map(r =>
          `${r.icon} ${esc(r.name)}`).join(" · ")}</p>`)).join("")}
      <div class="btnrow">
        <button onclick="go('inicio')">← Volver</button>
        <button class="primary" ${faction ? "" : "disabled"}
          onclick="go('crear/raza')">Continuar: elegir raza →</button>
      </div>
      ${faction ? "" : `<p class="small muted center">Toca una facción para elegirla.</p>`}`;
    return;
  }

  if (step === 2) {
    const className = id => {
      const found = data.classes.find(c => c.id === id);
      return found ? `${found.icon} ${esc(found.name)}` : id;
    };
    view.innerHTML = `
      ${creationHead(2, `Elige tu raza · ${faction.icon} ${esc(faction.name)}`,
        "Cada raza tiene su historia, su talento y las clases que puede usar. Toca una para leerla y elegirla.")}
      ${(data.races[faction.id] || []).map(r => pickCard(
        r.id === creation.race_id, `pickRace('${r.id}')`, `
        <h2>${r.icon} ${esc(r.name)}</h2>
        <p>${esc(r.description)}</p>
        <p>${esc(r.history || "")}</p>
        <p><span class="chip gold">✨ Talento: ${esc(r.talent)}</span></p>
        <p class="small muted">Clases que puede usar:<br>
          ${r.compatible_classes.map(className).join(" · ")}</p>`)).join("")}
      <div class="btnrow">
        <button onclick="go('crear')">← Facción</button>
        <button class="primary" ${race ? "" : "disabled"}
          onclick="go('crear/clase')">Continuar: elegir clase →</button>
      </div>
      ${race ? "" : `<p class="small muted center">Toca una raza para elegirla.</p>`}`;
    return;
  }

  if (step === 3) {
    const classes = data.classes.filter(c =>
      race.compatible_classes.includes(c.id));
    view.innerHTML = `
      ${creationHead(3, `Elige tu clase · ${race.icon} ${esc(race.name)}`,
        "Estas son las clases que tu raza puede usar. Cada una se juega distinto: lee su explicación y elige la tuya.")}
      ${classes.map(c => pickCard(c.id === creation.class_id,
        `pickClass('${c.id}')`, `
        <h2>${c.icon} ${esc(c.name)}</h2>
        ${c.art ? `<img class="class-art" src="${c.art}" alt="${esc(c.name)}" loading="lazy">` : ""}
        <p><span class="chip gold">${esc(c.role)}</span></p>
        <p>${esc(c.description)}</p>
        <p>${esc(c.explanation || "")}</p>
        <p class="small">🎮 <b>Cómo se juega:</b> ${esc(c.playstyle || "")}</p>
        <p class="small">👥 <b>En grupo:</b> ${esc(c.group_role || "")}</p>`)).join("")}
      <div class="btnrow">
        <button onclick="go('crear/raza')">← Raza</button>
        <button class="primary" ${cls ? "" : "disabled"}
          onclick="go('crear/nombre')">Continuar: nombre →</button>
      </div>
      ${cls ? "" : `<p class="small muted center">Toca una clase para elegirla.</p>`}`;
    return;
  }

  view.innerHTML = `
    ${creationHead(4, "Nombre y resumen",
      "Así empezará tu historia. Revisa tu elección y ponle nombre a tu héroe.")}
    <div class="card">
      <div class="slot"><span class="muted">Facción</span>
        <b>${faction.icon} ${esc(faction.name)}</b></div>
      <div class="slot"><span class="muted">Raza</span>
        <b>${race.icon} ${esc(race.name)}</b></div>
      <div class="slot"><span class="muted">Talento racial</span>
        <span>${esc(race.talent)}</span></div>
      <div class="slot"><span class="muted">Clase</span>
        <b>${cls.icon} ${esc(cls.name)}</b></div>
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
        <button class="primary" id="create">🎉 Crear personaje</button>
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
      toast(`🎉 ${created.name} ha llegado a Alderyn.`);
      go("inicio");
    } catch (err) {
      btn.disabled = false;
      btn.textContent = "🎉 Crear personaje";
      showMsg(err.message);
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
        ⚔️ Ataque ${item.attack_change >= 0 ? "+" : ""}${item.attack_change}</span>
      <span class="stat ${item.defense_change >= 0 ? "up" : "down"}">
        🛡️ Defensa ${item.defense_change >= 0 ? "+" : ""}${item.defense_change}</span></p>
    </div>` : "";
  const sheet = document.getElementById("sheet");
  sheet.innerHTML = `
    <div class="sheet-grab" onclick="closeSheet()"></div>
    <button class="sheet-close" onclick="closeSheet()" aria-label="Cerrar">✕</button>
    <div class="sheet-head">
      ${item.art ? `<img class="sheet-art" src="${item.art}" alt="">`
        : `<div class="sheet-icon rarity-border-${item.rarity}">${item.rarity_icon || "🎒"}</div>`}
      <div class="grow">
        <h2 class="sheet-name rarity-${item.rarity}">${esc(item.name)}${item.quantity > 1 ? ` <span class="muted">×${item.quantity}</span>` : ""}</h2>
        <p class="small muted">${item.rarity_icon || ""} ${esc(item.rarity_name || "")} · ${esc(item.kind_name || "Objeto")}</p>
        <p class="small"><span class="chip">${esc(item.slot_name || "")}</span></p>
      </div>
    </div>
    <div class="sheet-stats">
      ${item.attack ? `<p class="sheet-big">⚔️ +${item.attack} <span class="muted small">de ataque</span></p>` : ""}
      ${item.defense ? `<p class="sheet-big">🛡️ +${item.defense} <span class="muted small">de defensa</span></p>` : ""}
      ${item.attack ? `<p class="stat up">+${item.attack} Ataque</p>` : ""}
      ${item.defense ? `<p class="stat up">+${item.defense} Defensa</p>` : ""}
      <p class="${levelOk ? "muted" : "req-bad"} small">Nivel requerido: ${item.level}${levelOk ? "" : " (todavía no llegas)"}</p>
    </div>
    ${change}
    ${extra}
    ${item.description ? `<p class="sheet-flavor">«${esc(item.description)}»</p>` : ""}
    <p class="small muted">Valor: <span class="gold-text">🪙 ${item.price} de oro</span></p>
    <div class="btnrow">${actions}</div>`;
  document.getElementById("sheet-backdrop").hidden = false;
  sheet.hidden = false;
  sheet.scrollTop = 0;
};
function itemRow(item, actions, extra = "") {
  const key = registerSheetItem(item, actions, extra);
  return `<button class="item-row" onclick="openItemSheet('${key}')">
    <span class="item-row-icon rarity-border-${item.rarity}">${item.rarity_icon || "🎒"}</span>
    <span class="grow item-row-main">
      <b class="rarity-${item.rarity}">${esc(item.name)}</b>${item.quantity > 1 ? ` <span class="muted">×${item.quantity}</span>` : ""}
      <span class="small muted item-row-sub">${esc(item.slot_name || "")} · Nivel ${item.level} · ⚔️+${item.attack} 🛡️+${item.defense}</span>
    </span>
    <span class="muted">›</span>
  </button>`;
}
function itemCard(item, actions) { return itemRow(item, actions); }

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
    <div class="btnrow"><button class="primary" onclick="go('equipo')">
      🛡️ Ver mi equipo puesto</button></div>
    <h2>🏦 Banco</h2>
    ${data.bank.length ? data.bank.map(item => itemCard(item, `
      <div class="btnrow"><button class="primary" onclick="moveItem('${item.item_id}', false)">A la mochila</button></div>`)).join("")
      : `<div class="card center muted">El banco está vacío.</div>`}`;
}
window.equipItem = async itemId => {
  closeSheet();
  try {
    await api(`/api/characters/${character().id}/equip`,
      { method: "POST", body: { item_id: itemId } }, 0);
    toast("Objeto equipado.");
    route();
  } catch (err) { toast(err.message); }
};
window.unequipItem = async slot => {
  closeSheet();
  try {
    await api(`/api/characters/${character().id}/unequip`,
      { method: "POST", body: { slot } }, 0);
    route();
  } catch (err) { toast(err.message); }
};
window.moveItem = async (itemId, toBank) => {
  closeSheet();
  try {
    await api(`/api/characters/${character().id}/move-item`,
      { method: "POST", body: { item_id: itemId, quantity: 1, to_bank: toBank } }, 0);
    route();
  } catch (err) { toast(err.message); }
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
  } catch (err) { toast(err.message); }
};


/* ---------- Mi equipo: ranuras a los lados, retrato en el centro ---------- */
const SLOT_ICONS = { head: "🪖", amulet: "📿", cloak: "🧥", chest: "🦺",
  hands: "🧤", weapon: "⚔️", offhand: "🛡️", legs: "👖", feet: "🥾",
  ring: "💍" };
const LEFT_SLOTS = ["head", "amulet", "cloak", "chest", "hands"];
const RIGHT_SLOTS = ["weapon", "offhand", "legs", "feet", "ring"];
function equipSlot(slot) {
  if (!slot.item) {
    return `<button class="equip-slot empty" onclick="go('mochila')"
      aria-label="${esc(slot.slot_name)} vacío, ir a la mochila">
      <span class="equip-icon">${SLOT_ICONS[slot.slot] || "⬜"}</span>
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
    <span class="equip-icon">${SLOT_ICONS[slot.slot] || "🎒"}</span>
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
  syncChrome("mochila");
  const bySlot = {};
  data.equipment.forEach(slot => { bySlot[slot.slot] = slot; });
  const column = ids => `<div class="equip-col">${ids.map(id =>
    bySlot[id] ? equipSlot(bySlot[id]) : "").join("")}</div>`;
  view.innerHTML = `
    <h1>🛡️ Mi equipo</h1>
    <p class="muted small">Toca una pieza para ver su ficha completa.
    Toca un hueco vacío para buscar en tu mochila.</p>
    <div class="card equip-stage">
      ${column(LEFT_SLOTS)}
      <div class="equip-center">
        ${detail.class_art
          ? `<img class="equip-portrait" src="${detail.class_art}"
               alt="${esc(detail.class_name)}">`
          : `<div class="equip-portrait equip-portrait-empty">${detail.class_icon}</div>`}
        <p class="equip-name">${esc(detail.display_name)}</p>
        <p class="small muted">${detail.race_icon} ${esc(detail.race_name)} ·
          ${detail.class_icon} ${esc(detail.class_name)}<br>
          ${esc(detail.faction_name)} · Nivel ${detail.level}</p>
      </div>
      ${column(RIGHT_SLOTS)}
    </div>
    <div class="card">
      <h3>📊 Tus atributos</h3>
      <div class="slot"><span class="muted">❤️ Salud</span>
        <b>${detail.hp}/${detail.max_hp}</b></div>
      <div class="slot"><span class="muted">⚔️ Ataque</span>
        <b>${detail.attack}</b><span class="small muted">base ${detail.base_attack}
        + equipo ${detail.equipment_attack_bonus}</span></div>
      <div class="slot"><span class="muted">🛡️ Defensa</span>
        <b>${detail.defense}</b><span class="small muted">base ${detail.base_defense}
        + equipo ${detail.equipment_defense_bonus}</span></div>
      <div class="slot"><span class="muted">Piezas puestas</span>
        <b>${detail.equipment_piece_count} de ${data.equipment.length}</b></div>
      <div class="slot"><span class="muted">🪙 Oro</span><b>${detail.gold}</b></div>
    </div>
    <div class="btnrow">
      <button onclick="go('mochila')">🎒 Ir a la mochila</button>
      <button onclick="go('mercado')">🏪 Mercado</button>
    </div>`;
}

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
    ${data.listings.length ? data.listings.map(l => itemRow(l.item, `
      ${l.mine
        ? `<button class="danger" onclick="marketCancel(${l.listing_id})">Retirar oferta</button>`
        : `<button class="primary" onclick="marketBuy(${l.listing_id}, ${l.price})">Comprar por 🪙 ${l.price}</button>`}`,
      `<p class="small muted">Vende: ${esc(l.seller_name)}${l.mine ? " (tú)" : ""} ·
        Precio de la oferta: <b class="gold-text">🪙 ${l.price}</b>${l.quantity > 1 ? ` · ×${l.quantity}` : ""}</p>`)).join("")
      : `<div class="card center muted">No hay ofertas ahora mismo. Vende algo desde tu mochila.</div>`}
    <div class="btnrow"><button onclick="go('mochila')">🎒 Vender desde la mochila</button></div>`;
}
window.marketBuy = async (listingId, price) => {
  if (!confirm(`¿Comprar por ${price} de oro?`)) return;
  closeSheet();
  try {
    const res = await api(`/api/characters/${character().id}/market/buy`,
      { method: "POST", body: { listing_id: listingId } }, 0);
    toast(`✅ Compraste ${res.item.name}.`);
    await loadAccount();
    route();
  } catch (err) { toast(err.message); }
};
window.marketCancel = async listingId => {
  closeSheet();
  try {
    const res = await api(`/api/characters/${character().id}/market/cancel`,
      { method: "POST", body: { listing_id: listingId } }, 0);
    toast(res.message);
    route();
  } catch (err) { toast(err.message); }
};

/* ---------- Mazmorra, grupo, gremio, amigos, eventos, administración ---------- */
async function act(path, body, after) {
  try {
    const res = await api(path, { method: "POST", body: body || {} }, 0);
    if (res.message) toast(res.message);
    if (after) await after(res); else route();
    return res;
  } catch (err) { toast(err.message); return null; }
}
function chatCard(messages, sendFn) {
  return `<h2>💬 Chat</h2><div class="card">
    ${messages.length ? messages.map(m =>
      `<p class="small"><b>${esc(m.sender_name)}:</b> ${esc(m.message)}</p>`).join("")
      : `<p class="muted small">Sin mensajes todavía.</p>`}
    <input id="chat-text" maxlength="400" placeholder="Escribe un mensaje…">
    <div class="btnrow"><button class="primary" onclick="${sendFn}()">Enviar</button></div>
  </div>`;
}
function memberRows(members, extra) {
  return members.map(m => `<div class="card"><div class="row">
    <div class="grow"><b>${esc(m.name)}</b>
      <div class="muted small">${esc(m.class_name)} · Nivel ${m.level}</div></div>
    <span class="chip">${esc(m.role_name || "")}</span></div>
    ${extra ? extra(m) : ""}</div>`).join("");
}

async function pageMazmorra() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/dungeon`);
  syncChrome("mas");
  view.innerHTML = `<h1>🏰 Mazmorras</h1>
    <p class="muted">${esc(data.character.display_name)} · Nivel ${data.character.level} ·
    ❤️ ${data.character.hp}/${data.character.max_hp}</p>
    ${data.group ? `<p class="small">Grupo de ${data.group.members.length}:
      ${data.group.members.map(m => esc(m.name)).join(", ")}
      ${data.group.is_leader ? "(tú lideras)" : "(solo el líder inicia)"}</p>`
      : `<p class="small muted">Sin grupo: entrarás en solitario. Invita amigos desde Grupo.</p>`}
    ${data.pending_rewards.map(r => `<div class="card">
      <p>🎁 <b>${esc(r.dungeon_name)}</b> · +${r.xp} XP · +${r.gold} oro
      ${r.item ? `· ${esc(r.item.name)}` : ""}</p>
      <div class="btnrow"><button class="primary" onclick="dungeonClaim(${r.run_id})">Reclamar</button></div>
    </div>`).join("")}
    ${data.dungeons.map(d => `<div class="card">
      ${d.art ? `<img class="art" src="${esc(d.art)}" alt="${esc(d.boss_name)}" loading="lazy">` : ""}
      <h2>${d.icon} ${esc(d.name)}</h2>
      <p>${esc(d.description)}</p>
      <p class="small muted">Jefe: <b>${esc(d.boss_name)}</b> · desde nivel ${d.min_level} ·
      grupo recomendado ${d.recommended_party}. La expedición se resuelve sola y consume salud;
      máximo dos recompensas de progreso al día.</p>
      <div class="btnrow">${d.difficulties.map(m => `
        <button class="${m.unlocked ? "primary" : ""}" ${m.unlocked ? "" : "disabled"}
          onclick="dungeonRun('${d.id}','${m.id}','${esc(m.name)}')">
          ${m.unlocked ? "⚔️" : "🔒"} ${esc(m.name)} (Nv ${m.min_level})</button>`).join("")}
      </div></div>`).join("")}
    <div id="dungeon-result"></div>`;
}
window.dungeonRun = async (dungeonId, difficulty, modeName) => {
  if (!confirm(`¿Entrar en dificultad ${modeName}? La expedición consume salud.`)) return;
  const res = await act(`/api/characters/${character().id}/dungeon/run`,
    { dungeon_id: dungeonId, difficulty }, async () => {});
  if (!res) return;
  await loadAccount(); syncChrome("mas");
  document.getElementById("dungeon-result").innerHTML = `<div class="card">
    <h2>${res.success ? "🏆 Victoria" : "💀 Derrota"} · ${esc(res.dungeon_name)} (${esc(res.difficulty_name)})</h2>
    ${res.encounters.map(e => `<p>${e.rank === "boss" ? "👑" : "⚔️"} ${esc(e.enemy_name)}:
      ${e.outcome === "won" ? "superado" : "no superado"} (${e.rounds} rondas)</p>`).join("")}
    ${res.rewards.map(r => `<p class="small">• <b>${esc(r.name)}</b>${r.mine ? " (tú)" : ""} ·
      ❤️ ${r.hp_remaining} · +${r.xp} XP · +${r.gold} oro${r.item ? ` · 🎁 ${esc(r.item.name)}` : ""}</p>`).join("")}
    ${res.success ? "" : `<p class="muted small">Sin botín ni experiencia en derrota.</p>`}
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
  syncChrome("mas");
  const g = data.group;
  view.innerHTML = `<h1>👥 Grupo</h1>
    ${data.invites.map(i => `<div class="card"><p>📩 <b>${esc(i.leader_name)}</b> te invita a su grupo.</p>
      <div class="btnrow"><button class="primary" onclick="groupAccept(${i.group_id})">Unirme</button></div></div>`).join("")}
    ${g ? `${memberRows(g.members)}
      <div class="card"><h3>Tu rol</h3><div class="btnrow">
        ${[["tank","🛡️ Tanque"],["healer","💚 Sanador"],["damage","⚔️ Daño"],["support","✨ Apoyo"]]
          .map(([r, label]) => `<button onclick="groupRole('${r}')">${label}</button>`).join("")}
      </div></div>
      ${g.is_leader ? `<div class="card"><h3>Invitar amigo</h3>
        ${data.friends.filter(f => f.username).map(f =>
          `<div class="btnrow"><button onclick="groupInvite('${esc(f.username)}')">
            📩 @${esc(f.username)}</button></div>`).join("")
          || `<p class="muted small">Añade amigos primero (página Amigos).</p>`}</div>` : ""}
      ${chatCard(data.messages, "groupChat")}
      <div class="btnrow"><button onclick="go('mazmorra')">🏰 Ir a la mazmorra</button>
      <button class="danger" onclick="groupLeave()">Salir del grupo</button></div>`
    : `<div class="card center"><p>No estás en ningún grupo. Crea uno e invita a tus amigos (máx. 5).</p>
      <div class="btnrow"><button class="primary" onclick="groupCreate()">Crear grupo</button></div></div>`}`;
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
  syncChrome("mas");
  const g = data.guild;
  view.innerHTML = `<h1>🛡️ Gremio</h1>
    ${data.invites.map(i => `<div class="card"><p>📩 Invitación al gremio <b>${esc(i.guild_name)}</b>.</p>
      <div class="btnrow"><button class="primary" onclick="guildAccept(${i.guild_id})">Unirme</button></div></div>`).join("")}
    ${g ? `<div class="card"><h2>${esc(g.name)}</h2>
        <p class="muted small">${g.members.length}/30 miembros · tu rol: ${esc(g.my_role_name)}</p></div>
      ${memberRows(g.members, m => (g.my_role === "leader" || g.my_role === "officer")
          && m.id !== c.id && m.guild_role !== "leader" ? `<div class="btnrow">
          ${g.my_role === "leader" ? (m.guild_role === "officer"
            ? `<button onclick="guildRole(${m.id},'member')">Quitar oficial</button>`
            : `<button onclick="guildRole(${m.id},'officer')">Hacer oficial</button>`) : ""}
          <button class="danger" onclick="guildKick(${m.id},'${esc(m.name)}')">Expulsar</button>
        </div>` : "")}
      ${g.my_role !== "member" ? `<div class="card"><h3>Invitar amigo</h3>
        ${data.friends.filter(f => f.username).map(f =>
          `<div class="btnrow"><button onclick="guildInvite('${esc(f.username)}')">
            📩 @${esc(f.username)}</button></div>`).join("")
          || `<p class="muted small">Añade amigos primero (página Amigos).</p>`}</div>` : ""}
      ${chatCard(data.messages, "guildChat")}
      <div class="btnrow"><button class="danger" onclick="guildLeave()">Salir del gremio</button></div>`
    : `<div class="card"><h3>Crear tu gremio</h3>
        <input id="guild-name" maxlength="24" placeholder="Nombre (3-24 caracteres)">
        <div class="btnrow"><button class="primary" onclick="guildCreate()">Crear gremio</button></div></div>
      <div class="card"><h3>Buscar gremios</h3>
        <input id="guild-q" maxlength="24" placeholder="Nombre…" value="${esc(q)}">
        <div class="btnrow"><button onclick="guildSearch()">Buscar</button></div></div>
      ${data.public_guilds.map(pg => `<div class="card"><div class="row">
        <div class="grow"><b>${esc(pg.name)}</b>
          <div class="muted small">Líder ${esc(pg.leader_name)} · ${pg.member_count}/30</div></div>
        <button class="primary" onclick="guildJoin(${pg.id})">Unirme</button></div></div>`).join("")
        || `<div class="card center muted">No hay gremios con plazas libres ahora.</div>`}`}`;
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

async function pageAmigos() {
  loading();
  const data = await api("/api/friends");
  syncChrome("mas");
  const label = f => f.username ? "@" + esc(f.username) : esc(f.first_name || "Sin username");
  view.innerHTML = `<h1>🤝 Amigos</h1>
    ${data.requests.map(r => `<div class="card"><p>📩 <b>${label(r)}</b> quiere ser tu amigo.</p>
      ${r.username ? `<div class="btnrow"><button class="primary"
        onclick="friendAccept('${esc(r.username)}')">Aceptar</button></div>` : ""}</div>`).join("")}
    <div class="card"><h3>Añadir amigo</h3>
      <input id="friend-name" maxlength="40" placeholder="Username de Telegram (sin @)">
      <div class="btnrow"><button class="primary" onclick="friendRequest()">Enviar solicitud</button></div></div>
    ${data.friends.length ? data.friends.map(f =>
      `<div class="card"><b>${label(f)}</b>${f.first_name && f.username
        ? ` <span class="muted small">${esc(f.first_name)}</span>` : ""}</div>`).join("")
      : `<div class="card center muted">Todavía no tienes amigos en el juego.</div>`}
    <div class="card"><h3>🎁 Tu código de referido</h3>
      <p class="center"><b>${esc(data.referral_code || "—")}</b></p>
      <p class="small muted">Quien se registre con tu código y llegue a nivel 5
      os da oro a los dos.</p>
      <input id="referral-code" maxlength="20" placeholder="¿Tienes un código? Escríbelo">
      <div class="btnrow"><button onclick="referralRegister()">Registrar código</button></div></div>`;
}
window.friendRequest = () => {
  const username = document.getElementById("friend-name").value.trim();
  if (username) act("/api/friends/request", { username });
};
window.friendAccept = username => act("/api/friends/accept", { username });
window.referralRegister = () => {
  const code = document.getElementById("referral-code").value.trim();
  if (code) act("/api/referral", { code }, async () => {});
};

async function pageEventos() {
  const c = character(); if (!c) { go("inicio"); return; }
  loading();
  const data = await api(`/api/characters/${c.id}/events`);
  syncChrome("mas");
  view.innerHTML = `<h1>🎉 Eventos</h1>
    ${data.events.length ? data.events.map(e => `<div class="card">
      <h3>${esc(e.title)}</h3>
      ${e.description ? `<p>${esc(e.description)}</p>` : ""}
      <p class="small muted">🗓️ ${esc(e.starts_at)} UTC · Niveles ${e.min_level}-${e.max_level} ·
      ${e.participant_count}/${e.capacity} apuntados</p>
      <div class="btnrow">${e.joined
        ? `<span class="chip">✅ Apuntado</span>`
        : `<button class="primary" onclick="eventJoin(${e.id})">Apuntarme</button>`}
      ${e.mine ? `<button class="danger" onclick="eventClose(${e.id})">Cerrar inscripciones</button>` : ""}
      </div></div>`).join("")
      : `<div class="card center muted">No hay eventos publicados por ahora.</div>`}
    ${data.can_manage ? `<div class="card"><h3>Publicar evento (administración)</h3>
      <input id="ev-title" maxlength="60" placeholder="Título">
      <input id="ev-desc" maxlength="500" placeholder="Descripción">
      <input id="ev-when" placeholder="2026-12-20T20:00:00-05:00">
      <div class="row"><input id="ev-min" type="number" value="1" min="1" max="40">
      <input id="ev-max" type="number" value="40" min="1" max="40">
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
  view.innerHTML = `<h1>🛡️ Administración</h1>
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
    ${data.audit.length ? `<h2>📋 Auditoría reciente</h2><div class="card">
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
    <h1>⚙️ Configuración</h1>
    <div class="card">
      <h3>📧 Correo de la cuenta</h3>
      ${st.email ? `<p><b>${esc(st.email)}</b>
        <span class="chip">${st.email_verified ? "✅ Verificado" : "Sin verificar"}</span>
        ${st.google_linked ? `<span class="chip">G Google enlazado</span>` : ""}</p>`
        : `<p class="muted">Todavía no tienes Gmail enlazado.</p>`}
      ${st.pending_email ? `<p class="small muted">Pendiente de verificar:
        <b>${esc(st.pending_email)}</b></p>` : ""}
      ${!gmailReady ? `<p class="small muted">📧 El correo se está activando;
        esta parte se activará cuando el propietario configure el envío.</p>` : ""}
      ${gmailReady && !st.email ? `
        <label>Tu Gmail</label>
        <input id="set-email" type="email" autocomplete="email" placeholder="tu.correo@gmail.com">
        <label>Crea una contraseña para entrar con correo</label>
        <input id="set-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="link-email">Enlazar mi Gmail</button></div>` : ""}
      ${gmailReady && st.pending_email && !st.email ? `
        <label>Código que te enviamos</label>
        <input id="set-code" class="code" inputmode="numeric" maxlength="6" placeholder="123456">
        <div class="btnrow"><button class="primary" id="verify-email">Verificar Gmail</button></div>` : ""}
      ${gmailReady && st.email ? `
        <details><summary>Cambiar correo</summary>
          <label>Correo nuevo</label>
          <input id="new-email" type="email" autocomplete="email">
          <label>Tu contraseña actual</label>
          <input id="change-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button id="change-email">Enviar código al correo nuevo</button></div>
          <label>Código del correo nuevo</label>
          <input id="change-code" class="code" inputmode="numeric" maxlength="6" placeholder="123456">
          <div class="btnrow"><button class="primary" id="verify-change">Confirmar cambio</button></div>
        </details>
        <details><summary>Desvincular Gmail</summary>
          <p class="small muted">Dejarás de entrar con correo y contraseña.</p>
          <label>Tu contraseña</label>
          <input id="unlink-password" type="password" autocomplete="current-password">
          <div class="btnrow"><button class="danger" id="unlink-email">Desvincular Gmail</button></div>
        </details>` : ""}
    </div>
    <div class="card">
      <h3>🔑 Contraseña</h3>
      ${st.has_password ? `
        <label>Contraseña actual</label>
        <input id="current-password" type="password" autocomplete="current-password">
        <label>Contraseña nueva</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Cambiar contraseña</button></div>
        <p class="small muted">Al cambiarla se cierran las demás sesiones.</p>`
        : st.email ? `
        <p class="muted">Entraste con Google y aún no tienes contraseña.
        Crea una para poder entrar también con tu Gmail y tu contraseña.</p>
        <label>Contraseña nueva (mínimo 8 caracteres)</label>
        <input id="new-password" type="password" autocomplete="new-password">
        <div class="btnrow"><button class="primary" id="change-pass">Crear contraseña</button></div>`
        : `<p class="muted">Aún no tienes contraseña: se crea al enlazar tu Gmail.</p>`}
    </div>
    ${st.telegram_linked ? `<div class="card">
      <h3>✈️ Telegram</h3>
      <p>Enlazado${st.telegram_username ? ` como <b>@${esc(st.telegram_username)}</b>` : ""}.
      La entrada por Telegram ya se retiró de la app: entras con tu Gmail.</p>
      <details><summary>Desvincular Telegram</summary>
        <p class="small muted">Tu cuenta seguirá en la app con tu Gmail
        verificado y el bot dejará de reconocerla.</p>
        <label>Tu contraseña</label>
        <input id="tg-unlink-password" type="password" autocomplete="current-password">
        <div class="btnrow"><button class="danger" id="unlink-telegram">Desvincular Telegram</button></div>
      </details>
    </div>` : ""}
    <div class="card">
      <h3>📱 Sesiones activas</h3>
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
    } catch (err) { toast(err.message); }
  };
  wire("link-email", () => act2("/api/settings/email/link",
    { email: val("set-email"), password: val("set-password") }));
  wire("verify-email", () => act2("/api/settings/email/verify",
    { code: val("set-code") }));
  wire("change-email", () => act2("/api/settings/email/change",
    { email: val("new-email"), password: val("change-password") }, false));
  wire("verify-change", () => act2("/api/settings/email/change/verify",
    { code: val("change-code") }));
  wire("unlink-email", () => {
    if (confirm("¿Seguro que quieres desvincular tu Gmail?"))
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
  wire("close-others", () => act2("/api/settings/sessions/revoke-others", {}));
}
window.closeSession = async id => {
  try {
    const res = await api("/api/settings/sessions/revoke",
      { method: "POST", body: { session_id: id } }, 0);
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
      <div class="card tap" onclick="go('mazmorra')"><h3>🏰 Mazmorra</h3><p class="muted small">Expediciones y jefe.</p></div>
      <div class="card tap" onclick="go('mercado')"><h3>🏪 Mercado</h3><p class="muted small">Compra y vende objetos.</p></div>
      <div class="card tap" onclick="go('grupo')"><h3>👥 Grupo</h3><p class="muted small">Equipo de hasta 5 y su chat.</p></div>
      <div class="card tap" onclick="go('gremio')"><h3>🛡️ Gremio</h3><p class="muted small">Hasta 30, rangos y chat.</p></div>
      <div class="card tap" onclick="go('amigos')"><h3>🤝 Amigos</h3><p class="muted small">Solicitudes y referidos.</p></div>
      <div class="card tap" onclick="go('eventos')"><h3>🎉 Eventos</h3><p class="muted small">Agenda e inscripción.</p></div>
      <div class="card tap" onclick="go('configuracion')"><h3>⚙️ Configuración</h3>
        <p class="muted small">Tu cuenta: correo, contraseña y sesiones.</p></div>
      ${rank ? `<div class="card tap" onclick="go('admin')"><h3>🛡️ Administración</h3>
        <p class="muted small">Tu rango: ${esc(rank)}.</p></div>` : ""}
    </div>
    <div class="card">
      <p class="small muted">Tu cuenta y tus personajes viven en la app,
      con tu Gmail.</p>
      <div class="btnrow"><button class="danger" onclick="logout()">Cerrar sesión en este teléfono</button></div>
    </div>`;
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
  "configuracion": pageConfiguracion
};
const PUBLIC_PAGES = {
  "bienvenida": pageBienvenida, "entrar": pageEntrar,
  "registro": pageRegistro,
  "verificar": () => pageCodigo("verify"),
  "recuperar": () => pageCodigo("reset")
};
const CREATION_STEPS = { "crear": 1, "crear/raza": 2, "crear/clase": 3,
                         "crear/nombre": 4 };
window.route = async function route() {
  const name = (location.hash.replace(/^#\//, "") || "inicio").split("?")[0];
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
  "google-pendiente": "Entrar con Google falta conectarlo: es un paso único del propietario en Google y Render. Si ya tienes cuenta, entra con tu Gmail y tu contraseña.",
  "google-cancelado": "Cancelaste la entrada con Google. Puedes intentarlo de nuevo o entrar con tu Gmail y tu contraseña.",
  "google-error": "Google no confirmó tu cuenta. Inténtalo de nuevo o entra con tu Gmail y tu contraseña.",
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
