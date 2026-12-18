"""App web instalable de GAME ANK, servida por el mismo proceso que el bot.

- ``GET /app`` y estáticos ligeros (HTML/CSS/JS propios, sin CDN ni
  frameworks) pensados para teléfono y conexión mala.
- ``/api/...`` JSON sobre ``game_service``: misma lógica y misma base que
  Telegram. La identidad es la cuenta de Telegram enlazada con el código
  de un solo uso del comando ``/app`` del bot (ver ``web_auth``).
- Sesión en cookie HttpOnly; las peticiones que cambian estado exigen la
  cabecera ``X-Game-Ank: 1`` (protección CSRF simple junto a SameSite=Lax).
- Cuentas suspendidas no entran, igual que en el bot.
"""
from __future__ import annotations

import asyncio
import base64
import os
import logging
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

from aiohttp import web

import email_auth
from admin_system import ensure_owner_grant
import game_service as svc
import google_auth
from mailer import send_email, smtp_configured
from web_auth import redeem_link_code, revoke_session, session_account

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "web_static"
ASSETS_DIR = BASE_DIR / "assets"
SESSION_COOKIE = "game_ank_session"
GOOGLE_STATE_COOKIE = "game_ank_google_state"
GOOGLE_VERIFIER_COOKIE = "game_ank_google_verifier"
NOTICE_COOKIE = "game_ank_notice"
CSRF_HEADER = "X-Game-Ank"

# Límites por IP (en memoria; proceso único).
_LINK_ATTEMPTS: dict[str, list[float]] = {}
_LINK_MAX_ATTEMPTS = 10
_LINK_WINDOW_SECONDS = 10 * 60
_RATE_ATTEMPTS: dict[str, list[float]] = {}


def _client_ip(request: web.Request) -> str:
    """IP real del jugador tras el proxy de Render.

    Sin esto, muchas peticiones se ven con la IP del proxy y comparten
    el mismo cupo antiabuso: un jugador real puede quedar bloqueado
    por registros de otros (pasó el 2026-12-17 tras una prueba de carga).
    """
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip() or (request.remote or "?")
    return request.remote or "?"


def _rate_limited(bucket: str, ip: str, limit: int, window: int) -> bool:
    now = time.time()
    key = f"{bucket}:{ip}"
    attempts = [t for t in _RATE_ATTEMPTS.get(key, []) if now - t < window]
    attempts.append(now)
    _RATE_ATTEMPTS[key] = attempts
    return len(attempts) > limit


def _mail_sender(request: web.Request):
    """Remitente SMTP o None si aún no está configurado en Render."""
    if "mail_sender" in request.app:
        return request.app["mail_sender"]
    return send_email if smtp_configured() else None


def _session_response(result: dict) -> web.Response:
    response = _json({"ok": True})
    response.set_cookie(
        SESSION_COOKIE, result["token"],
        max_age=int(result["expires_at"] - time.time()),
        httponly=True, secure=True, samesite="Lax", path="/",
    )
    return response


def _json(data: Any, status: int = 200) -> web.Response:
    return web.json_response(data, status=status)


def _error(message: str, status: int = 400) -> web.Response:
    return _json({"error": message}, status=status)


async def _body(request: web.Request) -> dict[str, Any]:
    try:
        data = await request.json()
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _account(request: web.Request) -> int | None:
    return request.get("telegram_id")


@web.middleware
async def auth_middleware(request: web.Request,
                          handler: Callable[[web.Request], Awaitable[web.StreamResponse]]):
    public_paths = {
        "/api/auth/link", "/api/auth/status", "/api/auth/register",
        "/api/auth/verify", "/api/auth/resend", "/api/auth/login",
        "/api/auth/reset/request", "/api/auth/reset/confirm",
        "/api/auth/google/start", "/api/auth/google/callback",
    }
    if request.path.startswith("/api/") and request.path not in public_paths:
        db = request.app["db"]
        telegram_id = await asyncio.to_thread(
            session_account, db, request.cookies.get(SESSION_COOKIE))
        if telegram_id is None:
            return _error("Sesión no válida o cuenta suspendida. "
                          "Entra de nuevo con tu Gmail.", 401)
        request["telegram_id"] = telegram_id
        # La cuenta del propietario recibe owner al cargar la app, sin
        # pasos extra (concesión auditada e idempotente).
        await asyncio.to_thread(ensure_owner_grant, db, telegram_id)
        if request.method not in ("GET", "HEAD") and \
                request.headers.get(CSRF_HEADER) != "1":
            return _error("Petición rechazada.", 403)
    try:
        return await handler(request)
    except (svc.ServiceError, email_auth.AuthError) as exc:
        return _error(exc.message, exc.status)
    except Exception:
        logger.exception("Error en la app web: %s %s", request.method, request.path)
        return _error("Algo falló. Tu progreso no ha cambiado; inténtalo de nuevo.", 500)


