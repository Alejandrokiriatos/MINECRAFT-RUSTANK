"""«Entrar con Google»: registro sin correo y cuenta existente intacta."""
import asyncio
import re

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import email_auth
import google_auth
from admin_system import is_owner, set_suspension
from database import GameDatabase
from reset_preparation import prepare_reset
from web_app import register_web_routes
from web_auth import session_account

PASSWORD = "clave-segura-1"
OWNER_TG = 111_000_111


class FakeMailer:
    def __init__(self):
        self.sent = []

    def __call__(self, to, subject, body):
        self.sent.append((to, subject, body))

    def last_code(self):
        return re.search(r"\b(\d{6})\b", self.sent[-1][2]).group(1)


@pytest.fixture()
def db(tmp_path):
    database = GameDatabase(tmp_path / "google.sqlite3")
    database.initialize()
    return database


def test_google_registers_verified_and_plays(db):
    session = email_auth.google_login(db, "Nuevo.Jugador@gmail.com", "sub-1")
    account_id = session_account(db, session["token"])
    assert account_id is not None and account_id < 0
    view = email_auth.settings_view(db, account_id)
    assert view["email"] == "nuevo.jugador@gmail.com"
    assert view["email_verified"] and view["google_linked"]
    assert not view["has_password"]
    import game_service as svc
    created = svc.create_character(db, account_id, "HeroeGoogle", "pacto",
                                   "auralis", "bastion")
    assert created["name"] == "HeroeGoogle"
    # Segunda entrada con variante del mismo Gmail: misma cuenta.
    again = email_auth.google_login(db, "nuevojugador+ank@googlemail.com",
                                    "sub-1")
    assert session_account(db, again["token"]) == account_id
    # Puede crear contraseña en Configuración y entrar también con ella.
    email_auth.change_password(db, account_id, "", PASSWORD)
    by_password = email_auth.login(db, "nuevojugador@gmail.com", PASSWORD)
    assert session_account(db, by_password["token"]) == account_id


def test_google_enters_existing_account_without_touching_it(db):
    session = email_auth.register(db, "dueno@gmail.com", PASSWORD, None)
    account_id = session_account(db, session["token"])
    import game_service as svc
    svc.create_character(db, account_id, "PersonajeDueno", "legion",
                         "varkh", "bastion")
    google_session = email_auth.google_login(db, "d.u.e.n.o@gmail.com",
                                             "sub-dueno")
    assert session_account(db, google_session["token"]) == account_id
    # Contraseña y personaje intactos.
    assert session_account(
        db, email_auth.login(db, "dueno@gmail.com", PASSWORD)["token"]
    ) == account_id
    assert svc.account_state(db, account_id)["characters"]


def test_google_activates_pending_and_invalidates_pending_password(db):
    import time
    now = time.time()
    with db.connection() as conn:
        email_auth.initialize_email_schema(conn)
        conn.execute(
            "INSERT INTO users(telegram_id, username, first_name) "
            "VALUES(-5,NULL,NULL)")
        conn.execute(
            "INSERT INTO account_credentials(account_id, password_hash, "
            "pending_email, pending_normalized, created_at, updated_at) "
            "VALUES(-5,?,?,?,?,?)",
            (email_auth.hash_password("clave-ajena-1"),
             "pendiente@gmail.com", "pendiente@gmail.com", now, now))
    session = email_auth.google_login(db, "pendiente@gmail.com", "sub-p")
    account_id = session_account(db, session["token"])
    assert account_id == -5
    with pytest.raises(email_auth.AuthError):
        email_auth.login(db, "pendiente@gmail.com", "clave-ajena-1")
    assert email_auth.settings_view(db, account_id)["email_verified"]


