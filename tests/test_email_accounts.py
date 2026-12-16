"""Registro por Gmail verificado, Configuración y preparación del reinicio."""
import asyncio
import re
import time

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import email_auth
from admin_system import effective_rank, is_owner, set_suspension
from database import GameDatabase
from reset_preparation import build_clean_database, prepare_reset
from web_app import register_web_routes
from web_auth import create_link_code, session_account

OWNER_TG = 111_000_111
PLAYER_TG = 222_000_222
PASSWORD = "clave-segura-1"


class FakeMailer:
    def __init__(self):
        self.sent = []

    def __call__(self, to, subject, body):
        self.sent.append((to, subject, body))

    def last_code(self):
        return re.search(r"\b(\d{6})\b", self.sent[-1][2]).group(1)


@pytest.fixture()
def db(tmp_path):
    database = GameDatabase(tmp_path / "email.sqlite3")
    database.initialize()
    return database


@pytest.fixture()
def mailer():
    return FakeMailer()


def register_verified(db, mailer, email="jugador@gmail.com",
                      password=PASSWORD):
    email_auth.register(db, email, password, mailer)
    return email_auth.verify_registration(db, email, mailer.last_code())


def test_register_verify_and_play_without_telegram(db, mailer):
    result = email_auth.register(db, "Nuevo.Jugador+ank@gmail.com",
                                 PASSWORD, mailer)
    assert result["ok"]
    # Sin verificar no puede entrar.
    with pytest.raises(email_auth.AuthError):
        email_auth.login(db, "nuevojugador@gmail.com", PASSWORD)
    session = email_auth.verify_registration(
        db, "nuevojugador@gmail.com", mailer.last_code())
    account_id = session_account(db, session["token"])
    assert account_id is not None and account_id < 0
    # Código reusado: rechazado.
    with pytest.raises(email_auth.AuthError):
        email_auth.verify_registration(
            db, "nuevojugador@gmail.com", mailer.last_code())
    # Puede crear personaje y jugar en la app sin Telegram.
    import game_service as svc
    created = svc.create_character(db, account_id, "HeroeGmail", "pacto",
                                   "auralis", "bastion")
    assert created["name"] == "HeroeGmail"
    # Login con la variante con puntos también funciona.
    again = email_auth.login(db, "nuevo.jugador@gmail.com", PASSWORD)
    assert session_account(db, again["token"]) == account_id


def test_duplicate_gmail_variants_and_disposable_rejected(db, mailer):
    register_verified(db, mailer, "dueno@gmail.com")
    for variant in ("dueno@gmail.com", "d.u.e.n.o@gmail.com",
                    "dueno+otro@gmail.com", "dueno@googlemail.com"):
        with pytest.raises(email_auth.AuthError):
            email_auth.register(db, variant, PASSWORD, mailer)
    with pytest.raises(email_auth.AuthError):
        email_auth.register(db, "alguien@mailinator.com", PASSWORD, mailer)
    with pytest.raises(email_auth.AuthError):
        email_auth.register(db, "alguien@yahoo.com", PASSWORD, mailer)


def test_code_expires_and_attempts_limited(db, mailer):
    now = time.time()
    email_auth.register(db, "caduca@gmail.com", PASSWORD, mailer, now=now)
    code = mailer.last_code()
    with pytest.raises(email_auth.AuthError):
        email_auth.verify_registration(
            db, "caduca@gmail.com", code, now=now + 16 * 60)
    email_auth.register(db, "intentos@gmail.com", PASSWORD, mailer)
    good = mailer.last_code()
    wrong = "000000" if good != "000000" else "111111"
    for _ in range(5):
        with pytest.raises(email_auth.AuthError):
            email_auth.verify_registration(db, "intentos@gmail.com", wrong)
    with pytest.raises(email_auth.AuthError):
        email_auth.verify_registration(db, "intentos@gmail.com", good)


def test_smtp_not_configured_degrades_clearly(db):
    with pytest.raises(email_auth.AuthError) as exc:
        email_auth.register(db, "sin.smtp@gmail.com", PASSWORD, None)
    assert exc.value.status == 503
    assert "se está activando" in exc.value.message
    # No queda cuenta pendiente ocupando el correo.
    with db.connection() as conn:
        count = conn.execute(
            "SELECT COUNT(*) AS n FROM account_credentials").fetchone()["n"]
    assert count == 0