def _link_rate_limited(ip: str) -> bool:
    now = time.time()
    attempts = [t for t in _LINK_ATTEMPTS.get(ip, [])
                if now - t < _LINK_WINDOW_SECONDS]
    attempts.append(now)
    _LINK_ATTEMPTS[ip] = attempts
    return len(attempts) > _LINK_MAX_ATTEMPTS


async def auth_link(request: web.Request) -> web.Response:
    if not _telegram_enabled():
        return _error("La entrada por Telegram ya no está disponible. "
                      "Entra con tu Gmail.", 410)
    if _link_rate_limited(_client_ip(request)):
        return _error("Demasiados intentos. Espera unos minutos y pide un "
                      "código nuevo con /app en el bot.", 429)
    data = await _body(request)
    result = await asyncio.to_thread(
        redeem_link_code, request.app["db"], str(data.get("code", "")),
        None, request.headers.get("User-Agent"))
    if not result:
        return _error("Código no válido, caducado o ya usado. "
                      "Pide uno nuevo con /app en el bot.", 401)
    return _session_response(result)


async def auth_logout(request: web.Request) -> web.Response:
    await asyncio.to_thread(
        revoke_session, request.app["db"], request.cookies.get(SESSION_COOKIE))
    response = _json({"ok": True})
    response.del_cookie(SESSION_COOKIE, path="/")
    return response


def _telegram_enabled() -> bool:
    return os.getenv("GAME_ANK_TELEGRAM_DISABLED", "").strip().lower() \
        not in ("1", "true", "yes", "si", "sí")


async def auth_status(request: web.Request) -> web.Response:
    # Beta: registro abierto con cualquier correo, sin verificación
    # ni Google. La recuperación por correo solo si hay SMTP.
    return _json({
        "email_registration": True,
        "beta_open_registration": True,
        "password_reset": _mail_sender(request) is not None,
        "google_login": False,
        "telegram_enabled": _telegram_enabled(),
    })


def _google_redirect_uri(request: web.Request) -> str:
    scheme = request.headers.get("X-Forwarded-Proto", request.scheme)
    return google_auth.redirect_uri(scheme.split(",")[0].strip(),
                                    request.host)


def _notice_redirect(code: str) -> web.Response:
    """Vuelve a la app con un aviso claro que la página enseña al abrir."""
    response = web.HTTPFound("/app#/entrar")
    response.set_cookie(NOTICE_COOKIE, code, max_age=300,
                        samesite="Lax", path="/")
    return response


async def auth_google_start(request: web.Request) -> web.Response:
    if not google_auth.configured():
        return _notice_redirect("google-pendiente")
    if _rate_limited("google", _client_ip(request), 20, 600):
        return _notice_redirect("demasiados-intentos")
    state = google_auth.new_state()
    verifier = google_auth.new_verifier()
    response = web.HTTPFound(google_auth.authorize_url(
        _google_redirect_uri(request), state, verifier))
    secure = request.headers.get(
        "X-Forwarded-Proto", request.scheme).split(",")[0].strip() == "https"
    for name, value in ((GOOGLE_STATE_COOKIE, state),
                        (GOOGLE_VERIFIER_COOKIE, verifier)):
        response.set_cookie(name, value, max_age=600, httponly=True,
                            secure=secure, samesite="Lax", path="/")
    return response