def test_google_rejects_suspended(db, monkeypatch):
    session = email_auth.google_login(db, "suspendido@gmail.com", "sub-s")
    account_id = session_account(db, session["token"])
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER_TG))
    set_suspension(db, OWNER_TG, account_id, True, "prueba", "key-google")
    with pytest.raises(email_auth.AuthError) as exc:
        email_auth.google_login(db, "suspendido@gmail.com", "sub-s")
    assert exc.value.status == 403


def test_google_owner_email_counts_as_verified(db, monkeypatch):
    monkeypatch.setenv("OWNER_EMAIL", "propietario@gmail.com")
    session = email_auth.google_login(db, "propietario@gmail.com", "sub-o")
    account_id = session_account(db, session["token"])
    assert is_owner(db, account_id)


def test_google_configured_only_with_both_vars(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET", raising=False)
    assert not google_auth.configured()
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "cliente")
    assert not google_auth.configured()
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "secreto")
    assert google_auth.configured()
    url = google_auth.authorize_url(
        "https://game-ank.onrender.com/api/auth/google/callback",
        "estado", "verificador")
    assert "accounts.google.com" in url and "code_challenge=" in url


def test_http_google_flow_and_status(db, monkeypatch):
    asyncio.run(_http_google_flow(db, monkeypatch))


async def _http_google_flow(db, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "cliente")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "secreto")
    app = web.Application()
    app["db"] = db
    app["google_exchanger"] = lambda code, uri, verifier: {
        "email": "web.google@gmail.com", "sub": "sub-web"}
    register_web_routes(app)
    async with TestClient(TestServer(app)) as client:
        status = await (await client.get("/api/auth/status")).json()
        assert status["google_login"] is False  # beta: sin botón Google
        start = await client.get("/api/auth/google/start",
                                 allow_redirects=False)
        assert start.status == 302
        assert "accounts.google.com" in start.headers["Location"]
        state = start.cookies["game_ank_google_state"].value
        callback = await client.get(
            f"/api/auth/google/callback?code=abc&state={state}",
            allow_redirects=False)
        assert callback.status == 302
        assert callback.headers["Location"] == "/app#/inicio"
        assert "game_ank_session" in callback.cookies
        token = callback.cookies["game_ank_session"].value
        me = await client.get(
            "/api/me", headers={"Cookie": f"game_ank_session={token}"})
        assert me.status == 200
        # Estado incorrecto: aviso claro, sin sesión nueva.
        bad = await client.get(
            "/api/auth/google/callback?code=abc&state=malo",
            allow_redirects=False)
        assert bad.status == 302
        assert bad.cookies["game_ank_notice"].value == "google-error"


def test_http_google_not_configured_explains(db, monkeypatch):
    asyncio.run(_http_google_not_configured(db, monkeypatch))


async def _http_google_not_configured(db, monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET", raising=False)
    app = web.Application()
    app["db"] = db
    register_web_routes(app)
    async with TestClient(TestServer(app)) as client:
        status = await (await client.get("/api/auth/status")).json()
        assert status["google_login"] is False
        start = await client.get("/api/auth/google/start",
                                 allow_redirects=False)
        assert start.status == 302
        assert start.cookies["game_ank_notice"].value == "google-pendiente"
        page = await (await client.get("/app/app.js")).text()
        assert "Entrar con Google" not in page
        assert "Versión beta" in page


def test_reset_preserves_google_owner_without_password(db, tmp_path):
    email_auth.google_login(db, "propietario@gmail.com", "sub-owner")
    result = prepare_reset(db.path, tmp_path / "archive.sqlite3",
                           tmp_path / "clean.sqlite3",
                           "propietario@gmail.com")
    clean = GameDatabase(tmp_path / "clean.sqlite3")
    clean.initialize()
    # En la base limpia entra con Google y consta como Owner.
    session = email_auth.google_login(clean, "propietario@gmail.com",
                                      "sub-owner")
    account_id = session_account(clean, session["token"])
    from admin_system import is_owner
    assert is_owner(clean, account_id)
    assert result["owner_email"] == "propietario@gmail.com"