def test_login_lockout_and_suspended_blocked(db, mailer, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER_TG))
    session = register_verified(db, mailer, "bloqueo@gmail.com")
    account_id = session_account(db, session["token"])
    for _ in range(5):
        with pytest.raises(email_auth.AuthError):
            email_auth.login(db, "bloqueo@gmail.com", "incorrecta-1")
    with pytest.raises(email_auth.AuthError) as exc:
        email_auth.login(db, "bloqueo@gmail.com", PASSWORD)
    assert exc.value.status == 429
    # Suspensión: ni login ni sesión existente.
    set_suspension(db, OWNER_TG, account_id, True, "prueba", "key-susp-gmail")
    assert session_account(db, session["token"]) is None


def test_password_change_closes_other_sessions_and_reset(db, mailer):
    first = register_verified(db, mailer, "sesiones@gmail.com")
    second = email_auth.login(db, "sesiones@gmail.com", PASSWORD)
    account_id = session_account(db, first["token"])
    view = email_auth.settings_view(db, account_id, first["token"])
    assert view["email"] == "sesiones@gmail.com" and view["email_verified"]
    assert len(view["sessions"]) == 2
    email_auth.change_password(db, account_id, PASSWORD, "clave-nueva-2",
                               current_token=first["token"])
    assert session_account(db, first["token"]) == account_id
    assert session_account(db, second["token"]) is None
    with pytest.raises(email_auth.AuthError):
        email_auth.login(db, "sesiones@gmail.com", PASSWORD)
    # Recuperación por código.
    email_auth.request_password_reset(db, "sesiones@gmail.com", mailer)
    email_auth.reset_password(db, "sesiones@gmail.com", mailer.last_code(),
                              "clave-recuperada-3")
    assert session_account(db, first["token"]) is None
    ok = email_auth.login(db, "sesiones@gmail.com", "clave-recuperada-3")
    assert session_account(db, ok["token"]) == account_id


def test_link_gmail_to_telegram_account_without_duplicating(db, mailer):
    db.upsert_user(PLAYER_TG, "jugador", "Jugador")
    hero = db.create_character(PLAYER_TG, "HeroeTelegram", "pacto",
                               "auralis", "bastion")
    email_auth.link_email_start(db, PLAYER_TG, "enlazado@gmail.com",
                                PASSWORD, mailer)
    email_auth.verify_link_email(db, PLAYER_TG, mailer.last_code())
    session = email_auth.login(db, "enlazado@gmail.com", PASSWORD)
    assert session_account(db, session["token"]) == PLAYER_TG
    import game_service as svc
    state = svc.account_state(db, PLAYER_TG)
    assert [c["id"] for c in state["characters"]] == [hero]
    # Cambiar correo con verificación del nuevo.
    email_auth.change_email_start(db, PLAYER_TG, "nuevo.correo@gmail.com",
                                  PASSWORD, mailer)
    email_auth.verify_change_email(db, PLAYER_TG, mailer.last_code())
    assert email_auth.settings_view(db, PLAYER_TG)["email"] == \
        "nuevo.correo@gmail.com"
    # Desvincular Gmail deja la cuenta de Telegram intacta.
    email_auth.unlink_email(db, PLAYER_TG, PASSWORD)
    assert email_auth.settings_view(db, PLAYER_TG)["email"] is None
    assert svc.account_state(db, PLAYER_TG)["characters"][0]["id"] == hero