async def auth_google_callback(request: web.Request) -> web.Response:
    if request.query.get("error"):
        return _notice_redirect("google-cancelado")
    state = request.cookies.get(GOOGLE_STATE_COOKIE, "")
    verifier = request.cookies.get(GOOGLE_VERIFIER_COOKIE, "")
    code = request.query.get("code", "")
    if not state or not verifier or not code or \
            request.query.get("state", "") != state:
        return _notice_redirect("google-error")
    exchanger = request.app.get("google_exchanger",
                                google_auth.exchange_code)
    try:
        claims = await asyncio.to_thread(
            exchanger, code, _google_redirect_uri(request), verifier)
        result = await asyncio.to_thread(
            email_auth.google_login, request.app["db"], claims["email"],
            claims["sub"], None, request.headers.get("User-Agent"))
    except email_auth.AuthError as exc:
        return _notice_redirect(
            "cuenta-suspendida" if exc.status == 403 else "google-error")
    except google_auth.GoogleAuthError:
        return _notice_redirect("google-error")
    response = web.HTTPFound("/app#/inicio")
    response.set_cookie(
        SESSION_COOKIE, result["token"],
        max_age=int(result["expires_at"] - time.time()),
        httponly=True, secure=True, samesite="Lax", path="/")
    response.del_cookie(GOOGLE_STATE_COOKIE, path="/")
    response.del_cookie(GOOGLE_VERIFIER_COOKIE, path="/")
    return response


async def _auth_call(request: web.Request, func, *args) -> web.Response:
    result = await asyncio.to_thread(func, request.app["db"], *args)
    return _json(result)


async def auth_register(request: web.Request) -> web.Response:
    # Límite generoso: en Cuba muchas personas comparten IP.
    if _rate_limited("register", _client_ip(request), 300, 3600):
        return _error("Demasiados registros desde esta conexión. "
                      "Espera un rato.", 429)
    data = await _body(request)
    result = await asyncio.to_thread(
        email_auth.register, request.app["db"], str(data.get("email", "")),
        str(data.get("password", "")), None, None,
        request.headers.get("User-Agent"),
        str(data.get("referral_code", "")))
    return _session_response(result)


async def auth_verify(request: web.Request) -> web.Response:
    if _rate_limited("verify", _client_ip(request), 15, 600):
        return _error("Demasiados intentos. Espera unos minutos.", 429)
    data = await _body(request)
    result = await asyncio.to_thread(
        email_auth.verify_registration, request.app["db"],
        str(data.get("email", "")), str(data.get("code", "")), None,
        request.headers.get("User-Agent"))
    return _session_response(result)


async def auth_resend(request: web.Request) -> web.Response:
    if _rate_limited("resend", _client_ip(request), 5, 3600):
        return _error("Demasiados códigos pedidos. Espera un rato.", 429)
    data = await _body(request)
    return await _auth_call(
        request, email_auth.resend_registration_code,
        str(data.get("email", "")), _mail_sender(request))


async def auth_login(request: web.Request) -> web.Response:
    if _rate_limited("login", _client_ip(request), 300, 600):
        return _error("Demasiados intentos. Espera unos minutos.", 429)
    data = await _body(request)
    result = await asyncio.to_thread(
        email_auth.login, request.app["db"], str(data.get("email", "")),
        str(data.get("password", "")), None,
        request.headers.get("User-Agent"))
    return _session_response(result)


async def auth_reset_request(request: web.Request) -> web.Response:
    if _rate_limited("reset", _client_ip(request), 5, 3600):
        return _error("Demasiados intentos. Espera un rato.", 429)
    data = await _body(request)
    return await _auth_call(
        request, email_auth.request_password_reset,
        str(data.get("email", "")), _mail_sender(request))


async def auth_reset_confirm(request: web.Request) -> web.Response:
    if _rate_limited("verify", _client_ip(request), 15, 600):
        return _error("Demasiados intentos. Espera unos minutos.", 429)
    data = await _body(request)
    return await _auth_call(
        request, email_auth.reset_password, str(data.get("email", "")),
        str(data.get("code", "")), str(data.get("password", "")))


# --- Configuración / gestión de cuenta -------------------------------------

async def settings(request: web.Request) -> web.Response:
    result = await asyncio.to_thread(
        email_auth.settings_view, request.app["db"], _account(request),
        request.cookies.get(SESSION_COOKIE))
    result["email_registration"] = True
    result["beta_open_registration"] = True
    result["password_reset"] = _mail_sender(request) is not None
    result["google_login"] = False
    return _json(result)


async def settings_email_link(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.link_email_start, _account(request),
        str(data.get("email", "")), str(data.get("password", "")),
        _mail_sender(request))


async def settings_email_verify(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.verify_link_email, _account(request),
        str(data.get("code", "")))


async def settings_email_change(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.change_email_start, _account(request),
        str(data.get("email", "")), str(data.get("password", "")),
        _mail_sender(request))