def test_link_and_unlink_telegram(db, mailer):
    session = register_verified(db, mailer, "fusion@gmail.com")
    account_id = session_account(db, session["token"])
    import game_service as svc
    hero = svc.create_character(db, account_id, "HeroeFusion", "pacto",
                                "auralis", "bastion")["id"]
    # Telegram vacío: se fusiona y el personaje pasa a esa cuenta.
    db.upsert_user(PLAYER_TG, "vacio", "Vacío")
    code = create_link_code(db, PLAYER_TG)
    result = email_auth.link_telegram(db, account_id, code)
    assert result["account_id"] == PLAYER_TG
    assert svc.account_state(db, PLAYER_TG)["characters"][0]["id"] == hero
    # La sesión anterior sigue válida tras la fusión.
    assert session_account(db, session["token"]) == PLAYER_TG
    # Desvincular vuelve a cuenta solo-Gmail conservando el personaje.
    unlinked = email_auth.unlink_telegram(db, PLAYER_TG, PASSWORD,
                                          current_token=session["token"])
    assert unlinked["account_id"] < 0
    assert svc.account_state(
        db, unlinked["account_id"])["characters"][0]["id"] == hero
    # Telegram con personajes propios: no se fusiona.
    db.upsert_user(OWNER_TG, "ocupado", "Ocupado")
    db.create_character(OWNER_TG, "OtroHeroe", "pacto", "auralis", "bastion")
    code = create_link_code(db, OWNER_TG)
    with pytest.raises(email_auth.AuthError):
        email_auth.link_telegram(db, unlinked["account_id"], code)


def test_owner_email_grants_owner_and_ank(db, mailer, monkeypatch):
    monkeypatch.setenv("OWNER_EMAIL", "Propietario.Ank@gmail.com")
    session = register_verified(db, mailer, "propietarioank@gmail.com")
    account_id = session_account(db, session["token"])
    assert effective_rank(db, account_id) == "owner"
    assert is_owner(db, account_id)
    import game_service as svc
    created = svc.create_character(db, account_id, "ANK", "pacto",
                                   "auralis", "bastion")
    assert created["display_name"].endswith("👑 Owner")
    other = register_verified(db, mailer, "normal@gmail.com")
    other_id = session_account(db, other["token"])
    assert effective_rank(db, other_id) is None


def test_reset_preparation_preserves_only_owner(db, mailer, tmp_path):
    register_verified(db, mailer, "propietario@gmail.com")
    register_verified(db, mailer, "jugador2@gmail.com")
    db.upsert_user(PLAYER_TG, "telegram", "Telegram")
    db.create_character(PLAYER_TG, "SeBorra", "pacto", "auralis", "bastion")
    archive = tmp_path / "archive.sqlite3"
    clean = tmp_path / "clean.sqlite3"
    result = prepare_reset(db.path, archive, clean, "propietario@gmail.com")
    assert result["owner_email"] == "propietario@gmail.com"
    # El archivo conserva todo; la limpia solo al propietario, sin héroes.
    archived = GameDatabase(archive)
    assert archived.list_characters(PLAYER_TG)
    clean_db = GameDatabase(clean)
    with clean_db.connection() as conn:
        users = conn.execute("SELECT telegram_id FROM users").fetchall()
        characters = conn.execute(
            "SELECT COUNT(*) AS n FROM characters").fetchone()["n"]
        rank = conn.execute(
            "SELECT rank FROM account_admin_state").fetchone()["rank"]
    assert len(users) == 1 and characters == 0 and rank == "owner"
    # El propietario entra en la base limpia con su misma contraseña.
    session = email_auth.login(clean_db, "propietario@gmail.com", PASSWORD)
    assert session_account(clean_db, session["token"]) == -1
    # Sin registro del propietario no hay reinicio.
    with pytest.raises(RuntimeError):
        prepare_reset(db.path, tmp_path / "a2.sqlite3",
                      tmp_path / "c2.sqlite3", "nadie@gmail.com")


def test_http_register_login_settings(db, mailer):
    async def scenario(client):
        status = await client.get("/api/auth/status")
        assert (await status.json())["email_registration"] is True
        registered = await client.post("/api/auth/register", json={
            "email": "http@gmail.com", "password": PASSWORD})
        assert registered.status == 200
        verified = await client.post("/api/auth/verify", json={
            "email": "http@gmail.com", "code": mailer.last_code()})
        assert verified.status == 200
        client.session.cookie_jar.update_cookies(
            {"game_ank_session": verified.cookies["game_ank_session"].value})
        me = await client.get("/api/me")
        assert me.status == 200 and (await me.json())["characters"] == []
        settings = await client.get("/api/settings")
        body = await settings.json()
        assert body["email"] == "http@gmail.com"
        assert body["telegram_linked"] is False
        assert len(body["sessions"]) == 1
        # Sin cabecera CSRF no se cambia la contraseña.
        denied = await client.post("/api/settings/password", json={
            "current_password": PASSWORD, "new_password": "otra-clave-9"})
        assert denied.status == 403

    async def main():
        app = web.Application()
        app["db"] = db
        app["mail_sender"] = mailer
        register_web_routes(app)
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            await scenario(client)
        finally:
            await client.close()
    asyncio.run(main())