async def settings_email_change_verify(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.verify_change_email, _account(request),
        str(data.get("code", "")))


async def settings_email_unlink(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.unlink_email, _account(request),
        str(data.get("password", "")))


async def settings_password(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.change_password, _account(request),
        str(data.get("current_password", "")),
        str(data.get("new_password", "")),
        request.cookies.get(SESSION_COOKIE))


async def settings_telegram_link(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.link_telegram, _account(request),
        str(data.get("code", "")))


async def settings_telegram_unlink(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.unlink_telegram, _account(request),
        str(data.get("password", "")),
        request.cookies.get(SESSION_COOKIE))


async def settings_claim_owner(request: web.Request) -> web.Response:
    if _rate_limited("owner-claim", _client_ip(request), 10, 3600):
        return _error("Demasiados intentos. Espera un rato.", 429)
    data = await _body(request)
    import admin_system
    result = await asyncio.to_thread(
        admin_system.claim_owner, request.app["db"], _account(request),
        str(data.get("code", "")))
    if result.get("status") == "error":
        return _error("Ese código no es válido para esta cuenta.", 403)
    return _json({"ok": True,
                  "message": "👑 Ya eres Owner. Tu rango quedó guardado."})


async def settings_session_revoke(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _auth_call(
        request, email_auth.close_session, _account(request),
        str(data.get("session_id", "")))


async def settings_sessions_revoke_others(request: web.Request) -> web.Response:
    return await _auth_call(
        request, email_auth.close_other_sessions, _account(request),
        request.cookies.get(SESSION_COOKIE))


async def me(request: web.Request) -> web.Response:
    state = await asyncio.to_thread(
        svc.account_state, request.app["db"], _account(request))
    return _json(state)


def _character_id(request: web.Request) -> int:
    try:
        return int(request.match_info["character_id"])
    except (KeyError, ValueError):
        raise svc.ServiceError("Personaje inválido.", 404)


async def _call(request: web.Request, func, *args) -> web.Response:
    result = await asyncio.to_thread(
        func, request.app["db"], _account(request), *args)
    return _json(result)


async def character_detail(request: web.Request) -> web.Response:
    return await _call(request, svc.character_detail, _character_id(request))


async def inventory(request: web.Request) -> web.Response:
    return await _call(request, svc.inventory_view, _character_id(request))


async def equip(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.equip, _character_id(request),
                       str(data.get("item_id", "")))


async def unequip(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.unequip, _character_id(request),
                       str(data.get("slot", "")))


async def move_item(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.move_to_bank, _character_id(request),
                       str(data.get("item_id", "")),
                       int(data.get("quantity", 1) or 1),
                       bool(data.get("to_bank")))


async def create_character(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.create_character,
                       str(data.get("name", "")), str(data.get("faction_id", "")),
                       str(data.get("race_id", "")), str(data.get("class_id", "")))


async def creation_catalog(request: web.Request) -> web.Response:
    return _json(svc.creation_catalog())


async def explore(request: web.Request) -> web.Response:
    return await _call(request, svc.explore_view, _character_id(request))


async def fight_start(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.start_fight, _character_id(request),
                       str(data.get("enemy_id", "")))


async def fight_action(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.battle_action, _character_id(request),
                       str(data.get("action", "attack")))


async def fight_flee(request: web.Request) -> web.Response:
    return await _call(request, svc.flee_fight, _character_id(request))


async def quests(request: web.Request) -> web.Response:
    return await _call(request, svc.quest_board, _character_id(request))


async def quest_accept(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.accept_quest, _character_id(request),
                       str(data.get("quest_id", "")))


async def quest_investigate(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.investigate_quest, _character_id(request),
                       str(data.get("quest_id", "")))


async def quest_choice(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.choose_quest, _character_id(request),
                       str(data.get("quest_id", "")),
                       str(data.get("choice_id", "")))


async def quest_report(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.report_quest, _character_id(request),
                       str(data.get("quest_id", "")))


async def daily_claim(request: web.Request) -> web.Response:
    return await _call(request, svc.claim_daily, _character_id(request))


async def market(request: web.Request) -> web.Response:
    return await _call(request, svc.market_view, _character_id(request))


async def market_sell(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.market_sell, _character_id(request),
                       str(data.get("item_id", "")),
                       int(data.get("quantity", 1) or 1),
                       int(data.get("price", 0) or 0))


async def market_buy(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.market_buy, _character_id(request),
                       int(data.get("listing_id", 0) or 0))


async def market_cancel(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.market_cancel, _character_id(request),
                       int(data.get("listing_id", 0) or 0))


async def market_npc_sell(request: web.Request) -> web.Response:
    data = await _body(request)
    order_id = _int(data, "order_id", 0) or None
    return await _call(request, svc.market_npc_sell, _character_id(request),
                       str(data.get("item_id", "")), _int(data, "quantity", 1),
                       str(data.get("npc_id", "")), order_id)


# --- Mazmorra, grupo, gremio, amigos, eventos y administración -------------

def _int(data: dict, key: str, default: int = 0) -> int:
    try:
        return int(data.get(key, default) or default)
    except (TypeError, ValueError):
        raise svc.ServiceError("Número no válido.")


async def economy(request: web.Request) -> web.Response:
    return await _call(request, svc.economy_view, _character_id(request))


async def raids(request: web.Request) -> web.Response:
    return await _call(request, svc.raid_view, _character_id(request))


async def raid_create(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.raid_create, _character_id(request),
                       str(data.get("raid_id", "")))


async def raid_invite(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.raid_invite, _character_id(request),
                       str(data.get("username", "")))


async def raid_accept(request: web.Request) -> web.Response:
    return await _call(request, svc.raid_accept, _character_id(request))


async def raid_role(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.raid_role, _character_id(request),
                       str(data.get("role", "")),
                       str(data.get("healing_assignment", "")),
                       str(data.get("tank_assignment", "")))


async def raid_leave(request: web.Request) -> web.Response:
    return await _call(request, svc.raid_leave, _character_id(request))


async def raid_run(request: web.Request) -> web.Response:
    return await _call(request, svc.raid_run, _character_id(request))


async def dungeon(request: web.Request) -> web.Response:
    return await _call(request, svc.dungeon_view, _character_id(request))


async def dungeon_run(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.run_dungeon, _character_id(request),
                       str(data.get("dungeon_id", "")),
                       str(data.get("difficulty", "normal")))


async def dungeon_claim(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.claim_dungeon, _character_id(request),
                       _int(data, "run_id"))


async def professions(request: web.Request) -> web.Response:
    return await _call(request, svc.professions, _character_id(request))

async def profession_learn(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.profession_learn, _character_id(request),
                       str(data.get("profession_id", "")))

async def profession_forget(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.profession_forget, _character_id(request),
                       str(data.get("profession_id", "")))

async def profession_rank(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.profession_rank, _character_id(request),
                       str(data.get("profession_id", "")))

async def profession_tool(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.profession_tool, _character_id(request),
                       str(data.get("profession_id", "")))

async def profession_gather(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.profession_gather, _character_id(request),
                       str(data.get("node_id", "")))

async def profession_skin(request: web.Request) -> web.Response:
    return await _call(request, svc.profession_skin, _character_id(request))

async def profession_craft(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.profession_craft, _character_id(request),
                       str(data.get("recipe_id", "")), _int(data, "quantity", 1))

async def use_item(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.use_item, _character_id(request),
                       str(data.get("item_id", "")))


async def rest_at_inn(request: web.Request) -> web.Response:
    return await _call(request, svc.rest_at_inn, _character_id(request))

async def group(request: web.Request) -> web.Response:
    return await _call(request, svc.group_view, _character_id(request))


async def group_create(request: web.Request) -> web.Response:
    return await _call(request, svc.group_create, _character_id(request))


async def group_invite(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.group_invite, _character_id(request),
                       str(data.get("username", "")))


async def group_accept(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.group_accept, _character_id(request),
                       _int(data, "group_id"))


async def group_leave(request: web.Request) -> web.Response:
    return await _call(request, svc.group_leave, _character_id(request))


async def group_role(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.group_role, _character_id(request),
                       str(data.get("role", "")))


async def group_chat(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.group_chat, _character_id(request),
                       str(data.get("message", "")))


async def guild(request: web.Request) -> web.Response:
    query = request.query.get("q", "")
    return await _call(request, svc.guild_view, _character_id(request), query)


async def guild_create(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_create, _character_id(request),
                       str(data.get("name", "")))


async def guild_join(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_join, _character_id(request),
                       _int(data, "guild_id"))


async def guild_invite(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_invite, _character_id(request),
                       str(data.get("username", "")))


async def guild_accept(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_accept, _character_id(request),
                       _int(data, "guild_id"))


async def guild_leave(request: web.Request) -> web.Response:
    return await _call(request, svc.guild_leave, _character_id(request))


async def guild_member_role(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_member_role, _character_id(request),
                       _int(data, "target_character_id"),
                       str(data.get("role", "")))


async def guild_kick(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_kick, _character_id(request),
                       _int(data, "target_character_id"))


async def guild_chat(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_chat, _character_id(request),
                       str(data.get("message", "")))


async def guild_donate_gold(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_donate_gold, _character_id(request),
                       _int(data, "amount"))


async def guild_donate_item(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_donate_item, _character_id(request),
                       str(data.get("item_id", "")), _int(data, "quantity", 1))


async def guild_take_gold(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_take_gold, _character_id(request),
                       _int(data, "amount"))


async def guild_take_item(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_take_item, _character_id(request),
                       str(data.get("item_id", "")), _int(data, "quantity", 1))


async def guild_notice(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_notice_set, _character_id(request),
                       str(data.get("notice", "")))


async def guild_event_create(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_event_create, _character_id(request),
                       str(data.get("title", "")), str(data.get("description", "")),
                       str(data.get("goal_type", "donation")),
                       _int(data, "goal_target"), _int(data, "duration_hours", 72))


async def guild_event_join(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_event_signup, _character_id(request),
                       _int(data, "event_id"))


async def guild_event_cancel(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.guild_event_remove, _character_id(request),
                       _int(data, "event_id"))


async def friends(request: web.Request) -> web.Response:
    return await _call(request, svc.friends_view)


async def friends_search(request: web.Request) -> web.Response:
    query = request.query.get("q", "")
    return await _call(request, svc.friend_search, query)


async def friend_request(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.friend_request,
                       str(data.get("username", "")))


async def friend_accept(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.friend_accept,
                       str(data.get("username", "")))


async def events(request: web.Request) -> web.Response:
    return await _call(request, svc.events_view, _character_id(request))


async def event_join(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.event_join, _character_id(request),
                       _int(data, "event_id"))


async def event_create(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.event_create,
                       str(data.get("title", "")),
                       str(data.get("description", "")),
                       str(data.get("starts_at", "")),
                       _int(data, "min_level", 1), _int(data, "max_level", 40),
                       _int(data, "capacity", 100))


async def event_close(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.event_close, _int(data, "event_id"))


async def admin(request: web.Request) -> web.Response:
    return await _call(request, svc.admin_view)


async def admin_rank(request: web.Request) -> web.Response:
    data = await _body(request)
    rank = data.get("rank") or None
    return await _call(request, svc.admin_set_rank, _int(data, "target_id"),
                       str(rank) if rank else None,
                       str(data.get("reason", "")), str(data.get("key", "")))


async def admin_suspension(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.admin_set_suspension,
                       _int(data, "target_id"), bool(data.get("suspended")),
                       str(data.get("reason", "")), str(data.get("key", "")))


async def admin_gold(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.admin_adjust_gold,
                       _int(data, "character_id"), _int(data, "delta"),
                       str(data.get("reason", "")), str(data.get("key", "")))


async def admin_item(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.admin_adjust_item,
                       _int(data, "character_id"), str(data.get("item_id", "")),
                       _int(data, "delta"), str(data.get("reason", "")),
                       str(data.get("key", "")),
                       str(data.get("location", "inventory")))


async def admin_xp(request: web.Request) -> web.Response:
    data = await _body(request)
    return await _call(request, svc.admin_grant_xp,
                       _int(data, "character_id"), _int(data, "amount"),
                       str(data.get("reason", "")), str(data.get("key", "")))


# --- Estáticos de la PWA ---------------------------------------------------

_STATIC_FILES = {
    "index.html": "text/html; charset=utf-8",
    "app.css": "text/css; charset=utf-8",
    "app.js": "application/javascript; charset=utf-8",
    "manifest.webmanifest": "application/manifest+json",
    "sw.js": "application/javascript; charset=utf-8",
    "icon.svg": "image/svg+xml",
}


def _serve_file(path: Path, content_type: str, cache: str) -> web.Response:
    if not path.is_file():
        return _error("No encontrado.", 404)
    return web.Response(
        body=path.read_bytes(), content_type=content_type.split(";")[0],
        charset="utf-8" if "charset" in content_type else None,
        headers={"Cache-Control": cache},
    )


async def app_index(request: web.Request) -> web.Response:
    return _serve_file(STATIC_DIR / "index.html",
                       _STATIC_FILES["index.html"], "no-cache")


async def app_static(request: web.Request) -> web.Response:
    name = request.match_info["name"]
    if name not in _STATIC_FILES:
        return _error("No encontrado.", 404)
    cache = "no-cache" if name in ("index.html", "sw.js") else "public, max-age=3600"
    return _serve_file(STATIC_DIR / name, _STATIC_FILES[name], cache)


async def app_asset(request: web.Request) -> web.Response:
    # Solo imágenes dentro de assets/, sin salir del directorio.
    relative = request.match_info["path"]
    path = (ASSETS_DIR / relative).resolve()
    if ASSETS_DIR.resolve() not in path.parents or path.suffix.lower() not in (
            ".webp", ".png", ".jpg", ".jpeg", ".svg"):
        return _error("No encontrado.", 404)
    content_type = {".webp": "image/webp", ".png": "image/png",
                    ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                    ".svg": "image/svg+xml"}[path.suffix.lower()]
    cache = "public, max-age=604800, immutable"
    if path.is_file():
        return _serve_file(path, content_type, cache)
    # El conector de GitHub solo sube texto: el arte puede vivir en base64.
    encoded = path.with_name(path.name + ".b64")
    if encoded.is_file():
        try:
            body = base64.b64decode(encoded.read_text(encoding="ascii"))
        except Exception:
            return _error("No encontrado.", 404)
        return web.Response(body=body, content_type=content_type,
                            headers={"Cache-Control": cache})
    return _error("No encontrado.", 404)


def register_web_routes(app: web.Application) -> None:
    """Registra la app y la API en la aplicación aiohttp existente."""
    app.middlewares.append(auth_middleware)
    router = app.router
    router.add_get("/app", app_index)
    router.add_get("/app/", app_index)
    router.add_get("/app/assets/{path:.*}", app_asset)
    router.add_get("/app/{name}", app_static)

    router.add_post("/api/auth/link", auth_link)
    router.add_post("/api/auth/logout", auth_logout)
    router.add_get("/api/auth/status", auth_status)
    router.add_post("/api/auth/register", auth_register)
    router.add_post("/api/auth/verify", auth_verify)
    router.add_post("/api/auth/resend", auth_resend)
    router.add_post("/api/auth/login", auth_login)
    router.add_get("/api/auth/google/start", auth_google_start)
    router.add_get("/api/auth/google/callback", auth_google_callback)
    router.add_post("/api/auth/reset/request", auth_reset_request)
    router.add_post("/api/auth/reset/confirm", auth_reset_confirm)
    router.add_get("/api/settings", settings)
    router.add_post("/api/settings/email/link", settings_email_link)
    router.add_post("/api/settings/email/verify", settings_email_verify)
    router.add_post("/api/settings/email/change", settings_email_change)
    router.add_post("/api/settings/email/change/verify",
                    settings_email_change_verify)
    router.add_post("/api/settings/email/unlink", settings_email_unlink)
    router.add_post("/api/settings/password", settings_password)
    router.add_post("/api/settings/telegram/link", settings_telegram_link)
    router.add_post("/api/settings/telegram/unlink",
                    settings_telegram_unlink)
    router.add_post("/api/settings/claim-owner", settings_claim_owner)
    router.add_post("/api/settings/sessions/revoke",
                    settings_session_revoke)
    router.add_post("/api/settings/sessions/revoke-others",
                    settings_sessions_revoke_others)
    router.add_get("/api/me", me)
    router.add_get("/api/catalog/creation", creation_catalog)
    router.add_post("/api/characters", create_character)
    router.add_get("/api/characters/{character_id}", character_detail)
    router.add_get("/api/characters/{character_id}/inventory", inventory)
    router.add_post("/api/characters/{character_id}/equip", equip)
    router.add_post("/api/characters/{character_id}/unequip", unequip)
    router.add_post("/api/characters/{character_id}/move-item", move_item)
    router.add_get("/api/characters/{character_id}/explore", explore)
    router.add_post("/api/characters/{character_id}/fight/start", fight_start)
    router.add_post("/api/characters/{character_id}/fight/action", fight_action)
    router.add_post("/api/characters/{character_id}/fight/flee", fight_flee)
    router.add_get("/api/characters/{character_id}/quests", quests)
    router.add_post("/api/characters/{character_id}/quests/accept", quest_accept)
    router.add_post("/api/characters/{character_id}/quests/investigate",
                    quest_investigate)
    router.add_post("/api/characters/{character_id}/quests/choice", quest_choice)
    router.add_post("/api/characters/{character_id}/quests/report", quest_report)
    router.add_post("/api/characters/{character_id}/daily/claim", daily_claim)
    router.add_get("/api/characters/{character_id}/market", market)
    router.add_post("/api/characters/{character_id}/market/sell", market_sell)
    router.add_post("/api/characters/{character_id}/market/buy", market_buy)
    router.add_post("/api/characters/{character_id}/market/cancel", market_cancel)
    router.add_post("/api/characters/{character_id}/market/npc-sell", market_npc_sell)
    base = "/api/characters/{character_id}"
    router.add_get(base + "/economy", economy)
    router.add_get(base + "/raids", raids)
    router.add_post(base + "/raids/create", raid_create)
    router.add_post(base + "/raids/invite", raid_invite)
    router.add_post(base + "/raids/accept", raid_accept)
    router.add_post(base + "/raids/role", raid_role)
    router.add_post(base + "/raids/leave", raid_leave)
    router.add_post(base + "/raids/run", raid_run)
    router.add_get(base + "/dungeon", dungeon)
    router.add_post(base + "/dungeon/run", dungeon_run)
    router.add_post(base + "/dungeon/claim", dungeon_claim)
    router.add_get(base + "/professions", professions)
    router.add_post(base + "/professions/learn", profession_learn)
    router.add_post(base + "/professions/forget", profession_forget)
    router.add_post(base + "/professions/rank", profession_rank)
    router.add_post(base + "/professions/tool", profession_tool)
    router.add_post(base + "/professions/gather", profession_gather)
    router.add_post(base + "/professions/skin", profession_skin)
    router.add_post(base + "/professions/craft", profession_craft)
    router.add_post(base + "/use-item", use_item)
    router.add_post(base + "/rest", rest_at_inn)
    router.add_get(base + "/group", group)
    router.add_post(base + "/group/create", group_create)
    router.add_post(base + "/group/invite", group_invite)
    router.add_post(base + "/group/accept", group_accept)
    router.add_post(base + "/group/leave", group_leave)
    router.add_post(base + "/group/role", group_role)
    router.add_post(base + "/group/chat", group_chat)
    router.add_get(base + "/guild", guild)
    router.add_post(base + "/guild/create", guild_create)
    router.add_post(base + "/guild/join", guild_join)
    router.add_post(base + "/guild/invite", guild_invite)
    router.add_post(base + "/guild/accept", guild_accept)
    router.add_post(base + "/guild/leave", guild_leave)
    router.add_post(base + "/guild/member-role", guild_member_role)
    router.add_post(base + "/guild/kick", guild_kick)
    router.add_post(base + "/guild/chat", guild_chat)
    router.add_post(base + "/guild/donate-gold", guild_donate_gold)
    router.add_post(base + "/guild/donate-item", guild_donate_item)
    router.add_post(base + "/guild/take-gold", guild_take_gold)
    router.add_post(base + "/guild/take-item", guild_take_item)
    router.add_post(base + "/guild/notice", guild_notice)
    router.add_post(base + "/guild/events", guild_event_create)
    router.add_post(base + "/guild/events/join", guild_event_join)
    router.add_post(base + "/guild/events/cancel", guild_event_cancel)
    router.add_get("/api/friends", friends)
    router.add_get("/api/friends/search", friends_search)
    router.add_post("/api/friends/request", friend_request)
    router.add_post("/api/friends/accept", friend_accept)
    router.add_get(base + "/events", events)
    router.add_post(base + "/events/join", event_join)
    router.add_post("/api/events", event_create)
    router.add_post("/api/events/close", event_close)
    router.add_get("/api/admin", admin)
    router.add_post("/api/admin/rank", admin_rank)
    router.add_post("/api/admin/suspension", admin_suspension)
    router.add_post("/api/admin/gold", admin_gold)
    router.add_post("/api/admin/item", admin_item)
    router.add_post("/api/admin/xp", admin_xp)