def test_http_email_registration_not_configured(db, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)

    async def scenario(client):
        status = await client.get("/api/auth/status")
        assert (await status.json())["email_registration"] is False
        registered = await client.post("/api/auth/register", json={
            "email": "http2@gmail.com", "password": PASSWORD})
        assert registered.status == 503
        assert "se está activando" in (await registered.json())["error"]

    async def main():
        app = web.Application()
        app["db"] = db
        register_web_routes(app)
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            await scenario(client)
        finally:
            await client.close()
    asyncio.run(main())


def test_reregister_existing_account_never_overwrites_it(db, mailer):
    """Regresión: crear de nuevo una cuenta existente no la toca."""
    session = register_verified(db, mailer, "dueno.cuenta@gmail.com")
    account_id = session_account(db, session["token"])
    import game_service as svc
    hero = svc.create_character(db, account_id, "HeroeIntacto", "pacto",
                                "auralis", "bastion")["id"]
    for variant in ("duenocuenta@gmail.com", "dueno.cuenta+otro@gmail.com",
                    "duenocuenta@googlemail.com"):
        with pytest.raises(email_auth.AuthError) as exc:
            email_auth.register(db, variant, "clave-del-atacante-9", mailer)
        assert exc.value.status == 409
        assert "ya existe" in exc.value.message
    # Contraseña original, sesión y personaje intactos.
    again = email_auth.login(db, "duenocuenta@gmail.com", PASSWORD)
    assert session_account(db, again["token"]) == account_id
    assert session_account(db, session["token"]) == account_id
    with pytest.raises(email_auth.AuthError):
        email_auth.login(db, "duenocuenta@gmail.com", "clave-del-atacante-9")
    assert svc.account_state(db, account_id)["characters"][0]["id"] == hero


def test_reregister_pending_or_linked_account_never_overwrites(db, mailer):
    # Registro pendiente: no se sobrescribe la contraseña al reintentar.
    email_auth.register(db, "pendiente@gmail.com", PASSWORD, mailer)
    code = mailer.last_code()
    with pytest.raises(email_auth.AuthError) as exc:
        email_auth.register(db, "pendiente@gmail.com",
                            "clave-del-atacante-9", mailer)
    assert exc.value.status == 409
    session = email_auth.verify_registration(db, "pendiente@gmail.com", code)
    account_id = session_account(db, session["token"])
    ok = email_auth.login(db, "pendiente@gmail.com", PASSWORD)
    assert session_account(db, ok["token"]) == account_id
    # Cuenta de Telegram con Gmail enlazado: crear cuenta con ese Gmail
    # no duplica ni borra personajes ni cambia la contraseña.
    db.upsert_user(PLAYER_TG, "jugador", "Jugador")
    hero = db.create_character(PLAYER_TG, "HeroeTelegram2", "pacto",
                               "auralis", "bastion")
    email_auth.link_email_start(db, PLAYER_TG, "enlazado2@gmail.com",
                                PASSWORD, mailer)
    email_auth.verify_link_email(db, PLAYER_TG, mailer.last_code())
    with pytest.raises(email_auth.AuthError) as exc:
        email_auth.register(db, "enlazado2@gmail.com",
                            "clave-del-atacante-9", mailer)
    assert exc.value.status == 409
    session = email_auth.login(db, "enlazado2@gmail.com", PASSWORD)
    assert session_account(db, session["token"]) == PLAYER_TG
    import game_service as svc
    assert svc.account_state(db, PLAYER_TG)["characters"][0]["id"] == hero
